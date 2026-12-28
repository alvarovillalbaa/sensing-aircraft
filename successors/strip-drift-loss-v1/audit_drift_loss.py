"""Verify pair projections with independent terrain polygons and loss accounting."""

from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import cache

from audit_shared import pair_limit, verify_layout
from run_shared import TARGET, require, terrain


def audit(plan, context, baseline, saved, marker):
    optics, layouts, sensors, variants, earlier, cards, _ = context
    require(all(saved[k] == v for k, v in marker.items()) and saved["source_mission_variants"] == variants and
            {name: Q(x) for name, x in saved["position_radii_m"].items()} == cards, "same data and frozen experiment")
    roll, ceiling = Q(optics["roll_tangent_abs"]), plan["maximum_component_strips"]
    losses = plan["maximum_missing_passes"]
    allowed = plan["step_fractions_of_maximum"]
    pair_fractions = {str(min(1, Q(f)*r)) for f in allowed for r in range(1, max(losses)+2)}
    get_lines = cache(terrain.candidate_lines)
    stats = Counter()
    totals, amounts = {}, {str(k): [] for k in losses}

    @cache
    def polygon(at, overlap, cap, grade):
        stats["polygon_limits_checked"] += 1
        return pair_limit(at, overlap, cap, grade)

    for origin, previous, row in zip(earlier["rows"], baseline["rows"], saved["rows"], strict=True):
        require(all(origin[k] == previous[k] == row[k] for k in ("world_id", "family", "sensor")),
                "preserved layout and camera")
        width, height, q = layouts[row["world_id"], row["family"]]
        tangent = sensors[row["sensor"]]
        ray = (tangent-roll)/(1+tangent*roll)
        radius = width/2
        require(row["zero_error_count"] == previous["zero_error_count"] and
                row["conditions"].keys() == set(plan["slope_tokens"]), "unchanged no-error floors and slope domain")
        for token in plan["slope_tokens"]:
            h = origin["conditions"][f"{token}:{TARGET}"]
            original = h.get("minimum_strips")
            slope = Q(token)
            cap, grade = ray*height, ray*slope
            margin = ray*(height-slope*radius)
            knots = [] if original is None else sorted({x for ab, _, _ in get_lines(q, cap, grade, (-radius, radius)) for x in ab})

            @cache
            def bound(x, e, delta):
                # The right error grows with the left error until it reaches +e.
                a, b = x-e, x+e-delta
                require(0 <= delta <= 2*e and -radius <= a <= b <= radius, "admissible extended offset pair")
                interior = knots[bisect_right(knots, a):bisect_left(knots, b)]
                points = (a, *interior, b) if a != b else (a,)
                stats["drift_breakpoints_checked"] += len(points)
                return min(polygon(t, q, cap, grade) + x-t-delta for t in points)

            def check(placement, e, delta, max_strips, repeats=False):
                def limit(x):
                    return bound(x, e, delta)
                verify_layout(placement, radius, e, margin, max_strips, limit, stats)
                if repeats and placement["status"] == "certified":
                    centers = list(map(Q, placement["centres_m"]))
                    require(len(centers) >= 2, "component covers more than one lane")
                    for x in centers:
                        require(x <= limit(x) and -x <= limit(-x), "within-block repeated passes meet both overlaps")
                    stats["duplicate_positions_checked"] += len(centers)

            require(row["conditions"][token].keys() == cards.keys(), "complete inherited absolute radii")
            for name, e in cards.items():
                bundle = row["conditions"][token][name]
                components = bundle["components"]
                require(components.keys() == pair_fractions and bundle["plans"].keys() == set(allowed),
                        "complete component and scheduled drift rosters")
                for f, placement in components.items():
                    if original is None:
                        require(placement == {"status": h["status"]}, "retained domain refusal")
                        stats["component_domain_refusals"] += 1
                    else:
                        check(placement, e, Q(f)*2*e, ceiling, True)
                    inherited = previous["conditions"][token][name]
                    share = str(1-Q(f))
                    if share in inherited:
                        require(placement == inherited[share], "shared-offset parity for the identical pair set")
                        stats["parent_parity_controls"] += 1
                for f, arms in bundle["plans"].items():
                    require(arms.keys() == set(map(str, losses)), "all loss budgets retained")
                    for loss in losses:
                        r = loss+1
                        key = str(min(1, r*Q(f)))
                        component, result = components[key], arms[str(loss)]
                        require(result["effective_fraction"] == key and result["status"] == component["status"],
                                "same capped gap through all possible losses")
                        n = component.get("minimum_strips")
                        count = None if n is None else r*n
                        require(result.get("minimum_passes") == count and result.get("repeats") == (r if n else None),
                                "residue-class lower bound and repeated-block attainment")
                        stats["loss_plan_counts_checked"] += 1
                        k = f"{token}:{name}:{f}:{loss}"
                        total = totals.setdefault(k, {"passes": 0, "statuses": Counter()})
                        total["passes"] += count or 0
                        total["statuses"][component["status"]] += 1
            if token != plan["primary_slope"]:
                continue
            e = cards[plan["primary_card"]]
            tests = row["max_drift_at_error_free_count"]
            require(tests.keys() == set(map(str, losses)) and original is not None, "complete primary thresholds")
            for loss in losses:
                r, test = loss+1, tests[str(loss)]
                value = test["maximum_drift_mm"]
                control = tests["0"]["maximum_drift_mm"]
                want = control if control in (None, 2000) else control//r
                require(value == want, "integer threshold rescales by scheduled gap")
                if value is None:
                    check(test["failure_at_zero"], e, Q(0), original)
                    require(test["failure_at_zero"]["status"] != "certified", "fixed edge constraint prevents attainment")
                else:
                    require(type(value) is int and 0 <= value <= 2000 and test["passing"]["status"] == "certified"
                            and test["passing"]["minimum_strips"] == original, "preserved minimum at integer drift")
                    check(test["passing"], e, min(2*e, Q(r*value, 1000)), original, True)
                    if value == 2000:
                        require(test["following"] is None, "upper endpoint of authored drift grid")
                    else:
                        check(test["following"], e, min(2*e, Q(r*(value+1), 1000)), original)
                        require(test["following"]["status"] != "certified", "next drift fails")
                amounts[str(loss)].append(value)
                stats["integer_thresholds_checked"] += 1
    restoration = {}
    for loss, values in amounts.items():
        passed = [v for v in values if v is not None]
        require(len(values) == 36, "all threshold layout-camera pairs")
        restoration[loss] = {"restorable_pairs": len(passed), "boundary_exclusions": len(values)-len(passed),
                             "tightest_admitted_step_mm": min(passed, default=None)}
    require(saved["summary"] == {"grid": totals, "restoration": restoration}, "independent summary closure")
    return {"status": "PASS", **stats}
