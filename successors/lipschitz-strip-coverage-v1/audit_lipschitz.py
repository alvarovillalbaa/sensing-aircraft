"""Recompute pair limits by clipped polygons and verify the minimum layouts."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import pairwise, product

from run_lipschitz import HERE, MARKER, OUT, bind, marker, read, require, serialized, sha, verify_freeze


def add(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=True))


def scale(row, n):
    return tuple(x * n for x in row)


def sub(a, b):
    return add(a, scale(b, -1))


def eval2(line, point):
    x, y = point
    a, b, c = line
    return a * x + b * y + c


def clip(poly, plane):
    if not poly:
        return []
    left = []
    for a, b in zip(poly, poly[1:] + poly[:1], strict=True):
        u, v = eval2(plane, a), eval2(plane, b)
        if u >= 0:
            left.append(a)
        if (u < 0 < v) or (v < 0 < u):
            f = u / (u - v)
            left.append(add(a, scale(sub(b, a), f)))
    return list(dict.fromkeys(left))


def pair_limit(x, q, cap, g):
    if g == 0:
        return x + 2 * cap * (1 - q)
    if q == 0:
        target = x + cap
        ray = target / (1 + g if target >= 0 else 1 - g)
        return 2 * ray - x

    one, zero = Q(1), Q(0)
    l, u = (one, zero, zero), (zero, one, zero)
    m = add(scale(l, q), scale(u, 1 - q))
    z_l, z_u = (one, zero, cap - x), (zero, -one, cap + x)
    radius = (abs(x) + cap) / (1 - g)
    square = [(-radius, -radius), (radius, -radius), (radius, radius), (-radius, radius)]
    separate_edges = scale(sub(u, l), g)
    height_change = sub(z_u, z_l)
    bounds = [(Q(-1), zero, x), (zero, one, -x),
              add(separate_edges, height_change), sub(separate_edges, height_change)]
    common = add(m, (zero, zero, cap))
    best = []
    for zeros_before in range(4):
        signs = [-1] * zeros_before + [1] * (3 - zeros_before)
        a, b, c = signs
        poly = square
        limit_l, limit_u = scale(l, a*g), scale(u, c*g)
        for line in (*bounds, scale(l, a), scale(m, b), scale(u, c),
                     add(limit_l, z_l), sub(limit_l, z_l), add(limit_u, z_u), sub(limit_u, z_u)):
            poly = clip(poly, line)
        lines = [sub(common, h) for h in (scale(m, b*g),
                 add(z_l, scale(sub(m, l), g)), add(z_u, scale(sub(u, m), g)))]
        for line in lines:
            region = poly
            for rival in lines:
                if rival != line:
                    region = clip(region, sub(line, rival))
            if region:
                best.append(min(eval2(line, vertex) for vertex in region))
    require(bool(best), "nonempty exact terrain projection")
    return min(best)


def invert_ray(knots, k, side, target):
    values = [(x + side*k*z, x) for x, z in knots]
    first, last = values[0], values[-1]
    if target <= first[0]:
        return first[1] + target - first[0]
    if target >= last[0]:
        return last[1] + target - last[0]
    for (a, x), (b, y) in pairwise(values):
        if a <= target <= b:
            return x + (y - x) * (target - a) / (b - a)
    raise ValueError("projected ray")


def check_profile(witness, edge, x, y, flags, q, cap, k, slope, value):
    direction = "left_width" if flags[0] else "right_width"
    require(witness["pair_index"] == edge and witness["direction"] == direction and
            Q(witness["allowance_m_in_test_direction"]) == value, "first failing plane edge")
    points = [tuple(map(Q, v)) for v in witness["profile_X_z_m"]]
    require((0, 0) in points and all(x < y and abs(v - u) <= slope * (y - x)
            for (x, u), (y, v) in pairwise(points)), "actual Lipschitz witness knots and datum")
    a, b = invert_ray(points, k, -1, x - cap), invert_ray(points, k, 1, x + cap)
    c, d = invert_ray(points, k, -1, y - cap), invert_ray(points, k, 1, y + cap)
    width = (b - a) if flags[0] else (d - c)
    require(0 < width and b - c < q * width, "direct ray counterexample on shared nonplanar terrain")


def verify_layout(result, plane, q, k, cap, slope, right, limit, check, stats):
    centre = -right + cap - k*slope*right
    end = -centre
    status = result["status"]
    require(status in {"certified", "ceiling_unresolved"}, "declared computed arm")
    places = list(map(Q, result["centres_m"]))
    require(bool(places) and len(places) <= limit and all(-right <= x <= right for x in places), "centre domain")
    if centre >= 0:
        require(status == "certified" and places == [0] and result["one_fewer_frontier_m"] is None,
                "single-centre boundary witness")
    else:
        require(places[0] == centre and all(x <= end for x in places), "furthest left starting centre")
        for x, y in pairwise(places):
            f, r = check(x), check(-y)
            require(x < y <= f and -x <= r and (y == end or y == f or -x == r),
                    "exact admissibility and farthest-centre saturation")
            stats["new_transitions"] += 1
        if status == "certified":
            require(len(places) >= 2 and places[-2] < end == places[-1] and
                    Q(result["one_fewer_frontier_m"]) == places[-2], "one fewer strip cannot attain boundary")
    if status == "ceiling_unresolved":
        require(len(places) == limit and places[-1] < end, "honest finite ceiling")
        return
    require(result["minimum_strips"] == len(places) >= plane["minimum_strips"] == result["plane_strips"] and
            result["flat_strips"] == plane["flat_reference_strips"], "same lineage and exact strip counts")
    if slope == 0 or q == 0:
        require(result["minimum_strips"] == result["plane_strips"], "plane parity at zero slope or gap-only target")
    prior = list(map(Q, plane["centres_m"]))
    witness = result["plane_placement_violation"]
    for index, (x, y) in enumerate(pairwise(prior)):
        f, r = check(x), check(-y)
        flags = (y > f, -x > r)
        stats["old_transitions_examined"] += 1
        if any(flags):
            require(witness is not None, "record the exact first planar failure")
            check_profile(witness, index, x, y, flags, q, cap, k, slope, f if flags[0] else r)
            stats["projected_planar_counterexamples"] += 1
            break
    else:
        require(witness is None, "no counterexample to passing plane placement")


def audit(plan, pin, stored, source):
    layouts, sensors, count, prior = source
    require(stored["study"] == plan["study"] and stored["freeze_sha256"] == pin and
            stored["source_mission_variants"] == count and stored["source_layouts"] == len(layouts), "study lineage")
    rows = {(r["world_id"], r["family"], r["sensor"]): r["conditions"] for r in stored["rows"]}
    require(len(stored["rows"]) == len(rows) == len(prior) and set(rows) == set(prior), "all distinct layout/sensor roles")
    stats = Counter()
    axes = list(product(plan["terrain_slope_abs"], plan["targets"]))
    tags = {f"{a}:{b}" for a, b in axes}
    totals = {tag: Counter() for tag in tags}
    statuses = {tag: Counter() for tag in tags}
    roll = Q(plan["roll_tangent_abs"])
    compare = cache(pair_limit)
    for key, results in rows.items():
        width, height, native = layouts[key[:2]]
        tangent = sensors[key[2]]
        k = (tangent - roll) / (1 + tangent * roll)
        cap = k * height
        require(set(results) == tags, "all terrain and overlap roles")
        for token, name in axes:
            target = f"{token}:{name}"
            stats["conditions"] += 1
            q = Q(0) if name == "gap_free" else native
            slope = Q(token)
            plane = prior[key]["conditions"][f"{token}:{plan['roll_tangent_abs']}:{name}"]
            saved = results[target]
            statuses[target][saved["status"]] += 1
            if roll >= tangent or roll*tangent >= 1:
                reason = "roll_outside_optical_domain"
            elif slope*(tangent+roll)/(1-tangent*roll) >= 1:
                reason = "ray_parallel_or_behind"
            elif slope*width/2 >= height:
                reason = "terrain_reaches_camera_datum"
            else:
                reason = None
            if reason:
                require(saved == {"status": reason} and plane["status"] == reason, "same strict domain")
                continue
            verify_layout(saved, plane, q, k, cap, slope, width/2, plan["maximum_strips"],
                          lambda x: compare(x, q, cap, k*slope), stats)
            if saved["status"] == "certified":
                totals[target]["lipschitz_strips"] += saved["minimum_strips"]
                totals[target]["plane_strips_on_same_pairs"] += saved["plane_strips"]
                totals[target]["flat_strips_on_same_pairs"] += saved["flat_strips"]
                delta = saved["minimum_strips"] - saved["plane_strips"]
                totals[target]["increased_pairs_from_plane"] += delta > 0
                totals[target]["refuted_plane_placements"] += saved["plane_placement_violation"] is not None
                totals[target]["largest_increase_from_plane"] = max(totals[target]["largest_increase_from_plane"], delta)
    require(set(stored["summaries"]) == tags, "complete summary")
    for tag in tags:
        require(stored["summaries"][tag] == (dict(totals[tag]) | {"statuses": dict(statuses[tag])}), "summary parity")
    return {"status": "PASS", "counts": stats, "independent_pair_limits": compare.cache_info().misses}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    pin = args.freeze_sha256
    verify_freeze(plan, pin)
    require(sha(OUT) == args.study_sha256 and MARKER.read_bytes() == serialized(marker(pin)), "study and capture marker")
    print(serialized(audit(plan, pin, read(OUT), bind(plan)) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
