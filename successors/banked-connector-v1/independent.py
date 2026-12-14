"""Read-only RK4 reconstruction, using no primary heading/energy primitive."""
import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

HERE=Path(__file__).resolve().parent
FILES={'connector.py','independent.py','study.py','tests/test_connector.py','inputs.json','protocol.json','README.md','source-contract.json','reference.md'}


def require(ok,label):
    if not ok:raise ValueError(label)


def strict(raw):
    def pairs(rows):
        d={}
        for k,v in rows:require(k not in d,'duplicate JSON key');d[k]=v
        return d
    x=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
    def finite(v):
        if isinstance(v,float):require(math.isfinite(v),'nonfinite JSON number')
        elif isinstance(v,dict):
            for q in v.values():finite(q)
        elif isinstance(v,list):
            for q in v:finite(q)
    finite(x);return x


def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def read(base,name):
    require(not Path(name).is_absolute() and '..' not in Path(name).parts,'confined path')
    p=base
    for part in Path(name).parts:
        p/=part;require(not p.is_symlink(),'symlink file refused')
    require(p.is_file() and p.stat().st_size<=2097152,'bounded regular file required')
    return p.read_bytes()


def source_packet():
    c=strict(read(HERE,'source-contract.json'));raw={}
    expected={'freeze.json','inputs.json','results/study.json','results/independent.json'}
    require(set(c['producer_files'])==expected,'exact producer roles')
    for name,pin in c['producer_files'].items():
        raw[name]=read(HERE.parent/'coordinated-turn-v1',name);require(sha(raw[name])==pin,'producer raw digest')
    source=strict(raw['results/study.json']);audit=strict(raw['results/independent.json']);freeze=strict(raw['freeze.json'])
    require(source['schema_id']=='ae01/coordinated-turn-study/1.0.0' and source['case_count']==len(source['cases'])==144,'producer denominator/schema')
    require(audit['status']=='PASS' and not audit['errors'] and len(audit['cases'])==144 and audit['study_sha256']==sha(raw['results/study.json']),'producer independent gate')
    require(source['freeze_sha256']==sha(raw['freeze.json']) and source['source_files']==freeze['files'],'producer source binding')
    for name,pin in freeze['files'].items():require(sha(read(HERE.parent/'coordinated-turn-v1',name))==pin,'producer source drift')
    catraw=read(HERE.parents[1],'component_cards/catalog.json');require(sha(catraw)==c['native_catalog_sha256'],'native card drift')
    return source,strict(catraw)


def rhs(state,bank,p,speed):
    _,_,psi,_=state;g=p['gravity_m_s2'];vertical=p['mass_kg']*g
    radial=vertical*math.tan(bank);lift_squared=vertical*vertical+radial*radial
    qs=p['density_kg_m3']*speed*speed*p['area_m2']/2
    drag=qs*p['cd0']+lift_squared/(qs*math.pi*p['oswald']*p['aspect_ratio'])
    return [speed*math.cos(psi),speed*math.sin(psi),g*math.tan(bank)/speed,(drag*speed/p['eta']+p['auxiliary_W'])/3600]


def integrate(segments,parameters,speed,steps,trace=None):
    p={k:float(v) for k,v in parameters.items()};state=[0.,0.,0.,0.];elapsed=0.
    for s in segments:
        dt=s['duration_s']/steps
        for i in range(steps):
            t=i*dt;bank=lambda t:s['bank_start_rad']+s['roll_rate_rad_s']*t
            a=rhs(state,bank(t),p,speed)
            b=rhs([x+dt*y/2 for x,y in zip(state,a)],bank(t+dt/2),p,speed)
            c=rhs([x+dt*y/2 for x,y in zip(state,b)],bank(t+dt/2),p,speed)
            d=rhs([x+dt*y for x,y in zip(state,c)],bank(t+dt),p,speed)
            state=[x+dt*math.fsum((u,2*v,2*w,z))/6 for x,u,v,w,z in zip(state,a,b,c,d)]
        elapsed+=s['duration_s']
        if trace is not None:trace.append(list(state))
    return state,elapsed


class Audit:
    def __init__(self):self.checks=0
    def check(self,ok,label):self.checks+=1;require(ok,label)
    def near(self,a,b,tol,label):self.check(abs(a-b)<=tol,label)


