"""Finite-grid deterministic search; global only within the frozen grid."""
from itertools import product
from .model import evaluate


def candidates(catalog):
    g = catalog["grid"]
    return [{"version": "1", "wing_area_m2": a, "aspect_ratio": ar,
             "battery_mass_kg": b, "sensor_id": s["sensor_id"]}
            for a, ar, b, s in product(g["wing_area_m2"], g["aspect_ratio"], g["battery_mass_kg"], catalog["sensors"])]


def key(row):
    d = row["design"]
    return row["mass"]["total"], row["energy_Wh"], d["sensor_id"], d["wing_area_m2"], d["aspect_ratio"], d["battery_mass_kg"]


def pareto(rows):
    good = [r for r in rows if r["status"] == "feasible"]
    return [i for i, r in enumerate(rows) if r["status"] == "feasible" and not any(
        x["mass"]["total"] <= r["mass"]["total"] and x["energy_Wh"] <= r["energy_Wh"] and
        (x["mass"]["total"] < r["mass"]["total"] or x["energy_Wh"] < r["energy_Wh"]) for x in good)]


def optimize(mission, catalog):
    # Every arm receives the same cards, constraints and ceiling (48 unique calls).
    # A shared exhaustive ledger avoids spending calls twice; no arm sees future faults.
    designs = candidates(catalog)
    if len(designs) > 1000: raise ValueError("candidate budget exceeded")
    rows = [evaluate(mission, catalog, d) for d in designs]
    feasible = [r for r in rows if r["status"] == "feasible"]
    fixed = [r for r in feasible if all(r["design"][k] == v for k, v in catalog["fixed_geometry"].items())]
    reference = catalog["sensors"][0]["sensor_id"]
    stage1 = [r for r in feasible if r["design"]["sensor_id"] == reference]
    selected = min(stage1, key=key) if stage1 else None
    stage2 = [r for r in feasible if selected and all(r["design"][k] == selected["design"][k] for k in catalog["fixed_geometry"])]
    arms = {"fixed": min(fixed, key=key) if fixed else None,
            "sequential": min(stage2, key=key) if stage2 else None,
            "joint": min(feasible, key=key) if feasible else None}
    return {"rows": rows, "frontier_indices": pareto(rows), "selected": arms,
            "solver": {"status": "exhaustive_grid_complete", "iterations": len(rows),
                       "objective": "minimum installed takeoff mass, energy tie-break",
                       "budget_unique_evaluations": len(designs),
                       "global_optimum_scope": "enumerated catalog only",
                       "sequential_stage1": selected["design"] if selected else None}}
