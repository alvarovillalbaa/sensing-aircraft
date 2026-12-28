"""Optimize nominal strip centers with independent bounded errors."""

from collections import Counter
from fractions import Fraction as Q


def layout(half_width, margin, error, ceiling, actual_reach):
    start = -half_width + margin - error
    end = -start
    if error > half_width or start < -half_width + error:
        return {"status": "edge_unreachable", "centres_m": []}
    if start >= 0:
        return {"status": "certified", "centres_m": [Q(0)], "minimum_strips": 1}
    centers = [start]
    while centers[-1] < end and len(centers) < ceiling:
        x = centers[-1]
        y = min(end, actual_reach(x-error)-error)
        if y <= x:
            return {"status": "no_forward_step", "centres_m": centers}
        centers.append(y)
    if centers[-1] == end:
        return {"status": "certified", "centres_m": centers, "minimum_strips": len(centers)}
    return {"status": "more_than_strip_limit", "centres_m": centers}


def allowance(max_mm, original_count, assess):
    high, low = max_mm, 0
    upper = assess(Q(high, 1000), original_count)
    lower = assess(Q(0), original_count)
    if lower["status"] != "certified":
        raise ValueError("zero errors retain the original minimum")
    if upper["status"] == "certified":
        return {"maximum_tested_pass_mm": high, "feasible": upper, "next_mm": None, "next": None}
    while high-low > 1:
        middle = (high+low)//2
        check = assess(Q(middle, 1000), original_count)
        if check["status"] == "certified":
            low, lower = middle, check
        else:
            high, upper = middle, check
    return {"maximum_tested_pass_mm": low, "feasible": lower, "next_mm": high, "next": upper}


def summary(rows, slopes, cards, primary):
    comparisons = {}
    for slope in slopes:
        comparisons[slope] = {}
        for name in cards:
            output = [(r["conditions"][slope][name], r["original_counts"][slope]) for r in rows]
            accepted = [(cell, count) for cell, count in output if cell["status"] == "certified"]
            comparisons[slope][name] = {
                "statuses": dict(Counter(cell["status"] for cell,_ in output)),
                "strip_total": sum(r["minimum_strips"] for r,_ in accepted),
                "zero_error_total_on_same_pairs": sum(n for _,n in accepted),
                "more_strips": sum(r["minimum_strips"] > n for r,n in accepted),
            }
    tolerances = [r["same_count_allowance"] for r in rows if r["same_count_allowance"] is not None]
    spans = [t["maximum_tested_pass_mm"] for t in tolerances]
    return {"by_slope":comparisons, "allowance_slope":primary,
            "minimum_maximum_passing_allowance_mm":min(spans), "maximum_passing_allowance_mm":max(spans),
            "allowance_reaches_1m":sum(t["next_mm"] is None for t in tolerances)}
