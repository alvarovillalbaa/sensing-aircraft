"""Verify the count bounds and actual one-burst survivor rosters."""

from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import pairwise
from math import floor

from audit_distinct import closure, least, pair_limit, support_proof
from placement import boxes, lattice, support
from run_burst import geometry, require, summarize


def verify_roster(centers, k, a, b, edge, baseline, d, e, maps):
    n = len(centers)
    span = range(n)
    first, last, neighbors = set(), set(), set()
    tapes = 0
    for length in range(k+1):
        for start in range(n-length+1) if length else (0,):
            survivors = [i for i in span if i < start or i >= start+length]
            require(len(survivors) >= 2, "each burst leaves a viable neighbor roster")
            first.add(survivors[0])
            last.add(survivors[-1])
            neighbors.update(pairwise(survivors))
            tapes += 1
    require(first == set(range(k+1)) and last == set(range(n-k-1,n))
            and neighbors == {(i,j) for i in span for j in range(i+1,min(n,i+k+2))},
            "burst and arbitrary deletion rosters are exactly equal")
    require(a <= min(centers) <= max(centers) <= b
            and all(centers[i] <= edge for i in first) and all(centers[i] >= -edge for i in last),
            "all attainable surviving edges are covered")
    for i, j in neighbors:
        x, y = centers[i], centers[j]
        require(y-x-min((j-i)*d,2*e) >= baseline
                and all(y <= m*x+c for m,c in maps[j-i-1]), "actual minimum baseline and both robust overlap directions")
    return tapes, len(neighbors)


def audit_count(answer, n0, r, a, b, edge, step, maps, h, refinements, stats):
    limit = 1+floor((b-a)/step)
    first = answer["first_status"]
    require(limit == answer["count_ceiling"] == first["count_ceiling"], "continuous nominal span ceiling")
    denied = closure(a,b,edge,step,maps,r) or ("total_span_excluded" if n0 > limit else None)
    if denied is not None:
        require(first["status"] == answer["status"] == denied, "independent continuous exclusion")
        stats["continuous_exclusions"] += 1
        return
    exclusions = set()
    upper_first = first.get("sufficient_count")
    attempts = first["relaxed_count_attempts"]
    require([n for n,_ in attempts] == list(range(n0,(upper_first if upper_first is not None else limit)+1)),
            "all tested original counts in the registered range")
    outer_lattice = lattice(maps,step,h,True)
    for n, expected in attempts:
        admits = least(*boxes(n,r,a,b,edge,-edge,h,True),*outer_lattice)
        require(admits == expected, "independent first-stage lattice outcome")
        if not admits:
            exclusions.add(n)
        stats["coarse_lattice_counts"] += 1
    for row in answer.get("refined_attempts", []):
        n = row["count"]
        g = Q(row["grid_m"])
        require(n0 <= n <= limit and row["grid_m"] in refinements, "registered refinement")
        for relaxed,key in ((True,"outer_admits"),(False,"inner_admits")):
            admits = least(*boxes(n,r,a,b,edge,-edge,g,relaxed),*lattice(maps,step,g,relaxed))
            require(admits == row[key], "independent refinement outcome")
            if relaxed and not admits:
                exclusions.add(n)
            stats["refinement_lattice_counts"] += 1
    lower = next((n for n in range(n0,limit+1) if n not in exclusions),None)
    upper = answer.get("sufficient_count")
    require(answer.get("lower_count") == lower, "all smaller continuous counts excluded or uncertainty retained")
    if upper is None:
        require(answer["status"] == ("all_counts_excluded" if lower is None else "unresolved"), "no fabricated feasible count")
    else:
        require(lower is not None and lower <= upper <= limit and
                answer["status"] == ("exact_minimum" if lower == upper else "bounded_minimum"),
                "count certifies the exact minimum or preserves a remaining bracket")
        require(upper == len(answer["witness_centres_m"]), "realized sufficient count")


def audit(plan, previous_plan, context, drift, initial, joined, saved, marker):
    require(all(saved[k] == v for k,v in marker.items()), "same registered burst study")
    h = Q(previous_plan["position_grid_m"])
    polygon = cache(pair_limit)
    stats = Counter()
    by_id = {(r["world_id"],r["family"],r["sensor"],r["baseline_ratio"],r["losses"]):r for r in saved["rows"]}
    require(len(by_id) == len(saved["rows"]) == 216, "complete unique study rows")
    for ids,row,params,deltas,components in geometry(previous_plan,context,drift,initial,max(plan["loss_counts"])+1):
        height,q,radius,cap,grade,e,d,edge,native = params
        a,b = -radius+e,radius-e
        verified = {}
        for t,offset in deltas:
            if offset not in verified:
                pieces = row["affine_pieces_by_gap"][t-1] if t <= 3 else support(native,radius,e,offset)[0]
                maps, points = support_proof(pieces,native,radius,e,offset,q,cap,grade,polygon)
                verified[offset] = maps
                stats["envelope_points_checked"] += points
        maps = [verified[delta] for _,delta in deltas]
        for ratio in previous_plan["minimum_baseline_to_height"]:
            baseline = height*Q(ratio)
            step = baseline+d
            for loss in plan["loss_counts"]:
                r = loss+1
                expected = by_id[(ids["world_id"],ids["family"],ids["sensor"],ratio,loss)]
                lower = r*components
                require(expected["residue_lower_count"] == lower and Q(expected["actual_baseline_m"]) == baseline
                        and Q(expected["simultaneous_offset_ceiling_m"]) == min(r*d,2*e),
                        "same verified residue lower count and scheduled-index drift limit")
                audit_count(expected,lower,r,a,b,edge,step,maps[:r],h,plan["refine_grids_m"],stats)
                if "witness_centres_m" in expected:
                    loss_tapes,pairs = verify_roster(list(map(Q,expected["witness_centres_m"])),loss,a,b,edge,baseline,d,e,maps[:r])
                    stats["burst_tapes_checked"] += loss_tapes
                    stats["unique_surviving_pairs_checked"] += pairs
                    stats["witnesses_checked"] += 1
                stats["cases_checked"] += 1
    require(saved["summary"] == summarize(saved["rows"],joined), "same comparison on the paired two-loss cohort")
    return {"status":"PASS", **stats, "independent_terrain_polygons":polygon.cache_info().misses}
