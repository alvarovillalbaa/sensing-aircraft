"""Authored4kg/R40fixtures, distinct from all registered producer cases."""
import copy
import importlib.util
import math
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,HERE/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
C=load('connector');I=load('independent');S=load('study')


def parameters():
    return dict(mass_kg='4',gravity_m_s2='10',density_kg_m3='1.25',area_m2='1',aspect_ratio='8',
        oswald='0.8',cd0='0.03',eta='0.5',auxiliary_W='20',max_power_W='500',cl_max='1.6',
        stall_margin='1.1',max_load_factor='2',radius_m='40',speed_min_m_s='12',speed_max_m_s='25')


class Connector(unittest.TestCase):
    def test_gauss_polynomials(self):
        for power in range(16):self.assertAlmostEqual(C.gauss(lambda x:x**power,1.,4),1/(power+1),places=14)
    def test_constant_curvature_and_straight_exact(self):
        straight={'duration_s':3.,'bank_start_rad':0.,'roll_rate_rad_s':0.}
        self.assertEqual(C.advance(straight,[0.,0.,0.],16.,10.,4),[48.,0.,0.])
        bank=math.atan(16*16/(10*40));arc={'duration_s':math.pi*40/16,'bank_start_rad':bank,'roll_rate_rad_s':0.}
        x,y,h=C.advance(arc,[0.,0.,0.],16.,10.,4)
        self.assertAlmostEqual(x,0.,places=10);self.assertAlmostEqual(y,80.,places=10);self.assertAlmostEqual(h,math.pi,places=12)
    def test_triangular_and_hold_turns(self):
        for angle in [1e-10,.1,math.pi]:
            segments=C.turn_profile(angle,1,16.,10.,.6,.3,'toy')
            self.assertAlmostEqual(math.fsum(C.heading_change(s,s['duration_s'],16.,10.) for s in segments),angle,places=12)
            self.assertAlmostEqual(segments[-1]['bank_start_rad']+segments[-1]['roll_rate_rad_s']*segments[-1]['duration_s'],0.,places=14)
    def test_triangular_regime_never_invents_micro_hold(self):
        threshold=-2*10*C.log_cos(.6)/(16*.3)
        for i in range(1,80):
            angle=i/100
            if angle<threshold:
                phases=C.turn_profile(angle,1,16.,10.,.6,.3,'authored')
                self.assertEqual([x['label'] for x in phases],['authored-in','authored-out'])
    def test_narrow_and_wide_closed_paths(self):
        for spacing in [20.,80.,200.]:
            p=parameters();r=C.build(p,16.,spacing)
            self.assertEqual(r['status'],'model_supported')
            self.assertLess(r['position_closure_m'],1e-7)
            I.audit_path(r,{'parameters':p,'speed_m_s':'16','spacing_m':spacing},I.Audit())
    def test_bounded_rate_changes_duration(self):
        a=C.build(parameters(),16.,20.,.2);b=C.build(parameters(),16.,20.,.6)
        self.assertEqual(a['status'],'model_supported');self.assertEqual(b['status'],'model_supported')
        self.assertNotAlmostEqual(a['duration_s'],b['duration_s'],places=3)
    def test_constraint_failure_is_retained(self):
        p=parameters();p['max_power_W']='1';r=C.build(p,16.,20.)
        self.assertEqual(r['status'],'retained_gate_failure');self.assertIn('segments',r)
    def test_input_immutability_and_rejections(self):
        p=parameters();saved=copy.deepcopy(p);C.build(p,16.,20.);self.assertEqual(p,saved)
        for field,value in [('mass_kg',True),('eta','0'),('density_kg_m3','NaN'),('auxiliary_W','-1')]:
            bad=parameters();bad[field]=value
            with self.assertRaises(ValueError):C.build(bad,16.,20.)
        for speed,spacing,rate in [(0,20.,.3),(16.,-1.,.3),(16.,20.,0.),(16.,20.,2.)]:
            with self.assertRaises(ValueError):C.build(parameters(),speed,spacing,rate)
    def test_forged_geometry_energy_and_family_denied(self):
        p=parameters();r=C.build(p,16.,20.);case={'parameters':p,'speed_m_s':'16','spacing_m':20.}
        for field,value in [('energy_Wh',0.),('alpha_rad',0.),('target_spacing_m',21.),('physical_validation',True)]:
            bad=copy.deepcopy(r);bad[field]=value
            with self.assertRaises(ValueError):I.audit_path(bad,case,I.Audit())
        bad=copy.deepcopy(r);bad['segments'][0]['roll_rate_rad_s']=.31
        with self.assertRaises(ValueError):I.audit_path(bad,case,I.Audit())
    def test_source_negative_and_failed_attempts_not_filtered(self):
        class Mock:
            calls=0
            def build(self,*a):self.calls+=1;raise ValueError('authored failure')
        m=Mock();cases=[{'case_id':'negative','source_status':'model_infeasible'},
            {'case_id':'attempt','source_status':'model_feasible','parameters':parameters(),'speed_m_s':'16','spacing_m':20.}]
        r=S.build(m,{'cases':cases},{'files':{}},'authored')
        self.assertEqual(len(r['cases']),2);self.assertEqual(r['cases'][0]['status'],'source_not_admitted')
        self.assertEqual(r['cases'][1]['status'],'failed');self.assertEqual(m.calls,1)
    def test_strict_json(self):
        for raw in [b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":1e999}']:
            with self.assertRaises(ValueError):I.strict(raw)


if __name__=='__main__':unittest.main()
