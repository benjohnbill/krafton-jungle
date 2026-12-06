// ratchet-authz: minimal Docker Engine authorization plugin for the ratchet spike.
//
// Stdlib only. Written in Go so the request body is decoded with the same
// encoding/json semantics the daemon uses (case-insensitive keys, last
// duplicate wins); see docs.docker.com/engine/extend/plugins_authorization.
//
// Modes:
//
//	single  plugin socket; evaluates rules in-process.
//	front   plugin socket; allows non-gated requests at once, forwards gated
//	        requests (create/update) to an evaluator with a timeout and denies
//	        them if the evaluator fails (fail-closed for gated paths only).
//	eval    evaluator socket used by front; same evaluation as single.
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"strconv"
	"strings"
	"sync"
	"time"
)

// authzReq mirrors moby pkg/authorization.Request (only the fields we use).
type authzReq struct {
	RequestMethod string `json:"RequestMethod,omitempty"`
	RequestURI    string `json:"RequestUri,omitempty"`
	RequestBody   []byte `json:"RequestBody,omitempty"`
}

type authzRes struct {
	Allow bool   `json:"Allow"`
	Msg   string `json:"Msg,omitempty"`
	Err   string `json:"Err,omitempty"`
}

// Rule file (JSON). Re-read when its mtime or size changes.
type ruleSet struct {
	Revision int    `json:"revision"`
	Rules    []rule `json:"rules"`
}

type rule struct {
	ID           string   `json:"id"`
	Mode         string   `json:"mode"`  // enforce | audit | off
	Check        string   `json:"check"` // memory_limit_required
	MinBytes     int64    `json:"min_bytes"`
	Message      string   `json:"message"`
	FixHint      string   `json:"fix_hint"`
	ExemptImages []string `json:"exempt_image_prefixes"`
	ExemptNames  []string `json:"exempt_name_prefixes"`
	ExemptLabels []string `json:"exempt_labels"` // "key=value"
}

var (
	mode     = flag.String("mode", "single", "single | front | eval")
	sockPath = flag.String("sock", "/run/docker/plugins/ratchet.sock", "listen socket")
	backend  = flag.String("backend", "/run/ratchet/eval.sock", "evaluator socket (front mode)")
	timeout  = flag.Duration("timeout", 1500*time.Millisecond, "evaluator timeout (front mode)")
	rulesPth = flag.String("rules", "/etc/ratchet/rules.json", "rule file")
	faultPth = flag.String("fault", "/run/ratchet/fault", "fault-injection file (experiments only)")
)

// ---------- gating ----------

var (
	versionPrefix = regexp.MustCompile(`^/v[0-9.]+`)
	reContainerUp = regexp.MustCompile(`^/containers/[^/]+/update$`)
	reServiceUp   = regexp.MustCompile(`^/services/[^/]+/update$`)
)

type kind int

const (
	notGated kind = iota
	containerCreate
	containerUpdate
	serviceCreate
	serviceUpdate
)

func gate(method, rawURI string) (kind, url.Values) {
	if method != http.MethodPost {
		return notGated, nil
	}
	u, err := url.Parse(rawURI)
	if err != nil {
		// Unparseable URI on a POST: treat as gated create so it fails closed.
		return containerCreate, nil
	}
	p := versionPrefix.ReplaceAllString(u.Path, "")
	switch {
	case p == "/containers/create":
		return containerCreate, u.Query()
	case reContainerUp.MatchString(p):
		return containerUpdate, u.Query()
	case p == "/services/create":
		return serviceCreate, u.Query()
	case reServiceUp.MatchString(p):
		return serviceUpdate, u.Query()
	}
	return notGated, nil
}

// ---------- rules snapshot ----------

type snapshot struct {
	mu      sync.Mutex
	rs      *ruleSet
	modTime time.Time
	size    int64
	lastErr string
}

var snap snapshot

