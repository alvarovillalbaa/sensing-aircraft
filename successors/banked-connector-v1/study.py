"""Exclusive source-bound capture; original turn producer is data only."""
import argparse
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
FILES=('connector.py','independent.py','study.py','tests/test_connector.py','inputs.json','protocol.json','README.md','source-contract.json','reference.md')


def sha(b):return hashlib.sha256(b).hexdigest()
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'


def read(name):
    if Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('confined path required')
    p=HERE
    for part in Path(name).parts:
        p/=part
        if p.is_symlink():raise ValueError('symlink refused')
    if not p.is_file() or p.stat().st_size>2097152:raise ValueError('bounded regular input required')
    return p.read_bytes()


def source_files():
    raw={n:read(n) for n in FILES};c=json.loads(raw['source-contract.json']);inputs=json.loads(raw['inputs.json']);protocol=json.loads(raw['protocol.json'])
    expected={'freeze.json','inputs.json','results/study.json','results/independent.json'}
    if set(c['producer_files'])!=expected:raise ValueError('exact producer roles')
    for n,h in c['producer_files'].items():
        p=HERE.parent/'coordinated-turn-v1'/n
        if p.is_symlink() or sha(p.read_bytes())!=h:raise ValueError('producer raw drift')
    if sha((HERE.parents[1]/'component_cards/catalog.json').read_bytes())!=c['native_catalog_sha256']:raise ValueError('native card drift')
    origin=json.loads((HERE.parent/'coordinated-turn-v1/results/study.json').read_bytes())
    if len(inputs['cases'])!=144 or protocol['scheduled_cases']!=144:raise ValueError('exact source denominator')
    for case,prior in zip(inputs['cases'],origin['cases']):
        if case['case_id']!=prior['case_id'] or case['source_case_sha256']!=sha(encode(prior).rstrip(b'\n')):
            raise ValueError('ordered source case binding')
    return raw,inputs


def verified(expected):
    b=read('freeze.json')
    if sha(b)!=expected:raise ValueError('external freeze digest')
    f=json.loads(b);raw,inputs=source_files()
    if set(f['files'])!=set(FILES) or any(sha(raw[n])!=f['files'][n] for n in FILES):raise ValueError('frozen source drift')
    return f,inputs


def build(model,inputs,freeze,freeze_hash):
    rows=[]
    for case in inputs['cases']:
        row={'case_id':case['case_id'],'input':case}
        if case['source_status']!='model_feasible':row['status']='source_not_admitted'
        else:
            try:
                row['result']=model.build(case['parameters'],float(case['speed_m_s']),case['spacing_m'],.3)
                row['status']='ok'
            except Exception as exc:row.update(status='failed',error={'class':type(exc).__name__,'reason':str(exc)})
        rows.append(row)
    return {'schema_id':'ae01/banked-connector-study/1.0.0','freeze_sha256':freeze_hash,'source_files':freeze['files'],'case_count':len(rows),'cases':rows}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('mode',choices=('seal','capture','replay'));parser.add_argument('--freeze-sha256');args=parser.parse_args()
    if args.mode=='seal':
        if (HERE/'results').exists():raise ValueError('first output predates source seal')
        raw,_=source_files();f={'schema_id':'ae01/banked-connector-freeze/1.0.0','files':{n:sha(b) for n,b in raw.items()},'created_at':datetime.now(timezone.utc).isoformat()};data=encode(f)
        with (HERE/'freeze.json').open('xb') as out:out.write(data)
        print(json.dumps({'status':'SEALED','files':len(raw),'sha256':sha(data)}));return 0
    f,inputs=verified(args.freeze_sha256);results=HERE/'results';claimed=False
    try:
        if args.mode=='capture':
            if results.is_symlink():raise ValueError('symlink results')
            results.mkdir(exist_ok=True)
            if (results/'study.json').exists() or (results/'failure.json').exists():raise ValueError('first result/failure already exists')
            with (results/'claim.json').open('xb') as out:out.write(encode({'status':'started','freeze_sha256':args.freeze_sha256,'created_at':datetime.now(timezone.utc).isoformat()}))
            claimed=True
        else:
            if (results/'failure.json').exists():raise ValueError('failed first attempt cannot restart')
            first=read('results/study.json');claim=json.loads(read('results/claim.json'))
            if claim['freeze_sha256']!=args.freeze_sha256:raise ValueError('first claim differs')
        spec=importlib.util.spec_from_file_location('banked_connector_sealed',HERE/'connector.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        report=build(m,inputs,f,args.freeze_sha256);data=encode(report)
        if len(data)>2097152:raise ValueError('complete report exceeds2MiB')
        verified(args.freeze_sha256)
        if args.mode=='capture':
            with (results/'study.json').open('xb') as out:out.write(data)
        elif data!=first:raise ValueError('complete first report bytes differ')
        failures=sum(r['status']=='failed' for r in report['cases'])
        print(json.dumps({'status':'CAPTURED' if not failures else 'RETAINED_FAILURES','mode':args.mode,'cases':len(report['cases']),'source_not_admitted':sum(r['status']=='source_not_admitted' for r in report['cases']),'failed':failures,'bytes':len(data),'sha256':sha(data)}));return bool(failures)
    except BaseException as exc:
        if claimed:
            with (results/'failure.json').open('xb') as out:out.write(encode({'status':'failed_after_claim','class':type(exc).__name__,'reason':str(exc),'restart_allowed':False}))
        raise


if __name__=='__main__':raise SystemExit(main())
