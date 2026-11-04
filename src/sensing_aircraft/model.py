"""Conventional-wing drag polar and geometric sensing adapter, analytic-v1.

All performance is conditional on uncalibrated component cards. Feasible means
inside the declared mathematical model; it never means a flight-ready design.
"""
import math

CAT_UNITS = dict(gravity="m/s2", density="kg/m3", structure_areal_mass="kg/m2",
                 fuselage_mass="kg", span_mass_factor="kg/m2", avionics_mass="kg",
                 propulsion_mass="kg", wiring_mass="kg", thermal_mass="kg",
                 margin_fraction="1", pack_specific_energy="Wh/kg", soc_window="1",
                 cd0="1", oswald="1", cl_max="1", stall_margin="1",
                 propulsive_efficiency="1", avionics_power="W", compute_power="W",
                 max_power="W", wind_domain="m/s", power_ripple="1", turn_radius="m",
                 max_takeoff_mass="kg")
MISSION_UNITS = dict(area="m2", length="m", width="m", altitude="m", wind="m/s",
                     duration="s", reserve_fraction="1", transit_distance="m",
                     patch_transfer="m", overlap="1", gsd_limit="m/pixel",
                     blur_limit="pixel", georegistration_limit="m", coverage_min="1", airspeed="m/s")
SENSOR_UNITS = dict(mass="kg", power="W", idle_power="W", fov="rad", pixels_cross="pixel",
                    pixels_along="pixel", exposure="s", sample_rate="Hz",
                    georegistration_error="m", warmup_energy="Wh")
FACTORS = {"capacity_factor", "drag_factor", "mass_factor", "efficiency_factor", "quality_factor",
           "sensor_power_factor", "wind_override", "dropout", "quality_unknown"}


def values(parameters, units):
    if set(parameters) != set(units):
        raise ValueError("parameter set mismatch")
    out = {}
    for name, unit in units.items():
        p = parameters[name]
        if p.get("unit") != unit or p.get("evidence") not in {"measured", "modeled_assumption", "reference"} or not p.get("source"):
            raise ValueError(f"unit/provenance mismatch: {name}")
        v = p.get("value")
        if isinstance(v, bool) or not isinstance(v, (float, int)) or not math.isfinite(v) or v < 0:
            raise ValueError(f"invalid parameter: {name}")
        out[name] = v
    return out


def validate_inputs(mission, catalog, design):
    if mission.get("frame") != "local_ENU_m" or not mission.get("crs") or mission.get("altitude_datum") != "AGL flat ground; no terrain":
        raise ValueError("coordinate frame or altitude datum mismatch")
    if mission.get("launch_recovery") != "idealized runway, same origin":
        raise ValueError("unsupported launch/recovery")
    m = values(mission["parameters"], MISSION_UNITS)
    c = values(catalog["parameters"], CAT_UNITS)
    if catalog.get("version") != "1" or design.get("version") != "1":
        raise ValueError("unsupported catalog/design version")
    if set(design) != {"version", "sensor_id", "wing_area_m2", "aspect_ratio", "battery_mass_kg"}:
        raise ValueError("design parameters mismatch")
    if len({s["sensor_id"] for s in catalog["sensors"]}) != len(catalog["sensors"]):
        raise ValueError("duplicate sensor ID")
    candidates = [s for s in catalog["sensors"] if s["sensor_id"] == design["sensor_id"]]
    if len(candidates) != 1 or candidates[0].get("frame") != "body_nadir":
        raise ValueError("unknown sensor or frame mismatch")
    s = values(candidates[0]["parameters"], SENSOR_UNITS)
    for k, v in design.items():
        if k in {"version", "sensor_id"}: continue
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            raise ValueError("invalid geometry/pack")
    if not (.3 <= design["wing_area_m2"] <= 1.5 and 5 <= design["aspect_ratio"] <= 12 and .5 <= design["battery_mass_kg"] <= 4):
        raise ValueError("geometry outside adapter domain")
    if any(m[k] <= 0 for k in ("area", "length", "width", "altitude", "duration", "airspeed", "gsd_limit")):
        raise ValueError("degenerate mission")
    if abs(m["area"] - m["width"] * m["length"]) > m["area"] * 1e-9:
        raise ValueError("area/track geometry mismatch")
    if not 0 <= m["reserve_fraction"] < 1 or not 0 <= m["overlap"] < 1 or not 0 < m["coverage_min"] <= 1:
        raise ValueError("invalid mission fractions")
    if not 0 < c["soc_window"] <= 1 or not 0 < c["propulsive_efficiency"] <= 1 or not 0 < c["oswald"] <= 1:
        raise ValueError("invalid efficiency/window")
    if any(c[k] <= 0 for k in ("gravity", "density", "pack_specific_energy", "cl_max", "max_power")):
        raise ValueError("invalid physical model")
    if not 0 < s["fov"] < math.pi or any(s[k] <= 0 for k in ("pixels_cross", "pixels_along", "sample_rate", "mass")) or s["idle_power"] > s["power"]:
        raise ValueError("invalid sensor")
    return m, c, s