def audit_path(result,case,check):
    p={k:float(v) for k,v in case['parameters'].items()};v=float(case['speed_m_s']);spacing=case['spacing_m']
    check.check(result['schema_id']=='ae01/banked-connector/1.0.0' and result['physical_validation'] is False and result['control_authority']=='none','path schema/evidence')
    check.check(result['status']=='model_supported','all registered path gates must pass')
    check.check(result['airspeed_m_s']==v and result['target_spacing_m']==spacing and result['roll_cap_rad_s']==.3,'path input identity')
    check.near(result['bank_cap_rad'],math.atan2(v*v,p['gravity_m_s2']*p['radius_m']),1e-14,'bank cap from radius')
    segments=result['segments'];check.check(isinstance(segments,list) and 1<=len(segments)<=13,'bounded segment denominator')
    alpha,straight=result['alpha_rad'],result['middle_straight_m']
    check.check(0<=alpha<=math.pi and straight>=0,'registered family parameter domain')
    wanted=['right1','left1','left2','right2'] if alpha>0 else ['left1','left2']
    if straight>0:wanted.insert(wanted.index('left2'),'cross-track-straight')
    groups=[];group_records={}
    for s in segments:
        name=s['label'].rsplit('-',1)[0] if s['label']!='cross-track-straight' else s['label']
        if not groups or name!=groups[-1]:groups.append(name)
        group_records.setdefault(name,[]).append(s)
    check.check(groups==wanted,'registered ordered connector family')
    check.check(result['family']==('two-left-turns-with-straight' if alpha==0 else 'right-left-left-right-loop'),'family interpretation')
    for name,records in group_records.items():
        if name=='cross-track-straight':
            check.check(len(records)==1 and records[0]['bank_start_rad']==records[0]['roll_rate_rad_s']==0,'straight zero bank')
            check.near(records[0]['duration_s']*v,straight,1e-10,'straight length');continue
        labels=[s['label'].rsplit('-',1)[1] for s in records]
        check.check(labels in (['in','out'],['in','hold','out']),'triangular/trapezoidal bank profile')
        sign=-1 if name.startswith('right') else 1
        check.near(records[0]['bank_start_rad'],0.,1e-12,'zero bank entering turn')
        check.near(records[0]['roll_rate_rad_s'],sign*.3,1e-15,'entry rate')
        check.near(records[-1]['roll_rate_rad_s'],-sign*.3,1e-15,'exit rate')
        check.near(records[0]['duration_s'],records[-1]['duration_s'],1e-12,'symmetric bank ramps')
        if len(records)==3:
            check.check(records[1]['roll_rate_rad_s']==0,'constant bank hold')
            check.near(abs(records[1]['bank_start_rad']),result['bank_cap_rad'],1e-14,'held bank cap')
    last_bank=0.;peak_bank=0.;peak_roll=0.
    for s in segments:
        check.check(set(s)=={'duration_s','bank_start_rad','roll_rate_rad_s','label'} and s['duration_s']>0,'exact positive segment')
        a=s['bank_start_rad'];b=a+s['roll_rate_rad_s']*s['duration_s']
        check.near(a,last_bank,1e-12,'continuous bank at boundary');last_bank=b
        peak_bank=max(peak_bank,abs(a),abs(b));peak_roll=max(peak_roll,abs(s['roll_rate_rad_s']))
    check.near(last_bank,0.,1e-12,'zero exit bank');check.check(peak_roll<=.3+1e-15,'continuous roll-rate bound')
    check.check(peak_bank<=result['bank_cap_rad']+1e-14,'curvature bound throughout linear bank pieces')
    vertical=p['mass_kg']*p['gravity_m_s2'];qs=p['density_kg_m3']*v*v*p['area_m2']/2
    horizontal=vertical*math.tan(peak_bank);lift=math.hypot(vertical,horizontal)
    n=lift/vertical;cl=lift/qs;power=(qs*p['cd0']+lift*lift/(qs*math.pi*p['oswald']*p['aspect_ratio']))*v/p['eta']+p['auxiliary_W']
    check.check(n<=p['max_load_factor'] and cl<=p['cl_max']/p['stall_margin']**2 and power<=p['max_power_W'],'all-time quasi-steady physical constraints')
    check.near(result['peak_load_factor'],n,1e-12,'peak load');check.near(result['peak_cl'],cl,1e-12,'peakCL');check.near(result['peak_bus_power_W'],power,1e-8,'peak power')
    coarse,_=integrate(segments,case['parameters'],v,128);trace=[];fine,duration=integrate(segments,case['parameters'],v,256,trace)
    deltas={};last=0.
    for s,end in zip(segments,trace):
        name=s['label'].rsplit('-',1)[0] if s['label']!='cross-track-straight' else s['label']
        deltas[name]=deltas.get(name,0.)+end[2]-last;last=end[2]
    for name,delta in deltas.items():
        expected=0. if name=='cross-track-straight' else (-alpha if name.startswith('right') else math.pi/2+alpha)
        check.near(delta,expected,1e-7,'independently integrated turn angle')
    check.near(result['duration_s'],duration,1e-10,'duration ledger');check.near(result['length_m'],v*duration,1e-8,'length/time/speed')
    check.near(result['energy_Wh'],fine[3],1e-7,'RK4 energy versus analytic secant primitive')
    check.check(math.hypot(fine[0],fine[1]-spacing)<=1e-4,'independent position closure')
    check.near(fine[2],math.pi,1e-7,'independent heading closure')
    check.check(math.hypot(coarse[0]-fine[0],coarse[1]-fine[1])<=1e-4,'RK4 position refinement')
    check.near(coarse[3],fine[3],1e-7,'RK4 energy refinement')
    for key in ['endpoint_primary','endpoint_refined']:
        check.check(len(result[key])==3,'complete endpoint')
        check.check(math.hypot(fine[0]-result[key][0],fine[1]-result[key][1])<=1e-4,'primary and RK4 endpoint')
        check.near(result[key][2],fine[2],1e-7,'primary and RK4 heading')
    check.near(result['position_closure_m'],math.hypot(result['endpoint_refined'][0],result['endpoint_refined'][1]-spacing),1e-12,'reported position residual')
    check.near(result['heading_closure_rad'],abs(result['endpoint_refined'][2]-math.pi),1e-14,'reported heading residual')
    check.near(result['primary_refinement_m'],math.hypot(result['endpoint_refined'][0]-result['endpoint_primary'][0],result['endpoint_refined'][1]-result['endpoint_primary'][1]),1e-12,'reported quadrature refinement')
    check.check(result['position_closure_m']<=1e-7 and result['heading_closure_rad']<=1e-10 and result['primary_refinement_m']<=1e-7,'primary registered numerical gates')
    check.near(result['legacy_length_proxy_m'],math.pi*p['radius_m']+spacing,1e-10,'legacy length proxy only')
    return {'independent_endpoint':fine[:3],'independent_energy_Wh':fine[3],'position_closure_m':math.hypot(fine[0],fine[1]-spacing),
            'refinement_position_m':math.hypot(coarse[0]-fine[0],coarse[1]-fine[1]),'refinement_energy_Wh':abs(coarse[3]-fine[3]),
            'energy_discrepancy_Wh':abs(fine[3]-result['energy_Wh']),'segment_count':len(segments)}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256',required=True);args=parser.parse_args()
    fr=read(HERE,'freeze.json');require(sha(fr)==args.freeze_sha256,'external source freeze');f=strict(fr)
    require(set(f['files'])==FILES,'exact9file closure')
    for n,h in f['files'].items():require(sha(read(HERE,n))==h,'consumer source drift')
    raw=read(HERE,'results/study.json');require(sha(raw)==args.study_sha256,'external first report')
    study=strict(raw);inputs=strict(read(HERE,'inputs.json'));source,cat=source_packet();check=Audit()
    check.check(study['schema_id']=='ae01/banked-connector-study/1.0.0' and study['freeze_sha256']==args.freeze_sha256 and study['source_files']==f['files'],'report source binding')
    check.check(type(study['case_count']) is int and study['case_count']==len(study['cases'])==len(inputs['cases'])==len(source['cases'])==144,'full denominator')
    rows=[];errors=[]
    for row,case,origin in zip(study['cases'],inputs['cases'],source['cases']):
        try:
            check.check(row['case_id']==case['case_id']==origin['case_id'] and row['input']==case,'ordered immutable input')
            check.check(case['source_case_sha256']==sha(canonical(origin)) and case['parameters']==origin['parameters'] and case['design']==origin['design'],'exact producer record interpretation')
            check.check(case['source_status']==origin['envelope']['status'] and case['source_reason']==origin['envelope']['reason'],'source status/reason')
            sensor=next(s for s in cat['sensors'] if s['sensor_id']==case['design']['sensor_id'])
            spacing=2*100*math.tan(sensor['parameters']['fov']['value']/2)*(1-.3)
            check.near(case['spacing_m'],spacing,1e-12,'native sensor spacing interpretation')
            if origin['envelope']['status']!='model_feasible':
                check.check(row['status']=='source_not_admitted' and 'result' not in row and case['speed_m_s'] is None,'source negative cannot create path')
                rows.append({'case_id':row['case_id'],'status':'source_negative_retained'});continue
            low,high=map(float,origin['envelope']['supported_interval_m_s']);check.check(low<float(case['speed_m_s'])<high,'source inner interval admission')
            ends=origin['envelope']['supported_interval_m_s'];check.check(float(case['speed_m_s'])==float((Fraction(ends[0])+Fraction(ends[1]))/2),'prescribed source midpoint')
            check.check(row['status']=='ok','registered path attempt complete')
            audit=audit_path(row['result'],case,check);rows.append({'case_id':row['case_id'],'status':'verified',**audit})
        except Exception as exc:errors.append({'case_id':case['case_id'],'class':type(exc).__name__,'reason':str(exc)})
    result={'schema_id':'ae01/banked-connector-independent/1.0.0','status':'PASS' if not errors else 'RETAINED_DENIALS','freeze_sha256':args.freeze_sha256,'study_sha256':args.study_sha256,'checks':check.checks,'cases':rows,'errors':errors,'physical_validation':False,'method':'Independent RK4 point-mass geometry and Cartesian-lift energy;128/256steps per retained phase.'}
    print(json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False));return bool(errors)


if __name__=='__main__':raise SystemExit(main())
