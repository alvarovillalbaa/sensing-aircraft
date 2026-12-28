"""T2 authored polynomial,trigonometric and rigid-body proof controls."""

import sys
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,localcontext
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import enclosure as m
import reference as r

P=[F(0),F(1,2),F(4),F(20),F(49,5),F(1,5),F(7,10),F(4,5)]
SETTINGS={'guide_subintervals':8,'relative_width':'1e-5','absolute_width_Nm':'1e-9','maximum_leaves':256,'maximum_depth':30}


class EnvelopeControls(unittest.TestCase):
    def test_exact_square_root_brackets(self):
        for x in ('0','2','.001','100'):
            box=m.root(m.q(F(x)));self.assertLessEqual(F(box[0])**2,F(x));self.assertGreaterEqual(F(box[1])**2,F(x))

    def test_trigonometric_reference_containment(self):
        for x in ('-1.25','-.5','0','.1','.8','1.25'):
            actual=m.trig_point(D(x));expected=r.trig_point(D(x))
            for a,b in zip(actual,expected):self.assertLessEqual(a[0],b[0]);self.assertGreaterEqual(a[1],b[1])

    def test_trigonometric_interval_crossing_zero(self):
        s,c=m.trig((D('-.1'),D('.2')));self.assertLess(s[0],0);self.assertGreater(s[1],0);self.assertEqual(c[1],1)

    def test_trigonometric_domain_refusal(self):
        with self.assertRaises(ValueError):m.trig_point(D('1.3'))

    def test_bernstein_acceleration_and_jerk_contain_samples(self):
        for depth,index in [(0,0),(3,1),(3,5),(6,13)]:
            lo,hi=F(index,2**depth),F(index+1,2**depth);_,_,a,j=m.shape(lo,hi)
            for k in range(21):
                u=lo+(hi-lo)*k/20;acc=60*u-180*u*u+120*u**3;jerk=60-360*u+360*u*u
                self.assertLessEqual(F(a[0]),acc);self.assertGreaterEqual(F(a[1]),acc);self.assertLessEqual(F(j[0]),jerk);self.assertGreaterEqual(F(j[1]),jerk)

    def test_independent_cell_containment(self):
        for depth,index in [(0,0),(3,1),(3,5),(6,13)]:
            primary=m.cell(P,depth,index);independent=r.cell(P,depth,index)
            for upper,box in zip(primary['upper'],independent):self.assertGreaterEqual(upper,box[1])

    def test_full_euler_point_equivalence(self):
        for u in (F(0),F(1,5),F(1,2),F(4,5),F(1)):
            primary,_=m.evaluate(P,u,u);other=r.euler_point(P,u)
            for (box,_),ref in zip(primary,other):
                self.assertLessEqual(m.LOW.subtract(box[0],D('1e-45')),ref[0]);self.assertGreaterEqual(m.HIGH.add(box[1],D('1e-45')),ref[1])

    def test_bank_sign_and_time_reversal_absolute_invariance(self):
        u=F(2,7);original,_=m.evaluate(P,u,u)
        for parameters,time in (([-P[0],-P[1],*P[2:]],u),([P[1],P[0],*P[2:]],1-u)):
            value,_=m.evaluate(parameters,time,time)
            for (a,_),(b,_) in zip(original,value):
                aa,bb=m.magnitude(a),m.magnitude(b);self.assertLessEqual(aa[0],bb[1]);self.assertLessEqual(bb[0],aa[1])

    def test_held_bank_needs_gyroscopic_roll(self):
        p=[F(1,2),F(1,2),*P[2:]];values,_=m.evaluate(p,F(0),F(1));self.assertLess(values[0][0][1],0)
        self.assertEqual(values[1][0],m.ZERO);self.assertEqual(values[2][0],m.ZERO)

    def test_interior_peak_is_not_endpoint_maximum(self):
        p=[*P[:5],F(1),F(1),F(1)];solution=m.solve(p,SETTINGS)
        self.assertGreater(D(solution['peak_bounds'][0][0]),0)
        for u in (F(0),F(1)):self.assertEqual(m.evaluate(p,u,u)[0][0][0],m.ZERO)

    def test_refinement_partition_and_analytic_roll_peak(self):
        p=[*P[:5],F(1),F(1),F(1)];solution=m.solve(p,SETTINGS);prior=F(0)
        for depth,index in solution['leaves']:
            self.assertEqual(F(index,2**depth),prior);prior=F(index+1,2**depth)
        self.assertEqual(prior,1)
        with localcontext() as ctx:
            ctx.prec=80;expected=D('0.5')/16*10*D(3).sqrt()/3
        lo,hi=map(D,solution['peak_bounds'][0]);self.assertLessEqual(lo,expected);self.assertGreaterEqual(hi,expected)

    def test_resource_stop_preserves_unresolved_enclosure(self):
        result=m.solve(P,{**SETTINGS,'maximum_leaves':1});self.assertEqual(len(result['leaves']),1);self.assertEqual(result['width_diagnostic'],'UNRESOLVED')

    def test_invalid_coefficient_or_witness_domain(self):
        with self.assertRaises(ValueError):m.evaluate([*P[:2],F(0),*P[3:]],F(0),F(1))
        with self.assertRaises(ValueError):m.solve(P,SETTINGS,[F(2)])


if __name__=='__main__':unittest.main()
