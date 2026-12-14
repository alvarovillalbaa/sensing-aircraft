#!/usr/bin/env python3
"""Reproduce the cohort counts from the two verified AE-01 studies."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs/results/2026/12-02"
PARENTS = (
    (
        "strip-distinct-views-v1",
        "strip-distinct-views-first-verification.json",
        "98ea0f3118ba16d874557a1f50ac9eb440f037eb5932617aa65a9b7416d009bf",
    ),
    (
        "strip-distinct-refine-v1",
        "strip-distinct-refine-verification.json",
        "4b30bfe620ee325becdeb201d3f7a70ae63fc74793be995a39978ec22dc1894a",
    ),
)


def verified_study(name, receipt, pin):
    evidence = (RESULTS / receipt).read_bytes()
    if sha256(evidence).hexdigest() != pin:
        raise ValueError(f"{name}: verification receipt digest differs")
    verification = json.loads(evidence)
    study = (ROOT / "successors" / name / "results/study.json").read_bytes()
    digest = sha256(study).hexdigest()
    audit = verification["independent_audit"]
    if (
        verification["status"] != "PASS"
        or audit["status"] != "PASS"
        or not verification["exact_replay"]
        or verification["study_sha256"] != digest
        or audit["study_sha256"] != digest
    ):
        raise ValueError(f"{name}: verified study digest differs or a check failed")
    return json.loads(study)


def identity(row, ratio, losses):
    return row["world_id"], row["family"], row["sensor"], ratio, losses


def joined_result():
    original, refinement = (verified_study(*parent) for parent in PARENTS)
    refinements = {
        identity(row, row["baseline_ratio"], row["losses"]): row
        for row in refinement["refinements"]
    }
    if len(refinements) != len(refinement["refinements"]):
        raise ValueError("Duplicate refinement identities")
    rows = []
    seen = set()
    for row in original["rows"]:
        for ratio, roles in row["baseline_ratios"].items():
            for loss_key, role in roles.items():
                key = identity(row, ratio, int(loss_key))
                if key in seen:
                    raise ValueError(f"Duplicate study identity {key}")
                seen.add(key)
                status = role["status"]
                certificate = status
                minimum = None
                if status == "bounded_minimum":
                    resolved = refinements.pop(key)
                    bracket = [role["lower_count"], role["sufficient_count"]]
                    minimum = resolved["minimum_count"]
                    certificate = resolved["status"]
                    if (
                        resolved["old_count_bracket"] != bracket
                        or not bracket[0] <= minimum <= bracket[1]
                        or certificate not in {"exact_continuous", "exact_lattice_certificate"}
                    ):
                        raise ValueError(f"Invalid refinement for {key}")
                elif status == "exact_minimum":
                    minimum = role["lower_count"]
                elif status not in {"edge_span_excluded", "first_loss_span_excluded"}:
                    raise ValueError(f"Unexpected study status {status}")
                rows.append(dict(zip(
                    ("world_id", "family", "sensor", "baseline_ratio", "losses"), key,
                )) | {
                    "baseline_m": role["required_actual_baseline_m"],
                    "minimum_passes": minimum,
                    "previous_minimum_passes": role["inherited_minimum"],
                    "certificate": certificate,
                    "status": "exact_minimum" if minimum is not None else status,
                })
    if refinements:
        raise ValueError("Unmatched count refinements")

    summary = {}
    for key in original["summary"]:
        ratio, losses = key.split(":")
        cohort = [r for r in rows if r["baseline_ratio"] == ratio and r["losses"] == int(losses)]
        feasible = [r for r in cohort if r["minimum_passes"] is not None]
        summary[key] = {
            "counts": dict(Counter(r["status"] for r in cohort)),
            "minimum_passes": sum(r["minimum_passes"] for r in feasible),
            "previous_passes_on_same_cases": sum(r["previous_minimum_passes"] for r in feasible),
            "previous_count_retained": sum(
                r["minimum_passes"] == r["previous_minimum_passes"] for r in feasible
            ),
        }
    return {
        "source_verification_sha256": {receipt: pin for _, receipt, pin in PARENTS},
        "summary": summary,
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    result = joined_result()
    data = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    if args.capture:
        with args.result.open("xb") as file:
            file.write(data)
    elif args.result.read_bytes() != data:
        raise SystemExit("Joined result differs")
    print(f"{len(result['rows'])} roles, SHA-256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
