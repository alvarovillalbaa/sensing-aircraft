"""Check center positions with independent terrain-polygon inequalities."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import pairwise
from pathlib import Path
import sys

from run_center_error import OWNER, PARENT, TARGET, bind, marker, recorded, require, serialized, sha, OUT

sys.path.insert(0, str(PARENT))
from audit_lipschitz import pair_limit
sys.path.pop(0)


def audit_layout(result, radius, margin, error, ceiling, limit, counts):
    maximum_first = -radius + margin - error
    minimum_final = radius - margin + error
    feasible_span = -radius+error, radius-error
    centers = list(map(Q,result["centres_m"]))
    status = result["status"]
    counts["layouts_checked"] += 1
    if feasible_span[0] > feasible_span[1] or maximum_first < feasible_span[0]:
        require(status == "edge_unreachable" and not centers, "exact boundary placement exclusion")
        return
    require(1 <= len(centers) <= ceiling and all(feasible_span[0] <= x <= feasible_span[1] for x in centers),
            "all actual centers stay inside the map")
    if maximum_first >= minimum_final:
        require(status == "certified" and centers == [0] and result["minimum_strips"] == 1,
                "exact one-strip case")
        return
    require(centers[0] == maximum_first, "first center attains exact boundary limit")
    for x,y in pairwise(centers):
        left, right = x-error, y+error
        allowance, reverse = limit(left), limit(-right)
        require(x < y <= minimum_final and right <= allowance and -left <= reverse,
                "both directed requirements at the extreme actual centers")
        require(y == minimum_final or right == allowance or -left == reverse,
                "intermediate centers attain a tight overlap condition")
        counts["adjacent_extreme_pairs_checked"] += 1
    if status == "certified":
        require(centers[-1] == minimum_final and result["minimum_strips"] == len(centers),
                "first greedy arrival at the final boundary")
        return
    require(centers[-1] < minimum_final, "excluded fixed count cannot reach the final boundary")
    if status == "more_than_strip_limit":
        require(len(centers) == ceiling, "complete farthest frontier at the strip limit")
        return
    x = centers[-1]
    require(status == "no_forward_step" and len(centers) < ceiling and
            (x+error >= limit(x-error) or -(x-error) >= limit(-(x+error))),
            "monotonic overlap prevents any further positive step")


def audit(plan, old, layouts, sensors, variants, earlier, cards, result, pin):
    require(result["study"] == plan["study"] and result["freeze_sha256"] == pin
            and result["source_mission_variants"] == variants
            and {k:Q(v) for k,v in result["producer_position_radii_m"].items()} == cards,
            "same producer shifts, experiment and cohort")
    slopes = plan["slope_tokens"]
    primary = plan["primary_slope_token"]
    limit_mm = plan["allowance_grid_max_mm"]
    keys = ("world_id","family","sensor")
    roll = Q(old["roll_tangent_abs"])
    counts = Counter()
    totals = {token:{name:Counter() for name in cards} for token in slopes}
    maximum = []
    for archived, row in zip(earlier["rows"],result["rows"],strict=True):
        require(all(archived[k] == row[k] for k in keys), "same layout-camera identity")
        width,height,overlap = layouts[row["world_id"],row["family"]]
        bare = sensors[row["sensor"]]
        k = (bare-roll)/(1+bare*roll)
        radius = width/2
        require(set(row["conditions"]) == set(row["original_counts"]) == set(slopes),"all retained slope roles")
        for token in slopes:
            prior = archived["conditions"][f"{token}:{TARGET}"]
            output = row["conditions"][token]
            require(set(output) == set(cards), "all producer position cards")
            for name, item in output.items():
                totals[token][name][item["status"]] += 1
            if prior["status"] != "certified":
                require(all(c == {"status":prior["status"]} for c in output.values())
                        and row["original_counts"][token] is None, "inherited terrain domain refusal")
                counts["inherited_domain_refusals_checked"] += len(cards)
                continue
            slope = Q(token)
            margin = k*(height-slope*radius)
            original = prior["minimum_strips"]
            require(row["original_counts"][token] == original and output["nominal"]["minimum_strips"] == original
                    and output["nominal"]["centres_m"] == prior["centres_m"], "exact zero-error baseline")

            @cache
            def limit(center):
                counts["polygon_limits_checked"] += 1
                return pair_limit(center,overlap,k*height,k*slope)

            for name, error in cards.items():
                card = output[name]
                audit_layout(card,radius,margin,error,plan["maximum_strips"],limit,counts)
                if card["status"] == "certified":
                    count = card["minimum_strips"]
                    require(count >= original, "bounded error cannot improve an exact minimum")
                    group = totals[token][name]
                    group["strip_total"] += count
                    group["zero_error_total_on_same_pairs"] += original
                    group["more_strips"] += count > original
            if token != primary:
                continue
            threshold = row["same_count_allowance"]
            mm, next_mm = threshold["maximum_tested_pass_mm"], threshold["next_mm"]
            require(type(mm) is int and 0 <= mm <= limit_mm
                    and threshold["feasible"]["status"] == "certified"
                    and threshold["feasible"]["minimum_strips"] == original, "fixed-count passing allowance")
            maximum.append(mm)
            audit_layout(threshold["feasible"],radius,margin,Q(mm,1000),original,limit,counts)
            if mm == limit_mm:
                require(next_mm is None and threshold["next"] is None, "passing endpoint of the registered grid")
            else:
                require(next_mm == mm+1 and threshold["next"]["status"] != "certified",
                        "first unrecoverable millimetre by nesting")
                audit_layout(threshold["next"],radius,margin,Q(next_mm,1000),original,limit,counts)
            counts["same_count_allowances_checked"] += 1
    fields = ("strip_total", "zero_error_total_on_same_pairs", "more_strips")
    independent = {s:{card: {key: values[key] for key in fields} |
                            {"statuses":{key:count for key,count in values.items() if key not in fields}}
                      for card, values in totals[s].items()} for s in slopes}
    require(result["summary"] == {"by_slope":independent, "allowance_slope":primary,
           "minimum_maximum_passing_allowance_mm":min(maximum),"maximum_passing_allowance_mm":max(maximum),
           "allowance_reaches_1m":sum(x==limit_mm for x in maximum)}, "independent summary readback")
    return {"status":"PASS",**counts}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--producer-root",type=Path,default=OWNER.parent/"drone-coordination")
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    args = cli.parse_args()
    *inputs, freeze = bind(args.producer_root)
    result = recorded(marker(freeze,args.freeze_sha256),args.study_sha256)
    report = audit(*inputs,result,args.freeze_sha256)
    print(serialized(report | {"study_sha256":sha(OUT/"study.json")}).decode(),end="")


if __name__ == "__main__":
    main()
