"""Admit the two owners' pinned evidence and replay strip placement."""

import argparse
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

from center_error import allowance, layout, summary


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("lipschitz-strip-coverage-v1")
RECEIPT = OWNER / "docs/results/2026/11-27/lipschitz-strip-coverage-verification.json"
PRODUCER_DOCS = Path("docs/results/2026/11-18")
PRODUCER_RECEIPT = PRODUCER_DOCS / "tracking-tube-verification.json"
PRODUCER_ARTIFACT = PRODUCER_DOCS / "tracking-tube-cards.artifact.json"
PRODUCER_PAYLOAD = Path("successors/tracking-tube-v1/cards.json")
METHOD = ("README.md", "protocol.json", "center_error.py", "run_center_error.py",
          "audit_center_error.py", "tests/test_center_error.py")
OUT = HERE/"results"
FREEZE = HERE/"freeze.json"
TARGET = "native_overlap_of_guaranteed_width"

sys.path.insert(0, str(PARENT))
import run_lipschitz as terrain
from run_lipschitz import claim, read, require, serialized, sha
sys.path.pop(0)


def exchange(plan, root):
    receipt, artifact, payload = (root / p for p in (PRODUCER_RECEIPT, PRODUCER_ARTIFACT, PRODUCER_PAYLOAD))
    require(sha(receipt) == plan["producer_receipt_sha256"]
            and sha(artifact) == plan["producer_artifact_sha256"]
            and sha(payload) == plan["producer_payload_sha256"], "pinned AE-04 artifact, receipt and payload")
    evidence, envelope, cards = read(receipt), read(artifact), read(payload)
    require(evidence["status"] == "PASS" and evidence["files_sha256"][str(PRODUCER_PAYLOAD)] == sha(payload)
            and evidence["files_sha256"][str(PRODUCER_ARTIFACT)] == sha(artifact)
            and envelope["project_id"] == "AE-04" and envelope["producer_version"] == "1.0.0"
            and envelope["payload_schema"] == "urn:ae04:tracking-tube:cards:1.0.0"
            and envelope["payload_path"] == str(PRODUCER_PAYLOAD) and envelope["payload_sha256"] == sha(payload)
            and envelope["evidence_class"] == "synthetic_fixture"
            and cards["schema_version"] == "ae04/tracking-tube-cards/1.0.0"
            and cards["evidence_class"] == "authored_T2_sensitivity"
            and cards["units"]["position"] == "m" and cards["physical_coverage_verified"] is False,
            "same producer identity, units and authored scope")
    radii = {row["id"]: Q(row["position"]) for row in cards["cards"]}
    require(list(radii) == ["nominal", "small", "medium", "large"]
            and list(radii.values()) == sorted(set(radii.values())) and radii["nominal"] == 0,
            "ordered four position radii")
    return radii


def bind(root):
    plan = read(HERE / "protocol.json")
    require(sha(RECEIPT) == plan["terrain_receipt_sha256"], "pinned Lipschitz result receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(sha(OWNER/p)==h for p,h in receipt["files_sha256"].items()),
            "unchanged frozen geometry results")
    old = read(PARENT / "protocol.json")
    pin = receipt["files_sha256"][f"successors/{PARENT.name}/freeze.json"]
    terrain.verify_freeze(old, pin)
    require(terrain.MARKER.read_bytes() == serialized(terrain.marker(pin)), "exclusive parent capture")
    earlier = read(PARENT/"results/study.json")
    require(earlier["freeze_sha256"] == pin and old["terrain_slope_abs"] == plan["slope_tokens"],
            "unchanged slope domain")
    layouts, sensors, variants, _ = terrain.bind(old)
    cards = exchange(plan, root)
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["terrain_receipt_sha256"],
              "producer_payload_sha256": plan["producer_payload_sha256"],
              "files_sha256": {p:sha(HERE/p) for p in METHOD}}
    return plan, old, layouts, sensors, variants, earlier, cards, freeze


def marker(freeze, pin):
    require(sha(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned center-error method")
    return {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}


def recorded(first, pin):
    p = OUT/"study.json"
    require(read(OUT/"first-attempt.json") == first, "exclusive center-error capture")
    require(sha(p)==pin, "externally pinned center-error result")
    return read(p)


def solve(plan, old, layouts, sensors, variants, earlier, cards, pin):
    rows = []
    solve_lines = cache(terrain.candidate_lines)
    roll = Q(old["roll_tangent_abs"])
    for row in earlier["rows"]:
        identities = {k: row[k] for k in ("world_id", "family", "sensor")}
        width, height, overlap = layouts[row["world_id"],row["family"]]
        tangent = sensors[row["sensor"]]
        k = (tangent-roll)/(1+tangent*roll)
        radius = width/2
        span = -radius,radius
        outcomes, originals = {}, {}
        tolerance = None
        for token in plan["slope_tokens"]:
            prior = row["conditions"][f"{token}:{TARGET}"]
            if prior["status"] != "certified":
                originals[token] = None
                outcomes[token] = {name: {"status":prior["status"]} for name in cards}
                continue
            slope = Q(token)
            margin = k*(height-slope*radius)
            lines = solve_lines(overlap, k*height, k*slope, span)

            @cache
            def reach(center):
                return min(terrain.minimum(lines,center)[0], -terrain.first_at_least(lines,-center,span), radius)

            def assess(error, max_strips):
                return layout(radius,margin,error,max_strips,reach)

            originals[token] = prior["minimum_strips"]
            results = {name: assess(error,plan["maximum_strips"]) for name,error in cards.items()}
            require(results["nominal"]["minimum_strips"] == prior["minimum_strips"]
                    and results["nominal"]["centres_m"] == list(map(Q,prior["centres_m"])),
                    "exact zero-error placement and count parity")
            outcomes[token] = results
            if token == plan["primary_slope_token"]:
                tolerance = allowance(plan["allowance_grid_max_mm"], prior["minimum_strips"], assess)
        rows.append(identities | {"conditions":outcomes,"original_counts":originals,"same_count_allowance":tolerance})
    require(len(rows)==len(layouts)*len(sensors)==36,"complete layout-camera cohort")
    return {"study":plan["study"],"freeze_sha256":pin,"source_mission_variants":variants,
            "producer_position_radii_m":cards,
            "rows":rows,"summary":summary(rows,plan["slope_tokens"],cards,plan["primary_slope_token"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay"))
    cli.add_argument("--producer-root",type=Path,default=OWNER.parent/"drone-coordination")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind(args.producer_root)
    if args.action == "seal":
        require(not OUT.exists(),"uncaptured center-error study")
        claim(FREEZE,freeze)
        print(sha(FREEZE))
        return
    first = marker(freeze,args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json",first)
    else:
        recorded(first,args.study_sha256)
    result = solve(*inputs,args.freeze_sha256)
    p = OUT/"study.json"
    if args.action == "capture":
        claim(p,result)
    else:
        require(p.read_bytes() == serialized(result),"byte-identical center-error replay")
    print(sha(p))


if __name__ == "__main__":
    main()
