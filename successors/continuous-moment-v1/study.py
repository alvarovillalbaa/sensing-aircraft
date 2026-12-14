"""Continuous net-moment requirements from frozen lift-aligned source histories."""

import argparse
import hashlib
import json
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from decimal import Decimal as D
from pathlib import Path
import enclosure as model
import reference

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];VERSION='ae01/continuous-moment/1.0.0'
FILES=('README.md','reference.md','protocol.json','source-contract.json','development.json','deviation.json','enclosure.py','reference.py','study.py','tests/unit/test_enclosure.py')
MECHANICS=HERE.parent/'attitude-inertia-v1';PATHS=HERE.parent/'smooth-bank-v1';ALIGNMENT=HERE.parent/'lift-aligned-attitude-v1'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))
def encoded(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def digest(value):return hashlib.sha256(encoded(value)).hexdigest()
def exclusive(path,value):
    path.parent.mkdir(exist_ok=True)
    with path.open('xb') as stream:stream.write(encoded(value))
    return sha(path)
def executed(value):return F.from_float(float(F(value) if isinstance(value,str) else value))


def sources():
    contract=load(HERE/'source-contract.json')
    for name,meta in contract['files'].items():
        path=(OWNER/name).resolve()
        if Path(name).is_absolute() or '..' in Path(name).parts or not path.is_relative_to(OWNER):raise ValueError('unconfined source')
        if sha(path)!=meta['sha256'] or path.stat().st_size!=meta['bytes']:raise ValueError('producer drift:'+name)
    p=load(HERE/'protocol.json');mechanics=load(MECHANICS/'results/study.json');paths=load(PATHS/'results/study.json');alignment=load(ALIGNMENT/'results/study.json')
    for directory in (MECHANICS,PATHS,ALIGNMENT):
        audit=load(directory/'results/independent.json')
        if audit['status']!='PASS' or audit['study_sha256']!=sha(directory/'results/study.json'):raise ValueError('source scientific audit differs')
    if p['version']!=VERSION or len(mechanics['cases'])!=576 or len(paths['cases'])!=288 or len(alignment['cases'])!=576:raise ValueError('source denominator differs')
    return p,mechanics,paths,alignment
def checked(freeze):
    if sha(HERE/'freeze.json')!=freeze:raise ValueError('external freeze differs')
    frozen=load(HERE/'freeze.json')
    if frozen['version']!=VERSION or set(frozen['files'])!=set(FILES):raise ValueError('freeze closure differs')
    for name,h in frozen['files'].items():
        if sha(HERE/name)!=h:raise ValueError('frozen code changed:'+name)
    return sources()
def header(freeze):return {'version':VERSION,'freeze_sha256':freeze,'source_contract_sha256':sha(HERE/'source-contract.json'),'new_measurements':0,'physical_validation':False,'control_authority':'none','actuator_electrical_energy_Wh':None}


def schedule(mechanics,paths,alignment):
    path_index={(r['case_id'],r['acceleration_cap_rad_s2']):r for r in paths['cases']};aligned_index={(r['case_id'],r['acceleration_cap_rad_s2'],r['inertia_profile_id']):r for r in alignment['cases']};jobs={};rows=[]
    for source in mechanics['cases']:
        path=path_index[source['case_id'],source['acceleration_cap_rad_s2']];aligned=aligned_index[source['case_id'],source['acceleration_cap_rad_s2'],source['inertia_profile_id']]
        if source['parent_row_sha256']!=digest(path) or aligned['mechanical_parent_row_sha256']!=digest(source) or aligned['path_parent_row_sha256']!=digest(path):raise ValueError('source row linkage differs')
        row={k:source[k] for k in ('case_id','acceleration_cap_rad_s2','inertia_profile_id')};row.update(mechanical_parent_row_sha256=digest(source),path_parent_row_sha256=digest(path),alignment_parent_row_sha256=digest(aligned))
        if source['status']=='source_not_admitted':
            if aligned['status']!='source_not_admitted':raise ValueError('source exclusion changed')
            row['status']='source_not_admitted';rows.append(row);continue
        if source['status']!='ok' or aligned['status']!='ok':raise ValueError('unaccepted source history')
        principal=list(map(executed,source['result']['principal_inertias_kg_m2_exact']));speed=executed(path['result']['airspeed_m_s']);gravity=executed(path['input']['parameters']['gravity_m_s2']);phases=[]
        for i,(segment,old_phase) in enumerate(zip(path['result']['segments'],source['result']['phases'])):
            a,b=map(executed,(segment['bank_from_rad'],segment['bank_to_rad']));choices=[(a,b),(b,a),(-a,-b),(-b,-a)];which=min(range(4),key=lambda j:choices[j]);a,b=choices[which]
            parameters=list(map(str,(a,b,executed(segment['duration_s']),speed,gravity,*principal)));key=digest(parameters);seed=F(old_phase['sampled_max_moment_witness_u_exact']);seed=1-seed if which in (1,3) else seed
            if key not in jobs:jobs[key]={'job_id':key,'parameters':parameters,'seed_u':set()}
            jobs[key]['seed_u'].add(seed)
            phases.append({'phase_index':i,'label':segment['label'],'job_id':key,'canonical_bank_reflected':which in (2,3),'canonical_time_reversed':which in (1,3),
                           'legacy_sampled_components_Nm':old_phase['sampled_max_moment_components_abs_Nm'],'legacy_sampled_norm_Nm':old_phase['sampled_max_moment_norm_Nm']})
        row.update(status='source_admitted',phases=phases,parent_propulsion_energy_modified=False,scalar_work_reintegrated=False,actuator_electrical_energy_Wh=None);rows.append(row)
    prepared=[{**job,'seed_u':[str(u) for u in sorted(job['seed_u'])]} for job in jobs.values()]
    return prepared,rows


def primary_worker(task):
    job,settings=task
    try:return {**job,'status':'ENCLOSED',**model.solve(job['parameters'],settings,job['seed_u'])}
    except Exception as exc:return {**job,'status':'FAIL','retained_failure':type(exc).__name__+':'+str(exc)}
def run_map(function,tasks,workers):
    if workers==1:return map(function,tasks)
    # Processes compute pure independent jobs;only the parent writes scientific artifacts.
    executor=ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn'))
    def results():
        try:yield from executor.map(function,tasks,chunksize=8)
        finally:executor.shutdown(wait=True)
    return results()
def combine(phases,jobs):
    return [[str(max(D(jobs[p['job_id']]['peak_bounds'][axis][0]) for p in phases)),str(max(D(jobs[p['job_id']]['peak_bounds'][axis][1]) for p in phases))] for axis in range(4)]
def legacy_relation(value,bounds,guard):
    x=D.from_float(value);lo,hi=map(D,bounds);g=D(guard)
    return 'below_continuous_lower_bound' if model.HIGH.add(x,g)<lo else 'above_continuous_upper_bound' if model.LOW.subtract(x,g)>hi else 'overlaps_with_numeric_guard'
def finish_rows(rows,jobs,p):
    result=[]
    for source in rows:
        row=dict(source)
        if row['status']=='source_not_admitted':result.append(row);continue
        if any(jobs[phase['job_id']]['status']!='ENCLOSED' for phase in row['phases']):row['status']='FAIL';row['retained_failure']='At least one continuous phase failed';result.append(row);continue
        bounds=combine(row['phases'],jobs);legacy=[max(phase['legacy_sampled_components_Nm'][axis] for phase in row['phases']) for axis in range(3)]+[max(phase['legacy_sampled_norm_Nm'] for phase in row['phases'])]
        row.update(status='ENCLOSED',peak_bounds=bounds,legacy_sampled_peaks_Nm=legacy,legacy_peak_relations=[legacy_relation(x,b,p['legacy_comparison_guard_Nm']) for x,b in zip(legacy,bounds)],
                   width_diagnostic='RESOLVED' if all(jobs[phase['job_id']]['width_diagnostic']=='RESOLVED' for phase in row['phases']) else 'UNRESOLVED')
        result.append(row)
    return result
def capture(freeze):
    p,mechanics,paths,alignment=checked(freeze);jobs,rows=schedule(mechanics,paths,alignment)
    if len(jobs)!=1072 or sum(j['parameters'][0]!=j['parameters'][1] for j in jobs)!=888 or sum(len(r.get('phases',[])) for r in rows)!=4032:raise ValueError('registered phase/job matrix differs')
    solved=[]
    for i,job in enumerate(run_map(primary_worker,[(j,p['proof']) for j in jobs],p['compute_workers'])):
        solved.append(job)
        if (i+1)%64==0:print(json.dumps({'jobs_completed':i+1,'scheduled':len(jobs)}),flush=True)
    index={j['job_id']:j for j in solved};result_rows=finish_rows(rows,index,p);checked(freeze)
    return {**header(freeze),'status':'PASS' if all(j['status']=='ENCLOSED' for j in solved) else 'FAIL','jobs':solved,'cases':result_rows,'net_moment_quantities':['max_abs_Mx_Nm','max_abs_My_Nm','max_abs_Mz_Nm','max_moment_norm_Nm'],
            'actuator_allocation_identified':False,'aerodynamic_moment_contribution_identified':False,'physical_capacity_or_tracking_validated':False,'parent_propulsion_energy_modified':False,'scalar_work_reintegrated':False}


def audit_worker(task):
    job,settings=task;parameters=job['parameters'];bounds=list(map(lambda pair:tuple(map(D,pair)),job['peak_bounds']));upper=[D(0)]*4;previous=F(0);cell_checks=witness_checks=euler_checks=0
    if job['status']!='ENCLOSED' or not 1<=len(job['leaves'])<=settings['maximum_leaves']:raise ValueError('unaccepted phase proof')
    for depth,index in job['leaves']:
        if not 0<=depth<=settings['maximum_depth'] or not 0<=index<2**depth or F(index,2**depth)!=previous:raise ValueError('incomplete/noncontiguous dyadic partition')
        previous=F(index+1,2**depth);ref=reference.cell(parameters,depth,index)
        for axis,box in enumerate(ref):upper[axis]=max(upper[axis],box[1]);cell_checks+=1
    if previous!=1:raise ValueError('phase partition does not reach1')
    for axis,u_token in enumerate(job['witness_u']):
        u=F(u_token)
        if not 0<=u<=1:raise ValueError('peak witness outside phase')
        point=reference.point(parameters,u)
        if bounds[axis][0]>point[axis][0] or bounds[axis][1]<upper[axis] or bounds[axis][0]>bounds[axis][1]:raise ValueError('independent continuous enclosure/witness differs')
        witness_checks+=2
        primary,_=model.evaluate(parameters,u,u);other=reference.euler_point(parameters,u)
        for (box,_),target in zip(primary,other):
            if model.LOW.subtract(box[0],D('1e-45'))>target[0] or model.HIGH.add(box[1],D('1e-45'))<target[1]:raise ValueError('full Euler control differs')
            euler_checks+=1
    tolerance=[max(D(settings['absolute_width_Nm']),model.LOW.multiply(D(settings['relative_width']),a)) for a,_ in bounds]
    expected='RESOLVED' if all(model.HIGH.subtract(b,a)<=t for (a,b),t in zip(bounds,tolerance)) else 'UNRESOLVED'
    if job['width_diagnostic']!=expected or job['bound_cell_evaluations']!=2*len(job['leaves'])-1:raise ValueError('width/resource accounting differs')
    return {'job_id':job['job_id'],'leaf_count':len(job['leaves']),'cell_component_checks':cell_checks,'witness_endpoint_checks':witness_checks,'full_Euler_point_component_checks':euler_checks}
def audit_payload(report,p,mechanics,paths,alignment):
    if report['status']!='PASS' or report['actuator_allocation_identified'] is not False or report['actuator_electrical_energy_Wh'] is not None or report['physical_validation'] is not False:raise ValueError('unaccepted or physically promoted study')
    scheduled,rows=schedule(mechanics,paths,alignment);expected={j['job_id']:j for j in scheduled};observed={j['job_id']:j for j in report['jobs']}
    if len(report['jobs'])!=len(observed) or set(observed)!=set(expected):raise ValueError('phase job matrix incomplete')
    for key,source in expected.items():
        actual=observed[key]
        if actual['parameters']!=source['parameters'] or actual['seed_u']!=source['seed_u']:raise ValueError('source coefficients/witnesses differ')
    if report['cases']!=finish_rows(rows,observed,p):raise ValueError('source rows,exclusions,aggregates or legacy comparisons differ')
    results=[]
    for i,checked_job in enumerate(run_map(audit_worker,[(observed[j['job_id']],p['proof']) for j in scheduled],p['compute_workers'])):
        results.append(checked_job)
        if (i+1)%64==0:print(json.dumps({'jobs_audited':i+1,'scheduled':len(scheduled)}),flush=True)
    return {'status':'PASS','phase_jobs':len(results),'mapped_phase_references':4032,'source_admitted_histories':456,'source_exclusions':120,
            'leaf_cells':sum(r['leaf_count'] for r in results),'independent_cell_component_upper_checks':sum(r['cell_component_checks'] for r in results),
            'independent_witness_endpoint_checks':sum(r['witness_endpoint_checks'] for r in results),'full_Euler_point_component_checks':sum(r['full_Euler_point_component_checks'] for r in results),
            'primary_numeric_code_imported_by_reference':False,'primary_code_used_only_for_auxiliary_Euler_point_control_and_metadata':True,
            'shared_closed_moment_derivation_and_AD_rules':True,'formal_proof_checker_or_physical_validation':False}
def audit(freeze,study_sha):
    p,mechanics,paths,alignment=checked(freeze);path=HERE/'results/study.json'
    if sha(path)!=study_sha:raise ValueError('external first study differs')
    report=load(path)
    if report['freeze_sha256']!=freeze:raise ValueError('study freeze differs')
    result=audit_payload(report,p,mechanics,paths,alignment);checked(freeze);return {**header(freeze),'study_sha256':study_sha,**result}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['seal','capture','audit','replay','audit-replay'])
    for name in ('freeze','study','audit'):parser.add_argument('--'+name+'-sha256')
    args=parser.parse_args()
    if args.action=='seal':
        if (HERE/'results').exists():raise ValueError('prior first scientific claim exists')
        sources();print(exclusive(HERE/'freeze.json',{'version':VERSION,'files':{n:sha(HERE/n) for n in FILES}}));return
    p,*_=checked(args.freeze_sha256);is_audit=args.action in ('audit','audit-replay');replay=args.action in ('replay','audit-replay');path=HERE/'results'/('independent.json' if is_audit else 'study.json')
    if not replay:exclusive(HERE/'results'/('first-audit-attempt.json' if is_audit else 'first-capture-attempt.json'),{'action':args.action,'freeze_sha256':args.freeze_sha256,'study_sha256':args.study_sha256})
    result=audit(args.freeze_sha256,args.study_sha256) if is_audit else capture(args.freeze_sha256)
    raw=encoded(result)
    if replay:
        if sha(path)!=(args.audit_sha256 if is_audit else args.study_sha256) or path.read_bytes()!=raw:raise ValueError('exact-byte replay differs')
    else:exclusive(path,result)
    print(json.dumps({'status':result['status'],'file':path.name,'sha256':sha(path),'bytes':path.stat().st_size}),flush=True)
    if len(raw)>p['maximum_report_bytes']:raise ValueError('report byte budget exceeded;first bytes retained')
    if result['status']!='PASS':raise SystemExit(1)


if __name__=='__main__':main()
