#!/usr/bin/env python3
"""replay.py -- steps 5 and 6 with the deterministic checker of validation-data/rules/check.py.

usage (in the nmm-rules container, see README):
  replay.py /demo/out            proposal = out/proposals/cel/DEMO-01.json

Step 5  replay: does the proposed rule fire on the incident record, on the causal
        container, before labels.impact_at (first failed billing-api probe)?
Step 6  false-positive check against
        (a) LIVE: the app containers running on the demo server right now
            (out/live/inspect-live.json, taken after the rollback), and
        (b) the 48 synthetic healthy deploy records of validation-data (14's corpus).
        Then the scope adjustment: existing apps that fail the rule are listed for
        audit; everything else is enforced. Written to out/scope.json.
No LLM here. check.py's CelRule, score() and type checking are reused unchanged.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, "/rules")
import check  # validation-data/rules/check.py

OUT = Path(sys.argv[1])
# reuse build_incident.py's create_from_inspect (same normalisation as the incident record)
bi_src = open("/demo/scripts/build_incident.py").read()
ns = {}
exec(bi_src[bi_src.index("def create_from_inspect"):bi_src.index("# --- creates")], ns)
create_from_inspect = ns["create_from_inspect"]

prop = json.loads((OUT / "proposals/cel/DEMO-01.json").read_text())
rule = check.CelRule(prop["response"]["rule_text"])
print("== V  schema/type/actions:", "valid" if rule.valid else rule.errors)

inc = {"DEMO-01": json.loads((OUT / "records/incidents/DEMO-01.json").read_text())}
host = inc["DEMO-01"]["host"]

# live healthy records: one record per running app container, as its next redeploy would look
live = json.loads((OUT / "live/inspect-live.json").read_text())
deploy = {"id": "next-redeploy", "at": "2026-12-06T17:00:00Z", "path": "platform-ui", "trigger": "redeploy",
          "known_hosts": [], "recreates_verified": False}
live_recs = {}
for c in live:
    lab = c["Config"]["Labels"] or {}
    name = lab.get("coolify.resourceName") or c["Name"].lstrip("/")
    cr = create_from_inspect(c, deploy, name)
    live_recs[f"LIVE-{name}"] = {"id": f"LIVE-{name}", "host": host, "creates": [cr], "samples": []}

res = check.score(rule, "DEMO-01", inc, live_recs)
print("== C  replay on DEMO-01")
print("   firings:", res["incident_firings"])
print("   impact_at:", inc["DEMO-01"]["labels"]["impact_at"], " causal:", inc["DEMO-01"]["labels"]["causal_containers"])
print("   caught before impact:", res["caught"], " lead time (s):", round(res.get("lead_time_hours", 0) * 3600, 1))
print("== FP live server (apps running now):", {k: bool(v) for k, v in {h: h in res["healthy_hits"] for h in live_recs}.items()})
for h, r in live_recs.items():
    print(f"   {h:28s} memory_bytes={r['creates'][0]['container']['memory_bytes']:<10} platform={r['creates'][0]['container']['platform']}  fires={h in res['healthy_hits']}")

_, corpus = check.load_records(check.ROOT / "records")
stats = {"runtime_errors": 0, "runtime_error_examples": [], "impl_disagreements": 0}
hits = {hid: rule.firings(h, stats) for hid, h in corpus.items()}
nhit = sum(bool(v) for v in hits.values())
print(f"== FP 14's synthetic healthy corpus: fires on {nhit}/{len(corpus)} healthy deploy records")

# scope adjustment, decided by code: existing apps that would be denied -> audit; the rest -> enforce
grandfather = sorted({live_recs[h]["creates"][0]["container"]["labels"].get("coolify.applicationUuid", "")
                      for h in res["healthy_hits"]} - {""})
names = {live_recs[h]["creates"][0]["container"]["labels"].get("coolify.applicationUuid", ""): h for h in res["healthy_hits"]}
incident_app = inc["DEMO-01"]["creates"][0]["container"]["labels"].get("coolify.applicationUuid")
grandfather = [u for u in grandfather if u != incident_app]  # the app that caused the incident is not grandfathered
scope = {"enforce": "every container create (new apps, new deploys, docker run)",
         "audit_only_existing_apps": [{"coolify.applicationUuid": u, "record": names[u]} for u in grandfather],
         "incident_app_enforced": incident_app,
         "corpus_fp": f"{nhit}/{len(corpus)}", "live_fp": sorted(res["healthy_hits"]),
         "caught": res["caught"], "lead_time_s": round(res.get("lead_time_hours", 0) * 3600, 1)}
(OUT / "scope.json").write_text(json.dumps(scope, indent=1))
print("== Scope adjustment")
print("   enforce:", scope["enforce"])
print("   audit only (existing unlimited apps, grandfathered):", [g["record"] for g in scope["audit_only_existing_apps"]])
print("   incident app stays enforced:", incident_app)
