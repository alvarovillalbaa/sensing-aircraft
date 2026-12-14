"""Frozen source-bound inverse mechanics capture and read-only exact replay."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent; OWNER = HERE.parents[1]; PARENT = OWNER / 'successors/smooth-bank-v1'
VERSION = 'ae01/attitude-inertia/1.0.0'
FILES = ('README.md', 'reference.md', 'protocol.json', 'source-contract.json', 'development.json', 'deviation.json', 'dynamics.py', 'reference.py', 'audit.py', 'study.py', 'tests/unit/test_attitude.py')

def sha(raw): return hashlib.sha256(raw).hexdigest()
def encoded(value): return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()
def load(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result: raise ValueError('duplicate JSON key:' + key)
            result[key] = value
        return result
    def bad(value): raise ValueError('nonfinite JSON:' + value)
    result = json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)
    def finite(value):
        if isinstance(value, float) and not math.isfinite(value): raise ValueError('nonfinite JSON float')
        if isinstance(value, dict):
            for item in value.values(): finite(item)
        elif isinstance(value, list):
            for item in value: finite(item)
    finite(result); return result
def exclusive(path, value):
    path.parent.mkdir(parents=True, exist_ok=True); raw = encoded(value)
    with path.open('xb') as stream: stream.write(raw)
    return sha(raw)

def sources():
    contract = load((HERE / 'source-contract.json').read_bytes())
    for name, record in contract['files'].items():
        relative = Path(name); path = (OWNER / relative).resolve()
        if relative.is_absolute() or '..' in relative.parts or not path.is_relative_to(OWNER): raise ValueError('unconfined upstream path')
        raw = path.read_bytes()
        if len(raw) != record['bytes'] or sha(raw) != record['sha256']: raise ValueError('upstream drift:' + name)
    parent = load((PARENT / 'results/study.json').read_bytes()); audit = load((PARENT / 'results/independent.json').read_bytes())
    if parent['version'] != 'ae01/smooth-bank/1.0.0' or audit['status'] != 'PASS' or audit['study_sha256'] != sha((PARENT / 'results/study.json').read_bytes()): raise ValueError('parent scientific gate differs')
    if len(parent['cases']) != 288 or sum(r['status'] == 'source_not_admitted' for r in parent['cases']) != 60: raise ValueError('parent denominator differs')
    if any(r['status'] != 'ok' or r['result']['status'] != 'model_supported' for r in parent['cases'] if r['status'] != 'source_not_admitted'): raise ValueError('parent path not admitted')
    return load((HERE / 'protocol.json').read_bytes()), parent

def checked(digest):
    raw = (HERE / 'freeze.json').read_bytes()
    if sha(raw) != digest: raise ValueError('external freeze differs')
    freeze = load(raw)
    if freeze['version'] != VERSION or set(freeze['files']) != set(FILES): raise ValueError('frozen closure differs')
    for name, expected in freeze['files'].items():
        if sha((HERE / name).read_bytes()) != expected: raise ValueError('frozen local drift:' + name)
    return sources()

def build(digest):
    import dynamics
    protocol, parent = checked(digest); rows = []
    for index, source in enumerate(parent['cases']):
        for profile in protocol['inertia_profiles']:
            row = {'case_id': source['case_id'], 'acceleration_cap_rad_s2': source['acceleration_cap_rad_s2'], 'inertia_profile_id': profile['id'], 'parent_row_sha256': sha(encoded(source))}
            if source['status'] == 'source_not_admitted': row['status'] = 'source_not_admitted'
            else:
                try: row.update(status='ok', result=dynamics.analyse(source, profile, protocol))
                except Exception as exc: row.update(status='failed', retained_failure=type(exc).__name__ + ':' + str(exc))
            rows.append(row)
        if index % 12 == 0: print('processed source rows', index + 1, 'of288', file=sys.stderr, flush=True)
    checked(digest)
    return {'version': VERSION, 'freeze_sha256': digest, 'source_contract_sha256': sha((HERE / 'source-contract.json').read_bytes()), 'cases': rows, 'physical_validation': False, 'independent_holdout': False, 'actuator_electrical_energy_identified': False, 'control_authority': 'none', 'limits': protocol['limits']}

def audit(digest, study_sha):
    import audit as checker
    protocol, _ = checked(digest); raw = (HERE / 'results/study.json').read_bytes()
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
    protocol, _ = checked(args.freeze_sha256)
    if args.action in ('capture', 'audit'):
        if args.action == 'audit' and sha((HERE / 'results/study.json').read_bytes()) != args.study_sha256: raise ValueError('external study differs before audit claim')
        exclusive(HERE / ('results/first-attempt.json' if args.action == 'capture' else 'results/first-audit-attempt.json'), {'action': args.action, 'freeze_sha256': args.freeze_sha256, 'study_sha256': args.study_sha256})
        result = build(args.freeze_sha256) if args.action == 'capture' else audit(args.freeze_sha256, args.study_sha256)
        print(exclusive(HERE / ('results/study.json' if args.action == 'capture' else 'results/independent.json'), result))
        if len(encoded(result)) > protocol['maximum_report_bytes']: raise ValueError('first report exceeds resource limit; bytes retained')
        return int(args.action == 'audit' and result['status'] != 'PASS')
    path = HERE / ('results/study.json' if args.action == 'replay' else 'results/independent.json'); raw = path.read_bytes()
    if sha(raw) != (args.study_sha256 if args.action == 'replay' else args.audit_sha256): raise ValueError('external first output differs')
    result = build(args.freeze_sha256) if args.action == 'replay' else audit(args.freeze_sha256, args.study_sha256)
    if raw != encoded(result): raise ValueError('byte-exact replay differs')
    print('PASS exact ' + args.action + ' ' + sha(raw)); return 0

if __name__ == '__main__': raise SystemExit(main())
