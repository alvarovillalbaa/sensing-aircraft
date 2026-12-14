"""T2 rigid-body identities and artificial prescribed-attitude controls only."""
from fractions import Fraction as F
import json
import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(HERE))
import dynamics as d
import reference as r
import audit
import study

PROFILE = {'id': 'T2-unit', 'squared_radii_m2': ['.02', '.07', '.08']}
def ramp(a=0., b=.4, duration=2.): return {'bank_from_rad': a, 'bank_to_rad': b, 'duration_s': duration, 'label': 'T2-in'}
def source(): return {'case_id': 'T2-attitude-unit', 'input': {'parameters': {'mass_kg': '3', 'gravity_m_s2': '9.80665'}}, 'result': {'airspeed_m_s': 16., 'segments': [ramp(), dict(ramp(.4, 0.), label='T2-out')]}}

class AttitudeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = json.loads((HERE / 'protocol.json').read_text())
        cls.result = d.analyse(source(), PROFILE, cls.protocol)
    def test_inertia_exact_mass_scaling(self): self.assertEqual(d.inertia('3', PROFILE), [F('.06'), F('.21'), F('.24')])
    def test_nonpositive_inertia_refused(self):
        with self.assertRaises(ValueError): d.inertia('3', {'squared_radii_m2': ['0', '.1', '.1']})
    def test_triangle_violation_refused(self):
        with self.assertRaises(ValueError): d.inertia('3', {'squared_radii_m2': ['.01', '.01', '.1']})
    def test_negative_mass_refused(self):
        with self.assertRaises(ValueError): d.inertia('-3', PROFILE)
    def test_gyro_power_cancels_exactly(self):
        omega = [F(2, 3), F(-5, 7), F(11, 13)]; moments = [F(3), F(4), F(5)]; H = [i * w for i, w in zip(moments, omega)]
        self.assertEqual(sum(g * w for g, w in zip(d.cross(omega, H), omega)), 0)
    def test_euler_power_identity_exact(self):
        w = [F(2, 3), F(-5, 7), F(11, 13)]; a = [F(1, 5), F(2, 9), F(-3, 8)]; I = [F(3), F(4), F(5)]
        gyro = d.cross(w, [i * v for i, v in zip(I, w)]); M = [i * x + g for i, x, g in zip(I, a, gyro)]
        self.assertEqual(sum(m * v for m, v in zip(M, w)), sum(i * v * x for i, v, x in zip(I, w, a)))
    def test_zero_bank_motion_has_zero_moment(self):
        p = d.point(ramp(0., 0.), .3, 16., 9.80665, [.1, .2, .25])
        self.assertEqual(p['moment_Nm'], [0., 0., 0.]); self.assertEqual(p['kinetic_energy_J'], 0.)
    def test_hold_has_nonzero_resultant_roll_moment(self):
        p = d.point(ramp(.4, .4), .5, 16., 9.80665, [.1, .2, .25])
        self.assertEqual(p['roll_only_moment_Nm'], 0.); self.assertNotEqual(p['moment_Nm'][0], 0.)
        self.assertEqual(p['power_W'], 0.)
    def test_body_heading_components_required(self):
        p = d.point(ramp(.4, .4), .5, 16., 9.80665, [.1, .2, .25]); w = 9.80665 * math.tan(.4) / 16
        self.assertEqual(p['omega_rad_s'][0], 0.); self.assertAlmostEqual(p['omega_rad_s'][1], w * math.sin(.4)); self.assertAlmostEqual(p['omega_rad_s'][2], w * math.cos(.4))
    def test_isotropic_body_removes_gyro_moment(self):
        p = d.point(ramp(), .37, 16., 9.80665, [.2] * 3)
        for M, a in zip(p['moment_Nm'], p['omega_dot_body_rad_s2']): self.assertAlmostEqual(M, .2 * a)
    def test_matrix_route_matches_body_moment(self):
        for u in [0., .125, .5, .875, 1.]:
            p = d.point(ramp(), u, 16., 9.80665, [.1, .2, .25]); v = r.matrix_point(ramp(), u, 16., 9.80665, [.1, .2, .25])
            for a, b in zip(p['moment_Nm'], v['moment_Nm']): self.assertAlmostEqual(a, b, places=12)
    def test_matrix_route_matches_angular_acceleration(self):
        p = d.point(ramp(), .37, 16., 9.80665, [.1, .2, .25]); v = r.matrix_point(ramp(), .37, 16., 9.80665, [.1, .2, .25])
        for a, b in zip(p['omega_dot_body_rad_s2'], v['omega_dot_body_rad_s2']): self.assertAlmostEqual(a, b, places=12)
    def test_rotation_matrix_orthogonal(self):
        phi = .4; R = [[1, 0, 0], [0, math.cos(phi), -math.sin(phi)], [0, math.sin(phi), math.cos(phi)]]
        product = r.multiply(r.transpose(R), R)
        for i in range(3):
            for j in range(3): self.assertAlmostEqual(product[i][j], int(i == j))
    def test_kinetic_energy_scales_with_inertia(self):
        a = d.point(ramp(), .4, 16., 9.80665, [.1, .2, .25]); b = d.point(ramp(), .4, 16., 9.80665, [.2, .4, .5])
        self.assertEqual(b['kinetic_energy_J'], 2 * a['kinetic_energy_J'])
    def test_moment_scales_with_inertia(self):
        a = d.point(ramp(), .4, 16., 9.80665, [.1, .2, .25]); b = d.point(ramp(), .4, 16., 9.80665, [.2, .4, .5])
        self.assertEqual(b['moment_Nm'], [2 * x for x in a['moment_Nm']])
    def test_bank_rate_and_acceleration_zero_at_endpoints(self):
        for u in [0., 1.]:
            p = d.point(ramp(), u, 16., 9.80665, [.1, .2, .25]); self.assertEqual(p['bank_rate_rad_s'], 0.); self.assertEqual(p['bank_acceleration_rad_s2'], 0.)
    def test_normalized_time_refused(self):
        with self.assertRaises(ValueError): d.point(ramp(), -1., 16., 9.80665, [.1, .2, .25])
    def test_zero_duration_refused(self):
        with self.assertRaises(ValueError): d.point(ramp(duration=0.), .5, 16., 9.80665, [.1, .2, .25])
    def test_full_history_signed_work_zero(self): self.assertLess(abs(self.result['work_totals']['1024']['signed_J']), 1e-8)
    def test_positive_and_negative_work_remain_nonzero(self):
        work = self.result['work_totals']['1024']; self.assertGreater(work['positive_J'], 0.); self.assertGreater(work['negative_magnitude_J'], 0.)
        self.assertAlmostEqual(work['positive_J'], work['negative_magnitude_J'], places=8)
    def test_phase_signed_work_matches_endpoint_energy(self):
        for p in self.result['phases']: self.assertAlmostEqual(p['work']['1024']['signed_J'], p['final_kinetic_energy_J'] - p['initial_kinetic_energy_J'], places=8)
    def test_independent_energy_variation(self):
        p = self.result['phases'][0]; v = r.variation(ramp(), 16., 9.80665, [.06, .21, .24], 2048)
        self.assertAlmostEqual(p['work']['1024']['positive_J'], v['positive_J'], places=5)
    def test_full_artificial_audit(self):
        ck = audit.Checks(); audit.history(self.result, source(), PROFILE, self.protocol, ck)
        self.assertEqual(ck.errors, [])
    def test_large_bank_artificial_work_controls(self):
        s = source(); s['input']['parameters']['mass_kg'] = '9'; s['result']['airspeed_m_s'] = 12.
        s['result']['segments'] = [ramp(0., 1.1, 7.), dict(ramp(1.1, 0., 7.), label='T2-out')]
        value = d.analyse(s, PROFILE, self.protocol); ck = audit.Checks(); audit.history(value, s, PROFILE, self.protocol, ck)
        self.assertEqual(ck.errors, [])
    def test_electrical_consumption_not_inferred(self): self.assertIsNone(self.result['actuator_electrical_energy_Wh']); self.assertFalse(self.result['parent_propulsion_energy_modified'])
    def test_sampled_peaks_not_upper_bounds(self): self.assertFalse(self.result['sampled_peak_is_continuous_upper_bound']); self.assertTrue(all(p['sampled_peak_is_continuous_upper_bound'] is False for p in self.result['phases']))
    def test_duplicate_json_refused(self):
        with self.assertRaises(ValueError): study.load('{"a":1,"a":2}')
    def test_overflow_json_refused(self):
        with self.assertRaises(ValueError): study.load('{"a":1e999}')
    def test_exact_endpoint_ledger_telescopes(self):
        self.assertEqual(sum((F(p['final_kinetic_energy_J']) - F(p['initial_kinetic_energy_J']) for p in self.result['phases']), F(0)), 0)

if __name__ == '__main__': unittest.main()
