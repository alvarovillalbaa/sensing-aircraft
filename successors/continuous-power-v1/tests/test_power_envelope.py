"""Analytic T2 invariants; no physical observations or portfolio services."""
from copy import deepcopy
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from sensing_aircraft.cards import catalog, mission
from power_envelope import digest, screen, source_binding
from diagnose import counterexample


class PowerEnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.c = catalog()
        self.m = mission(0, "patchwork", 0, 3600)
        self.d = dict(self.c["fixed_geometry"], version="1", sensor_id=self.c["sensors"][0]["sensor_id"])

    def test_legacy_false_feasibility_is_overridden(self):
        result = counterexample()
        witness = result["runs"][1]
        self.assertEqual(witness["legacy_result"]["status"], "feasible")
        self.assertEqual(witness["screened_result"]["status"], "infeasible")
        self.assertIn("continuous_power_limit", witness["screened_result"]["reasons"])
        self.assertGreater(witness["power_screen"]["continuous_peak_W"], witness["power_screen"]["maximum_power_W"])

    def test_peak_is_independent_of_even_odd_and_coarse_sampling(self):
        result = counterexample()
        peaks = [run["power_screen"]["continuous_peak_W"] for run in result["runs"]]
        self.assertEqual(len(set(peaks)), 1)
        self.assertEqual({run["screened_result"]["status"] for run in result["runs"]}, {"infeasible"})
        self.assertGreater(len({run["legacy_result"]["power_peak_W"] for run in result["runs"]}), 1)

    def test_every_positive_duration_modeled_shape_is_covered(self):
        result = screen(self.m, self.c, self.d)
        envelopes = result["power_screen"]["leg_envelopes"]
        self.assertEqual({row["kind"] for row in envelopes}, {"mapping", "transit", "turn", "transfer", "loiter"})
        for row in envelopes:
            # Independent dense samples include the known analytic maximizer.
            curve = [row["propulsion_base_W"] * (1 + .08 * math.sin(math.pi * j / 1000))
                     + row["auxiliary_W"] for j in range(1001)]
            self.assertAlmostEqual(max(curve), row["continuous_peak_W"], places=10)
            self.assertTrue(all(value <= row["continuous_peak_W"] + 1e-10 for value in curve))

    def test_gated_sensor_idle_and_active_auxiliaries(self):
        result = screen(self.m, self.c, self.d, duty="gated", factors={"sensor_power_factor": 3})
        for row in result["power_screen"]["leg_envelopes"]:
            self.assertEqual(row["auxiliary_W"], 45 if row["kind"] == "mapping" else 22)
        continuous = screen(self.m, self.c, self.d, factors={"sensor_power_factor": 3})
        self.assertEqual({row["auxiliary_W"] for row in continuous["power_screen"]["leg_envelopes"]}, {45})

    def test_constant_power_and_zero_duration_legs(self):
        self.c["parameters"]["power_ripple"]["value"] = 0
        self.m["parameters"]["patch_transfer"]["value"] = 0
        result = screen(self.m, self.c, self.d)
        self.assertEqual(result["power_screen"]["continuous_peak_W"], result["legacy_result"]["power_peak_W"])
        self.assertTrue(all(row["duration_s"] > 0 for row in result["power_screen"]["leg_envelopes"]))
        for row in result["power_screen"]["leg_envelopes"]:
            self.assertEqual(row["continuous_peak_W"], row["propulsion_base_W"] + row["auxiliary_W"])

    def test_drag_mass_efficiency_factors_enter_peak(self):
        factors = {"mass_factor": 1.1, "drag_factor": 1.2, "efficiency_factor": .9}
        result = screen(self.m, self.c, self.d, factors=factors)
        mass = result["legacy_result"]["mass"]["total"]
        q = .5 * 1.225 * 18**2 * .85
        cl = mass * 9.80665 / q
        base = q * (.028 * 1.2 + cl**2 / (math.pi * .78 * 7)) * 18 / (.65 * .9)
        self.assertAlmostEqual(result["power_screen"]["continuous_peak_W"], base * 1.15 * 1.08 + 29, places=10)

    def test_equality_at_declared_limit_passes_this_screen_only(self):
        peak = screen(self.m, self.c, self.d)["power_screen"]["continuous_peak_W"]
        self.c["parameters"]["max_power"]["value"] = peak
        self.assertEqual(screen(self.m, self.c, self.d)["power_screen"]["disposition"], "passed")

    def test_other_legacy_failures_and_unknowns_are_not_cleared(self):
        result = screen(self.m, self.c, self.d, factors={"dropout": .2})
        self.assertIn("accepted_coverage", result["screened_result"]["reasons"])
        self.assertEqual(result["screened_result"]["status"], "infeasible")
        self.c["parameters"]["max_power"]["value"] = 1
        result = screen(self.m, self.c, self.d, factors={"quality_unknown": True})
        self.assertEqual(result["legacy_result"]["status"], "indeterminate")
        self.assertEqual(result["screened_result"]["status"], "infeasible")
        self.assertIn("quality_model_unknown", result["screened_result"]["reasons"])

    def test_outside_route_domain_has_no_invented_peak(self):
        result = screen(self.m, self.c, self.d, factors={"wind_override": 20})
        self.assertEqual(result["power_screen"]["disposition"], "indeterminate")
        self.assertIsNone(result["power_screen"]["continuous_peak_W"])

    def test_malformed_inputs_fail(self):
        for options in ({"step_s": True}, {"step_s": float("nan")}, {"factors": []}, {"factors": {"bad": 1}}, {"duty": "unknown"}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                screen(self.m, self.c, self.d, **options)
        with self.assertRaises(ValueError):
            screen(None, self.c, self.d)

    def test_input_provenance_and_unchanged_energy_mass_ledgers(self):
        original = deepcopy((self.m, self.c, self.d))
        result = screen(self.m, self.c, self.d)
        self.assertEqual(original, (self.m, self.c, self.d))
        self.assertEqual(result["input_sha256"], digest({"mission": self.m, "catalog": self.c, "design": self.d,
                                                       "duty": "continuous", "factors": {}, "step_s": 30}))
        for field in ("mass", "energy_Wh", "analytic_energy_Wh", "overhead_Wh", "available_energy_Wh"):
            self.assertEqual(result["legacy_result"][field], result["screened_result"][field])
        self.assertTrue(all(len(value) == 64 for value in result["source_sha256"].values()))
        self.assertFalse(result["physical_validation"])

    def test_changed_legacy_source_binding_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="ae01-power-source-") as folder:
            fake = Path(folder) / "model.py"
            fake.write_text("different source\n", encoding="utf-8")
            with patch("power_envelope.legacy.__file__", str(fake)), self.assertRaisesRegex(ValueError, "Unsupported legacy source"):
                source_binding()

    def test_changed_protocol_cannot_silently_change_source_or_shape_meaning(self):
        with tempfile.TemporaryDirectory(prefix="ae01-power-protocol-") as folder:
            (Path(folder) / "protocol.json").write_text('{"legacy_sources": {}}\n', encoding="utf-8")
            with patch("power_envelope.HERE", Path(folder)), self.assertRaisesRegex(ValueError, "Unsupported correction protocol"):
                source_binding()


if __name__ == "__main__":
    unittest.main()
