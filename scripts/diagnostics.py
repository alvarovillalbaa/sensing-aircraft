"""Secondary descriptive distributions, without changing frozen primary analyses."""
import argparse
from collections import defaultdict
import json
import statistics
from analyze import paired
from study import ROOT, encoded, load_study


def distribution(pairs):
    data = [v for _, v in pairs]
    return dict(paired(pairs), minimum=min(data) if data else None,
                median=statistics.median(data) if data else None, maximum=max(data) if data else None)


def build():
    rows = load_study("main")["outcomes"]
    results = {}
    for arm in ("fixed", "sequential", "joint"):
        for case in ("nominal", "adverse", "favorable"):
            selected = [r for r in rows if r["arm"] == arm and r["case"] == "uncertainty:" + case]
            metrics = defaultdict(list)
            for r in selected:
                w = r["world_id"]
                feasible = r["status"] == "feasible"
                metrics["end_to_end_completion_fraction"].append((w, int(feasible)))
                metrics["end_to_end_accepted_coverage_fraction"].append((w, r["quality"]["accepted_coverage"] if feasible else 0))
                if feasible:
                    metrics["conditional_mass_kg"].append((w, r["mass"]["total"]))
                    metrics["conditional_energy_Wh_per_accepted_km2"].append((w, r["energy_per_accepted_km2"]))
            results[arm + "/" + case] = {k: distribution(v) for k, v in metrics.items()}
    return {"analysis_class": "secondary descriptive analysis added after outcomes; no new primary or confirmatory claims",
            "denominator": "162 scheduled slots/arm/corner; completion and end-to-end coverage assign zero to no feasible design. Mass/energy conditional on feasible designs, counts shown.",
            "interval_limits": "World-cluster resampling only; corners are correlated ranges, not probability draws. Not calibrated physical accuracy.",
            "distributions": results}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--check", action="store_true"); a = p.parse_args()
    dest = ROOT / "reports/main/distributions.json"
    data = encoded(build())
    if a.check:
        if data != dest.read_bytes(): raise ValueError("distribution regeneration differs")
    else: dest.write_bytes(data)
    print("Secondary mass/energy/completion/coverage distributions reproduced")
