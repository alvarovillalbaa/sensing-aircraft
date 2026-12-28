"""Exclusive frozen capture and externally bound read-only replays."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent; OWNER = HERE.parents[1]
PARENT = OWNER / 'successors/banked-connector-v1.0.1'
VERSION = 'ae01/smooth-bank/1.0.0'
FILES = ('README.md', 'reference.md', 'protocol.json', 'source-contract.json', 'development.json', 'deviation.json', 'connector.py', 'audit.py', 'study.py', 'tests/unit/test_smooth.py')

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def load(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key:' + key)
            result[key] = value
        return result
    def bad(value):
        raise ValueError('nonfinite JSON:' + value)
    result = json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)
    def finite(value):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError('nonfinite JSON float')
        if isinstance(value, dict):
            for item in value.values(): finite(item)
        if isinstance(value, list):
            for item in value: finite(item)
    finite(result); return result

def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()

def exclusive(path, value):
    path.parent.mkdir(parents=True, exist_ok=True); raw = encoded(value)
    with path.open('xb') as stream: stream.write(raw)
    return sha(raw)

def sources():
    contract = load((HERE / 'source-contract.json').read_bytes())
    for name, record in contract['files'].items():
        relative = Path(name); target = (OWNER / relative).resolve()
        if relative.is_absolute() or '..' in relative.parts or not target.is_relative_to(OWNER):
            raise ValueError('unconfined upstream path')
        raw = target.read_bytes()
        if len(raw) != record['bytes'] or sha(raw) != record['sha256']:
            raise ValueError('upstream drift:' + name)
    inputs = load((PARENT / 'inputs.json').read_bytes()); parent = load((PARENT / 'results/study.json').read_bytes()); independent = load((PARENT / 'results/independent.json').read_bytes())
    if independent['status'] != 'PASS' or independent['study_sha256'] != sha((PARENT / 'results/study.json').read_bytes()):
        raise ValueError('parent independent gate differs')
    if len(inputs['cases']) != 144 or len(parent['cases']) != 144:
        raise ValueError('parent denominator differs')
    if len(inputs['cases']) != 144 or any(case != row['input'] for case, row in zip(inputs['cases'], parent['cases'])):
        raise ValueError('ordered exposed parent input differs')
    if sum(c['source_status'] == 'model_feasible' for c in inputs['cases']) != 114:
        raise ValueError('parent admission count differs')
    protocol = load((HERE / 'protocol.json').read_bytes())
    return protocol, inputs, parent

def checked(digest):
    raw = (HERE / 'freeze.json').read_bytes()
    if sha(raw) != digest: raise ValueError('external freeze differs')
    freeze = load(raw)
    if freeze['version'] != VERSION or set(freeze['files']) != set(FILES): raise ValueError('frozen closure differs')
    for name, expected in freeze['files'].items():
        if sha((HERE / name).read_bytes()) != expected: raise ValueError('frozen local drift:' + name)
    return sources()

def build(digest):
    import connector
    protocol, inputs, parent = checked(digest); prior = {r['case_id']: r for r in parent['cases']}; rows = []
    for case in inputs['cases']:
        for acceleration in protocol['acceleration_caps_rad_s2']:
            row = {'case_id': case['case_id'], 'input': case, 'acceleration_cap_rad_s2': acceleration}
            if case['source_status'] != 'model_feasible': row['status'] = 'source_not_admitted'
            else:
                try:
                    result = connector.build(case['parameters'], float(case['speed_m_s']), case['spacing_m'], acceleration, protocol['gates'])
                    row.update(status='ok', result=result)
                    if 'duration_s' in result:
                        old = prior[case['case_id']]['result']
                        row['matched_parent_difference'] = {'duration_change_s': result['duration_s'] - old['duration_s'], 'length_change_m': result['length_m'] - old['length_m'], 'energy_change_Wh': result['energy_Wh'] - old['energy_Wh']}
                except Exception as exc:
                    row.update(status='failed', retained_failure=type(exc).__name__ + ':' + str(exc))
            rows.append(row)
        print(case['case_id'], [r.get('result', {}).get('status', r['status']) for r in rows[-2:]], file=sys.stderr, flush=True)
    checked(digest)
    return {'version': VERSION, 'freeze_sha256': digest, 'source_contract_sha256': sha((HERE / 'source-contract.json').read_bytes()), 'cases': rows, 'physical_validation': False, 'independent_holdout': False, 'actuation_energy_included': False, 'control_authority': 'none', 'limits': protocol['limits']}

def audit(digest, study_sha):
    import audit as checker
    protocol, _, _ = checked(digest); raw = (HERE / 'results/study.json').read_bytes()
    if sha(raw) != study_sha: raise ValueError('external first study differs')
    result = checker.check(load(raw), protocol); checked(digest)
    return {'version': VERSION, 'freeze_sha256': digest, 'study_sha256': study_sha, **result}

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('action', choices=['seal', 'capture', 'audit', 'replay', 'audit-replay'])
    for name in ['freeze', 'study', 'audit']: parser.add_argument('--' + name + '-sha256')
    args = parser.parse_args()
    if args.action == 'seal':
        if (HERE / 'results').exists(): raise ValueError('first phase claim exists')
        sources(); print(exclusive(HERE / 'freeze.json', {'version': VERSION, 'files': {n: sha((HERE / n).read_bytes()) for n in FILES}})); return 0
    protocol, _, _ = checked(args.freeze_sha256)
    if args.action in ('capture', 'audit'):
        if args.action == 'audit' and sha((HERE / 'results/study.json').read_bytes()) != args.study_sha256: raise ValueError('external study differs before audit claim')
        exclusive(HERE / ('results/first-attempt.json' if args.action == 'capture' else 'results/first-audit-attempt.json'), {'action': args.action, 'freeze_sha256': args.freeze_sha256, 'study_sha256': args.study_sha256})
        result = build(args.freeze_sha256) if args.action == 'capture' else audit(args.freeze_sha256, args.study_sha256)
        print(exclusive(HERE / ('results/study.json' if args.action == 'capture' else 'results/independent.json'), result))
        if len(encoded(result)) > protocol['maximum_report_bytes']: raise ValueError('first report exceeds resource limit; bytes retained')
        return int(args.action == 'audit' and result['status'] != 'PASS')
    path = HERE / ('results/study.json' if args.action == 'replay' else 'results/independent.json'); raw = path.read_bytes()
    expected = args.study_sha256 if args.action == 'replay' else args.audit_sha256
    if sha(raw) != expected: raise ValueError('external first output differs')
    result = build(args.freeze_sha256) if args.action == 'replay' else audit(args.freeze_sha256, args.study_sha256)
    if raw != encoded(result): raise ValueError('byte-exact replay differs')
    print('PASS exact ' + args.action + ' ' + sha(raw)); return 0

if __name__ == '__main__': raise SystemExit(main())
