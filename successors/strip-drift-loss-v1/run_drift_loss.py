"""Compute exact geometric pass counts with drift and missing captures."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
SHARED = HERE.with_name("strip-shared-offset-v1")
sys.path.insert(0, str(SHARED))
import run_shared as parent
from run_shared import TARGET, claim, read, require, serialized, sha, terrain

RECEIPT = OWNER / "docs/results/2026/12-02/strip-shared-offset-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "run_drift_loss.py", "audit_drift_loss.py")


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(sha(RECEIPT) == plan["shared_offset_receipt_sha256"], "pinned shared-offset receipt")
    prior = read(RECEIPT)
    roots = {"sensing-aircraft": OWNER, "drone-coordination": producer}
    for key, pin in prior["files_sha256"].items():
        name, relative = key.split("/", 1)
        require(sha(roots[name] / relative) == pin, "unchanged shared-offset inputs")
    old_plan, context, method = parent.bind(producer)
    saved = read(SHARED / "results/study.json")
    require(prior["status"] == prior["independent_audit"]["status"] == "PASS"
            and prior["study_sha256"] == sha(SHARED / "results/study.json")
            and prior["freeze_sha256"] == saved["freeze_sha256"] == sha(SHARED / "freeze.json")
            and read(SHARED / "freeze.json") == method,
            "same verified previous result")
    require(all(plan[k] == old_plan[k] for k in ("slope_tokens", "primary_slope", "primary_card"))
            and plan["maximum_component_strips"] == old_plan["maximum_strips"] and plan["step_grid_mm"] == 1
            and plan["maximum_missing_passes"] == [0, 1, 2], "same source support and registered loss grid")
    freeze = {"study": plan["study"], "shared_offset_receipt_sha256": plan["shared_offset_receipt_sha256"],
              "files_sha256": {p: sha(HERE / p) for p in FILES}}
    return plan, context, saved, freeze


def effective_fractions(plan):
    return sorted({min(Q(1), Q(f)*(k+1)) for f in plan["step_fractions_of_maximum"]
                   for k in plan["maximum_missing_passes"]})


def max_step(assess, hi):
    lo = 0
    passing = assess(lo)
    if passing["status"] != "certified":
        return {"maximum_drift_mm": None, "failure_at_zero": passing}
    failing = assess(hi)
    if failing["status"] == "certified":
        return {"maximum_drift_mm": hi, "passing": failing, "following": None}
    while hi-lo > 1:
        middle = (lo+hi)//2
        outcome = assess(middle)
        if outcome["status"] == "certified":
            lo, passing = middle, outcome
        else:
            hi, failing = middle, outcome
    return {"maximum_drift_mm": lo, "passing": passing, "following": failing}


def summarize(rows, plan, cards):
    grouped = {}
    for slope in plan["slope_tokens"]:
        for card in cards:
            for f in plan["step_fractions_of_maximum"]:
                for loss in map(str, plan["maximum_missing_passes"]):
                    arms = [r["conditions"][slope][card]["plans"][f][loss] for r in rows]
                    grouped[f"{slope}:{card}:{f}:{loss}"] = {
                        "statuses": dict(Counter(a["status"] for a in arms)),
                        "passes": sum(a.get("minimum_passes", 0) for a in arms)}
    restoration = {}
    for loss in map(str, plan["maximum_missing_passes"]):
        sizes = [r["max_drift_at_error_free_count"][loss]["maximum_drift_mm"] for r in rows]
        admitted = [v for v in sizes if v is not None]
        restoration[loss] = {"restorable_pairs": len(admitted), "boundary_exclusions": sizes.count(None),
                             "tightest_admitted_step_mm": min(admitted, default=None)}
    return {"grid": grouped, "restoration": restoration}


def evaluate(plan, context, saved, marker):
    optics, layouts, sensors, variants, earlier, cards, _ = context
    roll, ceiling = Q(optics["roll_tangent_abs"]), plan["maximum_component_strips"]
    lines_for = cache(terrain.candidate_lines)
    fractions = effective_fractions(plan)
    result = []
    for reference, baseline in zip(earlier["rows"], saved["rows"], strict=True):
        ids = {k: reference[k] for k in ("world_id", "family", "sensor")}
        require(all(baseline[k] == v for k, v in ids.items()), "unchanged layout and camera")
        width, height, q = layouts[ids["world_id"], ids["family"]]
        tangent = sensors[ids["sensor"]]
        ray = (tangent-roll)/(1+tangent*roll)
        radius = width/2
        conditions, thresholds = {}, {}
        for token in plan["slope_tokens"]:
            slope = Q(token)
            origin = reference["conditions"][f"{token}:{TARGET}"]
            original = origin.get("minimum_strips")
            require(original == baseline["zero_error_count"][token], "same error-free count")
            lines = None if original is None else lines_for(q, ray*height, ray*slope, (-radius, radius))
            margin = ray*(height-slope*radius)

            @cache
            def assess(total, drift, bound):
                share = total-drift/2
                return parent.place(lines, radius, margin, total, share, bound)

            per_card = {}
            for card, e in cards.items():
                components = {}
                for f in fractions:
                    component = {"status": origin["status"]} if lines is None else assess(e, 2*e*f, ceiling)
                    share_key = str(1-f)
                    if share_key in baseline["conditions"][token][card]:
                        require(serialized(component) == serialized(baseline["conditions"][token][card][share_key]),
                                "exact matched pair-projection parity")
                    if component["status"] == "certified":
                        require(component["minimum_strips"] >= 2, "attaining duplicate blocks use an adjacent transition")
                    components[str(f)] = component
                plans = {}
                for f in plan["step_fractions_of_maximum"]:
                    outcomes = {}
                    for missing in plan["maximum_missing_passes"]:
                        repeats = missing+1
                        key = str(min(Q(1), Q(f)*repeats))
                        component = components[key]
                        outcome = {"effective_fraction": key, "status": component["status"]}
                        if component["status"] == "certified":
                            outcome.update(minimum_passes=repeats*component["minimum_strips"], repeats=repeats)
                        outcomes[str(missing)] = outcome
                    plans[f] = outcomes
                per_card[card] = {"components": components, "plans": plans}
            conditions[token] = per_card
            if token == plan["primary_slope"]:
                e = cards[plan["primary_card"]]
                require(original is not None and 2*e*1000 == 2000, "registered primary absolute uncertainty domain")
                for missing in plan["maximum_missing_passes"]:
                    repeats = missing+1
                    thresholds[str(missing)] = max_step(
                        lambda mm: assess(e, min(2*e, Q(repeats*mm, 1000)), original), int(2*e*1000))
        result.append(ids | {"zero_error_count": baseline["zero_error_count"], "conditions": conditions,
                             "max_drift_at_error_free_count": thresholds})
    require(len(result) == len(layouts)*len(sensors) == 36, "complete layout-camera cohort")
    return marker | {"source_mission_variants": variants, "position_radii_m": cards, "rows": result,
                     "summary": summarize(result, plan, cards)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--producer-root", type=Path, default=OWNER.parent / "drone-coordination")
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, context, saved, method = bind(args.producer_root)
    if args.action == "seal":
        require(not OUT.exists(), "fresh drift-loss experiment")
        claim(FREEZE, method)
        print(sha(FREEZE))
        return
    require(sha(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned drift-loss method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(plan, context, saved, marker))
        print(sha(result))
        return
    require(read(first) == marker and sha(result) == args.study_sha256, "pinned first drift-loss result")
    if args.action == "replay":
        require(result.read_bytes() == serialized(evaluate(plan, context, saved, marker)), "byte-identical drift-loss result")
        print(args.study_sha256)
    else:
        from audit_drift_loss import audit
        check = audit(plan, context, saved, read(result), marker)
        sys.stdout.buffer.write(serialized(check | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
