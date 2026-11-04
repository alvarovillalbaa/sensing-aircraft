"""Versioned, invented component/mission cards for software research only."""
import math
import random

SOURCE = "urn:ae01:authored:hypothetical-cards-v1"


def q(value, unit, source=SOURCE):
    return {"value": value, "unit": unit, "evidence": "modeled_assumption", "source": source}


def catalog():
    def sensor(identity, mass, power, fov, pixels, rate):
        return {"sensor_id": identity, "version": "1", "kind": identity,
                "calibration": "none; geometric/blur proxies only", "frame": "body_nadir",
                "parameters": {k: q(v, u) for k, v, u in [
                    ("mass", mass, "kg"), ("power", power, "W"), ("idle_power", 1, "W"),
                    ("fov", fov, "rad"), ("pixels_cross", pixels, "pixel"),
                    ("pixels_along", pixels * .75, "pixel"), ("exposure", .0004, "s"),
                    ("sample_rate", rate, "Hz"), ("georegistration_error", .4, "m"),
                    ("warmup_energy", .5, "Wh")]}}
    return {"version": "1", "rights": "Original synthetic fixtures; no measured or personal data",
            "parameters": {k: q(v, u) for k, v, u in [
                ("gravity", 9.80665, "m/s2"), ("density", 1.225, "kg/m3"),
                ("structure_areal_mass", 1.3, "kg/m2"), ("fuselage_mass", .65, "kg"),
                ("span_mass_factor", .07, "kg/m2"), ("avionics_mass", .25, "kg"),
                ("propulsion_mass", .4, "kg"), ("wiring_mass", .12, "kg"),
                ("thermal_mass", .08, "kg"), ("margin_fraction", .12, "1"),
                ("pack_specific_energy", 185, "Wh/kg"), ("soc_window", .8, "1"),
                ("cd0", .028, "1"), ("oswald", .78, "1"), ("cl_max", 1.3, "1"),
                ("stall_margin", 1.25, "1"), ("propulsive_efficiency", .65, "1"),
                ("avionics_power", 12, "W"), ("compute_power", 9, "W"),
                ("max_power", 1100, "W"), ("wind_domain", 10, "m/s"),
                ("power_ripple", .08, "1"), ("turn_radius", 35, "m"),
                ("max_takeoff_mass", 9, "kg")]},
            "sensors": [sensor("hypothetical-RGB", .3, 8, .9, 3000, 2),
                        sensor("hypothetical-multispectral", .75, 35, 1.3, 5000, 3)],
            "grid": {"wing_area_m2": [.55, .85, 1.15], "aspect_ratio": [7, 10],
                     "battery_mass_kg": [1, 1.6, 2.2, 2.8]},
            "fixed_geometry": {"wing_area_m2": .85, "aspect_ratio": 7, "battery_mass_kg": 2.2}}


def mission(world, family, wind, duration):
    """Hold out whole rectangles/route layouts by world ID, not individual steps."""
    rng = random.Random(world * 107 + 19)
    ratio = {"square": 1.0, "corridor": 8.0, "patchwork": 2.0}[family]
    area = 1e6 * rng.uniform(.85, 1.15)
    width = math.sqrt(area / ratio)
    length = area / width
    return {"mission_id": f"{family}-{world}-w{wind}-t{duration}", "world_id": world,
            "family": family, "frame": "local_ENU_m", "crs": "local tangent plane, synthetic origin",
            "altitude_datum": "AGL flat ground; no terrain", "launch_recovery": "idealized runway, same origin",
            "weather_id": f"steady-x-wind-{wind}", "sensor_requirement": "spatial quality proxy; no spectral claim",
            "parameters": {k: q(v, u) for k, v, u in [
                ("area", area, "m2"), ("length", length, "m"), ("width", width, "m"),
                ("altitude", 100, "m"), ("wind", wind, "m/s"),
                ("duration", duration, "s"), ("reserve_fraction", .15, "1"),
                ("transit_distance", rng.uniform(800, 1800), "m"),
                ("patch_transfer", 600 if family == "patchwork" else 0, "m"),
                ("overlap", .3, "1"), ("gsd_limit", .04, "m/pixel"),
                ("blur_limit", 1, "pixel"), ("georegistration_limit", 1, "m"),
                ("coverage_min", .99, "1"), ("airspeed", 18, "m/s")]}}


def uncertainty_cases():
    # Correlated adverse/favorable corners; no probability distribution is claimed.
    return {"nominal": {},
            "adverse": {"capacity_factor": .8, "drag_factor": 1.2, "mass_factor": 1.1,
                        "efficiency_factor": .9, "quality_factor": 1.1},
            "favorable": {"capacity_factor": 1.05, "drag_factor": .9, "mass_factor": .95,
                          "efficiency_factor": 1.05, "quality_factor": .95}}


def failure_cases():
    return {"headwind_outside_domain": {"wind_override": 20},
            "aged_battery": {"capacity_factor": .55}, "sensor_dropout": {"dropout": .2},
            "payload_power_spike": {"sensor_power_factor": 20},
            "overweight_integration": {"mass_factor": 2},
            "reserve_exhaustion": {"capacity_factor": .1},
            "missing_quality_calibration": {"quality_unknown": True}}
