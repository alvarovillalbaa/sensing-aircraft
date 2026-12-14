"""Exclusive first capture and read-only byte replay for the turn successor."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent
FILES=('turn.py','independent.py','study.py','tests/test_turn.py','inputs.json','protocol.json','README.md','source-contract.json')


def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'


def read(name):
    p=HERE
    for part in Path(name).parts:
        if part in ('.','..') or Path(name).is_absolute():raise ValueError('confined relative path')
        p=p/part
        if p.is_symlink():raise ValueError('symlink refused')
    if not p.is_file() or p.stat().st_size>2097152:raise ValueError('bounded regular file required')
    return p.read_bytes()


def sources():
    raw={name:read(name) for name in FILES};inputs=json.loads(raw['inputs.json']);protocol=json.loads(raw['protocol.json'])
    if len(inputs['cases'])!=144 or len({x['case_id'] for x in inputs['cases']})!=144 or protocol['envelopes']!=144:raise ValueError('complete matrix required')
    contract=json.loads(raw['source-contract.json'])
    for name,pin in contract['native_sources'].items():
        p=HERE.parents[1]/name
        if p.is_symlink() or sha(p.read_bytes())!=pin:raise ValueError('native source drift')
    return raw,inputs


def verified(expected):
    frozen=read('freeze.json')
    if sha(frozen)!=expected:raise ValueError('external freeze digest differs')
    f=json.loads(frozen);raw,inputs=sources()
    if set(f['files'])!=set(FILES) or any(sha(raw[n])!=f['files'][n] for n in FILES):raise ValueError('frozen source drift')
    return f,inputs


def build(model,inputs,freeze,freeze_hash):
    rows=[]
    for case in inputs['cases']:
        row={**case}
        errors=[]
        try:
            row['envelope']=model.envelope(case['parameters'])
        except Exception as exc:errors.append({'slot':'envelope','class':type(exc).__name__,'reason':str(exc)})
        row['points']=[]
        for speed in ('12','18','25'):
            try:row['points'].append(model.state(case['parameters'],speed))
            except Exception as exc:
                error={'slot':speed,'class':type(exc).__name__,'reason':str(exc)}
                errors.append(error);row['points'].append({'speed_m_s':speed,'status':'failed','error':error})
        row['status']='failed' if errors else 'ok'
        if errors:row['errors']=errors
        rows.append(row)
    return {'schema_id':'ae01/coordinated-turn-study/1.0.0','freeze_sha256':freeze_hash,'source_files':freeze['files'],'case_count':len(rows),'cases':rows}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('mode',choices=('seal','capture','replay'));parser.add_argument('--freeze-sha256');args=parser.parse_args()
    if args.mode=='seal':
        if (HERE/'results').exists():raise ValueError('result predates seal')
        raw,_=sources();f={'schema_id':'ae01/coordinated-turn-freeze/1.0.0','files':{n:sha(b) for n,b in raw.items()},'created_at':datetime.now(timezone.utc).isoformat()}
        data=canonical(f)
        with (HERE/'freeze.json').open('xb') as out:out.write(data)
        print(json.dumps({'status':'SEALED','sha256':sha(data),'files':len(FILES)}));return 0
    freeze,inputs=verified(args.freeze_sha256);results=HERE/'results';claimed=False
    try:
        if args.mode=='capture':
            if results.is_symlink():raise ValueError('symlink results')
            results.mkdir(exist_ok=True)
            if (results/'study.json').exists() or (results/'failure.json').exists():raise ValueError('first result/failure already exists')
            with (results/'claim.json').open('xb') as out:out.write(canonical({'freeze_sha256':args.freeze_sha256,'created_at':datetime.now(timezone.utc).isoformat(),'status':'started'}))
            claimed=True
        else:
            if (results/'failure.json').exists():raise ValueError('incomplete first attempt cannot restart')
            first=read('results/study.json');claim=json.loads(read('results/claim.json'))
            if claim['freeze_sha256']!=args.freeze_sha256:raise ValueError('claim source differs')
        spec=importlib.util.spec_from_file_location('turn_sealed',HERE/'turn.py');model=importlib.util.module_from_spec(spec);spec.loader.exec_module(model)
        report=build(model,inputs,freeze,args.freeze_sha256);raw=canonical(report)
        if len(raw)>2097152:raise ValueError('report exceeds2MiB; no full result retained')
        verified(args.freeze_sha256)
        if args.mode=='capture':
            with (results/'study.json').open('xb') as out:out.write(raw)
        elif raw!=first:raise ValueError('first report bytes differ')
        failed=sum(r['status']=='failed' for r in report['cases'])
        print(json.dumps({'status':'PASS' if not failed else 'RETAINED_FAILURES','cases':len(report['cases']),'failed':failed,'bytes':len(raw),'sha256':sha(raw),'mode':args.mode}))
        return bool(failed)
    except BaseException as exc:
        if claimed:
            with (results/'failure.json').open('xb') as out:out.write(canonical({'status':'failed_or_interrupted_after_claim','class':type(exc).__name__,'reason':str(exc),'automatic_restart_allowed':False}))
        raise


if __name__=='__main__':raise SystemExit(main())
