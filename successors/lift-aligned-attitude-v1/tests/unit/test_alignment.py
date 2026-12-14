"""T2 exact composition/covariance controls and independent frame calculations."""
from copy import deepcopy
from fractions import Fraction as F
import json
import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(HERE))
import alignment as a
import independent as r
import audit
import study

def segment(): return {'bank_from_rad': 0., 'bank_to_rad': .4, 'duration_s': 2., 'label': 'T2-ramp'}
def cross(x, y): return [x[1]*y[2]-x[2]*y[1], x[2]*y[0]-x[0]*y[2], x[0]*y[1]-x[1]*y[0]]
def rational_trig(t): return 2*t/(1+t*t), (1-t*t)/(1+t*t)
def fixture():
    s = segment(); principal = [.06, .21, .24]
    first = a.moment(s, 0., 16., 9.80665, principal, 1); last = a.moment(s, 1., 16., 9.80665, principal, 1); middle = a.moment(s, .5, 16., 9.80665, principal, 1)
    old = {'phase_index': 0, 'label': s['label'], 'duration_s': s['duration_s'], 'initial_omega_rad_s': first['omega_rad_s'], 'final_omega_rad_s': last['omega_rad_s'], 'sampled_max_moment_witness_Nm': middle['moment_Nm'], 'sampled_max_moment_witness_u_exact': '1/2', 'held_bank_roll_moment_Nm': None, 'work': {'fixture_only': True}}
    source = {'case_id': 'T2-composition', 'input': {'parameters': {'mass_kg': '3', 'gravity_m_s2': '9.80665'}}, 'result': {'airspeed_m_s': 16.}}
    return s, old, source, principal

class AlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.protocol = json.loads((HERE / 'protocol.json').read_text())
    def test_zero_bank_lift(self):
        v = a.forces(0., .7, 3., 9.80665, 16.)
        self.assertEqual(v['old_lift_N'], v['aligned_lift_N']); self.assertEqual(v['old_force_discrepancy_norm_N'], 0.)
    def test_positive_bank_old_force_opposes_turn(self):
        v = a.forces(.4, 0., 3., 9.80665, 16.)
        self.assertLess(v['old_lift_N'][1], 0.); self.assertGreater(v['required_lift_N'][1], 0.)
    def test_negative_bank_force_direction(self):
        v = a.forces(-.4, 0., 3., 9.80665, 16.)
        self.assertGreater(v['old_lift_N'][1], 0.); self.assertLess(v['aligned_lift_N'][1], 0.)
    def test_corrected_force_closes_newton(self):
        for beta in [-.7, .0, .8]:
            for heading in [-1.1, .0, .7]:
                v = a.forces(beta, heading, 3., 9.80665, 16.); self.assertLess(v['newton_residual_norm_N'], 1e-10)
    def test_old_error_identity(self):
        v = a.forces(.4, .7, 3., 9.80665, 16.)
        self.assertAlmostEqual(v['old_force_discrepancy_norm_N'], 2*3*9.80665*abs(math.tan(.4)), places=12)
    def test_full_rotation_force_route(self):
        for beta in [-.4, .4]:
            for heading in [-1.1, .7]:
                lift, required = r.force(beta, heading, 3., 9.80665, 16., -1)
                for x, y in zip(lift, required): self.assertAlmostEqual(x, y, places=12)
    def test_exact_rational_lift_composition(self):
        for t in [F(-1,4), F(1,7), F(2,5)]:
            sb, cb = rational_trig(t)
            for h in [F(-1,3), F(0), F(1,2)]:
                sh, ch = rational_trig(h); mg = F(7,3); L = mg/cb
                self.assertEqual([-L*sh*sb,L*ch*sb,L*cb],[-mg*sh*sb/cb,mg*ch*sb/cb,mg])
    def test_exact_old_horizontal_error(self):
        sb, cb = rational_trig(F(1,4)); sh, ch = rational_trig(F(1,3)); mg = F(7,3)
        error = [2*mg*sh*sb/cb,-2*mg*ch*sb/cb]
        self.assertEqual(sum(x*x for x in error), (2*mg*sb/cb)**2)
    def test_C_preserves_cross_product_exactly(self):
        x = [F(2,3),F(-5,7),F(11,13)]; y = [F(3,5),F(7,9),F(-2,3)]
        self.assertEqual(cross(a.mapped(x),a.mapped(y)),a.mapped(cross(x,y)))
    def test_C_preserves_norm_exactly(self):
        v = [F(2,3),F(-5,7),F(11,13)]; self.assertEqual(sum(x*x for x in v),sum(x*x for x in a.mapped(v)))
    def test_C_commutes_with_diagonal_inertia(self):
        I = [F(2),F(3),F(4)]; v = [F(2,3),F(-5,7),F(11,13)]
        self.assertEqual(a.mapped([i*x for i,x in zip(I,v)]),[i*x for i,x in zip(I,a.mapped(v))])
    def test_C_preserves_moment_power_exactly(self):
        M = [F(2,3),F(-5,7),F(11,13)]; w = [F(3,5),F(7,9),F(-2,3)]
        self.assertEqual(sum(m*x for m,x in zip(M,w)),sum(m*x for m,x in zip(a.mapped(M),a.mapped(w))))
    def test_corrected_moment_component_signs(self):
        for u in [0., .125, .5, .875, 1.]:
            old = a.moment(segment(), u, 16., 9.80665, [.06,.21,.24], 1); new = a.moment(segment(), u, 16., 9.80665, [.06,.21,.24], -1)
            self.assertEqual(new['moment_Nm'], a.mapped(old['moment_Nm']))
    def test_independent_inertial_moment_route(self):
        for heading in [0.,.7,-1.1]:
            p = a.moment(segment(), .37, 16., 9.80665, [.06,.21,.24], -1); q = r.moment(segment(), .37, 16., 9.80665, [.06,.21,.24], heading)
            for x,y in zip(p['moment_Nm'],q['moment_Nm']): self.assertAlmostEqual(x,y,places=12)
    def test_kinetic_energy_and_power_invariant(self):
        old = a.moment(segment(), .37, 16., 9.80665, [.06,.21,.24], 1); new = a.moment(segment(), .37, 16., 9.80665, [.06,.21,.24], -1)
        self.assertEqual(old['kinetic_energy_J'],new['kinetic_energy_J']); self.assertEqual(old['power_W'],new['power_W'])
    def test_phase_packet_inheritance(self):
        s, old, source, I = fixture(); new = a.phase(s,old,3.,9.80665,16.,I,self.protocol)
        self.assertEqual(new['inherited_scalar_packet_sha256'],a.digest(a.phase_scalar_packet(old))); self.assertFalse(new['scalar_work_reintegrated'])
    def test_phase_independent_audit(self):
        s, old, source, I = fixture(); new = a.phase(s,old,3.,9.80665,16.,I,self.protocol); ck = audit.Checks()
        audit.phase(new,old,s,source,I,self.protocol,ck,True); self.assertEqual(ck.errors,[])
    def test_changed_scalar_packet_changes_digest(self):
        _, old, _, _ = fixture(); changed = deepcopy(old); changed['work']['fixture_only'] = False
        self.assertNotEqual(a.digest(a.phase_scalar_packet(old)),a.digest(a.phase_scalar_packet(changed)))
    def test_changed_vector_does_not_change_scalar_packet(self):
        _, old, _, _ = fixture(); changed = deepcopy(old); changed['initial_omega_rad_s'] = [1.,2.,3.]
        self.assertEqual(a.digest(a.phase_scalar_packet(old)),a.digest(a.phase_scalar_packet(changed)))
    def test_negative_time_refused(self):
        with self.assertRaises(ValueError): a.bank_state(segment(),-.1)
    def test_zero_duration_refused(self):
        s = segment(); s['duration_s'] = 0.
        with self.assertRaises(ValueError): a.bank_state(s,.5)
    def test_invalid_attitude_sign_refused(self):
        with self.assertRaises(ValueError): a.moment(segment(),.5,16.,9.80665,[.06,.21,.24],0)
    def test_duplicate_json_refused(self):
        with self.assertRaises(ValueError): study.load('{"a":1,"a":2}')
    def test_overflow_json_refused(self):
        with self.assertRaises(ValueError): study.load('{"a":1e999}')

if __name__ == '__main__': unittest.main()