// current returns the last known good rule set, reloading if the file changed.
// An invalid file keeps the previous snapshot (logged). No snapshot at all
// returns nil, which the evaluator treats as fail-closed for gated requests.
func (s *snapshot) current() *ruleSet {
	s.mu.Lock()
	defer s.mu.Unlock()
	fi, err := os.Stat(*rulesPth)
	if err != nil {
		if s.lastErr != err.Error() {
			log.Printf("rules: stat: %v (keeping revision %v)", err, rev(s.rs))
			s.lastErr = err.Error()
		}
		return s.rs
	}
	if s.rs != nil && fi.ModTime().Equal(s.modTime) && fi.Size() == s.size {
		return s.rs
	}
	b, err := os.ReadFile(*rulesPth)
	if err == nil {
		var rs ruleSet
		if err = json.Unmarshal(b, &rs); err == nil {
			s.rs, s.modTime, s.size, s.lastErr = &rs, fi.ModTime(), fi.Size(), ""
			log.Printf("rules: loaded revision %d (%d rules)", rs.Revision, len(rs.Rules))
			return s.rs
		}
	}
	if s.lastErr != err.Error() {
		log.Printf("rules: invalid file: %v (keeping revision %v)", err, rev(s.rs))
		s.lastErr = err.Error()
	}
	s.modTime, s.size = fi.ModTime(), fi.Size()
	return s.rs
}

func rev(rs *ruleSet) any {
	if rs == nil {
		return "none"
	}
	return rs.Revision
}

// ---------- fault injection (experiments only) ----------

// fault returns (scope, delay). File content: "sleep_all <ms>" or "sleep_gated <ms>".
func fault() (string, time.Duration) {
	b, err := os.ReadFile(*faultPth)
	if err != nil {
		return "", 0
	}
	f := strings.Fields(string(b))
	if len(f) != 2 {
		return "", 0
	}
	ms, _ := strconv.Atoi(f[1])
	return f[0], time.Duration(ms) * time.Millisecond
}

func injectFault(g kind) {
	scope, d := fault()
	if d > 0 && (scope == "sleep_all" || (scope == "sleep_gated" && g != notGated)) {
		time.Sleep(d)
	}
}

// ---------- evaluation ----------

// Bodies are decoded with encoding/json like the daemon does
// (daemon/internal/runconfig.decodeCreateRequest), so case-folded or duplicate
// keys resolve the same way on both sides.
type containerCreateBody struct {
	Image      string
	Labels     map[string]string
	HostConfig *struct{ Memory int64 }
}

type containerUpdateBody struct{ Memory int64 }

type serviceSpecBody struct {
	Name         string
	Labels       map[string]string
	TaskTemplate struct {
		ContainerSpec *struct {
			Image  string
			Labels map[string]string
		}
		Resources *struct {
			Limits *struct{ MemoryBytes int64 }
		}
	}
}

type subject struct {
	image  string
	name   string
	labels map[string]string
	memory int64 // 0 = no limit; -1 = remove limit (update)
	isUpd  bool  // update: 0 means "unchanged"
}

func parseSubject(g kind, body []byte, q url.Values) (subject, error) {
	var s subject
	switch g {
	case containerCreate:
		var b containerCreateBody
		if len(body) > 0 {
			if err := json.Unmarshal(body, &b); err != nil {
				return s, err
			}
		}
		s.image, s.labels, s.name = b.Image, b.Labels, q.Get("name")
		if b.HostConfig != nil {
			s.memory = b.HostConfig.Memory
		}
	case containerUpdate:
		var b containerUpdateBody
		if len(body) > 0 {
			if err := json.Unmarshal(body, &b); err != nil {
				return s, err
			}
		}
		s.memory, s.isUpd = b.Memory, true
	case serviceCreate, serviceUpdate:
		var b serviceSpecBody
		if len(body) > 0 {
			if err := json.Unmarshal(body, &b); err != nil {
				return s, err
			}
		}
		s.name, s.labels = b.Name, b.Labels
		if cs := b.TaskTemplate.ContainerSpec; cs != nil {
			s.image = cs.Image
		}
		if r := b.TaskTemplate.Resources; r != nil && r.Limits != nil {
			s.memory = r.Limits.MemoryBytes
		}
	}
	return s, nil
}

func exempt(r rule, s subject) bool {
	for _, p := range r.ExemptImages {
		if s.image != "" && strings.HasPrefix(s.image, p) {
			return true
		}
	}
	for _, p := range r.ExemptNames {
		if s.name != "" && strings.HasPrefix(strings.TrimPrefix(s.name, "/"), p) {
			return true
		}
	}
	for _, kv := range r.ExemptLabels {
		k, v, _ := strings.Cut(kv, "=")
		if got, ok := s.labels[k]; ok && got == v {
			return true
		}
	}
	return false
}

