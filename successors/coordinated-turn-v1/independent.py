"""Read-only force-component and continuous-envelope audit; no primary import."""
import argparse
from decimal import Decimal, Context, ROUND_HALF_EVEN, localcontext
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
CTX = Context(prec=140, rounding=ROUND_HALF_EVEN)


def require(ok, label):
    if not ok: raise ValueError(label)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def read(name):
    p=HERE/name
    require(not p.is_symlink() and p.is_file() and p.stat().st_size<=2097152,'bounded regular input')
    return p.read_bytes()


def strict(raw):
    def pairs(rows):
        d={}
        for k,v in rows:
            require(k not in d,'duplicate JSON key');d[k]=v
        return d
    result=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
    def finite(value):
        if isinstance(value,float):require(math.isfinite(value),'nonfinite JSON number')
        elif isinstance(value,dict):
            for x in value.values():finite(x)
        elif isinstance(value,list):
            for x in value:finite(x)
    finite(result)
    return result


def dec(x):
    x=F(x)
    return CTX.divide(Decimal(x.numerator),Decimal(x.denominator))


@lru_cache(maxsize=1)
def pi_bounds():
    def atan(x,n):
        s=sum(((-1)**j*x**(2*j+1)/F(2*j+1) for j in range(n)),F(0))
        return s,s+x**(2*n+1)/F(2*n+1)
    a,b=atan(F(1,5),200);c,d=atan(F(1,239),80)
    return 16*a-4*d,16*b-4*c


def data(record): return {k:F(v) for k,v in record.items()}


def terms(p,pi):
    m,g,rho,s=(p[k] for k in ('mass_kg','gravity_m_s2','density_kg_m3','area_m2'))
    k=1/(pi*p['oswald']*p['aspect_ratio'])
    a=(rho*s*p['cd0']/2+2*k*m*m/(rho*s*p['radius_m']**2))/p['eta']
    b=2*k*(m*g)**2/(rho*s*p['eta'])
    delta=(rho*s*p['cl_max']/(2*p['stall_margin']**2))**2-(m/p['radius_m'])**2
    return a,b,delta


def supported(p,v,pi,needed):
    if not p['speed_min_m_s']<=v<=p['speed_max_m_s']: return False
    lift2=(p['mass_kg']*p['gravity_m_s2'])**2+(p['mass_kg']*v*v/p['radius_m'])**2
    allowed=p['density_kg_m3']*v*v*p['area_m2']*p['cl_max']/(2*p['stall_margin']**2)
    if lift2>allowed**2 or lift2>(p['max_load_factor']*p['mass_kg']*p['gravity_m_s2'])**2:return False
    a,b,_=terms(p,pi)
    return a*v**3+b/v+p['auxiliary_W']<=p['max_power_W']


def root4(x):
    low,high=F(0),F(1000)
    for _ in range(240):
        mid=(low+high)/2
        if mid**4<=x:low=mid
        else:high=mid
    return low,high


def reference(p,v):
    # Cartesian vertical and radial force components, not a primary n multiplier.
    with localcontext(CTX):
        pi=sum(pi_bounds())/2
        vertical=p['mass_kg']*p['gravity_m_s2'];radial=p['mass_kg']*v*v/p['radius_m']
        lift2=vertical**2+radial**2;lift=dec(lift2).sqrt();n=lift/dec(vertical)
        qs=p['density_kg_m3']*v*v*p['area_m2']/2
        parasite=qs*p['cd0'];induced=lift2/(qs*pi*p['oswald']*p['aspect_ratio'])
        straight=vertical**2/(qs*pi*p['oswald']*p['aspect_ratio'])
        return {'load_factor':n,'tan_bank':dec(radial/vertical),'lift_N':lift,'cl':lift/dec(qs),
            'parasite_drag_N':dec(parasite),'induced_drag_N':dec(induced),
            'bus_power_W':dec((parasite+induced)*v/p['eta']+p['auxiliary_W']),
            'turn_stall_speed_m_s':(2*lift/dec(p['density_kg_m3']*p['area_m2']*p['cl_max'])).sqrt(),
            'straight_propulsion_W':dec((parasite+straight)*v/p['eta']),
            'old_15_percent_proxy_bus_W':dec(F('1.15')*(parasite+straight)*v/p['eta']+p['auxiliary_W'])}


