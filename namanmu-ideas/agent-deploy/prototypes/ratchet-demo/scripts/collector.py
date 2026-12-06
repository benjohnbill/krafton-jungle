#!/usr/bin/env python3
"""collector.py -- runs inside the VM as root during the incident window.

usage: collector.py OUTDIR SECONDS B_APP_UUID A_APP_UUID KILL_AFTER_S

Writes, with UTC ISO timestamps:
  OUTDIR/events.jsonl    `docker events` (container create/start/die/oom/kill/destroy)
  OUTDIR/samples.jsonl   every ~1 s: /proc/meminfo, per-container RSS/limit/state, B /health status
  OUTDIR/kernel.log      kernel OOM lines (journalctl -k) for the window
  OUTDIR/mitigation.json when it killed the new A container
Prints one summary line per sample, for the console recording.
Mitigation stands in for the on-call human: KILL_AFTER_S seconds after a new
container of app A appears, it runs `docker kill` on it. It runs inside the VM
because SSH from outside stalls while the VM is out of memory (seen in run 1).
No inference here; build_incident.py turns these into an incident record.
"""
import json, os, subprocess, sys, threading, time, urllib.request
from datetime import datetime, timezone

out, secs, b_uuid, a_uuid, kill_after = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4], float(sys.argv[5])
os.makedirs(out, exist_ok=True)
iso = lambda: datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
start = iso()

def events():
    p = subprocess.Popen(["docker", "events", "--format", "{{json .}}", "--filter", "type=container"],
                         stdout=subprocess.PIPE, text=True)
    with open(f"{out}/events.jsonl", "w") as f:
        for line in p.stdout:
            f.write(line); f.flush()

threading.Thread(target=events, daemon=True).start()

def meminfo():
    m = {}
    for line in open("/proc/meminfo"):
        k, v = line.split(":"); m[k] = int(v.split()[0]) * 1024
    return m

def containers():
    ids = subprocess.run(["docker", "ps", "-aq"], capture_output=True, text=True).stdout.split()
    if not ids:
        return []
    info = json.loads(subprocess.run(["docker", "inspect", *ids], capture_output=True, text=True).stdout or "[]")
    res = []
    for c in info:
        cg = f"/sys/fs/cgroup/system.slice/docker-{c['Id']}.scope/memory.current"
        rss = int(open(cg).read()) if os.path.exists(cg) else 0
        lab = c["Config"]["Labels"] or {}
        res.append({"id": c["Id"][:12], "name": c["Name"].lstrip("/"), "app_uuid": lab.get("coolify.applicationUuid", ""),
                    "app_name": lab.get("coolify.resourceName", ""), "status": c["State"]["Status"],
                    "oom_killed": c["State"]["OOMKilled"], "exit_code": c["State"]["ExitCode"],
                    "restarts": c["RestartCount"], "mem_bytes": rss, "limit_bytes": c["HostConfig"]["Memory"],
                    "ip": next((n["IPAddress"] for n in c["NetworkSettings"]["Networks"].values()), "")})
    return res

def health(cs):
    b = [c for c in cs if c["app_uuid"] == b_uuid and c["status"] == "running"]
    if not b or not b[0]["ip"]:
        return {"status": 0, "ms": None}
    t = time.time()
    try:
        code = urllib.request.urlopen(f"http://{b[0]['ip']}:8080/health", timeout=1).status
    except Exception:
        code = 0
    return {"status": code, "ms": round((time.time() - t) * 1000)}

load = lambda: float(open("/proc/loadavg").read().split()[0])
t_end = time.time() + secs
a_before = None
a_new_seen = None
killed = False
with open(f"{out}/samples.jsonl", "w") as f:
    while time.time() < t_end:
        t0 = time.time()
        cs = containers(); m = meminfo()
        a_ids = {c["id"] for c in cs if c["app_uuid"] == a_uuid}
        if a_before is None:
            a_before = a_ids
        new = [c for c in cs if c["app_uuid"] == a_uuid and c["id"] not in a_before]
        if new and a_new_seen is None:
            a_new_seen = time.time()
        h = health(cs)
        f.write(json.dumps({"t": iso(), "mem_total": m["MemTotal"], "mem_available": m["MemAvailable"],
                            "swap_used": m["SwapTotal"] - m["SwapFree"], "load1": load(),
                            "containers": cs, "b_health": h}) + "\n"); f.flush()
        b = next((c for c in cs if c["app_uuid"] == b_uuid and c["status"] == "running"), None)
        print(f"{iso()[11:23]}  host avail {m['MemAvailable']//2**20:5d} MiB | report-worker(new) "
              f"{sum(c['mem_bytes'] for c in new)//2**20:5d} MiB | billing-api health={h['status'] or 'DOWN':>4} "
              f"restarts={b['restarts'] if b else '-'}", flush=True)
        if new and not killed and time.time() - a_new_seen >= kill_after:
            subprocess.run(["docker", "kill", *[c["id"] for c in new]], capture_output=True)
            killed = True
            json.dump({"t": iso(), "killed": [c["name"] for c in new]}, open(f"{out}/mitigation.json", "w"))
            print(f"{iso()[11:23]}  on-call: docker kill {' '.join(c['name'] for c in new)}", flush=True)
        time.sleep(max(0, 1 - (time.time() - t0)))

k = subprocess.run(["journalctl", "-k", "--since", start.replace("T", " ").rstrip("Z"), "--utc", "-o", "short-iso-precise",
                    "--no-pager"], capture_output=True, text=True, env={**os.environ, "TZ": "UTC"}).stdout
open(f"{out}/kernel.log", "w").write("\n".join(l for l in k.splitlines() if "oom" in l.lower() or "Killed process" in l) + "\n")
print(f"collector done: {start} .. {iso()}")
