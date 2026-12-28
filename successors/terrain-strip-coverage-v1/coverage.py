"""Minimum strip count for the declared robust cross-section."""

from fractions import Fraction as Q


def minimum_strips(width, height, tangent, slope, roll, overlap, maximum):
    if roll >= tangent or roll * tangent >= 1:
        return {"status": "roll_outside_optical_domain"}
    outside_ray = (tangent + roll) / (1 - tangent * roll)
    if slope * outside_ray >= 1:
        return {"status": "ray_parallel_or_behind"}
    right = width / 2
    if slope * right >= height:
        return {"status": "terrain_reaches_camera_datum"}
    k = (tangent - roll) / (1 + tangent * roll)
    start = height * k - right * (1 + slope * k)
    if start >= 0:
        return {"status": "certified", "centres_m": [Q(0)], "minimum_strips": 1,
                "one_fewer_frontier_m": None}

    # The two overlap conditions are affine after clearing positive denominators.
    extent = 2 * height * k * (1 - overlap)
    end = -start
    limits = []
    for s in (-slope, slope):
        z = s * k
        limits.extend(((1 - z + 2 * overlap * z, 1 + z),
                       (1 - z, 1 + (1 - 2 * overlap) * z)))
    reached = [start]
    while reached[-1] < end and len(reached) < maximum:
        previous = reached[-1]
        upper = min((extent + a * previous) / denominator for a, denominator in limits)
        if upper <= previous:
            raise ValueError("positive strip advance in admitted optical domain")
        reached.append(min(end, upper))
    if reached[-1] < end:
        return {"status": "ceiling_unresolved", "frontier_m": reached[-1], "strip_ceiling": maximum}
    return {"status": "certified", "centres_m": reached, "minimum_strips": len(reached),
            "one_fewer_frontier_m": reached[-2]}
