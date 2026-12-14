"""Extend exact cross-track loss bounds and retain the burst-equivalence witness."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PARENT = HERE.with_name("strip-distinct-views-v1")
REFINE = HERE.with_name("strip-distinct-refine-v1")
DOCS = OWNER / "docs/results/2026/12-02"
FIRST_RECEIPT = DOCS / "strip-distinct-views-first-verification.json"
REFINE_RECEIPT = DOCS / "strip-distinct-refine-verification.json"
JOINED = DOCS / "strip-distinct-counts.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path[:0] = [str(PARENT), str(OWNER / "scripts")]
from run_distinct import bind as bind_first, claim, disposition, read, require, serialized, sha, terrain
from placement import boxes, greatest, lattice, support
from join_distinct_views import joined_result


def bind():
    plan = read(HERE / "protocol.json")
    pins = {}
    for path, key in ((FIRST_RECEIPT, "distinct_receipt_sha256"), (REFINE_RECEIPT, "refinement_receipt_sha256"),
                      (JOINED, "joined_counts_sha256")):
        require(sha(path) == plan[key], "pinned distinct-view cohort")
        pins[str(path.relative_to(ROOT))] = plan[key]
    original, refined = read(FIRST_RECEIPT), read(REFINE_RECEIPT)
    inherited = original["files_sha256"] | refined["files_sha256"]
    require(all(original["files_sha256"][p] == refined["files_sha256"][p]
                for p in original["files_sha256"].keys() & refined["files_sha256"].keys()), "same common verification files")
    for name, pin in inherited.items():
        src = ROOT / name
        require(src.resolve() == src and src.is_relative_to(ROOT) and sha(src) == pin, "confined verified parent input")
    previous_plan, context, drift, method = bind_first(ROOT / "drone-coordination")
    initial = PARENT / "results/study.json"
    require(read(PARENT / "freeze.json") == method and sha(initial) == original["study_sha256"]
            and sha(REFINE / "results/study.json") == refined["study_sha256"]
            and joined_result() == read(JOINED), "same independently verified predecessor cohort and join")
    files = ("protocol.json", "README.md", "run_burst.py", "audit_burst.py")
    pins.update(inherited)
    pins["sensing-aircraft/scripts/join_distinct_views.py"] = sha(OWNER / "scripts/join_distinct_views.py")
    method = {"study": plan["study"], "bound_workspace_sha256": pins,
              "files_sha256": {name: sha(HERE / name) for name in files}}
    return plan, previous_plan, context, drift, read(initial), read(JOINED), method


def geometry(previous_plan, context, drift, initial, max_gap):
    optics, layouts, sensors, _, earlier, cards, _ = context
    slope = Q(previous_plan["primary_slope"])
    card, frac = previous_plan["position_card"], previous_plan["drift_fraction"]
    e, roll = cards[card], Q(optics["roll_tangent_abs"])
    d = 2*e*Q(frac)
    for ref, inherited, row in zip(earlier["rows"], drift["rows"], initial["rows"], strict=True):
        ids = {k: row[k] for k in ("world_id", "family", "sensor")}
        require(all(ref[k] == inherited[k] == row[k] for k in ids), "same paired layout and camera")
        width, height, q = layouts[ids["world_id"], ids["family"]]
        tangent = sensors[ids["sensor"]]
        ray = (tangent-roll)/(1+tangent*roll)
        radius = width/2
        cap, grade = ray*height, ray*slope
        edge = -radius+ray*(height-slope*radius)-e
        native = terrain.candidate_lines(q, cap, grade, (-radius, radius))
        condition = inherited["conditions"][str(slope)][card]
        values = [(t, min(t*d, 2*e)) for t in range(1, max_gap+1)]
        require(values[3][1] == values[4][1] == 2*e and
                condition["components"]["1"]["status"] == "certified", "aligned saturated-drift lower bound")
        yield ids, row, (height, q, radius, cap, grade, e, d, edge, native), values, condition["components"]["1"]["minimum_strips"]


def refined(estimate, r, a, b, edge, step, maps, grids):
    if estimate["status"] not in ("bounded_minimum", "unresolved"):
        return estimate
    lo = estimate["lower_count"]
    sufficient = estimate.get("sufficient_count")
    attempts = []
    for n in range(lo, sufficient if sufficient is not None else estimate["count_ceiling"]+1):
        excluded = False
        for token in grids:
            grid = Q(token)
            outer = greatest(*boxes(n, r, a, b, edge, -edge, grid, True), *lattice(maps, step, grid, True))
            inner = greatest(*boxes(n, r, a, b, edge, -edge, grid, False), *lattice(maps, step, grid, False)) if outer is not None else None
            attempts.append({"count": n, "grid_m": token, "outer_admits": outer is not None, "inner_admits": inner is not None})
            if outer is None:
                excluded = True
                break
            if inner is not None:
                return estimate | {"status": "exact_minimum" if n == lo else "bounded_minimum",
                                   "lower_count": lo, "sufficient_count": n, "witness_centres_m": [x*grid for x in inner],
                                   "refined_attempts": attempts}
        if excluded and n == lo:
            lo += 1
        if sufficient is not None and lo == sufficient:
            break
    status = "exact_minimum" if lo == sufficient else estimate["status"]
    if lo > estimate["count_ceiling"]:
        status, lo = "all_counts_excluded", None
    return estimate | {"status": status, "lower_count": lo, "refined_attempts": attempts}


def summarize(rows, joined):
    previous = {(r["world_id"], r["family"], r["sensor"], r["baseline_ratio"]): r
                for r in joined["rows"] if r["losses"] == 2}
    result = {}
    for ratio, loss in sorted({(r["baseline_ratio"], r["losses"]) for r in rows}):
        group = [r for r in rows if (r["baseline_ratio"], r["losses"]) == (ratio, loss)]
        certified = [r for r in group if r["status"] == "exact_minimum"]
        keys = [(r["world_id"], r["family"], r["sensor"], ratio) for r in certified]
        result[f"{ratio}:{loss}"] = {"statuses": dict(Counter(r["status"] for r in group)),
                                     "minimum_passes_on_certified_cases": sum(r["sufficient_count"] for r in certified),
                                     "two_loss_passes_on_same_cases": sum(previous[k]["minimum_passes"] for k in keys)}
    return result


def build(plan, previous_plan, context, drift, initial, joined, marker):
    rows = []
    h = Q(previous_plan["position_grid_m"])
    envelope = cache(support)
    for ids, original, params, deltas, components in geometry(previous_plan, context, drift, initial, max(plan["loss_counts"])+1):
        height, _, radius, _, _, e, d, edge, native = params
        a, b = -radius+e, radius-e
        pieces, maps = zip(*(envelope(tuple(native), radius, e, delta) for _, delta in deltas), strict=True)
        require(serialized(pieces[:3]) == serialized(original["affine_pieces_by_gap"]), "same first three pair projections")
        for ratio in previous_plan["minimum_baseline_to_height"]:
            baseline = height*Q(ratio)
            gap = baseline+d
            for loss in plan["loss_counts"]:
                r = loss+1
                n0 = r*components
                first = disposition(n0, r, a, b, edge, -edge, gap, h, maps[:r])
                result = refined(first, r, a, b, edge, gap, maps[:r], plan["refine_grids_m"])
                rows.append(ids | {"baseline_ratio": ratio, "actual_baseline_m": baseline, "losses": loss,
                                   "simultaneous_offset_ceiling_m": deltas[r-1][1], "residue_lower_count": n0,
                                   "first_status": first, **result})
    require(len(rows) == 216, "complete extended loss cohort")
    return marker | {"rows": rows, "summary": summarize(rows, joined)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh burst geometry study")
        claim(FREEZE, method)
        print(sha(FREEZE))
        return
    require(read(FREEZE) == method and sha(FREEZE) == args.freeze_sha256, "pinned burst study method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, build(*inputs, marker))
        print(sha(study))
        return
    require(read(first) == marker and sha(study) == args.study_sha256, "pinned burst study result")
    if args.action == "audit":
        from audit_burst import audit
        sys.stdout.buffer.write(serialized(audit(*inputs, read(study), marker) | {"study_sha256": args.study_sha256}))
    else:
        require(study.read_bytes() == serialized(build(*inputs, marker)), "byte-identical burst study replay")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
