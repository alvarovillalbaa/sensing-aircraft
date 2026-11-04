"""Independent arithmetic, accounting, denominator and split audit."""
from collections import Counter
from decimal import Decimal
import json
import math
from sensing_aircraft import evaluate
from sensing_aircraft.cards import mission
from study import ROOT, check_freeze, load_study, scenarios, write


def verify():
    check_freeze("main")
    pilot, s = load_study("pilot"), load_study("main")
    p = json.loads((ROOT / "experiments/main-protocol.json").read_text())
    pp = json.loads((ROOT / "experiments/pilot-protocol.json").read_text())
    assert not set(p["world_ids"]) & set(pp["world_ids"])
    assert not set(p["winds_m_s"]) & set(pp["winds_m_s"])
    cases = list(scenarios(p))
    assert {x["family"] for x in cases} == {"square", "corridor", "patchwork"}
    assert len({x["mission_id"] for x in cases}) == len(cases)
    assert len(s["candidate_rows"]) == len(cases) * 48
    assert len(s["outcomes"]) == len(cases) * 32
    assert len(s["selections"]) == len(cases) * 3
    c = json.loads((ROOT / "component_cards/catalog.json").read_text())
    maximum = 0
    for r in s["candidate_rows"] + [x for x in s["outcomes"] if "mass" in x]:
        mass = sum(Decimal(str(x)) for x in r["mass"]["parts"].values())
        residual = abs(mass - Decimal(str(r["mass"]["total"]))) / mass
        maximum = max(maximum, float(residual)); assert residual <= Decimal(".001")
        if "energy_Wh" not in r: continue
        assert abs(r["available_energy_Wh"] + r["reserve_Wh"] - r["usable_energy_Wh"]) < 1e-9
        if r["status"] == "feasible":
            assert r["energy_Wh"] <= r["available_energy_Wh"]
            assert r["quality"]["accepted_coverage"] >= .99
            assert not r["reasons"]
    intervals, maximum_energy_error = 0, 0
    # Full independently accumulated W*s ledger for every nominal candidate.
    for m in cases:
        selected = [r for r in s["candidate_rows"] if r["mission_id"] == m["mission_id"]]
        assert len(selected) == 48
        for r in selected:
            e = evaluate(m, c, r["design"], trace=True)
            if "power_series" not in e: continue
            energy = sum(Decimal(str(t["power_W"])) * Decimal(str(t["dt_s"])) / 3600 for t in e["power_series"])
            energy += Decimal(str(e["overhead_Wh"]))
            residual = abs(energy - Decimal(str(r["energy_Wh"]))) / energy
            maximum_energy_error = max(maximum_energy_error, float(residual))
            assert residual <= Decimal(".001")
            time = 0
            for t in e["power_series"]:
                assert abs(t["t_s"] - time) < 1e-8 and t["dt_s"] > 0
                assert abs(t["power_W"] - t["propulsion_W"] - t["auxiliary_W"]) < 1e-8
                time += t["dt_s"]
            assert abs(time - e["duration_s"]) < 1e-8
            intervals += len(e["power_series"])
        feasible = [r for r in selected if r["status"] == "feasible"]
        j = next(r for r in s["selections"] if r["mission_id"] == m["mission_id"] and r["arm"] == "joint")
        assert (j["selected"] is None) == (not feasible)
        if feasible:
            winner = next(r for r in feasible if r["design"] == j["selected"])
            assert winner["mass"]["total"] == min(r["mass"]["total"] for r in feasible)
    for r in s["refinement"]:
        assert r["relative_change"] <= .02 and r["resolved"]
        assert len(set(r["statuses"])) == 1
    # All scheduled stress cases exist, including unattempted due to no design.
    assert len({(r["mission_id"], r["case"], r["arm"]) for r in s["outcomes"]}) == len(s["outcomes"])
    for r in s["outcomes"]:
        if r["case"] == "fault:headwind_outside_domain" and r["status"] != "unattempted":
            assert r["status"] == "indeterminate"
        if r["case"] == "fault:sensor_dropout" and r["status"] != "unattempted":
            assert r["status"] == "infeasible"
    receipt = {"candidate_evaluations": len(s["candidate_rows"]), "scheduled_outcomes": len(s["outcomes"]),
               "synthetic_worlds": len(p["world_ids"]), "families": 3, "independent_decimal_intervals": intervals,
               "maximum_normalized_mass_residual": maximum, "maximum_normalized_energy_residual": maximum_energy_error,
               "refinement_all_resolved": True, "disjoint_layouts_and_weather": True,
               "full_candidate_and_failure_denominators": True, "physical_validation": False}
    print(json.dumps(receipt)); return receipt


if __name__ == "__main__": verify()