def mass_ledger(design, c, s, mass_factor=1):
    area, ar = design["wing_area_m2"], design["aspect_ratio"]
    parts = {"structure": (c["fuselage_mass"] + area * c["structure_areal_mass"] + area * ar * c["span_mass_factor"]) * mass_factor,
             "payload": s["mass"], "avionics": c["avionics_mass"], "propulsion": c["propulsion_mass"],
             "energy_storage": design["battery_mass_kg"], "wiring": c["wiring_mass"], "thermal": c["thermal_mass"]}
    parts["integration_margin"] = sum(parts.values()) * c["margin_fraction"]
    return {"unit": "kg", "evidence": "modeled_assumption", "source": "analytic-v1 mass ledger",
            "parts": parts, "total": math.fsum(parts.values())}


def route(m, s, c):
    """Lawnmower tracks with banked turns, transit, transfer and minimum loiter."""
    swath = 2 * m["altitude"] * math.tan(s["fov"] / 2)
    spacing = swath * (1 - m["overlap"])
    tracks = max(1, math.ceil(max(0, m["width"] - swath) / spacing) + 1)
    v, w = m["airspeed"], m["wind"]
    legs = []
    def leg(kind, distance, direction, start, end):
        # Positive wind flows toward +x. Crab into crosswind to hold ground track.
        dx, dy = end[0] - start[0], end[1] - start[1]
        norm = math.hypot(dx, dy)
        cosine = dx / norm if norm else direction
        parallel = w * cosine
        cross_squared = w * w * (1 - cosine * cosine)
        ground = math.sqrt(max(0, v * v - cross_squared)) + parallel
        duration = distance / ground if ground > 0 else None
        legs.append({"kind": kind, "distance_m": distance, "ground_speed_m_s": ground,
                     "duration_s": duration, "start_ENU_m": start, "end_ENU_m": end})
    origin = [-m["transit_distance"], swath / 2, 0]
    leg("transit", m["transit_distance"], 1, origin, [0, swath / 2, m["altitude"]])
    for i in range(tracks):
        direction = 1 if i % 2 == 0 else -1
        y = swath / 2 + i * spacing
        a, b = (0, m["length"]) if direction == 1 else (m["length"], 0)
        leg("mapping", m["length"], direction, [a, y, m["altitude"]], [b, y, m["altitude"]])
        if i + 1 < tracks:
            # Conservative turn path includes cross-track repositioning.
            leg("turn", math.pi * c["turn_radius"] + spacing, 0,
                [b, y, m["altitude"]], [b, swath / 2 + (i + 1) * spacing, m["altitude"]])
    endpoint = legs[-1]["end_ENU_m"]
    leg("transfer", m["patch_transfer"], 0, endpoint, endpoint)
    distance_home = math.hypot(endpoint[0] - origin[0], endpoint[1] - origin[1])
    leg("transit", distance_home, -1, endpoint, origin)
    if all(l["duration_s"] is not None for l in legs):
        remaining = max(0, m["duration"] - sum(l["duration_s"] for l in legs))
        legs.insert(-1, {"kind": "loiter", "distance_m": remaining * v, "ground_speed_m_s": v,
                         "duration_s": remaining, "start_ENU_m": endpoint, "end_ENU_m": endpoint})
    return {"adapter": "parametric-conventional-wing-v1", "frame": "local_ENU_m",
            "swath_m": swath, "tracks": tracks, "legs": legs}