func evaluate(req *authzReq) authzRes {
	g, q := gate(req.RequestMethod, req.RequestURI)
	injectFault(g)
	if g == notGated {
		return authzRes{Allow: true}
	}
	rs := snap.current()
	if rs == nil {
		return authzRes{Allow: false, Msg: "ratchet: no rule snapshot loaded (fail-closed for create/update)"}
	}
	s, err := parseSubject(g, req.RequestBody, q)
	if err != nil {
		// The daemon would reject a body it cannot decode as well; deny with the reason.
		return authzRes{Allow: false, Msg: "ratchet: cannot decode request body: " + err.Error()}
	}
	for _, r := range rs.Rules {
		if r.Mode == "off" || r.Check != "memory_limit_required" || exempt(r, s) {
			continue
		}
		violated := false
		switch {
		case s.isUpd:
			violated = s.memory < 0 // removing the limit
		default:
			violated = s.memory <= 0 || (r.MinBytes > 0 && s.memory < r.MinBytes)
		}
		if !violated {
			continue
		}
		msg := fmt.Sprintf("[%s rev %d] %s Fix: %s", r.ID, rs.Revision, r.Message, r.FixHint)
		if r.Mode == "audit" {
			log.Printf("audit: would deny %s %s: %s", req.RequestMethod, req.RequestURI, msg)
			continue
		}
		return authzRes{Allow: false, Msg: msg}
	}
	return authzRes{Allow: true}
}

// ---------- front -> eval forwarding ----------

var evalClient *http.Client

func forward(raw []byte) authzRes {
	ctx, cancel := context.WithTimeout(context.Background(), *timeout)
	defer cancel()
	hreq, _ := http.NewRequestWithContext(ctx, http.MethodPost, "http://eval/AuthZPlugin.AuthZReq", bytes.NewReader(raw))
	resp, err := evalClient.Do(hreq)
	if err != nil {
		return authzRes{Allow: false, Msg: "ratchet: evaluator unavailable, create/update denied (fail-closed): " + err.Error()}
	}
	defer resp.Body.Close()
	var out authzRes
	if err := json.NewDecoder(resp.Body).Decode(&out); err != nil || resp.StatusCode != http.StatusOK {
		return authzRes{Allow: false, Msg: fmt.Sprintf("ratchet: evaluator error (status %d), create/update denied (fail-closed)", resp.StatusCode)}
	}
	return out
}

// ---------- HTTP ----------

func writeJSON(w http.ResponseWriter, v any) {
	w.Header().Set("Content-Type", "application/vnd.docker.plugins.v1.2+json")
	_ = json.NewEncoder(w).Encode(v)
}

func handleReq(w http.ResponseWriter, r *http.Request) {
	start := time.Now()
	raw, err := io.ReadAll(r.Body)
	if err != nil {
		writeJSON(w, authzRes{Err: "ratchet: read: " + err.Error()})
		return
	}
	var req authzReq
	if err := json.Unmarshal(raw, &req); err != nil {
		writeJSON(w, authzRes{Err: "ratchet: decode: " + err.Error()})
		return
	}
	var res authzRes
	switch *mode {
	case "front":
		if g, _ := gate(req.RequestMethod, req.RequestURI); g == notGated {
			res = authzRes{Allow: true}
		} else {
			res = forward(raw)
		}
	default:
		res = evaluate(&req)
	}
	if g, _ := gate(req.RequestMethod, req.RequestURI); g != notGated || !res.Allow {
		log.Printf("decision mode=%s allow=%v %s %s took=%s msg=%q", *mode, res.Allow, req.RequestMethod, req.RequestURI, time.Since(start), res.Msg)
	}
	writeJSON(w, res)
}

func main() {
	flag.Parse()
	log.SetFlags(log.LstdFlags | log.Lmicroseconds)
	if *mode == "front" {
		evalClient = &http.Client{Transport: &http.Transport{
			DialContext: func(ctx context.Context, _, _ string) (net.Conn, error) {
				var d net.Dialer
				return d.DialContext(ctx, "unix", *backend)
			},
		}}
	} else {
		snap.current()
	}
	mux := http.NewServeMux()
	mux.HandleFunc("/Plugin.Activate", func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, map[string][]string{"Implements": {"authz"}})
	})
	mux.HandleFunc("/AuthZPlugin.AuthZReq", handleReq)
	mux.HandleFunc("/AuthZPlugin.AuthZRes", func(w http.ResponseWriter, r *http.Request) {
		_, _ = io.Copy(io.Discard, r.Body)
		writeJSON(w, authzRes{Allow: true})
	})
	_ = os.Remove(*sockPath)
	l, err := net.Listen("unix", *sockPath)
	if err != nil {
		log.Fatal(err)
	}
	log.Printf("ratchet-authz mode=%s listening on %s", *mode, *sockPath)
	log.Fatal(http.Serve(l, mux))
}
