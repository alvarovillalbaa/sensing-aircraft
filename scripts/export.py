"""File-only mission/vehicle cards and FND-01 evidence envelopes."""
import argparse
import json
import statistics
from study import ROOT, encoded, sha, load_study, check_freeze

LIMITS = ["Hypothetical components, uncalibrated geometry/sensing proxies; zero measured aircraft.",
          "Mathematical feasibility and bootstrap intervals are conditional on synthetic fixtures.",
          "No physical operation, flight control, product qualification or public redistribution license."]


def build():
    f = check_freeze("main")
    p = json.loads((ROOT / "experiments/main-protocol.json").read_text())
    s = load_study("main")
    docs = {}
    def content_sha(path):
        from study import digest
        return digest(encoded(docs[path])) if path in docs else sha(path)
    def ref(name, path, scope="payload"):
        return {"artifact_id": "ae01-" + name, "locator": path, "sha256": content_sha(path), "hash_scope": scope}
    # The cards explicitly retain per-mission applicability, not a universal vehicle rating.
    cards = []
    for selected in s["selections"]:
        if selected["arm"] != "joint": continue
        mid = selected["mission_id"]
        outcomes = [r for r in s["outcomes"] if r["mission_id"] == mid and r["arm"] == "joint" and r["case"].startswith("uncertainty:")]
        cards.append({"mission_id": mid, "design": selected["selected"],
                      "nominal_status": next(r["status"] for r in outcomes if r["case"] == "uncertainty:nominal"),
                      "robust_in_declared_corners": all(r["status"] == "feasible" for r in outcomes),
                      "corner_statuses": {r["case"]: r["status"] for r in outcomes},
                      "calibration": "none", "physical_operation_authorized": False})
    docs["examples/vehicle-mission-cards.json"] = {"schema_version": "0.1.0", "evidence_class": "synthetic_fixture",
        "mission_payload": ref("missions-main", "missions/main.json.gz"),
        "catalog_payload": ref("catalog", "component_cards/catalog.json"),
        "units": {"mass": "kg", "energy": "Wh", "power": "W", "time": "s", "frame": "local_ENU_m"},
        "cards": cards, "limitations": LIMITS}
    paths = {"missions-main": "missions/main.json.gz", "catalog": "component_cards/catalog.json",
             "study": "results/main/study.json.gz", "analysis": "reports/main/analysis.json",
             "vehicle-cards": "examples/vehicle-mission-cards.json", "trajectory": "examples/trajectory.json"}
    artifacts = {}
    for name, path in paths.items():
        a = {"schema_version": "0.1.0", "artifact_id": "ae01-" + name, "project_id": "AE-01",
             "artifact_type": "SensingAircraft-" + name, "producer_version": "0.1.0",
             "payload_path": path, "payload_sha256": content_sha(path), "payload_schema": "urn:ae01:" + name.replace("main", "set") + ":v1",
             "evidence_class": "synthetic_fixture", "units": {"mass": "kg", "energy": "Wh", "power": "W", "time": "s"},
             "provenance": {"source_refs": ["docs/sources/AE-01-sensing-aircraft.md", "component_cards/catalog.json"],
                            "created_at": f["frozen_at"], "producer_revision": f["code_revision"], "parent_artifact_ids": []},
             "limitations": LIMITS}
        artifacts[name] = a; docs[f"results/contracts/{name}.artifact.json"] = a
    import gzip
    missions = json.loads(gzip.decompress((ROOT / paths["missions-main"]).read_bytes()))
    dataset = {"schema_version": "0.1.0", "dataset_id": "ae01-main-layouts-v1", "project_id": "AE-01",
               "payload": ref("missions-main", paths["missions-main"]), "source_url": "urn:ae01:authored:missions:v1",
               "source_version": "1", "accessed_on": "2026-11-04", "evidence_class": "synthetic_fixture",
               "rights": {"status": "permission_confirmed", "basis": "Authored synthetic fixtures in user-authorized private research",
                          "allowed_uses": ["private research", "offline reproduction"], "redistribution": "requires_review"},
               "sensitivity": "synthetic_only", "row_count": len(missions),
               "splits": [{"name": "heldout-synthetic", "record_ids": [m["mission_id"] for m in missions]}],
               "split_policy": {"grouping_key": "whole-layout world; all weather/duration variants nested",
                                "time_policy": "Mission-relative seconds; no temporal train/test split",
                                "deduplication_policy": "Disjoint pilot/main world IDs and weather; unique complete layout recipes",
                                "holdout_access_policy": p["splits"]}, "parent_dataset_ids": [], "limitations": LIMITS}
    docs["results/contracts/dataset.json"] = dataset
    arms = [{"arm_id": arm, "kind": "classical", "configuration_ref": "component_cards/catalog.json",
             "configuration_sha256": sha("component_cards/catalog.json"),
             "budget": {"max_model_calls": 0, "max_tool_calls": 0, "max_input_tokens": 0, "max_output_tokens": 0,
                        "max_wall_time_ms": 60000, "max_spend": {"amount": 0, "currency": "EUR"}}}
            for arm in ("fixed", "sequential", "joint")]
    experiment = {"schema_version": "0.1.0", "experiment_id": "ae01-main-v1", "project_id": "AE-01", "study_stage": "fixture",
                  "protocol_id": p["protocol_id"], "protocol_sha256": sha("experiments/main-protocol.json"),
                  "code_revision": f["code_revision"], "dependency_lock_sha256": sha("environment.json"),
                  "input_artifacts": [ref("missions-main", paths["missions-main"]), ref("catalog", paths["catalog"])],
                  "input_manifests": [ref("missions-main-manifest", "results/contracts/missions-main.artifact.json", "manifest"),
                                      ref("dataset-manifest", "results/contracts/dataset.json", "manifest")],
                  "arms": arms, "scenario_ids": [m["mission_id"] for m in missions], "seed_policy": p["splits"],
                  "repetitions_per_scenario": 1, "independent_unit": p["independent_unit"], "split_policy": p["splits"],
                  "metrics": [{"metric_id": "nominal-feasible-mass", "definition": "Installed mass on nominal feasible mission; every missing design retained in denominator",
                               "unit": "kg", "direction": "minimize", "denominator": "162 scheduled missions per arm; conditional feasible mean is separate",
                               "aggregation": "Mean only when every mission is feasible; otherwise suppressed; paired complete-case effects in analysis"}],
                  "primary_metric_id": "nominal-feasible-mass", "failure_policy": p["stopping"], "analysis_plan": p["analysis"],
                  "stopping_rule": p["stopping"], "limitations": LIMITS}
    docs["results/contracts/experiment.json"] = experiment
    for arm in ("fixed", "sequential", "joint"):
        selected = [r for r in s["outcomes"] if r["arm"] == arm and r["case"] == "uncertainty:nominal"]
        valid = [r for r in selected if r["status"] == "feasible"]
        missing = len([r for r in selected if r["status"] == "unattempted"])
        failures = len(selected) - len(valid) - missing
        result = {"schema_version": "0.1.0", "result_id": "ae01-" + arm, "project_id": "AE-01", "experiment_id": experiment["experiment_id"],
                  "arm_id": arm, "metric_id": "nominal-feasible-mass", "evidence_class": "synthetic_fixture",
                  "scheduled_count": len(selected), "attempted_count": len(selected) - missing,
                  "unattempted_count": missing, "unattempted_reasons": [{"reason": "no_nominal_feasible_design", "count": missing}] if missing else [],
                  "valid_count": len(valid), "failed_count": failures, "independent_unit_count": len({r["world_id"] for r in selected}),
                  "estimate": {"status": "reported" if len(valid) == len(selected) else "not_estimated",
                               "value": statistics.mean(r["mass"]["total"] for r in valid) if len(valid) == len(selected) else None,
                               "unit": "kg", "method": "All-scheduled nominal mean; suppressed if any design is missing/infeasible. Conditional paired effects separately reported."},
                  "failures": [{"type": "infeasible-or-indeterminate", "count": failures}] if failures else [],
                  "analysis_artifact": ref("analysis", paths["analysis"]), "limitations": LIMITS}
        docs[f"results/contracts/{arm}.result.json"] = result
    docs["results/contracts/bundle.json"] = {"dataset": dataset, "experiment": experiment,
        "result": docs["results/contracts/joint.result.json"],
        "bindings": {"protocol": {"locator": "experiments/main-protocol.json", "sha256": sha("experiments/main-protocol.json")},
                     "dependency_lock": {"locator": "environment.json", "sha256": sha("environment.json")}}}
    return docs


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--check", action="store_true"); args = p.parse_args()
    for path, value in build().items():
        dest = ROOT / path
        if args.check:
            if dest.read_bytes() != encoded(value): raise ValueError(f"export differs: {path}")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(encoded(value))
    print("FND-01 envelopes and vehicle/mission cards reproduced")
