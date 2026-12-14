"""Freeze and replay cross-track strip count for every layout and sensor."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import gzip
from hashlib import sha256
from itertools import product
import json
from math import ceil, tan
from pathlib import Path

from coverage import minimum_strips


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
RECEIPT = OWNER / "docs/results/2026/11-04/verification.json"
FROZEN = ("README.md", "geometry.md", "protocol.json", "coverage.py", "run.py", "audit.py", "tests/test_coverage.py")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def serialized(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()


def bind(plan):
    require(sha(RECEIPT) == plan["source_verification_sha256"], "accepted AE-01 source verification")
    prior = read(RECEIPT)
    require(prior["full_candidate_and_failure_denominators"] and not prior["physical_validation"],
            "accepted synthetic context")
    for name, pin in plan["source_files_sha256"].items():
        require(sha(OWNER / name) == pin, f"unchanged source {name}")
    p = read(OWNER / "experiments/main-protocol.json")
    with gzip.open(OWNER / "missions/main.json.gz") as stream:
        missions = json.load(stream)
    catalog = read(OWNER / "component_cards/catalog.json")
    require(len(missions) == len(set(m["mission_id"] for m in missions)) ==
            len(p["world_ids"]) * len(p["winds_m_s"]) * len(p["durations_s"]), "complete scenario cohort")
    layouts = {}
    for m in missions:
        tags = m["parameters"]
        key = m["world_id"], m["family"]
        require(m["frame"] == "local_ENU_m" and m["altitude_datum"] == "AGL flat ground; no terrain",
                "native flat-ground source")
        measurements = ("width", "altitude", "overlap")
        require([tags[k]["unit"] for k in measurements] == ["m", "m", "1"], "native units")
        row = tuple(Q(tags[k]["value"]) for k in measurements)
        require(layouts.setdefault(key, row) == row and row[0] > 0 and row[1] > 0 and 0 <= row[2] < 1,
                "geometric invariants across repeated mission arms")
    require({k[0] for k in layouts} == set(p["world_ids"]) and len(layouts) == prior["synthetic_worlds"],
            "complete world and family layout count")
    sensors = {}
    for item in catalog["sensors"]:
        card = item["parameters"]["fov"]
        name = item["sensor_id"]
        require(card["unit"] == "rad" and item["frame"] == "body_nadir"
                and tan(card["value"] / 2).hex() == plan["half_tangent_hex"][name], "native camera tangent")
        sensors[name] = Q(float.fromhex(plan["half_tangent_hex"][name]))
    require(set(sensors) == set(plan["half_tangent_hex"]), "all sensor cards")
    return layouts, sensors, len(missions)


def summarize(rows, label):
    classified = Counter()
    total = baseline = largest = 0
    for row in rows:
        a = row["conditions"][label]
        if a["status"] != "certified":
            classified[a["status"]] += 1
            continue
        change = a["minimum_strips"] - a["flat_reference_strips"]
        require(change >= 0, "reducing camera footprint cannot lower optimal count")
        classified["increased" if change else "unchanged"] += 1
        total += a["minimum_strips"]
        baseline += a["flat_reference_strips"]
        largest = max(largest, change)
    return {"counts": classified, "covered_pairs": classified["increased"] + classified["unchanged"],
            "total_strips_on_covered_pairs": total, "flat_strips_on_same_pairs": baseline,
            "largest_count_increase": largest}


def study(plan, pin, source):
    layouts, sensors, mission_count = source
    params = list(product(plan["terrain_slope_abs"], plan["roll_tangent_abs"], plan["targets"]))
    rows = []
    for (world, family), (width, height, native_overlap) in sorted(layouts.items()):
        for camera, tangent in sorted(sensors.items()):
            nominal_swath = 2 * float(height) * float(tangent)
            native_strips = max(1, ceil(max(0, float(width) - nominal_swath) /
                                        (nominal_swath * (1 - float(native_overlap)))) + 1)
            q_values = {"gap_free": Q(0), "native_overlap_of_guaranteed_width": native_overlap}
            flat = {target: minimum_strips(width, height, tangent, Q(0), Q(0), overlap, plan["maximum_strips"])
                    for target, overlap in q_values.items()}
            require(flat["native_overlap_of_guaranteed_width"]["minimum_strips"] == native_strips,
                    "original flat overlap track count")
            arms = {}
            for s, r, target in params:
                result = minimum_strips(width, height, tangent, Q(s), Q(r), q_values[target], plan["maximum_strips"])
                arms[":".join((s, r, target))] = {**result, "flat_reference_strips": flat[target]["minimum_strips"]}
            rows.append({"world_id": world, "family": family, "sensor": camera, "width_m": width, "height_m": height,
                         "half_tangent": tangent, "native_overlap": native_overlap,
                         "native_flat_strips": native_strips, "conditions": arms})
    summaries = {":".join(arm): summarize(rows, ":".join(arm)) for arm in params}
    return {"study": plan["study"], "freeze_sha256": pin, "source_mission_variants": mission_count,
            "source_layouts": len(layouts), "primary_arm": ":".join(plan["primary"]),
            "summaries": summaries, "rows": rows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("phase", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = read(HERE / "protocol.json")
    inputs = bind(plan)
    freeze = HERE / "freeze.json"
    baseline = {"study": plan["study"], "frozen_before_strip_counts": True,
                "files_sha256": {name: sha(HERE / name) for name in FROZEN}}
    if args.phase == "freeze":
        with freeze.open("xb") as stream:
            stream.write(serialized(baseline))
        print(sha(freeze))
        return
    pin = args.freeze_sha256
    require(sha(freeze) == pin and read(freeze) == baseline, "external pin and unchanged protocol")
    out = HERE / "results"
    if args.phase == "capture":
        out.mkdir()

    def retain(name, data):
        path, content = out / name, serialized(data)
        if args.phase == "capture":
            with path.open("xb") as stream:
                stream.write(content)
        else:
            require(path.read_bytes() == content, f"byte-identical replay {name}")

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    report = study(plan, pin, inputs)
    retain("study.json", report)
    print(json.dumps({"status": "PASS", "primary": report["summaries"][report["primary_arm"]],
                      "study_sha256": sha(out / "study.json")}))


if __name__ == "__main__":
    main()
