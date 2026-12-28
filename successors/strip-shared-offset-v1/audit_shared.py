"""Recompute the worst shared shifts with exact terrain polygons."""

from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import pairwise
import sys

from run_shared import TARGET, previous, require, terrain

sys.path.insert(0, str(previous.PARENT))
from audit_lipschitz import pair_limit
sys.path.pop(0)


def verify_layout(saved, radius, total, margin, ceiling, limit, stats):
    a, b = -radius + total, radius - total
    first = -radius + margin - total
    final = -first
    status = saved["status"]
    centres = list(map(Q, saved["centres_m"]))
    stats["placements_checked"] += 1
    if a > b or first < a:
        require(status == "edge_unreachable" and not centres, "exact starting-edge obstruction")
        return
    if first >= final:
        require(status == "certified" and centres == [0] and saved["minimum_strips"] == 1, "exact one-strip role")
        return
    require(1 <= len(centres) <= ceiling and centres[0] == first
            and all(a <= x <= b for x in centres), "full map containment at every possible error")
    for x, y in pairwise(centres):
        forward, reflected = limit(x), limit(-y)
        require(x < y <= final and y <= forward and -x <= reflected, "continuous common-bias overlap in both directions")
        require(y == final or y == forward or -x == reflected, "saturated transition or exact final boundary")
        stats["adjacent_transitions_checked"] += 1
    if status == "certified":
        require(centres[-1] == final and saved["minimum_strips"] == len(centres), "exact first greedy arrival")
    else:
        require(centres[-1] < final, "incomplete edge coverage")
        if status == "more_than_strip_limit":
            require(len(centres) == ceiling, "complete farthest frontier at the strip limit")
        else:
            x = centres[-1]
            require(status == "no_forward_step" and len(centres) < ceiling
                    and (x >= limit(x) or -x >= limit(-x)), "no admissible positive step")


def audit(plan, context, saved, marker):
    optics, layouts, sensors, variants, earlier, cards, old = context
    require(all(saved[k] == v for k, v in marker.items()) and saved["source_mission_variants"] == variants and
            {name: Q(x) for name, x in saved["position_radii_m"].items()} == cards, "same data and frozen experiment")
    slopes = plan["slope_tokens"]
    fractions = plan["shared_fractions"]
    roll = Q(optics["roll_tangent_abs"])
    get_lines = cache(terrain.candidate_lines)
    stats = Counter()
    totals = {(s, card, f): Counter() for s in slopes for card in cards for f in fractions}
    restoration = []

    @cache
    def polygon(at, overlap, cap, grade):
        stats["polygon_limits_checked"] += 1
        return pair_limit(at, overlap, cap, grade)

    for entry, baseline, row in zip(earlier["rows"], old["rows"], saved["rows"], strict=True):
        require(all(entry[k] == baseline[k] == row[k] for k in ("world_id", "family", "sensor")), "same source pair")
        width, height, q = layouts[row["world_id"], row["family"]]
        tangent = sensors[row["sensor"]]
        k = (tangent - roll) / (1 + tangent * roll)
        radius = width / 2
        require(row["conditions"].keys() == row["zero_error_count"].keys() == set(slopes), "all source slopes")
        for token in slopes:
            prior = entry["conditions"][f"{token}:{TARGET}"]
            original = prior.get("minimum_strips")
            require(row["zero_error_count"][token] == original and row["conditions"][token].keys() == cards.keys(),
                    "same source count and position radii")
            slope = Q(token)
            cap, grade = k * height, k * slope
            margin = k * (height - slope * radius)
            knots = []
            if original is not None:
                # F is an affine lower envelope between the registered candidate domain endpoints.
                knots = sorted({x for ab, _, _ in get_lines(q, cap, grade, (-radius, radius)) for x in ab})

            @cache
            def robust_limit(x, e, common):
                j = e - common
                low, high = x - e, x + common - j
                require(-radius <= low <= high <= radius, "all extreme actual centers inside map")
                points = [low, *knots[bisect_right(knots, low):bisect_left(knots, high)]]
                if high != low:
                    points.append(high)
                stats["bias_breakpoint_evaluations"] += len(points)
                return x - 2 * j + min(polygon(t, q, cap, grade) - t for t in points)

            for name, e in cards.items():
                arms = row["conditions"][token][name]
                require(arms.keys() == set(fractions) and arms["0"] == baseline["conditions"][token][name],
                        "same fully independent arm and all registered decompositions")
                previous_count = plan["maximum_strips"] + 1
                for f in fractions:
                    arm = arms[f]
                    out = totals[token, name, f]
                    out[arm["status"]] += 1
                    if original is None:
                        require(arm == {"status": prior["status"]}, "retained domain refusal")
                        stats["domain_refusals_checked"] += 1
                        continue
                    if f != "0":
                        verify_layout(arm, radius, e, margin, plan["maximum_strips"],
                                      lambda x: robust_limit(x, e, Q(f) * e), stats)
                    else:
                        stats["audited_parent_controls_bound"] += 1
                    if arm["status"] == "certified":
                        n = arm["minimum_strips"]
                        require(original <= n <= previous_count, "nested offset sets give ordered counts")
                        previous_count = n
                        out["strips"] += n
                        out["changed"] += n > original
                    else:
                        require(previous_count == plan["maximum_strips"] + 1, "shared uncertainty cannot break a passing control")
            if token != plan["primary_slope"]:
                continue
            t = row["restoration"]
            shared_mm = t["minimum_shared_mm"]
            e = cards[plan["primary_card"]]
            if shared_mm is None:
                require(t["fully_shared_failure"]["status"] != "certified", "fully common bias still needs more strips")
                verify_layout(t["fully_shared_failure"], radius, e, margin, original,
                              lambda x: robust_limit(x, e, e), stats)
            else:
                require(type(shared_mm) is int and 0 <= shared_mm <= 1000, "registered millimetre threshold")
                require(t["passing"]["status"] == "certified" and t["passing"]["minimum_strips"] == original, "preserved count")
                verify_layout(t["passing"], radius, e, margin, original,
                              lambda x: robust_limit(x, e, Q(shared_mm, 1000)), stats)
                prev = t["preceding"]
                if shared_mm == 0:
                    require(prev is None, "zero shared offset is the first possible grid point")
                else:
                    require(prev["status"] != "certified", "preceding millimetre fails")
                    verify_layout(prev, radius, e, margin, original,
                                  lambda x: robust_limit(x, e, Q(shared_mm - 1, 1000)), stats)
            restoration.append(shared_mm)
            stats["restoration_thresholds_checked"] += 1

    recomputed = {}
    for (s, name, arm), counts in totals.items():
        recomputed.setdefault(s, {}).setdefault(name, {})[arm] = {
            "statuses": {key: n for key, n in counts.items() if key not in {"strips", "changed"}},
            "strip_total": counts["strips"], "changed_from_zero_error": counts["changed"]}
    require(len(restoration) == len(layouts) * len(sensors) == 36 and saved["summary"] == {
        "by_slope": recomputed, "restore_without_shared": restoration.count(0),
        "restore_with_positive_shared": sum(v is not None and v > 0 for v in restoration),
        "unrestored_with_all_shared": restoration.count(None),
        "largest_required_shared_mm": max((v for v in restoration if v is not None), default=None)},
        "complete independently reconstructed denominators and strip counts")
    return {"status": "PASS", **stats}
