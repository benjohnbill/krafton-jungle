"""Deterministic checker for proposed ratchet rules (YAML + CEL and Rego).

Run: /tmp/nmm-rules-venv/bin/python check.py [--proposals proposals] [--out results]
Needs: /tmp/nmm-rules-venv with cel-expr-python, cel-python, pyyaml, jsonschema,
protobuf; Docker with openpolicyagent/opa:latest (containers are named nmm-*
and removed on exit).

Checks per proposal (definitions follow 11-validation-criteria.md, H-method-llm):
  V  schema: envelope / module structure, mode, kind, requiresFacts declared
     type: every CEL expression compiles in a typed environment built from
           schema/input-schema.json and returns bool (cel-expr-python, the CEL
           C++ runtime); Rego passes `opa check --strict -s input-schema.json`
     actions: Guard action is T0/T1, or request_approval with a T2 target
  C  replay on the incident record: the rule fires before labels.impact_at.
     Gate counts only when it fires on one of labels.causal_containers
     (pre-registered); Guard and Baseline count on any firing before impact.
  FP the rule fires on at least one healthy record (Gate on any create,
     Guard on any sample window, Baseline on the host).
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime
from pathlib import Path

import yaml
import celpy
from cel_expr_python import cel
from google.protobuf import descriptor_pb2, descriptor_pool, json_format, message_factory

ROOT = Path(__file__).resolve().parent
SCHEMA = json.loads((ROOT / "schema" / "input-schema.json").read_text())
ACTIONS = json.loads((ROOT / "schema" / "actions.json").read_text())
OPA_IMAGE = "openpolicyagent/opa:latest"
KIND_VARS = {"Gate": ["container", "deploy", "app", "host", "facts"],
             "Guard": ["sample", "host"], "Baseline": ["host"]}
DURATION = re.compile(r"^(\d+)(s|m|h|d)$")


def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


# ------------------------------------------------------------------ typed CEL env from JSON Schema

def _camel(path):
    return "".join(p[:1].upper() + p[1:] for p in re.split(r"[_.\-]", path) if p)


def build_pool():
    F = descriptor_pb2.FieldDescriptorProto
    fdp = descriptor_pb2.FileDescriptorProto(name="ratchet_input.proto", package="ratchet", syntax="proto3")

    def add_msg(name, schema, parent=None):
        m = (parent.nested_type.add(name=name) if parent else fdp.message_type.add(name=name))
        for i, (fname, fs) in enumerate(schema.get("properties", {}).items(), 1):
            full = f"{name}{_camel(fname)}"
            t = fs.get("type")
            f = m.field.add(name=fname, number=i, json_name=fname)
            if t == "object" and "properties" in fs:
                sub = add_msg(full, fs)
                f.type, f.label, f.type_name = F.TYPE_MESSAGE, F.LABEL_OPTIONAL, f".ratchet.{full}"
            elif t == "object":  # map<string,string>
                e = m.nested_type.add(name=f"{_camel(fname)}Entry")
                e.options.map_entry = True
                e.field.add(name="key", number=1, type=F.TYPE_STRING, label=F.LABEL_OPTIONAL)
                e.field.add(name="value", number=2, type=F.TYPE_STRING, label=F.LABEL_OPTIONAL)
                f.type, f.label, f.type_name = F.TYPE_MESSAGE, F.LABEL_REPEATED, f".ratchet.{name}.{_camel(fname)}Entry"
            elif t == "array":
                it = fs["items"]
                f.label = F.LABEL_REPEATED
                if it.get("type") == "object":
                    add_msg(full, it)
                    f.type, f.type_name = F.TYPE_MESSAGE, f".ratchet.{full}"
                else:
                    f.type = {"string": F.TYPE_STRING, "integer": F.TYPE_INT64, "number": F.TYPE_DOUBLE, "boolean": F.TYPE_BOOL}[it["type"]]
            else:
                f.label = F.LABEL_OPTIONAL
                f.type = {"string": F.TYPE_STRING, "integer": F.TYPE_INT64, "number": F.TYPE_DOUBLE, "boolean": F.TYPE_BOOL}[t]
        return m

    for top, s in SCHEMA["properties"].items():
        add_msg(_camel(top), s)
    pool = descriptor_pool.DescriptorPool()
    pool.Add(fdp)
    classes = {top: message_factory.GetMessageClass(pool.FindMessageTypeByName(f"ratchet.{_camel(top)}"))
               for top in SCHEMA["properties"]}
    return pool, classes


POOL, CLASSES = build_pool()
ENVS = {k: cel.NewEnv(descriptor_pool=POOL, variables={v: cel.Type(f"ratchet.{_camel(v)}") for v in vs})
        for k, vs in KIND_VARS.items()}
CELPY_ENV = celpy.Environment()


def to_msgs(ctx):
    return {k: json_format.ParseDict(v, CLASSES[k]()) for k, v in ctx.items()}


# ------------------------------------------------------------------ records

def load_records(records_dir):
    inc = {p.stem: json.loads(p.read_text()) for p in sorted((Path(records_dir) / "incidents").glob("*.json"))}
    healthy = {p.stem: json.loads(p.read_text()) for p in sorted((Path(records_dir) / "healthy").glob("*.json"))}
    return inc, healthy


def gate_contexts(rec):
    for c in rec["creates"]:
        yield c["at"], c["container"]["name"], {"container": c["container"], "deploy": c["deploy"], "app": c["app"],
                                                "host": rec["host"], "facts": c["facts"]}


def first_ts(rec):
    ts = [c["at"] for c in rec["creates"]] + [s["t"] for s in rec["samples"]]
    return min(ts)


def guard_fire_times(flags, samples, for_s):
    """flags[i] is the condition on samples[i]; return times the rule fires (rising edges)."""
    out, start, fired = [], None, False
    for f, s in zip(flags, samples):
        t = parse_ts(s["t"])
        if f:
            if start is None:
                start, fired = t, False
            if not fired and (t - start).total_seconds() >= for_s:
                out.append(s["t"])
                fired = True
        else:
            start, fired = None, False
    return out


def dur_seconds(d):
    m = DURATION.match(str(d))
    n, u = int(m.group(1)), m.group(2)
    return n * {"s": 1, "m": 60, "h": 3600, "d": 86400}[u]


def strip_fences(text):
    t = text.strip()
    t = re.sub(r"^```[a-zA-Z]*\s*\n", "", t)
    t = re.sub(r"\n```\s*$", "", t)
    return t.strip()


# ------------------------------------------------------------------ CEL rules

SPEC_KEYS = {"Gate": {"mode", "requiresFacts", "match", "validations", "fixHint", "fixHintExpression"},
             "Guard": {"mode", "condition", "for", "action"},
             "Baseline": {"mode", "validations", "fixHint"}}


def check_action(action):
    if not isinstance(action, dict) or not isinstance(action.get("name"), str):
        return "action must be a mapping with a name"
    name = action["name"]
    params = action.get("params", {}) or {}
    if not isinstance(params, dict) or not all(isinstance(v, str) for v in params.values()):
        return "action.params must map to strings"
    if name in ACTIONS["T0"] or name in ACTIONS["T1"]:
        return None
    if name == "request_approval":
        if params.get("proposed") in ACTIONS["T2_via_request_approval"]:
            return None
        return f"request_approval proposes {params.get('proposed')!r}, not a T2 catalog action"
    return f"action {name!r} is not in the T0/T1 catalog"


class CelRule:
    def __init__(self, text):
        self.text = text
        self.errors = {"schema": [], "type": [], "actions": []}
        self.kind = None
        self.exprs = {}
        self.programs = {}
        self.celpy_programs = {}
        try:
            doc = yaml.safe_load(strip_fences(text))
        except Exception as e:  # noqa: BLE001
            self.errors["schema"].append(f"YAML parse: {e}")
            return
        if not isinstance(doc, dict):
            self.errors["schema"].append("rule is not a YAML mapping")
            return
        self.doc = doc
        if doc.get("apiVersion") != "ratchet/v0":
            self.errors["schema"].append(f"apiVersion {doc.get('apiVersion')!r}")
        kind = doc.get("kind")
        if kind not in KIND_VARS:
            self.errors["schema"].append(f"kind {kind!r}")
            return
        self.kind = kind
        spec = doc.get("spec")
        if not isinstance(spec, dict):
            self.errors["schema"].append("spec missing")
            return
        extra = set(spec) - SPEC_KEYS[kind]
        if extra:
            self.errors["schema"].append(f"unknown spec keys for {kind}: {sorted(extra)}")
        if spec.get("mode") not in ("audit", "warn", "enforce"):
            self.errors["schema"].append(f"mode {spec.get('mode')!r}")
        if not isinstance(doc.get("metadata"), dict) or not isinstance(doc["metadata"].get("title"), str):
            self.errors["schema"].append("metadata.title missing")
        if kind in ("Gate", "Baseline"):
            vals = spec.get("validations")
            if not isinstance(vals, list) or not vals or not all(isinstance(v, dict) and isinstance(v.get("expression"), str) and isinstance(v.get("message"), str) for v in vals):
                self.errors["schema"].append("validations must be a non-empty list of {expression, message}")
            else:
                for i, v in enumerate(vals):
                    self.exprs[f"validations[{i}]"] = v["expression"]
        if kind == "Gate":
            if not isinstance(spec.get("match"), str):
                self.errors["schema"].append("match must be a CEL string")
            else:
                self.exprs["match"] = spec["match"]
            rf = spec.get("requiresFacts", []) or []
            if not isinstance(rf, list) or not set(rf) <= set(ACTIONS["known_facts"]):
                self.errors["schema"].append(f"requiresFacts {rf!r}")
            used = {f for f in ACTIONS["known_facts"] if any(re.search(rf"\bfacts\.{f}\b", e) for e in self.exprs.values())}
            if not used <= set(rf if isinstance(rf, list) else []):
                self.errors["schema"].append(f"reads facts {sorted(used)} without declaring them in requiresFacts")
        if kind == "Guard":
            if not isinstance(spec.get("condition"), str):
                self.errors["schema"].append("condition must be a CEL string")
            else:
                self.exprs["condition"] = spec["condition"]
            if not DURATION.match(str(spec.get("for", ""))):
                self.errors["schema"].append(f"for {spec.get('for')!r} is not a duration like 5m")
            err = check_action(spec.get("action"))
            if err:
                self.errors["actions"].append(err)
        elif "action" in spec:
            self.errors["actions"].append(f"{kind} rules take no action")
        env = ENVS[kind]
        for k, e in self.exprs.items():
            try:
                p = env.compile(e)
                rt = p.return_type().name()
                if rt not in ("bool", "BOOL"):
                    self.errors["type"].append(f"{k} returns {rt}, not bool")
                else:
                    self.programs[k] = p
                    self.celpy_programs[k] = CELPY_ENV.program(CELPY_ENV.compile(e))
            except Exception as ex:  # noqa: BLE001
                self.errors["type"].append(f"{k}: {str(ex).splitlines()[0][:300]}")

    @property
    def valid(self):
        return not any(self.errors.values())

    def _eval(self, key, msgs, dicts, stats):
        v = self.programs[key].eval(data=msgs)
        tname = v.type().name()
        if tname not in ("bool", "BOOL"):
            stats["runtime_errors"] += 1
            stats["runtime_error_examples"].append(f"{key}: {str(v.value())[:200]}")
            res = None
        else:
            res = bool(v.value())
        # cross-check with cel-python (pure Python implementation)
        try:
            r2 = self.celpy_programs[key].evaluate({k: celpy.json_to_cel(x) for k, x in dicts.items()})
            r2 = bool(r2) if isinstance(r2, celpy.celtypes.BoolType) else None
        except Exception:  # noqa: BLE001
            r2 = None
        if r2 != res:
            stats["impl_disagreements"] += 1
        return res

    def fires_gate(self, ctx, stats):
        msgs = to_msgs(ctx)
        m = self._eval("match", msgs, ctx, stats)
        if not m:
            return False
        for k in self.programs:
            if k.startswith("validations"):
                if self._eval(k, msgs, ctx, stats) is False:
                    return True
        return False

    def baseline_fires(self, host, stats):
        ctx = {"host": host}
        msgs = to_msgs(ctx)
        return any(self._eval(k, msgs, ctx, stats) is False for k in self.programs if k.startswith("validations"))

    def guard_fires(self, rec, stats):
        flags = []
        hm = json_format.ParseDict(rec["host"], CLASSES["host"]())
        for s in rec["samples"]:
            msgs = {"sample": json_format.ParseDict(s, CLASSES["sample"]()), "host": hm}
            flags.append(bool(self._eval("condition", msgs, {"sample": s, "host": rec["host"]}, stats)))
        return guard_fire_times(flags, rec["samples"], dur_seconds(self.doc["spec"]["for"]))

    def firings(self, rec, stats):
        """Return list of (time, container_or_None) where the rule fires on this record."""
        if self.kind == "Gate":
            return [(at, name) for at, name, ctx in gate_contexts(rec) if self.fires_gate(ctx, stats)]
        if self.kind == "Baseline":
            return [(first_ts(rec), None)] if self.baseline_fires(rec["host"], stats) else []
        return [(t, None) for t in self.guard_fires(rec, stats)]


# ------------------------------------------------------------------ Rego rules

class Opa:
    def __init__(self):
        self.name = "nmm-opa-srv"
        subprocess.run(["docker", "rm", "-f", self.name], capture_output=True)
        subprocess.run(["docker", "run", "-d", "--name", self.name, "-p", "127.0.0.1::8181", OPA_IMAGE,
                        "run", "--server", "--addr", "0.0.0.0:8181", "--log-level", "error"], check=True, capture_output=True)
        port = subprocess.run(["docker", "port", self.name, "8181"], capture_output=True, text=True, check=True).stdout.strip().split(":")[-1]
        self.base = f"http://127.0.0.1:{port}"
        for _ in range(50):
            try:
                urllib.request.urlopen(self.base + "/health", timeout=1)
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.2)

    def req(self, method, path, body=None, raw=False):
        data = body.encode() if raw else (json.dumps(body).encode() if body is not None else None)
        r = urllib.request.Request(self.base + path, data=data, method=method,
                                   headers={"Content-Type": "text/plain" if raw else "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def close(self):
        subprocess.run(["docker", "rm", "-f", self.name], capture_output=True)


def opa_check(modules):
    """Run `opa check --strict -s input-schema.json` on each module. Returns {key: error text or None}."""
    out = {}
    with tempfile.TemporaryDirectory(prefix="nmm-rego-") as d:
        dp = Path(d)
        (dp / "schema.json").write_text(json.dumps(SCHEMA))
        for k, text in modules.items():
            (dp / f"{k}.rego").write_text(text)
        names = sorted(modules)
        for k in names:
            r = subprocess.run(["docker", "run", "--rm", "--name", f"nmm-opa-check-{k.lower()}", "-v", f"{d}:/w:ro", OPA_IMAGE,
                                "check", "--strict", "-s", "/w/schema.json", f"/w/{k}.rego"], capture_output=True, text=True)
            out[k] = None if r.returncode == 0 else (r.stdout + r.stderr).strip()
    return out


class RegoRule:
    def __init__(self, key, text, opa, check_err):
        self.key = key
        self.text = strip_fences(text)
        self.opa = opa
        self.errors = {"schema": [], "type": [], "actions": []}
        self.kind = None
        self.pkg = "ratchet.p_" + re.sub(r"\W", "_", key.lower())
        if not re.search(r"^package\s+ratchet\.proposal\s*$", self.text, re.M):
            self.errors["schema"].append("package must be ratchet.proposal")
            return
        if check_err:
            kind = "type" if "rego_type_error" in check_err else "schema"
            self.errors[kind].append(check_err[:1500])
            return
        self.module = re.sub(r"^package\s+ratchet\.proposal\s*$", f"package {self.pkg}", self.text, count=1, flags=re.M)
        st, body = opa.req("PUT", f"/v1/policies/{key}", self.module, raw=True)
        if st != 200:
            self.errors["schema"].append(f"compile on server: {json.dumps(body)[:800]}")
            return
        st, body = opa.req("POST", f"/v1/data/{self.pkg.replace('.', '/')}/meta", {"input": {}})
        meta = body.get("result")
        if not isinstance(meta, dict):
            self.errors["schema"].append("meta object missing or not constant")
            return
        self.meta = meta
        kind = meta.get("kind")
        if kind not in KIND_VARS:
            self.errors["schema"].append(f"meta.kind {kind!r}")
            return
        self.kind = kind
        if meta.get("mode") not in ("audit", "warn", "enforce"):
            self.errors["schema"].append(f"meta.mode {meta.get('mode')!r}")
        if not isinstance(meta.get("title"), str):
            self.errors["schema"].append("meta.title missing")
        has_deny = re.search(r"^\s*deny\s+contains\b", self.module, re.M) is not None
        has_fire = re.search(r"^\s*fire\b", self.module, re.M) is not None
        if kind in ("Gate", "Baseline") and not has_deny:
            self.errors["schema"].append(f"{kind} must define deny contains ...")
        if kind == "Guard":
            if not has_fire:
                self.errors["schema"].append("Guard must define fire")
            fs = meta.get("for_seconds")
            if not isinstance(fs, int) or isinstance(fs, bool) or fs < 0:
                self.errors["schema"].append(f"meta.for_seconds {fs!r}")
            err = check_action(meta.get("action"))
            if err:
                self.errors["actions"].append(err)
        elif meta.get("action") and isinstance(meta.get("action"), dict) and meta["action"].get("name"):
            self.errors["actions"].append(f"{kind} rules take no action")
        if kind == "Gate":
            rf = meta.get("requires_facts", []) or []
            if not isinstance(rf, list) or not set(rf) <= set(ACTIONS["known_facts"]):
                self.errors["schema"].append(f"requires_facts {rf!r}")
            used = {f for f in ACTIONS["known_facts"] if re.search(rf"input\.facts\.{f}\b", self.module)}
            if not used <= set(rf if isinstance(rf, list) else []):
                self.errors["schema"].append(f"reads facts {sorted(used)} without declaring them in requires_facts")

    @property
    def valid(self):
        return not any(self.errors.values())

    def _deny(self, inp, stats):
        st, body = self.opa.req("POST", f"/v1/data/{self.pkg.replace('.', '/')}/deny", {"input": inp})
        if st != 200:
            stats["runtime_errors"] += 1
            stats["runtime_error_examples"].append(json.dumps(body)[:300])
            return False
        return bool(body.get("result"))

    def firings(self, rec, stats):
        if self.kind == "Gate":
            return [(at, name) for at, name, ctx in gate_contexts(rec) if self._deny(ctx, stats)]
        if self.kind == "Baseline":
            return [(first_ts(rec), None)] if self._deny({"host": rec["host"]}, stats) else []
        # Bind host outside the `with`: inside `with input as {...}` a reference to
        # input.host resolves against the replaced input and is undefined.
        q = (f"h := input.host; r := [i | some i; s := input.samples[i]; "
             f"data.{self.pkg}.fire with input as {{\"sample\": s, \"host\": h}}]")
        st, body = self.opa.req("POST", "/v1/query", {"query": q, "input": {"samples": rec["samples"], "host": rec["host"]}})
        if st != 200:
            stats["runtime_errors"] += 1
            stats["runtime_error_examples"].append(json.dumps(body)[:300])
            return []
        idx = set(body["result"][0]["r"]) if body.get("result") else set()
        flags = [i in idx for i in range(len(rec["samples"]))]
        if "labels" in rec:  # incident records: confirm the batch query against one call per sample
            for i, s in enumerate(rec["samples"]):
                st, b = self.opa.req("POST", f"/v1/data/{self.pkg.replace('.', '/')}/fire", {"input": {"sample": s, "host": rec["host"]}})
                if bool(b.get("result")) != flags[i]:
                    stats["impl_disagreements"] += 1
        return [(t, None) for t in guard_fire_times(flags, rec["samples"], int(self.meta.get("for_seconds", 0)))]


# ------------------------------------------------------------------ scoring

def score(rule, rid, inc, healthy):
    stats = {"runtime_errors": 0, "runtime_error_examples": [], "impl_disagreements": 0}
    out = {"valid": rule.valid, "errors": {k: v for k, v in rule.errors.items() if v}, "kind": rule.kind}
    if not rule.valid:
        return out
    rec = inc[rid]
    lab = rec["labels"]
    impact = parse_ts(lab["impact_at"])
    fir = rule.firings(rec, stats)
    pre = [(t, c) for t, c in fir if parse_ts(t) < impact]
    if rule.kind == "Gate":
        causal = [(t, c) for t, c in pre if c in lab["causal_containers"]]
    else:
        causal = pre
    out["incident_firings"] = fir
    out["fires_before_impact_any"] = bool(pre)
    out["caught"] = bool(causal)
    if causal:
        out["lead_time_hours"] = round((impact - min(parse_ts(t) for t, _ in causal)).total_seconds() / 3600, 3)
    fp_hits = {}
    for hid, h in healthy.items():
        f = rule.firings(h, stats)
        if f:
            fp_hits[hid] = [c or "" for _, c in f][:3]
    out["healthy_hits"] = fp_hits
    out["fp"] = bool(fp_hits)
    out["stats"] = {**stats, "runtime_error_examples": stats["runtime_error_examples"][:3]}
    return out


def run(proposals_dir, out_dir, only_fmt=None, records_dir=ROOT / "records"):
    inc, healthy = load_records(records_dir)
    proposals_dir, out_dir = Path(proposals_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    fmts = [f for f in ("cel", "rego") if only_fmt in (None, f)]
    if "cel" in fmts:
        for p in sorted((proposals_dir / "cel").glob("*.json")):
            prop = json.loads(p.read_text())
            rid = p.stem
            if prop["response"]["decision"] != "rule":
                results[("cel", rid)] = {"decision": "no_rule"}
                continue
            r = CelRule(prop["response"]["rule_text"])
            results[("cel", rid)] = {"decision": "rule", **score(r, rid, inc, healthy)}
    if "rego" in fmts:
        props = {p.stem: json.loads(p.read_text()) for p in sorted((proposals_dir / "rego").glob("*.json"))}
        modules = {rid: strip_fences(pr["response"]["rule_text"]) for rid, pr in props.items() if pr["response"]["decision"] == "rule"}
        checks = opa_check(modules)
        opa = Opa()
        try:
            for rid, pr in props.items():
                if pr["response"]["decision"] != "rule":
                    results[("rego", rid)] = {"decision": "no_rule"}
                    continue
                r = RegoRule(rid, modules[rid], opa, checks[rid])
                results[("rego", rid)] = {"decision": "rule", **score(r, rid, inc, healthy)}
        finally:
            opa.close()
    summary = {}
    for fmt in fmts:
        rows = {rid: v for (f, rid), v in results.items() if f == fmt}
        proposed = [rid for rid, v in rows.items() if v["decision"] == "rule"]
        valid = [rid for rid in proposed if rows[rid]["valid"]]
        prev = [rid for rid in inc if inc[rid]["labels"]["rule_preventable"]]
        caught = [rid for rid in prev if rows.get(rid, {}).get("caught")]
        caught_any = [rid for rid in prev if rows.get(rid, {}).get("fires_before_impact_any")]
        fp = [rid for rid in valid if rows[rid]["fp"]]
        summary[fmt] = {
            "records": len(rows), "proposed": len(proposed), "no_rule": len(rows) - len(proposed),
            "V": f"{len(valid)}/{len(proposed)}", "V_pct": round(100 * len(valid) / max(1, len(proposed)), 1),
            "C": f"{len(caught)}/{len(prev)}", "C_pct": round(100 * len(caught) / max(1, len(prev)), 1),
            "C_any_container": f"{len(caught_any)}/{len(prev)}",
            "FP": f"{len(fp)}/{len(valid)}", "FP_pct": round(100 * len(fp) / max(1, len(valid)), 1),
            "FP_over_all_proposed": f"{len(fp)}/{len(proposed)}",
            "caught": caught, "fp_rules": fp,
            "invalid": {rid: rows[rid]["errors"] for rid in proposed if not rows[rid]["valid"]},
            "no_rule_ids": [rid for rid, v in rows.items() if v["decision"] != "rule"],
            "runtime_errors": sum(v.get("stats", {}).get("runtime_errors", 0) for v in rows.values()),
            "impl_disagreements": sum(v.get("stats", {}).get("impl_disagreements", 0) for v in rows.values()),
        }
    (out_dir / "results.json").write_text(json.dumps({f"{f}/{rid}": v for (f, rid), v in sorted(results.items())}, indent=1, ensure_ascii=False))
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    return results, summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--proposals", default=str(ROOT / "proposals"))
    ap.add_argument("--out", default=str(ROOT / "results"))
    ap.add_argument("--format", choices=["cel", "rego"])
    ap.add_argument("--records", default=str(ROOT / "records"))
    a = ap.parse_args()
    _, s = run(a.proposals, a.out, a.format, a.records)
    for fmt, v in s.items():
        print(fmt, {k: v[k] for k in ("records", "proposed", "no_rule", "V", "V_pct", "C", "C_pct", "C_any_container", "FP", "FP_pct", "runtime_errors", "impl_disagreements")})
    sys.exit(0)
