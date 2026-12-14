"""Authored fixtures distinct from all48 registered installed-mass designs."""
import copy
from decimal import Decimal as D,localcontext,getcontext,setcontext,ROUND_DOWN
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,HERE/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
T=load('turn');I=load('independent');S=load('study')


def fixture():
    return dict(mass_kg='4',gravity_m_s2='10',density_kg_m3='1.25',area_m2='1',aspect_ratio='8',
        oswald='0.8',cd0='0.03',eta='0.5',auxiliary_W='20',max_power_W='500',cl_max='1.6',
        stall_margin='1.1',max_load_factor='2',radius_m='40',speed_min_m_s='12',speed_max_m_s='25')


class Turn(unittest.TestCase):
    def close(self,a,b):
        with localcontext(T.CTX):self.assertLessEqual(abs(D(a)-D(b)),D('1e-55')*(1+abs(D(b))))
    def test_level45degree_force_balance(self):
        p=fixture();r=T.state(p,'20')['values']
        with localcontext(T.CTX):self.close(r['load_factor'],D(2).sqrt())
        self.close(r['tan_bank'],1)
        with localcontext(T.CTX):self.close(D(r['lift_N'])**2,3200)
    def test_stall_rises_with_sqrt_load(self):
        r=T.state(fixture(),'20')['values']
        with localcontext(T.CTX):self.close(D(r['turn_stall_speed_m_s'])**2,40*D(r['load_factor']))
    def test_induced_force_and_power_identities(self):
        r=T.state(fixture(),'20')['values']
        with localcontext(T.CTX):self.close(r['bus_power_W'],(D(r['parasite_drag_N'])+D(r['induced_drag_N']))*40+20)
        self.close(I.reference(I.data(fixture()),I.F(20))['bus_power_W'],r['bus_power_W'])
    def test_continuous_interval_and_independent_certificate(self):
        p=fixture();row={'parameters':p,'envelope':T.envelope(p),'points':[T.state(p,v) for v in ('12','18','25')]}
        self.assertEqual(I.audit_case(row,I.Audit()),'continuous_interval_certified')
    def test_stall_radius_excludes_all_speeds(self):
        p=fixture();p['radius_m']='1';row={'parameters':p,'envelope':T.envelope(p),'points':[T.state(p,v) for v in ('12','18','25')]}
        self.assertEqual(row['envelope']['reason'],'stall_radius_impossible');I.audit_case(row,I.Audit())
    def test_load_and_speed_disjoint(self):
        p=fixture();p['max_load_factor']='1.00001';row={'parameters':p,'envelope':T.envelope(p),'points':[T.state(p,v) for v in ('12','18','25')]}
        self.assertEqual(row['envelope']['reason'],'stall_load_domain_disjoint');I.audit_case(row,I.Audit())
    def test_power_negative_certificate(self):
        p=fixture();p['max_power_W']='1';row={'parameters':p,'envelope':T.envelope(p),'points':[T.state(p,v) for v in ('12','18','25')]}
        self.assertEqual(row['envelope']['reason'],'power_insufficient');I.audit_case(row,I.Audit())
    def test_both_power_roots_and_forged_interval(self):
        p=fixture();p.update(speed_min_m_s='4',speed_max_m_s='30',cl_max='10',stall_margin='1',max_power_W='80')
        row={'parameters':p,'envelope':T.envelope(p),'points':[T.state(p,v) for v in ('12','18','25')]}
        I.audit_case(row,I.Audit())
        changed=copy.deepcopy(row);changed['envelope']['supported_interval_m_s'][1]='30'
        with self.assertRaises(ValueError):I.audit_case(changed,I.Audit())
    def test_hostile_context_and_input_preservation(self):
        p=fixture();before=copy.deepcopy(p);expected=T.envelope(p);saved=getcontext().copy()
        try:
            getcontext().prec=4;getcontext().rounding=ROUND_DOWN
            for signal in getcontext().traps:getcontext().traps[signal]=True
            self.assertEqual(T.envelope(p),expected)
        finally:setcontext(saved)
        self.assertEqual(p,before)
    def test_reject_bad_fields_and_domains(self):
        for field,value in [('eta','0'),('eta','1.1'),('mass_kg','NaN'),('radius_m','-1'),('max_load_factor','1'),('cl_max',True)]:
            p=fixture();p[field]=value
            with self.assertRaises(ValueError):T.envelope(p)
        p=fixture();p['unexpected']='1'
        with self.assertRaises(ValueError):T.envelope(p)
    def test_all_point_failures_retained_and_attempted(self):
        class Mock:
            calls=[]
            def envelope(self,p):raise ValueError('authored envelope failure')
            def state(self,p,v):
                self.calls.append(v)
                if v=='18':raise ValueError('authored point failure')
                return {'speed_m_s':v,'status':'authored_mock'}
        mock=Mock();r=S.build(mock,{'cases':[{'case_id':'authored','parameters':fixture()}]},{'files':{}},'mock')
        self.assertEqual(mock.calls,['12','18','25']);self.assertEqual(len(r['cases'][0]['points']),3)
        self.assertEqual(len(r['cases'][0]['errors']),2)
    def test_strict_json_and_independent_numeric_forgery(self):
        with self.assertRaises(ValueError):I.strict(b'{"x":1,"x":2}')
        with self.assertRaises(ValueError):I.strict(b'{"x":NaN}')
        with self.assertRaises(ValueError):I.strict(b'{"x":1e999}')
        p=fixture();row={'parameters':p,'envelope':T.envelope(p),'points':[T.state(p,v) for v in ('12','18','25')]}
        row['points'][0]['values']['load_factor']='1'
        with self.assertRaises(ValueError):I.audit_case(row,I.Audit())
    def test_evidence_and_minimum_forgery(self):
        p=fixture();row={'parameters':p,'envelope':T.envelope(p),'points':[T.state(p,v) for v in ('12','18','25')]}
        for key,value in [('evidence_class','measured'),('minimum_bus_power_W','1'),('minimum_power_speed_m_s','1')]:
            changed=copy.deepcopy(row);changed['envelope'][key]=value
            with self.assertRaises(ValueError):I.audit_case(changed,I.Audit())


if __name__=='__main__':unittest.main()
