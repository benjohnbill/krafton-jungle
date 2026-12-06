"""Secondary analysis (not metrics of 11): generalization across incidents,
literal identifiers copied from the incident, rule size, proposer timing.

Run: /tmp/nmm-rules-venv/bin/python analyze.py [--records records] [--proposals proposals] [--out results]
"""
import argparse
import json
import re
from pathlib import Path

import check

ROOT = Path(__file__).resolve().parent


def literals(rec):
    """Identifiers that only make sense for this incident: container names, apps, route hosts, IPs."""
    out = set()
    for c in rec["creates"]:
        ct = c["container"]
        out |= {ct["name"], ct["app"]} | {r["host"] for r in ct["routes"]}
    for s in rec["samples"]:
        out |= {c["name"] for c in s["containers"] if not c["platform"]}
        out |= {r["host"] for r in s["probes"]["routes"]}
    out |= set(rec["host"]["public_ips"]) | set(rec["host"]["private_ips"])
    return {x for x in out if x and len(x) > 3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", default=str(ROOT / "records"))
    ap.add_argument("--proposals", default=str(ROOT / "proposals"))
    ap.add_argument("--out", default=str(ROOT / "results"))
    a = ap.parse_args()
    inc, _ = check.load_records(a.records)
    preventable = [rid for rid in inc if inc[rid]["labels"]["rule_preventable"]]
    out = {"cross_catch": {}, "literals": {}, "size": {}, "timing": {}}
    opa = check.Opa()
    try:
        props = {}
        for fmt in ("cel", "rego"):
            for p in sorted((Path(a.proposals) / fmt).glob("*.json")):
                props[(fmt, p.stem)] = json.loads(p.read_text())
        rego_mods = {rid: check.strip_fences(pr["response"]["rule_text"]) for (f, rid), pr in props.items()
                     if f == "rego" and pr["response"]["decision"] == "rule"}
        checks = check.opa_check(rego_mods)
        for (fmt, rid), pr in props.items():
            out["timing"][f"{fmt}/{rid}"] = pr.get("seconds")
            if pr["response"]["decision"] != "rule":
                continue
            text = check.strip_fences(pr["response"]["rule_text"])
            body = "\n".join(l for l in text.splitlines() if l.strip() and not re.match(r"\s*(#|tags|origin|id:|\"id\"|\"tags\"|\"origin\"|import |package )", l))
            out["size"][f"{fmt}/{rid}"] = {"lines": len(body.splitlines()), "chars": len(body)}
            lits = sorted(x for x in literals(inc[rid]) if x in text)
            out["literals"][f"{fmt}/{rid}"] = lits
            rule = check.CelRule(text) if fmt == "cel" else check.RegoRule(rid, text, opa, checks[rid])
            if not rule.valid:
                continue
            caught = []
            for other in preventable:
                if other == rid:
                    continue
                stats = {"runtime_errors": 0, "runtime_error_examples": [], "impl_disagreements": 0}
                rec = inc[other]
                impact = check.parse_ts(rec["labels"]["impact_at"])
                fir = [(t, c) for t, c in rule.firings(rec, stats) if check.parse_ts(t) < impact]
                if rule.kind == "Gate":
                    fir = [(t, c) for t, c in fir if c in rec["labels"]["causal_containers"]]
                if fir:
                    caught.append(other)
            out["cross_catch"][f"{fmt}/{rid}"] = caught
    finally:
        opa.close()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    for fmt in ("cel", "rego"):
        sz = [v for k, v in out["size"].items() if k.startswith(fmt)]
        lit = [k for k, v in out["literals"].items() if k.startswith(fmt) and v]
        cc = {k: v for k, v in out["cross_catch"].items() if k.startswith(fmt)}
        tm = [v for k, v in out["timing"].items() if k.startswith(fmt) and v]
        print(fmt, "rules", len(sz), "median lines", sorted(x["lines"] for x in sz)[len(sz) // 2],
              "median chars", sorted(x["chars"] for x in sz)[len(sz) // 2],
              "rules with incident literals", len(lit), lit,
              "rules catching >=1 other preventable incident", sum(1 for v in cc.values() if v),
              "median seconds", sorted(tm)[len(tm) // 2] if tm else None)


if __name__ == "__main__":
    main()
