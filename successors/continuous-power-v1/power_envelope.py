"""Exact continuous power screen for AE-01's declared half-sine route loads."""

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

from sensing_aircraft import model as legacy

VERSION = "1.0.0"
PROTOCOL_SHA256 = "6b7d847937f1eaef7c1658b72f0eeece2888018653a42837b0da9a85d6e83c90"
HERE = Path(__file__).resolve().parent
KINDS = {"transit", "mapping", "turn", "transfer", "loiter"}


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def source_binding():
    protocol_bytes = (HERE / "protocol.json").read_bytes()
    if hashlib.sha256(protocol_bytes).hexdigest() != PROTOCOL_SHA256:
        raise ValueError("Unsupported correction protocol bytes")
    protocol = json.loads(protocol_bytes)
    sources = {}
    for name, expected in protocol["legacy_sources"].items():
        actual = hashlib.sha256((Path(legacy.__file__).parent / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError("Unsupported legacy source: " + name)
        sources["legacy/" + name] = actual
    sources["successor/power_envelope.py"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    sources["successor/protocol.json"] = PROTOCOL_SHA256
    return sources


def screen(mission, catalog, design, *, duty="continuous", factors=None, step_s=30):
    """Screen one design; a proven route-power violation overrides legacy status.

    Mass and energy remain the unchanged legacy calculation. This function
    neither selects a new design nor defines instantaneous lumped climb/warmup.
    """
    if isinstance(step_s, bool):
        raise ValueError("step_s must be a finite numeric duration")
    if not all(isinstance(value, dict) for value in (mission, catalog, design)):
        raise ValueError("mission, catalog and design must be objects")
    inputs = deepcopy({"mission": mission, "catalog": catalog, "design": design,
                       "duty": duty, "factors": {} if factors is None else factors,
                       "step_s": step_s})
    if not isinstance(inputs["factors"], dict):
        raise ValueError("factors must be an object")
    try:
        input_hash = digest(inputs)
        sources = source_binding()
        old = deepcopy(legacy.evaluate(mission, catalog, design, duty=duty,
                                       factors=inputs["factors"], step_s=step_s))
        m, c, sensor = legacy.validate_inputs(mission, catalog, design)
    except (KeyError, TypeError, AttributeError, ZeroDivisionError, OverflowError) as error:
        raise ValueError("Malformed or numerically unsupported AE-01 input") from error
    output = {"schema": "ae01-continuous-power-result-v1", "version": VERSION,
              "evidence_class": "analytic_model_screen", "input_sha256": input_hash,
              "source_sha256": sources, "legacy_result": old,
              "screened_result": deepcopy(old),
              "scope": "Declared route half-sines plus duty-specific auxiliaries only",
              "unmodeled_instantaneous_terms": ["lumped climb energy", "lumped sensor warmup energy"],
              "energy_and_mass": "Unchanged legacy ledgers; no corrected integration or sizing claim",
              "physical_validation": False}
    if "route" not in old:
        output["power_screen"] = {"disposition": "indeterminate", "reason": "outside legacy route domain",
                                  "continuous_peak_W": None, "leg_envelopes": []}
        return output
    v, area = m["airspeed"], design["wing_area_m2"]
    q_area = .5 * c["density"] * v * v * area
    cl = old["mass"]["total"] * c["gravity"] / q_area
    cd = c["cd0"] * inputs["factors"].get("drag_factor", 1) + cl * cl / (
        math.pi * c["oswald"] * design["aspect_ratio"])
    base = q_area * cd * v / (c["propulsive_efficiency"] *
                             inputs["factors"].get("efficiency_factor", 1))
    envelopes, elapsed = [], 0.
    for index, leg in enumerate(old["route"]["legs"]):
        kind, duration = leg["kind"], leg["duration_s"]
        if kind not in KINDS or not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration < 0:
            raise ValueError("Unsupported route power shape")
        if duration == 0:
            continue
        auxiliary = c["avionics_power"] + c["compute_power"]
        auxiliary += (sensor["power"] * inputs["factors"].get("sensor_power_factor", 1)
                      if duty == "continuous" or kind == "mapping" else sensor["idle_power"])
        propulsion = base * (1.15 if kind in {"turn", "loiter"} else 1.)
        peak = propulsion * (1 + c["power_ripple"]) + auxiliary
        if not math.isfinite(peak):
            raise ValueError("Nonfinite route peak")
        envelopes.append({"leg_index": index, "kind": kind, "duration_s": duration,
                          "propulsion_base_W": propulsion, "auxiliary_W": auxiliary,
                          "ripple_fraction": c["power_ripple"], "continuous_peak_W": peak,
                          "one_peak_time_s": elapsed + (duration / 2 if c["power_ripple"] else 0)})
        elapsed += duration
    if not envelopes:
        raise ValueError("No positive-duration route power shapes")
    peak = max(leg["continuous_peak_W"] for leg in envelopes)
    exceeded = peak > c["max_power"]
    corrected = output["screened_result"]
    corrected["power_peak_W"] = peak
    if exceeded:
        corrected["status"] = "infeasible"
        if "continuous_power_limit" not in corrected["reasons"]:
            corrected["reasons"].append("continuous_power_limit")
    output["power_screen"] = {
        "disposition": "failed" if exceeded else "passed",
        "continuous_peak_W": peak, "legacy_sampled_peak_W": old["power_peak_W"],
        "maximum_power_W": c["max_power"], "margin_W": c["max_power"] - peak,
        "leg_envelopes": envelopes, "quadrature_independent": True,
        "claim": "Exact maximum of the declared mathematical shapes, not measured aircraft power",
    }
    return output
