#!/usr/bin/env python3
"""L: POST /containers/create latency with and without the authz plugin.

Runs inside nmm-authz-a. The plugin is added/removed by rewriting
/etc/docker/daemon.json and sending SIGHUP to dockerd (no restart), so both
conditions hit the same daemon. Conditions alternate in blocks to spread drift.

usage: latency.py LABEL RUNS_PER_CONDITION BLOCK
writes /tmp/latency-LABEL.csv (copy out with docker cp) and prints a JSON summary.
"""
import http.client, json, os, signal, socket, statistics, subprocess, sys, time

SOCK = "/var/run/docker.sock"
LABEL, N, BLOCK = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])


class UConn(http.client.HTTPConnection):
    def __init__(self):
        super().__init__("d", timeout=60)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(SOCK)


def call(method, path, body=None):
    c = UConn()
    hdr = {"Content-Type": "application/json"} if body is not None else {}
    t0 = time.perf_counter()
    c.request(method, path, body=json.dumps(body) if body is not None else None, headers=hdr)
    r = c.getresponse()
    data = r.read()
    dt = (time.perf_counter() - t0) * 1000
    c.close()
    return r.status, data, dt


def dockerd_pid():
    return int(subprocess.check_output(["pidof", "dockerd"]).split()[0])


def set_plugin(on):
    # An explicit empty list is written for "off". `docker info` keeps showing the
    # startup plugin list after a reload (see logs/reload-toggle.tsv), so the
    # effective state is checked with a probe: removing the memory limit of a
    # container that does not exist is denied (403) by the plugin and 404 without it,
    # so the probe creates nothing in either condition.
    cfg = {"authorization-plugins": ["ratchet"] if on else []}
    with open("/etc/docker/daemon.json", "w") as f:
        json.dump(cfg, f)
    os.kill(dockerd_pid(), signal.SIGHUP)
    for _ in range(100):
        st, _, _ = call("POST", "/v1.57/containers/nmm-nonexistent/update", {"Memory": -1})
        if (st == 403) == on:
            time.sleep(0.2)  # let the reload settle before timed requests
            return
        time.sleep(0.05)
    raise SystemExit(f"reload did not take effect: on={on} probe={st}")


def create_once():
    st, data, dt = call("POST", "/v1.57/containers/create",
                        {"Image": "alpine:3.22", "Cmd": ["true"], "HostConfig": {"Memory": 67108864}})
    if st != 201:
        raise SystemExit(f"create failed {st} {data[:200]}")
    cid = json.loads(data)["Id"]
    call("DELETE", f"/v1.57/containers/{cid}?force=1")
    return dt


def ps_once():
    return call("GET", "/v1.57/containers/json")[2]


def pct(xs, p):
    xs = sorted(xs)
    k = (len(xs) - 1) * p / 100
    f = int(k)
    return xs[f] if f + 1 >= len(xs) else xs[f] + (xs[f + 1] - xs[f]) * (k - f)


rows = []
res = {"on": {"create": [], "ps": []}, "off": {"create": [], "ps": []}}
# warm-up both conditions
for on in (True, False):
    set_plugin(on)
    for _ in range(5):
        create_once(); ps_once()
done = {True: 0, False: 0}
on = True
while done[True] < N or done[False] < N:
    if done[on] < N:
        set_plugin(on)
        for _ in range(min(BLOCK, N - done[on])):
            c, p = create_once(), ps_once()
            key = "on" if on else "off"
            res[key]["create"].append(c); res[key]["ps"].append(p)
            rows.append((key, done[on], round(c, 3), round(p, 3)))
            done[on] += 1
    on = not on
set_plugin(True)  # leave the plugin enabled

with open(f"/tmp/latency-{LABEL}.csv", "w") as f:
    f.write("condition,i,create_ms,ps_ms\n")
    for r in rows:
        f.write(",".join(map(str, r)) + "\n")

summary = {"label": LABEL, "n_per_condition": N}
for op in ("create", "ps"):
    on_, off_ = res["on"][op], res["off"][op]
    paired = [a - b for a, b in zip(on_, off_)]
    summary[op] = {
        "with_p50": round(pct(on_, 50), 2), "with_p95": round(pct(on_, 95), 2),
        "without_p50": round(pct(off_, 50), 2), "without_p95": round(pct(off_, 95), 2),
        "diff_of_p50": round(pct(on_, 50) - pct(off_, 50), 2),
        "diff_of_p95": round(pct(on_, 95) - pct(off_, 95), 2),
        "paired_diff_p95": round(pct(paired, 95), 2),
        "with_mean": round(statistics.mean(on_), 2), "without_mean": round(statistics.mean(off_), 2),
    }
print(json.dumps(summary, indent=1))
