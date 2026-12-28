"""Certify projected strips and minimum counts in the reverse direction."""

from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction as Q
import gzip
from hashlib import sha256
from itertools import product
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]


def check(value, message):
    if not value:
        raise ValueError(message)


def read(file):
    return json.loads(file.read_bytes())


def tangent_check(fov, compiled):
    with localcontext() as ctx:
        ctx.prec = 60
        x = Decimal(fov) / 2
        sterm, cterm = x, Decimal(1)
        sine, cosine = sterm, cterm
        for n in range(1, 30):
            sterm *= -x * x / (2 * n * (2 * n + 1))
            cterm *= -x * x / (2 * n * (2 * n - 1))
            sine += sterm
            cosine += cterm
        exact_binary = Decimal(compiled.numerator) / Decimal(compiled.denominator)
        return abs(sine / cosine - exact_binary)


def project(x, h, s, u):
    # Use camera clearance and ray advance, rather than the solved coordinate form.
    return x + u * ((h - s * x) / (1 + s * u))


def margins(x, y, h, s, k, overlap):
    left, end = project(x, h, s, -k), project(x, h, s, k)
    begin, right = project(y, h, s, -k), project(y, h, s, k)
    common = end - begin
    return common - overlap * (end - left), common - overlap * (right - begin)


def reverse(right, height, slope, k, overlap):
    limits = []
    for s in {-slope, slope}:
        at_zero = margins(Q(0), right, height, s, k, overlap)
        at_one = margins(Q(1), right, height, s, k, overlap)
        for a, b in zip(at_zero, at_one, strict=True):
            check(b > a, "positive backward interval coefficient")
            limits.append(-a / (b - a))
    return max(limits)


def check_arm(record, width, height, tangent, slope, roll, overlap, maximum):
    half = width / 2
    if roll >= tangent or tangent * roll >= 1:
        check(record["status"] == "roll_outside_optical_domain", "positive optical aperture")
        return 0, 0
    rotated = (tangent + roll) / (1 - tangent * roll)
    if slope * rotated >= 1:
        check(record["status"] == "ray_parallel_or_behind", "downward intersection condition")
        return 0, 0
    if slope * half >= height:
        check(record["status"] == "terrain_reaches_camera_datum", "terrain intersects the camera plane")
        return 0, 0
    k = (tangent - roll) / (1 + tangent * roll)
    sl = (-slope, slope)
    # Invert the projected left boundary at both endpoint slopes.
    starts = [-half + k * (height + s * half) for s in sl]
    endings = [half - k * (height - s * half) for s in sl]
    permissible_start, minimum_end = min(starts), max(endings)
    begin = minimum_end
    count = 1
    while begin > permissible_start and count < maximum:
        earlier = reverse(begin, height, slope, k, overlap)
        check(earlier < begin, "strict backward progress")
        begin = earlier
        count += 1
    if begin > permissible_start:
        check(record["status"] == "ceiling_unresolved" and record["strip_ceiling"] == maximum,
              "no witness within the registered strip count")
        return 0, count - 1
    check(record["status"] == "certified" and record["minimum_strips"] == count, "reverse minimum")
    centres = list(map(Q, record["centres_m"]))
    check(len(centres) == count and centres == sorted(set(centres))
          and -half <= centres[0] <= centres[-1] <= half, "ordered internal centres")
    endpoints = (*sl, Q(0), slope / 3)
    for s in endpoints:
        check(project(centres[0], height, s, -k) <= -half
              and half <= project(centres[-1], height, s, k), "map edge coverage")
        for a, b in zip(centres, centres[1:]):
            check(min(margins(a, b, height, s, k, overlap)) >= 0, "adjacent projected overlap")
    if count > 1:
        check(Q(record["one_fewer_frontier_m"]) == centres[-2]
              and centres[-2] < minimum_end, "forward one-fewer witness")
    return len(endpoints) * (len(centres) + 1), count - 1


