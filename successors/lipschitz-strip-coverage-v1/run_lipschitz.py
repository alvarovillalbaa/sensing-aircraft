"""Freeze, calculate and replay shared Lipschitz cross-sections."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import pairwise, product
from pathlib import Path
import sys

from geometry import candidate_lines, first_at_least, minimum, worst_profile

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("terrain-strip-coverage-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/terrain-strip-coverage-verification.json"
METHOD = ("README.md", "protocol.json", "geometry.py", "run_lipschitz.py", "audit_lipschitz.py", "tests/test_lipschitz.py")
MARKER = HERE / "results/first-attempt.json"
OUT = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run as plane
from run import read, require, serialized, sha
sys.path.pop(0)


def bind(plan):
    require(sha(RECEIPT) == plan["plane_receipt_sha256"], "pinned plane receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS", "accepted plane lineage")
    for name, pin in receipt["files_sha256"].items():
        require(sha(OWNER / name) == pin, f"unchanged plane artifact {name}")
    old = read(PARENT / "protocol.json")
    freeze = read(PARENT / "freeze.json")
    require(freeze["study"] == old["study"] and freeze["files_sha256"] ==
            {p: sha(PARENT / p) for p in plane.FROZEN}, "frozen plane method")
    plane_pin = receipt["files_sha256"][f"successors/{PARENT.name}/freeze.json"]
    require((PARENT / "results/first-attempt.json").read_bytes() ==
            serialized({"exclusive": True, "freeze_sha256": plane_pin}), "plane first capture")
    layouts, sensors, variants = plane.bind(old)
    report = read(PARENT / "results/study.json")
    require(report["freeze_sha256"] == plane_pin, "plane study pin")
    card = {(row["world_id"], row["family"], row["sensor"]): row for row in report["rows"]}
    require(len(card) == len(layouts) * len(sensors) == 36, "fixed layout sensor pairs")
    return layouts, sensors, variants, card


def claim(path, report):
    with path.open("xb") as f:
        f.write(serialized(report))


def marker(pin):
    return {"freeze_sha256": pin, "exclusive_first_capture": True}


def freeze_record(plan):
    return {"study": plan["study"], "before_first_lipschitz_result": True,
            "files_sha256": {p: sha(HERE / p) for p in METHOD}}


def verify_freeze(plan, pin):
    freeze = HERE / "freeze.json"
    require(sha(freeze) == pin and read(freeze) == freeze_record(plan), "frozen Lipschitz protocol")


def count(candidates, domain, height_margin, ceiling):
    right = domain[1]
    start = -right + height_margin
    if start >= 0:
        return {"status": "certified", "centres_m": [Q(0)], "minimum_strips": 1, "one_fewer_frontier_m": None}
    end = -start
    centres = [start]
    while centres[-1] < end and len(centres) < ceiling:
        x = centres[-1]
        reach = min(end, minimum(candidates, x)[0], -first_at_least(candidates, -x, domain))
        require(x < reach, "positive step from strict clearance and subunit overlap")
        centres.append(reach)
    if centres[-1] < end:
        return {"status": "ceiling_unresolved", "centres_m": centres}
    return {"status": "certified", "centres_m": centres, "minimum_strips": len(centres),
            "one_fewer_frontier_m": centres[-2]}


def first_violation(candidates, prior, q, cap, k):
    for i, (x, y) in enumerate(pairwise(prior)):
        for reflected, a, b in ((False, x, y), (True, -y, -x)):
            if b > minimum(candidates, a)[0]:
                allowed, knots = worst_profile(candidates, a, q, cap, k)
                profile = sorted([(-u, v) for u, v in knots]) if reflected else knots
                return {"pair_index": i, "direction": "right_width" if reflected else "left_width",
                        "allowance_m_in_test_direction": allowed, "profile_X_z_m": profile}
    return None


def summary(rows, keys):
    result = {}
    for tag in keys:
        status = Counter(row["conditions"][tag]["status"] for row in rows)
        covered = [row["conditions"][tag] for row in rows if row["conditions"][tag]["status"] == "certified"]
        result[tag] = {"statuses": status, "lipschitz_strips": sum(r["minimum_strips"] for r in covered),
                       "plane_strips_on_same_pairs": sum(r["plane_strips"] for r in covered),
                       "flat_strips_on_same_pairs": sum(r["flat_strips"] for r in covered),
                       "increased_pairs_from_plane": sum(r["minimum_strips"] > r["plane_strips"] for r in covered),
                       "refuted_plane_placements": sum(r["plane_placement_violation"] is not None for r in covered),
                       "largest_increase_from_plane": max((r["minimum_strips"] - r["plane_strips"]
                                                            for r in covered), default=0)}
    return result


def solve(plan, pin, source):
    layouts, sensors, variants, prior = source
    roll = Q(plan["roll_tangent_abs"])
    axes = list(product(plan["terrain_slope_abs"], plan["targets"]))
    keys = [":".join(arm) for arm in axes]
    rows = []
    candidates_for = cache(candidate_lines)
    for (world, family), (width, height, q_native) in sorted(layouts.items()):
        domain = (-width / 2, width / 2)
        for camera, half_tangent in sorted(sensors.items()):
            old = prior[world, family, camera]
            k = (half_tangent - roll) / (1 + half_tangent * roll)
            cap = k * height
            row = {"world_id": world, "family": family, "sensor": camera, "conditions": {}}
            for (token, target), tag in zip(axes, keys, strict=True):
                plane_case = old["conditions"][":".join((token, plan["roll_tangent_abs"], target))]
                if plane_case["status"] != "certified":
                    row["conditions"][tag] = {"status": plane_case["status"]}
                    continue
                q = Q(0) if target == "gap_free" else q_native
                slope = Q(token)
                candidates = candidates_for(q, cap, k * slope, domain)
                result = count(candidates, domain, k * (height - slope * domain[1]), plan["maximum_strips"])
                plane_n = plane_case["minimum_strips"]
                plane_shape = list(map(Q, plane_case["centres_m"]))
                if result["status"] == "certified":
                    require(result["minimum_strips"] >= plane_n, "all planes remain admissible")
                    violation = first_violation(candidates, plane_shape, q, cap, k)
                    require(result["minimum_strips"] == plane_n or violation is not None,
                            "plane witness must fail when count increases")
                    result.update(plane_strips=plane_n, flat_strips=plane_case["flat_reference_strips"],
                                  plane_placement_violation=violation)
                row["conditions"][tag] = result
            rows.append(row)
    return {"study": plan["study"], "freeze_sha256": pin, "source_mission_variants": variants,
            "source_layouts": len(layouts), "rows": rows, "summaries": summary(rows, keys)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)
    if args.action == "freeze":
        require(not MARKER.exists() and not OUT.exists(), "research version already attempted")
        claim(HERE / "freeze.json", freeze_record(plan))
        print(sha(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    verify_freeze(plan, pin)
    if args.action == "capture":
        MARKER.parent.mkdir(exist_ok=True)
        claim(MARKER, marker(pin))
        claim(OUT, solve(plan, pin, source))
    else:
        require(MARKER.read_bytes() == serialized(marker(pin)), "exclusive first attempt")
        require(OUT.read_bytes() == serialized(solve(plan, pin, source)), "byte-exact Lipschitz study")
    print(sha(OUT))


if __name__ == "__main__":
    main()
