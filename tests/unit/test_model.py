"""T2: invented cards only. Independent identities and rejection boundaries."""
import copy
from decimal import Decimal
import math
import unittest

from sensing_aircraft import evaluate, optimize
from sensing_aircraft.cards import catalog, mission


class SizingTests(unittest.TestCase):
    def setUp(self):
        self.c = catalog()
        self.m = mission(0, "square", 0, 3600)
        self.d = dict(self.c["fixed_geometry"], version="1", sensor_id=self.c["sensors"][0]["sensor_id"])

    def test_mass_closure(self):
        r = evaluate(self.m, self.c, self.d)
        total = sum(Decimal(str(v)) for v in r["mass"]["parts"].values())
        self.assertLess(abs(total - Decimal(str(r["mass"]["total"]))) / total, Decimal(".001"))
        self.assertEqual(len(r["mass"]["parts"]), 8)

    def test_independent_constant_power_energy(self):
        # Disable only the ripple: independently integrate constant leg powers.
        self.c["parameters"]["power_ripple"]["value"] = 0
        r = evaluate(self.m, self.c, self.d, trace=True)
        weight = r["mass"]["total"] * 9.80665
        cl = weight / (.5 * 1.225 * 18 ** 2 * .85)
        cd = .028 + cl ** 2 / (math.pi * .78 * 7)
        prop = .5 * 1.225 * 18 ** 3 * .85 * cd / .65
        expected = weight * 100 / .65 / 3600 + .5
        for leg in r["route"]["legs"]:
            expected += (prop * (1.15 if leg["kind"] in {"turn", "loiter"} else 1) + 29) * leg["duration_s"] / 3600
        self.assertAlmostEqual(expected, r["energy_Wh"], places=9)
        integrated = sum(Decimal(str(s["power_W"])) * Decimal(str(s["dt_s"])) / 3600 for s in r["power_series"])
        self.assertLess(abs(float(integrated) + r["overhead_Wh"] - expected), expected * .001)

    def test_w_wh_mismatch_rejected(self):
        self.c["sensors"][0]["parameters"]["power"]["unit"] = "Wh"
        with self.assertRaisesRegex(ValueError, "unit/provenance"): evaluate(self.m, self.c, self.d)

    def test_frame_mismatch_rejected(self):
        self.m["frame"] = "NED"
        with self.assertRaises(ValueError): evaluate(self.m, self.c, self.d)

    def test_sensor_frame_rejected(self):
        self.c["sensors"][0]["frame"] = "world_up"
        with self.assertRaises(ValueError): evaluate(self.m, self.c, self.d)

    def test_missing_provenance_rejected(self):
        del self.c["parameters"]["cd0"]["source"]
        with self.assertRaises(ValueError): evaluate(self.m, self.c, self.d)

    def test_unknown_model_domain_is_indeterminate(self):
        r = evaluate(self.m, self.c, self.d, factors={"wind_override": 20})
        self.assertEqual(r["status"], "indeterminate")
        self.assertEqual(r["reasons"], ["wind_outside_model_domain"])

    def test_reserve_is_separate_from_soc_window(self):
        r = evaluate(self.m, self.c, self.d)
        self.assertAlmostEqual(r["usable_energy_Wh"], 2.2 * 185 * .8)
        self.assertAlmostEqual(r["reserve_Wh"], r["usable_energy_Wh"] * .15)
        self.assertAlmostEqual(r["available_energy_Wh"] + r["reserve_Wh"], r["usable_energy_Wh"])
        depleted = evaluate(self.m, self.c, self.d, factors={"capacity_factor": .01})
        self.assertIn("energy_reserve", depleted["reasons"])

    def test_dropout_is_not_accepted_coverage(self):
        r = evaluate(self.m, self.c, self.d, factors={"dropout": .2})
        self.assertEqual(r["status"], "infeasible")
        self.assertEqual(r["quality"]["accepted_coverage"], .8)

    def test_unknown_quality_is_indeterminate(self):
        r = evaluate(self.m, self.c, self.d, factors={"quality_unknown": True})
        self.assertEqual(r["status"], "indeterminate")

    def test_gating_preserves_geometry_and_coverage(self):
        a = evaluate(self.m, self.c, self.d)
        b = evaluate(self.m, self.c, self.d, duty="gated")
        self.assertEqual(a["route"], b["route"])
        self.assertEqual(a["quality"], b["quality"])
        # Warmup energy is charged on every reactivation, not hidden.
        self.assertGreater(b["overhead_Wh"], a["overhead_Wh"])

    def test_refinement_and_exact_integral(self):
        errors = [evaluate(self.m, self.c, self.d, step_s=x)["numerical_error_Wh"] for x in (60, 30, 15)]
        self.assertGreater(errors[0], errors[1])
        self.assertGreater(errors[1], errors[2])

    def test_finite_search_is_global_on_its_grid(self):
        r = optimize(self.m, self.c)
        self.assertEqual(r["solver"]["iterations"], 48)
        feasible = [x for x in r["rows"] if x["status"] == "feasible"]
        self.assertTrue(feasible)
        self.assertEqual(r["selected"]["joint"]["mass"]["total"], min(x["mass"]["total"] for x in feasible))
        self.assertTrue(r["frontier_indices"])

    def test_all_rejected_candidates_are_retained(self):
        self.m["parameters"]["duration"]["value"] = 1
        r = optimize(self.m, self.c)
        self.assertEqual(len(r["rows"]), 48)
        self.assertTrue(all(x is None for x in r["selected"].values()))

    def test_nonfinite_and_invalid_designs_rejected(self):
        for value in (float("nan"), -1, True, 0):
            d = dict(self.d, battery_mass_kg=value)
            with self.assertRaises(ValueError): evaluate(self.m, self.c, d)

    def test_duplicate_sensor_rejected(self):
        self.c["sensors"].append(copy.deepcopy(self.c["sensors"][0]))
        with self.assertRaises(ValueError): evaluate(self.m, self.c, self.d)

    def test_geometry_area_mismatch_rejected(self):
        self.m["parameters"]["area"]["value"] *= 2
        with self.assertRaises(ValueError): evaluate(self.m, self.c, self.d)

    def test_route_continuity_and_full_cross_track_coverage(self):
        r = evaluate(self.m, self.c, self.d)
        legs = r["route"]["legs"]
        for a, b in zip(legs, legs[1:]):
            self.assertEqual(a["end_ENU_m"], b["start_ENU_m"])
        self.assertEqual(legs[0]["start_ENU_m"], legs[-1]["end_ENU_m"])
        tracks = [l for l in legs if l["kind"] == "mapping"]
        half = r["route"]["swath_m"] / 2
        self.assertAlmostEqual(tracks[0]["start_ENU_m"][1] - half, 0)
        self.assertGreaterEqual(tracks[-1]["start_ENU_m"][1] + half, self.m["parameters"]["width"]["value"])

    def test_invalid_factors_rejected(self):
        for f in ({"dropout": 2}, {"capacity_factor": -1}, {"unknown": 1}, {"quality_unknown": 1}):
            with self.assertRaises(ValueError): evaluate(self.m, self.c, self.d, factors=f)


if __name__ == "__main__": unittest.main()
