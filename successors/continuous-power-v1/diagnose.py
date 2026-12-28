"""Reproduce the authored analytic counterexample without changing frozen studies."""
import argparse
import json
from pathlib import Path

from sensing_aircraft.cards import catalog, mission
from sensing_aircraft.model import route, validate_inputs
from power_envelope import screen

HERE = Path(__file__).resolve().parent


def counterexample():
    c = catalog()
    m = mission(0, "square", 0, 3600)
    d = dict(c["fixed_geometry"], version="1", sensor_id=c["sensors"][0]["sensor_id"])
    parameters, constants, sensor = validate_inputs(m, c, d)
    plan = route(parameters, sensor, constants)
    m["parameters"]["duration"]["value"] = sum(
        leg["duration_s"] for leg in plan["legs"] if leg["kind"] != "loiter")
    turn_s = next(leg["duration_s"] for leg in plan["legs"] if leg["kind"] == "turn")
    coarse = screen(m, c, d, step_s=turn_s / 2)
    peak = coarse["power_screen"]["continuous_peak_W"]
    c["parameters"]["max_power"]["value"] = (
        peak + coarse["legacy_result"]["power_peak_W"]) / 2
    runs = [screen(m, c, d, step_s=step) for step in (120, turn_s / 2, turn_s / 4, turn_s / 5)]
    witness = runs[1]
    assert witness["legacy_result"]["status"] == "feasible"
    assert witness["screened_result"]["status"] == "infeasible"
    assert all(run["power_screen"]["continuous_peak_W"] == peak for run in runs)
    return {"schema": "ae01-continuous-power-counterexample-v1",
            "classification": "T2 post-outcome analytic counterexample; zero measured aircraft",
            "request": {"mission": m, "catalog": c, "design": d},
            "witness": {"step_s": turn_s / 2,
                        "legacy_peak_W": witness["legacy_result"]["power_peak_W"],
                        "continuous_peak_W": peak,
                        "limit_W": c["parameters"]["max_power"]["value"]},
            "runs": runs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = counterexample()
    destination = HERE / "results" / "counterexample.json"
    if args.check:
        assert json.loads(destination.read_text(encoding="utf-8")) == result
    elif args.write:
        destination.parent.mkdir(exist_ok=True)
        with destination.open("x", encoding="utf-8") as output:
            json.dump(result, output, indent=2, sort_keys=True, allow_nan=False)
            output.write("\n")
    print(json.dumps({"status": "PASS", "runs": len(result["runs"]), **result["witness"]}, sort_keys=True))
