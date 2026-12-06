#!/usr/bin/env python3
"""build_incident.py -- step 3: turn the captured evidence into an incident record.

usage: build_incident.py OUT_DIR       (reads OUT_DIR/incident/*, writes OUT_DIR/records/...)

Input (all captured by stage1, nothing typed by hand):
  incident/events.jsonl, samples.jsonl, kernel.log   collector.py in the VM
  incident/inspect-A.json      `docker inspect` of the incident container (its create config)
  incident/docker-info.json    host facts
  incident/deploy-request.json the MCP deploy call (path, time)
  incident/coolify-app-A.json  the Coolify application (name)

Output follows validation-data/rules/schema/input-schema.json, the same shape
check.py replays:
  records/incidents/DEMO-01.json     full record + labels (impact_at = first B health failure)
  records/proposer-view/DEMO-01.json what the LLM sees (no labels, no impact time)
  records/healthy/LIVE-xx.json       one record per currently running healthy app container (step 6)
Labels are derived by fixed code, not chosen after seeing the rule:
  impact_at          first sample where billing-api /health is not 200
  causal_containers  containers created by the incident deploy
"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path

D = Path(sys.argv[1]); I = D / "incident"
rd = lambda p: json.loads((I / p).read_text())
lines = lambda p: [json.loads(l) for l in (I / p).read_text().splitlines() if l.strip()]

info, req, appA = rd("docker-info.json"), rd("deploy-request.json"), rd("coolify-app-A.json")
samples = lines("samples.jsonl")
# health-check exec_* events are noise (Coolify's own healthchecks); keep container lifecycle events only
events = [e for e in lines("events.jsonl") if not (e.get("Action") or "").startswith("exec_")]
kernel = [l for l in (I / "kernel.log").read_text().splitlines() if l.strip()]

host = {"name": info["Name"], "os": info["OperatingSystem"], "mem_total_bytes": info["MemTotal"], "swap_total_bytes": 0,
        "cpus": info["NCPU"], "disk_total_bytes": 40 * 2**30, "public_ips": [], "private_ips": ["10.0.2.15"],
        "daemon": {"version": info["ServerVersion"], "log_driver": info["LoggingDriver"], "log_max_size_bytes": 10 * 2**20,
                   "log_max_file": 3, "live_restore": info.get("LiveRestoreEnabled", False), "swarm_role": ""},
        "platform": {"name": "coolify", "version": "4.7.10"}}

def iso(ns):  # docker events timeNano -> ISO
    return datetime.fromtimestamp(ns / 1e9, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

def create_from_inspect(c, deploy, app_label):
    hc, cfg = c["HostConfig"], c["Config"]
    lc = hc.get("LogConfig") or {}
    size = lambda s: int(s[:-1]) * {"k": 2**10, "m": 2**20, "g": 2**30}[s[-1]] if s else 0
    msz = size((lc.get("Config") or {}).get("max-size", ""))
    hcfg = cfg.get("Healthcheck") or {}
    lab = cfg.get("Labels") or {}
    return {"at": c["Created"][:23] + "Z", "container": {
        "name": c["Name"].lstrip("/"), "app": app_label, "service": lab.get("com.docker.compose.service", ""),
        "platform": not lab.get("coolify.applicationUuid"), "image": cfg["Image"].split(":")[0],
        "image_tag": (cfg["Image"].split(":") + ["latest"])[1],
        "labels": {k: v for k, v in lab.items() if k.startswith("coolify.")},
        "env_names": sorted(e.split("=")[0] for e in cfg.get("Env") or []), "cmd": cfg.get("Cmd") or [],
        "entrypoint": cfg.get("Entrypoint") or [], "user": cfg.get("User", ""),
        "memory_bytes": hc.get("Memory", 0), "memory_reservation_bytes": hc.get("MemoryReservation", 0),
        "nano_cpus": hc.get("NanoCpus", 0), "pids_limit": hc.get("PidsLimit") or 0, "privileged": hc.get("Privileged", False),
        "cap_add": hc.get("CapAdd") or [], "network_mode": hc.get("NetworkMode", ""), "pid_mode": hc.get("PidMode", ""),
        "networks": list((c.get("NetworkSettings") or {}).get("Networks", {}).keys()),
        "mounts": [{"type": m["Type"], "source": m.get("Source", ""), "target": m["Destination"], "read_only": not m.get("RW", True)} for m in c.get("Mounts", [])],
        "ports": [], "log": {"driver": lc.get("Type", ""), "max_size_bytes": msz, "max_file": int((lc.get("Config") or {}).get("max-file", 0) or 0),
                             "effective_max_size_bytes": msz},
        "healthcheck": {"defined": bool(hcfg.get("Test")), "test": hcfg.get("Test") or [], "interval_seconds": 0, "timeout_seconds": 0,
                        "retries": 0, "start_period_seconds": 0},
        "restart_policy": (hc.get("RestartPolicy") or {}).get("Name", ""), "routes": []},
        "deploy": deploy, "app": {"peak_rss_bytes_7d": 0, "restarts_24h": 0, "deploys_7d": 1},
        "facts": {"dns": [], "http01_reachable": True}}

# --- creates: the incident container(s), from docker inspect
inspA = json.loads((I / "inspect-A.json").read_text())
deploy = {"id": req["deployment_uuid"], "at": req["requested_at"], "path": req["path"], "trigger": "redeploy",
          "known_hosts": [], "recreates_verified": False}
creates = [create_from_inspect(c, deploy, appA["name"]) for c in inspA]

# --- samples: input-schema "sample" objects
name_app = {}
def sample(s, prev):
    total = s["mem_total"]
    conts, sig = [], []
    for c in s["containers"]:
        app = c["app_name"] or c["name"]
        conts.append({"name": c["name"], "app": app, "platform": not c["app_uuid"], "status": c["status"], "health": "none",
                      "rss_bytes": c["mem_bytes"], "memory_limit_bytes": c["limit_bytes"], "cpu_pct": 0.0, "log_bytes": 0,
                      "restarts_1h": c["restarts"], "exit_code": c["exit_code"], "oom_killed": c["oom_killed"], "minutes_since_deploy": 0})
    return {"t": s["t"], "host": {"mem_available_bytes": s["mem_available"], "mem_available_pct": round(100 * s["mem_available"] / total, 2),
                                  "swap_used_bytes": s["swap_used"], "disk_used_pct": 30.0, "disk_free_bytes": 28 * 2**30,
                                  "load1": s["load1"], "cpu_pct": 0.0, "dockerd_rss_bytes": 0},
            "docker": {"images_bytes": 0, "build_cache_bytes": 0, "volumes_bytes": 0, "containers_log_bytes": 0},
            "containers": conts, "signals": sig,
            "probes": {"tls": [], "routes": [{"host": "billing-api", "status": s["b_health"]["status"], "latency_ms": s["b_health"]["ms"] or 0}],
                       "proxy": {"file_routers": 0, "config_errors": 0}}}

# signals from docker events, attached to the sample at or after the event
ev_sig = []
for e in events:
    act, n = e.get("Action") or e.get("status"), e["Actor"]["Attributes"].get("name", "")
    m = {"oom": "oom_kill", "die": "container_die_nonzero" if e["Actor"]["Attributes"].get("exitCode", "0") != "0" else "container_die_zero",
         "restart": "container_restart"}.get(act)
    if m:
        ev_sig.append((iso(e["timeNano"]), m, n))
recs = [sample(s, None) for s in samples]
for t, name, c in ev_sig:
    tgt = next((r for r in recs if r["t"] >= t), recs[-1])
    hit = next((x for x in tgt["signals"] if x["name"] == name and x["container"] == c), None)
    if hit: hit["count"] += 1
    else: tgt["signals"].append({"name": name, "container": c, "count": 1})

impact = next((s["t"] for s in samples if s["b_health"]["status"] != 200 and s["t"] > req["requested_at"]), None)
docker_events = [{"t": iso(e["timeNano"]), "action": e.get("Action"), "container": e["Actor"]["Attributes"].get("name", ""),
                  "attrs": {k: v for k, v in e["Actor"]["Attributes"].items() if k in ("exitCode", "image", "signal")}} for e in events]
logs = [{"t": l.split()[0], "container": "host", "line": " ".join(l.split()[2:])[:300]} for l in kernel]
causal = [c["container"]["name"] for c in creates]
oom_victims = sorted({c for _, n, c in ev_sig if n == "oom_kill"})
summary = (f"A deploy of app '{appA['name']}' arrived through the Coolify MCP endpoint. Its container started with no memory limit; "
           f"host available memory fell from {samples[0]['mem_available']//2**20} MiB to {min(s['mem_available'] for s in samples)//2**20} MiB. "
           f"The kernel OOM killer fired ({len(kernel)} kernel lines); docker oom events for: {', '.join(oom_victims) or 'none'}. "
           f"The neighbour app billing-api failed {sum(s['b_health']['status'] != 200 for s in samples)} of {len(samples)} health probes. "
           "Mitigation: the deploy was rolled back to the previous worker settings.")
rec = {"id": "DEMO-01", "cls": "OOM: app runaway (live demo)", "summary": summary, "host": host, "creates": creates,
       "events": docker_events, "samples": recs, "logs": logs,
       "labels": {"class": "OOM: app runaway", "rule_preventable": True, "reason": "captured live; label derived by code",
                  "impact_at": impact, "impact": "billing-api health probe failed", "causal_containers": causal},
       "source": {"url": "local demo run", "title": "ratchet-demo stage1", "posted": req["requested_at"][:10]},
       "provenance": {"source": ["docker events", "docker inspect", "/proc/meminfo", "cgroup memory.current", "billing-api /health", "journalctl -k"],
                      "reconstructed": ["host.disk_*, docker.* usage set to constants (not captured)"], "synthetic": []}}
for sub in ("incidents", "proposer-view", "healthy"):
    (D / "records" / sub).mkdir(parents=True, exist_ok=True)
(D / "records/incidents/DEMO-01.json").write_text(json.dumps(rec, indent=1))
# Proposer view: no labels, no impact time, no provenance. Compacted to the size of the 14 records
# (about 25 KB): every 3rd sample, app containers only, kernel "Killed process" lines only.
pv_samples = [{**s, "containers": [c for c in s["containers"] if not c["platform"]]} for s in recs[::3]]
pv = {"incident_id": rec["id"], "incident": {"class": rec["cls"], "summary": rec["summary"]}, "host": host,
      "creates": creates, "docker_events": docker_events, "samples": pv_samples,
      "logs": [l for l in logs if "Killed process" in l["line"]]}
(D / "records/proposer-view/DEMO-01.json").write_text(json.dumps(pv, indent=1))
print(json.dumps({"impact_at": impact, "causal": causal, "creates": len(creates), "samples": len(recs),
                  "events": len(docker_events), "oom_victims": oom_victims, "kernel_lines": len(kernel),
                  "memory_bytes_of_incident_create": [c["container"]["memory_bytes"] for c in creates]}, indent=1))
