#!/usr/bin/env python3
"""compile_rule.py -- turn the approved CEL proposal + scope.json into the authz plugin's rules.json.

usage: compile_rule.py OUT_DIR REVISION > rules.json      (runs in the nmm-rules container)

The spike plugin (spikes/authz/plugin/main.go) has no CEL engine. It knows one
check, memory_limit_required (deny a create whose HostConfig.Memory <= 0). This
compiler only accepts a Gate whose validations include exactly
`container.memory_bytes > 0` and refuses anything else. Not compiled, and said so
in the output: other validations (here `memory_bytes <= host.mem_total_bytes / 2`).

Scope from step 6:
  rule 1 (audit)   same check, no exemptions -> logs every violation, existing apps included
  rule 2 (enforce) exempts the grandfathered existing apps (label coolify.applicationUuid=<uuid>)
                   and Coolify's own helper image (13: Coolify cannot deploy at all without it)
"""
import json, sys
from pathlib import Path
import yaml

sys.path.insert(0, "/rules")
import check

OUT, rev = Path(sys.argv[1]), int(sys.argv[2])
prop = json.loads((OUT / "proposals/cel/DEMO-01.json").read_text())
scope = json.loads((OUT / "scope.json").read_text())
doc = yaml.safe_load(check.strip_fences(prop["response"]["rule_text"]))
spec = doc["spec"]
exprs = [v["expression"].replace(" ", "") for v in spec["validations"]]
if doc["kind"] != "Gate" or "container.memory_bytes>0" not in exprs:
    sys.exit("compile_rule: this plugin can only enforce `container.memory_bytes > 0` Gates")
msg = next(v["message"] for v in spec["validations"] if v["expression"].replace(" ", "") == "container.memory_bytes>0")
skipped = [v["expression"] for v in spec["validations"] if v["expression"].replace(" ", "") != "container.memory_bytes>0"]
base = {"check": "memory_limit_required", "message": f"{msg} (incident DEMO-01)", "fix_hint": spec.get("fixHint", ""),
        "exempt_image_prefixes": [], "exempt_name_prefixes": [], "exempt_labels": []}
rules = {"revision": rev, "source": {"proposal": "out/proposals/cel/DEMO-01.json", "title": doc["metadata"]["title"],
                                     "not_compiled": skipped, "proposed_mode": spec["mode"]},
         "rules": [
             {**base, "id": "R-DEMO-01-audit", "mode": "audit"},
             {**base, "id": "R-DEMO-01", "mode": "enforce",
              "exempt_image_prefixes": ["docker.io/coollabsio/coolify-helper:", "coollabsio/coolify-helper:"],
              "exempt_labels": [f"coolify.applicationUuid={g['coolify.applicationUuid']}" for g in scope["audit_only_existing_apps"]]},
         ]}
print(json.dumps(rules, indent=1))