def main():
    plan = read(HERE / "protocol.json")
    output = read(HERE / "results/study.json")
    for name, pin in plan["source_files_sha256"].items():
        check(sha256((OWNER / name).read_bytes()).hexdigest() == pin, "archive content pin")
    with gzip.open(OWNER / "missions/main.json.gz", "rb") as stream:
        data = json.load(stream)
    widths = {}
    for row in data:
        key = row["world_id"], row["family"]
        values = tuple(Q(row["parameters"][k]["value"]) for k in ("width", "altitude", "overlap"))
        check(widths.setdefault(key, values) == values, "scenario repetition invariants")
    cams = {}
    max_tangent_error = Decimal(0)
    for sensor in read(OWNER / "component_cards/catalog.json")["sensors"]:
        name = sensor["sensor_id"]
        t = Q(float.fromhex(plan["half_tangent_hex"][name]))
        defect = tangent_check(sensor["parameters"]["fov"]["value"], t)
        check(defect < Decimal("2e-16"), "independent sine and cosine roll conversion")
        max_tangent_error = max(defect, max_tangent_error)
        cams[name] = t
    grid = list(product(plan["terrain_slope_abs"], plan["roll_tangent_abs"], plan["targets"]))
    summary = {":".join(a): {"counts": Counter(), "covered_pairs": 0, "total_strips_on_covered_pairs": 0,
                            "flat_strips_on_same_pairs": 0, "largest_count_increase": 0} for a in grid}
    pairs = set(product(widths, cams))
    checks = transitions = records = 0
    for row in output["rows"]:
        key, camera = (row["world_id"], row["family"]), row["sensor"]
        pairs.remove((key, camera))
        width, height, native_overlap = widths[key]
        tangent = cams[camera]
        check(tuple(Q(row[k]) for k in ("width_m", "height_m", "native_overlap", "half_tangent"))
              == (width, height, native_overlap, tangent), "matched frozen inputs")
        swath = 2 * height * tangent
        flats = {}
        for name, q in (("gap_free", Q(0)), ("native_overlap_of_guaranteed_width", native_overlap)):
            quotient = max(0, width - swath) / (swath * (1 - q))
            flats[name] = 1 + (-(-quotient.numerator // quotient.denominator))
        check(row["native_flat_strips"] == flats["native_overlap_of_guaranteed_width"], "flat analytical baseline")
        check(set(row["conditions"]) == set(summary), "all registered arms")
        for slope, roll, target in grid:
            label = ":".join((slope, roll, target))
            record = row["conditions"][label]
            q = native_overlap if target == "native_overlap_of_guaranteed_width" else Q(0)
            c, t = check_arm(record, width, height, tangent, Q(slope), Q(roll), q, plan["maximum_strips"])
            checks += c
            transitions += t
            records += 1
            check(record["flat_reference_strips"] == flats[target], "unchanged reference count")
            result = summary[label]
            if record["status"] != "certified":
                result["counts"][record["status"]] += 1
                continue
            count = record["minimum_strips"]
            diff = count - flats[target]
            result["counts"]["unchanged" if not diff else "increased"] += 1
            result["covered_pairs"] += 1
            result["total_strips_on_covered_pairs"] += count
            result["flat_strips_on_same_pairs"] += flats[target]
            result["largest_count_increase"] = max(result["largest_count_increase"], diff)
    check(not pairs and output["source_mission_variants"] == len(data) and output["source_layouts"] == len(widths),
          "complete source and role sets")
    check(output["summaries"] == summary and output["primary_arm"] == ":".join(plan["primary"]),
          "independent counts")
    print(json.dumps({"status": "PASS", "conditions_checked": records, "projection_checks": checks,
                      "reverse_greedy_transitions": transitions, "maximum_tangent_difference": str(max_tangent_error)}))


if __name__ == "__main__":
    main()