def evaluate(mission, catalog, design, *, duty="continuous", factors=None, step_s=30, trace=False):
    m, c, s = validate_inputs(mission, catalog, design)
    factors = factors or {}
    if set(factors) - FACTORS or duty not in {"continuous", "gated"}:
        raise ValueError("unknown intervention")
    if not isinstance(step_s, (int, float)) or not math.isfinite(step_s) or step_s < .1 or step_s > 120:
        raise ValueError("step must be between .1 and 120 s")
    for k, value in factors.items():
        if k == "quality_unknown":
            if not isinstance(value, bool): raise ValueError("quality_unknown must be boolean")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError("invalid factor")
    if factors.get("dropout", 0) > 1 or factors.get("efficiency_factor", 1) * c["propulsive_efficiency"] > 1:
        raise ValueError("invalid factor bound")
    m = dict(m, wind=factors.get("wind_override", m["wind"]))
    ledger = mass_ledger(design, c, s, factors.get("mass_factor", 1))
    mass, v = ledger["total"], m["airspeed"]
    r = {"design": design, "mission_id": mission["mission_id"], "duty": duty,
         "factors": factors, "mass": ledger, "evidence_class": "synthetic_fixture",
         "calibration": "none; mathematical feasibility only", "status": "indeterminate", "reasons": [],
         "geometry": {"wing_area_m2": design["wing_area_m2"], "aspect_ratio": design["aspect_ratio"],
                      "span_m": math.sqrt(design["wing_area_m2"] * design["aspect_ratio"]),
                      "chord_m": math.sqrt(design["wing_area_m2"] / design["aspect_ratio"]),
                      "adapter_version": "parametric-conventional-wing-v1"}}
    if m["wind"] > c["wind_domain"] or m["wind"] >= v:
        r["reasons"] = ["wind_outside_model_domain"]
        return r
    if not 12 <= v <= 25 or not 30 <= m["altitude"] <= 150:
        r["reasons"] = ["airspeed_or_altitude_outside_model_domain"]
        return r
    if factors.get("efficiency_factor", 1) <= 0:
        raise ValueError("zero efficiency")
    plan = route(m, s, c)
    r["route"] = plan
    area = design["wing_area_m2"]
    cl = mass * c["gravity"] / (.5 * c["density"] * v * v * area)
    cd = c["cd0"] * factors.get("drag_factor", 1) + cl * cl / (math.pi * c["oswald"] * design["aspect_ratio"])
    drag = .5 * c["density"] * v * v * area * cd
    efficiency = c["propulsive_efficiency"] * factors.get("efficiency_factor", 1)
    base = drag * v / efficiency
    stall = math.sqrt(2 * mass * c["gravity"] / (c["density"] * area * c["cl_max"]))
    blur = max(l["ground_speed_m_s"] for l in plan["legs"] if l["kind"] == "mapping") * s["exposure"] / (plan["swath_m"] / s["pixels_cross"])
    gsd = plan["swath_m"] / s["pixels_cross"] * factors.get("quality_factor", 1)
    sampling_gap = max(l["ground_speed_m_s"] for l in plan["legs"] if l["kind"] == "mapping") / s["sample_rate"]
    along_footprint = plan["swath_m"] * s["pixels_along"] / s["pixels_cross"]
    coverage = 1 - factors.get("dropout", 0)
    if gsd > m["gsd_limit"] or blur > m["blur_limit"] or s["georegistration_error"] > m["georegistration_limit"] or sampling_gap > along_footprint * (1 - m["overlap"]):
        coverage = 0
    total_s, energy, exact, peak = 0., 0., 0., 0.
    samples = []
    # Lumped climb and warmup are explicit and conservatively charged in full.
    overhead = mass * c["gravity"] * m["altitude"] / efficiency / 3600 + s["warmup_energy"]
    starts = sum(l["kind"] == "mapping" for l in plan["legs"])
    if duty == "gated": overhead += max(0, starts - 1) * s["warmup_energy"]
    for index, l in enumerate(plan["legs"]):
        duration = l["duration_s"]
        if duration == 0: continue
        sensor_on = duty == "continuous" or l["kind"] == "mapping"
        sensor_power = s["power"] * factors.get("sensor_power_factor", 1) if sensor_on else s["idle_power"]
        aux = c["avionics_power"] + c["compute_power"] + sensor_power
        # Banked turns/loiter use a declared 15% propulsion penalty.
        propulsion = base * (1.15 if l["kind"] in {"turn", "loiter"} else 1)
        n = max(1, math.ceil(duration / step_s))
        dt = duration / n
        exact += (propulsion * (1 + 2 * c["power_ripple"] / math.pi) + aux) * duration / 3600
        for j in range(n):
            power = propulsion * (1 + c["power_ripple"] * math.sin(math.pi * (j + .5) / n)) + aux
            energy += power * dt / 3600
            peak = max(peak, power)
            if trace: samples.append({"t_s": total_s, "dt_s": dt, "power_W": power,
                                      "propulsion_W": power - aux, "auxiliary_W": aux, "leg": index})
            total_s += dt
    energy += overhead
    exact += overhead
    usable = design["battery_mass_kg"] * c["pack_specific_energy"] * c["soc_window"] * factors.get("capacity_factor", 1)
    reserve = usable * m["reserve_fraction"]
    available = usable - reserve
    for failed, reason in [(v < stall * c["stall_margin"], "stall_margin"),
                           (mass > c["max_takeoff_mass"], "mass_limit"),
                           (peak > c["max_power"], "power_limit"),
                           (energy > available, "energy_reserve"),
                           (total_s > m["duration"] + 1e-7, "mission_deadline"),
                           (coverage < m["coverage_min"], "accepted_coverage")]:
        if failed: r["reasons"].append(reason)
    residual = abs(energy - exact)
    decision_margin = abs(available - energy)
    unresolved = residual >= max(1e-10, decision_margin) or factors.get("quality_unknown", False)
    if factors.get("quality_unknown", False): r["reasons"].append("quality_model_unknown")
    if residual >= max(1e-10, decision_margin): r["reasons"].append("numerical_decision_unresolved")
    r.update(status="indeterminate" if unresolved else "infeasible" if r["reasons"] else "feasible",
             energy_Wh=energy, analytic_energy_Wh=exact, overhead_Wh=overhead,
             usable_energy_Wh=usable, reserve_Wh=reserve, available_energy_Wh=available,
             energy_margin_Wh=available - energy, numerical_error_Wh=residual,
             duration_s=total_s, power_peak_W=peak, stall_speed_m_s=stall,
             quality={"proxy": True, "gsd_m_pixel": gsd, "blur_pixel": blur,
                      "accepted_coverage": coverage, "accepted_area_km2": m["area"] / 1e6 * coverage,
                      "georegistration_m": s["georegistration_error"]},
             energy_per_accepted_km2=energy / (m["area"] / 1e6 * coverage) if coverage else None)
    if trace: r["power_series"] = samples
    return r