class Audit:
    def __init__(self):self.checks=0;self.max_difference=F(0)
    def check(self,ok,label):self.checks+=1;require(ok,label)
    def near(self,actual,expected,label):
        diff=abs(F(actual)-F(expected));self.max_difference=max(self.max_difference,diff)
        self.check(diff<=F('1e-50')*(1+abs(F(expected))),label)


def audit_case(row,check):
    p=data(row['parameters']);out=row['envelope'];pi_lo,pi_hi=pi_bounds()
    base_keys={'schema_id','power_coefficients','stall_delta','supported_interval_m_s',
               'boundary_brackets_m_s','status','reason','physical_validation','evidence_class','control_authority'}
    check.check(set(out) in (base_keys,base_keys|{'minimum_bus_power_W','minimum_power_speed_m_s'}),'exact envelope fields')
    check.check(out['schema_id']=='ae01/coordinated-turn-envelope/1.0.0' and out['evidence_class']=='synthetic_fixture','schema/evidence class')
    a,b,delta=terms(p,(pi_lo+pi_hi)/2)
    check.near(out['power_coefficients']['a_W_s3_m3'],a,'cubic power coefficient')
    check.near(out['power_coefficients']['b_W_m_s'],b,'inverse power coefficient')
    check.near(out['stall_delta'],delta,'stall radius denominator')
    check.check(out['physical_validation'] is False and out['control_authority']=='none','evidence limits')
    if 'minimum_bus_power_W' in out:
        check.check(delta>0,'positive stall denominator for minimum')
        lower4=max(p['speed_min_m_s']**4,(p['mass_kg']*p['gravity_m_s2'])**2/delta)
        upper4=min(p['speed_max_m_s']**4,(p['gravity_m_s2']*p['radius_m'])**2*(p['max_load_factor']**2-1))
        check.check(lower4<=upper4,'bounded minimum domain')
        lo,hi=root4(max(lower4,min(upper4,b/(3*a))));opt=(lo+hi)/2
        check.near(out['minimum_power_speed_m_s'],opt,'minimum power speed')
        check.near(out['minimum_bus_power_W'],a*opt**3+b/opt+p['auxiliary_W'],'minimum bus power')
    for result,speed in zip(row['points'],('12','18','25')):
        check.check(set(result)=={'speed_m_s','values','status','violations'},'exact point fields')
        v=F(speed);check.check(result['speed_m_s']==speed,'point order')
        ref=reference(p,v);check.check(set(result['values'])==set(ref),'complete point quantities')
        for k,x in ref.items():check.near(result['values'][k],x,k)
        lift2=(p['mass_kg']*p['gravity_m_s2'])**2+(p['mass_kg']*v*v/p['radius_m'])**2
        allowed=p['density_kg_m3']*v*v*p['area_m2']*p['cl_max']/(2*p['stall_margin']**2)
        failures=[]
        if lift2>allowed**2:failures.append('turn_stall_margin')
        if lift2>(p['max_load_factor']*p['mass_kg']*p['gravity_m_s2'])**2:failures.append('authored_load_factor')
        if ref['bus_power_W']>dec(p['max_power_W']):failures.append('steady_bus_power')
        check.check(result['violations']==failures and result['status']==('model_infeasible' if failures else 'model_feasible'),'point feasibility')
    if out['status']=='model_feasible':
        check.check(out['reason']=='certified_inner_interval','interval interpretation')
        low,high=map(F,out['supported_interval_m_s']);check.check(low<high,'nonempty interval')
        # Worst induced drag uses the lower certified pi. Stall is monotone inV^4,
        # load is antitone; P''=6aV+2b/V^3>0, so endpoint powers bound all interior.
        check.check(supported(p,low,pi_lo,True) and supported(p,high,pi_lo,True),'all-speed interval certificate')
        lb,ub=[list(map(F,pair)) for pair in out['boundary_brackets_m_s']]
        check.check(lb[0]<=lb[1]<low<high<ub[0]<=ub[1],'boundary enclosure ordering')
        check.check(not supported(p,lb[0],pi_hi,False) and supported(p,lb[1],pi_lo,True),'lower boundary bracket')
        check.check(supported(p,ub[0],pi_lo,True) and not supported(p,ub[1],pi_hi,False),'upper boundary bracket')
        check.check(lb[1]-lb[0]<F('1e-39') and ub[1]-ub[0]<F('1e-39'),'boundary bracket resolution')
        return 'continuous_interval_certified'
    if out['status']=='indeterminate':
        check.check(out['reason'] in {'numerical_tangency_or_degenerate_interval','numerically_unresolved_interval'}
                    and out['supported_interval_m_s'] is None,'retained numerical ambiguity')
        return 'retained_indeterminate'
    check.check(out['status']=='model_infeasible','known envelope status')
    if out['reason']=='stall_radius_impossible':check.check(delta<=0,'no finite speed can meet stall margin')
    else:
        check.check(delta>0,'positive stall denominator')
        low4=max(p['speed_min_m_s']**4,(p['mass_kg']*p['gravity_m_s2'])**2/delta)
        high4=min(p['speed_max_m_s']**4,(p['gravity_m_s2']*p['radius_m'])**2*(p['max_load_factor']**2-1))
        if out['reason']=='stall_load_domain_disjoint':check.check(low4>high4,'disjoint speed constraints')
        else:
            check.check(out['reason']=='power_insufficient' and low4<=high4,'power failure role')
            amin,bmin,_=terms(p,pi_hi)
            lo,hi=root4(max(low4,min(high4,bmin/(3*amin))))
            lower_power=amin*lo**3+bmin/hi+p['auxiliary_W']
            check.check(lower_power>p['max_power_W'],'bounded global minimum exceeds power cap')
    return 'negative_certificate_verified'


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256',required=True);args=parser.parse_args()
    frozen=read('freeze.json');require(sha(frozen)==args.freeze_sha256,'external freeze digest')
    freeze=strict(frozen)
    require(set(freeze['files'])=={'turn.py','independent.py','study.py','tests/test_turn.py','inputs.json','protocol.json','README.md','source-contract.json'},'exact scientific closure')
    for name,pin in freeze['files'].items():require(sha(read(name))==pin,'source drift '+name)
    raw=read('results/study.json');require(sha(raw)==args.study_sha256,'external study digest')
    study=strict(raw);inputs=strict(read('inputs.json'));check=Audit()
    check.check(study['schema_id']=='ae01/coordinated-turn-study/1.0.0' and study['freeze_sha256']==args.freeze_sha256,'report schema/freeze')
    check.check(study['source_files']==freeze['files'],'report source bindings')
    check.check(type(study['case_count']) is int and study['case_count']==len(study['cases'])==len(inputs['cases'])==144,'complete144denominator')
    rows=[];errors=[]
    for row,expected in zip(study['cases'],inputs['cases']):
        try:
            check.check(row['case_id']==expected['case_id'] and row['parameters']==expected['parameters'] and row['design']==expected['design'],'exact ordered design/radius matrix')
            check.check(row['status']=='ok' and len(row['points'])==3,'all3point attempts')
            rows.append({'case_id':row['case_id'],'audit':audit_case(row,check)})
        except Exception as exc:errors.append({'case_id':expected['case_id'],'class':type(exc).__name__,'error':str(exc)})
    result={'schema_id':'ae01/coordinated-turn-independent/1.0.0','status':'PASS' if not errors else 'RETAINED_DENIALS','study_sha256':args.study_sha256,'freeze_sha256':args.freeze_sha256,'cases':rows,'errors':errors,'checks':check.checks,'maximum_absolute_numeric_difference':str(dec(check.max_difference)),'method':'Independent rational lift components, Machin pi bounds, monotone lift/load and convex-power certificates','physical_validation':False}
    print(json.dumps(result,sort_keys=True,separators=(',',':')))
    return bool(errors)


if __name__=='__main__':raise SystemExit(main())
