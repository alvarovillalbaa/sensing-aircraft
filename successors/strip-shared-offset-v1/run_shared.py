"""Certify exact strip counts with a common and individual error split."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("strip-center-error-v1")
sys.path.insert(0, str(PARENT))
import run_center_error as previous
from run_center_error import TARGET, claim, read, require, serialized, sha, terrain

RECEIPT = OWNER / "docs/results/2026/11-28/strip-center-error-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "run_shared.py", "audit_shared.py")


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(sha(RECEIPT) == plan["center_error_receipt_sha256"], "pinned independent-error receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and
            all(sha(OWNER / p) == pin for p, pin in receipt["files_sha256"].items()), "unchanged independent-error results")
    controls, optics, layouts, sensors, variants, terrain_result, cards, freeze = previous.bind(producer)
    prefix = f"successors/{PARENT.name}/results/study.json"
    old = previous.recorded(previous.marker(freeze, receipt["freeze_sha256"]), receipt["files_sha256"][prefix])
    require(plan["slope_tokens"] == controls["slope_tokens"] and plan["maximum_strips"] == controls["maximum_strips"]
            and plan["primary_slope"] == controls["primary_slope_token"]
            and cards[plan["primary_card"]] == 1 and plan["bias_grid_step_mm"] == 1
            and plan["shared_fractions"] == ["0", "1/2", "1"], "registered paired slope and error domains")
    method = {"study": plan["study"], "center_error_receipt_sha256": plan["center_error_receipt_sha256"],
              "files_sha256": {p: sha(HERE / p) for p in FILES}}
    return plan, (optics, layouts, sensors, variants, terrain_result, cards, old), method


def translated_lines(lines, radius, total, shared):
    """Build the lower envelope for the worst common shift."""
    jitter = total - shared
    bounds = -radius + total, radius - total
    pieces = {}

    def retain(left, right, slope, intercept):
        lo, hi = max(left, bounds[0]), min(right, bounds[1])
        if lo <= hi:
            pieces[(lo, hi), (slope, intercept)] = ()

    for (a, b), (m, c), _ in lines:
        # Actual left center ranges from x-total to x+shared-jitter.
        upper_shift = shared - jitter
        xlo, xhi = a - upper_shift, b + total
        if m >= 1:
            turn = a + total
            retain(xlo, turn, Q(1), c + (m - 1) * a - 2 * jitter)
            retain(turn, xhi, m, c - (m - 1) * total - 2 * jitter)
        else:
            turn = b - upper_shift
            retain(xlo, turn, m, c + (m - 1) * upper_shift - 2 * jitter)
            retain(turn, xhi, Q(1), c + (m - 1) * b - 2 * jitter)
    return [(span, line, basis) for (span, line), basis in pieces.items()]


def place(lines, radius, margin, total, shared, ceiling):
    start = -radius + margin - total
    end = -start
    left, right = -radius + total, radius - total
    if left > right or start < left:
        return {"status": "edge_unreachable", "centres_m": []}
    if start >= end:
        return {"status": "certified", "centres_m": [Q(0)], "minimum_strips": 1}
    candidate = translated_lines(lines, radius, total, shared)
    max_reflected = terrain.minimum(candidate, right)[0]
    centres = [start]
    while centres[-1] < end and len(centres) < ceiling:
        x = centres[-1]
        if max_reflected < -x:
            return {"status": "no_forward_step", "centres_m": centres}
        forward = terrain.minimum(candidate, x)[0]
        reflected = -terrain.first_at_least(candidate, -x, (left, right))
        y = min(forward, reflected, end)
        if y <= x:
            return {"status": "no_forward_step", "centres_m": centres}
        centres.append(y)
    if centres[-1] == end:
        return {"status": "certified", "centres_m": centres, "minimum_strips": len(centres)}
    return {"status": "more_than_strip_limit", "centres_m": centres}


def restoration(assess, max_mm):
    lo, hi = 0, max_mm
    failed = assess(lo)
    if failed["status"] == "certified":
        return {"minimum_shared_mm": lo, "passing": failed, "preceding": None}
    passing = assess(hi)
    if passing["status"] != "certified":
        return {"minimum_shared_mm": None, "fully_shared_failure": passing}
    while hi - lo > 1:
        mid = (hi + lo) // 2
        result = assess(mid)
        if result["status"] == "certified":
            hi, passing = mid, result
        else:
            lo, failed = mid, result
    return {"minimum_shared_mm": hi, "passing": passing, "preceding": failed}


def summary(rows, plan, cards):
    counts = {}
    for token in plan["slope_tokens"]:
        counts[token] = {}
        for card in cards:
            counts[token][card] = {}
            for fraction in plan["shared_fractions"]:
                peers = [(r["conditions"][token][card][fraction], r["zero_error_count"][token]) for r in rows]
                certified = [(x["minimum_strips"], n) for x, n in peers if x["status"] == "certified"]
                counts[token][card][fraction] = {"statuses": dict(Counter(x["status"] for x, _ in peers)),
                                                 "strip_total": sum(x for x, _ in certified),
                                                 "changed_from_zero_error": sum(x != n for x, n in certified)}
    thresholds = [r["restoration"]["minimum_shared_mm"] for r in rows]
    return {"by_slope": counts, "restore_without_shared": thresholds.count(0),
            "restore_with_positive_shared": sum(v is not None and v > 0 for v in thresholds),
            "unrestored_with_all_shared": thresholds.count(None),
            "largest_required_shared_mm": max((v for v in thresholds if v is not None), default=None)}


def evaluate(plan, context, marker):
    optics, layouts, sensors, variants, earlier, cards, old = context
    roll = Q(optics["roll_tangent_abs"])
    candidates = cache(terrain.candidate_lines)
    result = []
    for untouched, independent in zip(earlier["rows"], old["rows"], strict=True):
        ids = {k: untouched[k] for k in ("world_id", "family", "sensor")}
        require(all(independent[k] == v for k, v in ids.items()), "unchanged layout and camera")
        width, height, q = layouts[ids["world_id"], ids["family"]]
        tan = sensors[ids["sensor"]]
        k = (tan - roll) / (1 + tan * roll)
        radius = width / 2
        zero, conditions, threshold = {}, {}, None
        for token in plan["slope_tokens"]:
            reference = untouched["conditions"][f"{token}:{TARGET}"]
            zero[token] = reference.get("minimum_strips")
            bounds = {}
            if reference["status"] != "certified":
                bounds = {card: {share: {"status": reference["status"]} for share in plan["shared_fractions"]}
                          for card in cards}
            else:
                slope = Q(token)
                lines = candidates(q, k * height, k * slope, (-radius, radius))
                margin = k * (height - slope * radius)

                @cache
                def assess(total, shared, limit):
                    return place(lines, radius, margin, total, shared, limit)

                for card, total in cards.items():
                    arms = {share: assess(total, total * Q(share), plan["maximum_strips"])
                            for share in plan["shared_fractions"]}
                    require(serialized(arms["0"]) == serialized(independent["conditions"][token][card]),
                            "exact fully independent control parity")
                    bounds[card] = arms
                if token == plan["primary_slope"]:
                    total = cards[plan["primary_card"]]
                    threshold = restoration(lambda mm: assess(total, Q(mm, 1000), zero[token]), int(total * 1000))
            conditions[token] = bounds
        require(threshold is not None, "all layout-camera pairs admitted at primary slope")
        result.append(ids | {"zero_error_count": zero, "conditions": conditions, "restoration": threshold})
    return marker | {"source_mission_variants": variants, "position_radii_m": cards, "rows": result,
                     "summary": summary(result, plan, cards)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "drone-coordination")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, context, method = bind(args.producer_root)
    if args.action == "seal":
        require(not OUT.exists(), "uncaptured shared-bias protocol")
        claim(FREEZE, method)
        print(sha(FREEZE))
        return
    pin = args.freeze_sha256
    require(sha(FREEZE) == pin and read(FREEZE) == method, "pinned shared-bias method")
    marker = {"study": method["study"], "freeze_sha256": pin}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(plan, context, marker))
        print(sha(result))
        return
    require(read(first) == marker and sha(result) == args.study_sha256, "pinned first shared-bias result")
    if args.action == "replay":
        require(result.read_bytes() == serialized(evaluate(plan, context, marker)), "byte-identical shared-bias replay")
        print(sha(result))
    else:
        from audit_shared import audit
        report = audit(plan, context, read(result), marker)
        sys.stdout.buffer.write(serialized(report | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
