"""T2 artificial kinematics/geometry controls; no registered-case capture."""
from copy import deepcopy
from fractions import Fraction as F
import json
import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(HERE))
import connector as c
import audit
import study

PARAMS = {'mass_kg': 3., 'gravity_m_s2': 9.80665, 'density_kg_m3': 1.225, 'area_m2': 1., 'aspect_ratio': 8., 'oswald': .8, 'cd0': .03, 'eta': .7, 'auxiliary_W': 20., 'max_power_W': 2000., 'cl_max': 2., 'stall_margin': 1.2, 'max_load_factor': 2., 'radius_m': 50., 'speed_min_m_s': 10., 'speed_max_m_s': 25.}

class SmoothTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = json.loads((HERE / 'protocol.json').read_text())
        cls.result = c.build(PARAMS, 16., 60., .6, cls.protocol['gates'])
    def test_shape_endpoints(self):
        self.assertEqual(c.smooth(0), 0); self.assertEqual(c.smooth(1), 1)
    def test_exact_midpoint(self):
        self.assertEqual(c.smooth(F(1, 2)), F(1, 2))
    def test_complement_symmetry(self):
        for u in [F(1, 7), F(2, 5), F(5, 6)]: self.assertEqual(c.smooth(u) + c.smooth(1 - u), 1)
    def test_derivative_endpoint_identities(self):
        for u in [0, 1]:
            self.assertEqual(30 * u ** 2 * (1 - u) ** 2, 0); self.assertEqual(60 * u * (1 - u) * (1 - 2 * u), 0)
    def test_rate_extremum(self):
        u = F(1, 2); self.assertEqual(30 * u ** 2 * (1 - u) ** 2, F(15, 8))
    def test_acceleration_critical_polynomial(self):
        # Reducing (60u-180u²+120u³)² by 6u²-6u+1 gives100/3.
        u = (3 - math.sqrt(3)) / 6; value = 60 * u * (1 - u) * (1 - 2 * u)
        self.assertAlmostEqual(value * value, 100 / 3, places=12)
    def test_duration_exact_rate_bound(self):
        t = F(c.ramp_duration(.7, .3, .15)); self.assertLessEqual(15 * F(.7), 8 * F(.3) * t)
    def test_duration_exact_acceleration_bound(self):
        t = F(c.ramp_duration(.7, .3, .15)); self.assertLessEqual(F(100, 3) * F(.7) ** 2, F(.15) ** 2 * t ** 4)
    def test_zero_turn_has_no_phase(self):
        self.assertEqual(c.turn(0., 1, 16., 9.80665, .4, .3, .6, 'left'), [])
    def test_small_turn_no_microhold(self):
        s = c.turn(.001, 1, 16., 9.80665, .4, .3, .6, 'left')
        self.assertEqual(len(s), 2); self.assertLess(s[0]['bank_to_rad'], .4)
    def test_large_turn_holds_at_cap(self):
        s = c.turn(4., -1, 16., 9.80665, .4, .3, .6, 'right')
        self.assertEqual(len(s), 3); self.assertEqual(s[1]['bank_from_rad'], -.4); self.assertEqual(s[1]['bank_to_rad'], -.4)
    def test_circle_primitive(self):
        s = {'bank_from_rad': .2, 'bank_to_rad': .2, 'duration_s': 2., 'label': 'circle'}
        end = c.endpoint([s], 16., 9.80665, 4); w = 9.80665 * math.tan(.2) / 16
        self.assertAlmostEqual(end[0], 16 * math.sin(2 * w) / w); self.assertAlmostEqual(end[1], 16 * (1 - math.cos(2 * w)) / w)
    def test_straight_primitive(self):
        s = {'bank_from_rad': 0., 'bank_to_rad': 0., 'duration_s': 2., 'label': 'straight'}
        self.assertEqual(c.endpoint([s], 16., 9.80665, 4), [32., 0., 0.])
    def test_artificial_connector_closure(self):
        self.assertEqual(self.result['status'], 'model_supported'); self.assertLess(self.result['position_closure_m'], 1e-7)
    def test_independent_geometry_and_energy(self):
        ck = audit.Checks(); case = {'parameters': PARAMS, 'speed_m_s': 16., 'spacing_m': 60.}
        audit.path(self.result, case, .6, self.protocol, ck)
        self.assertEqual(ck.errors, [])
    def test_phase_bank_continuity(self):
        prior = 0.
        for s in self.result['segments']:
            self.assertEqual(s['bank_from_rad'], prior); prior = s['bank_to_rad']
        self.assertEqual(prior, 0.)
    def test_every_ramp_extremum_is_bounded(self):
        for s in self.result['segments']:
            delta = F(s['bank_to_rad']) - F(s['bank_from_rad']); t = F(s['duration_s'])
            self.assertLessEqual(15 * abs(delta), 8 * F(.3) * t)
            self.assertLessEqual(F(100, 3) * delta ** 2, F(.6) ** 2 * t ** 4)
    def test_missing_parameter_refused(self):
        p = dict(PARAMS); p.pop('eta')
        with self.assertRaises(ValueError): c.build(p, 16., 60., .6, self.protocol['gates'])
    def test_boolean_parameter_refused(self):
        p = dict(PARAMS, eta=True)
        with self.assertRaises(ValueError): c.build(p, 16., 60., .6, self.protocol['gates'])
    def test_negative_acceleration_refused(self):
        with self.assertRaises(ValueError): c.build(PARAMS, 16., 60., -.6, self.protocol['gates'])
    def test_nonfinite_speed_refused(self):
        with self.assertRaises(ValueError): c.build(PARAMS, math.inf, 60., .6, self.protocol['gates'])
    def test_speed_domain_refused(self):
        with self.assertRaises(ValueError): c.build(PARAMS, 30., 60., .6, self.protocol['gates'])
    def test_duplicate_json_refused(self):
        with self.assertRaises(ValueError): study.load('{"a":1,"a":2}')
    def test_float_overflow_refused(self):
        with self.assertRaises(ValueError): study.load('{"a":1e999}')
    def test_energy_remains_partial(self):
        self.assertFalse(self.result['actuation_energy_included']); self.assertFalse(self.result['physical_validation'])
    def test_tampered_kinematic_duration_denied(self):
        altered = deepcopy(self.result); altered['segments'][0]['duration_s'] /= 100
        ck = audit.Checks(); audit.path(altered, {'parameters': PARAMS, 'speed_m_s': 16., 'spacing_m': 60.}, .6, self.protocol, ck, False)
        self.assertIn('whole-ramp acceleration', ck.errors)

if __name__ == '__main__': unittest.main()
