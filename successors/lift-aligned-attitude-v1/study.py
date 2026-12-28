"""Exclusive composition capture with immutable source/work references and replay."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent; OWNER = HERE.parents[1]
MECHANICS = OWNER / 'successors/attitude-inertia-v1'; PATHS = OWNER / 'successors/smooth-bank-v1'
VERSION = 'ae01/lift-aligned-attitude/1.0.0'
FILES = ('README.md', 'reference.md', 'protocol.json', 'source-contract.json', 'development.json', 'deviation.json', 'alignment.py', 'independent.py', 'audit.py', 'study.py', 'tests/unit/test_alignment.py')

def sha(raw): return hashlib.sha256(raw).hexdigest()
def encoded(value): return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()
def load(raw):
    def pairs(items):
        d = {}
        for key, value in items:
            if key in d: raise ValueError('duplicate JSON key:' + key)
            d[key] = value
        return d
    def bad(value): raise ValueError('nonfinite JSON:' + value)
    d = json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)
    def finite(value):
        if isinstance(value, float) and not math.isfinite(value): raise ValueError('nonfinite JSON float')
        if isinstance(value, dict):
            for item in value.values(): finite(item)
        elif isinstance(value, list):
            for item in value: finite(item)
    finite(d); return d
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
    mechanics = load((MECHANICS / 'results/study.json').read_bytes()); paths = load((PATHS / 'results/study.json').read_bytes())
    for directory, version in [(MECHANICS, 'ae01/attitude-inertia/1.0.0'), (PATHS, 'ae01/smooth-bank/1.0.0')]:
        report = load((directory / 'results/study.json').read_bytes()); audit = load((directory / 'results/independent.json').read_bytes())
        if report['version'] != version or audit['status'] != 'PASS' or audit['study_sha256'] != sha((directory / 'results/study.json').read_bytes()): raise ValueError('upstream scientific gate differs')
    if len(mechanics['cases']) != 576 or len(paths['cases']) != 288: raise ValueError('upstream denominator differs')
    index = {(r['case_id'], r['acceleration_cap_rad_s2']): r for r in paths['cases']}
    if len(index) != 288: raise ValueError('duplicate source path')
    for row in mechanics['cases']:
        source = index[row['case_id'], row['acceleration_cap_rad_s2']]
        if row['parent_row_sha256'] != sha(encoded(source)): raise ValueError('mechanical/path identity differs')
    if sum(r['status'] == 'source_not_admitted' for r in mechanics['cases']) != 120: raise ValueError('source exclusion denominator differs')
    return load((HERE / 'protocol.json').read_bytes()), mechanics, paths

def checked(digest):
    raw = (HERE / 'freeze.json').read_bytes()
    if sha(raw) != digest: raise ValueError('external freeze differs')
    freeze = load(raw)
    if freeze['version'] != VERSION or set(freeze['files']) != set(FILES): raise ValueError('frozen closure differs')
    for name, expected in freeze['files'].items():
        if sha((HERE / name).read_bytes()) != expected: raise ValueError('local frozen drift:' + name)
    return sources()

def build(digest):
    import alignment
    protocol, mechanics, paths = checked(digest); index = {(r['case_id'], r['acceleration_cap_rad_s2']): r for r in paths['cases']}; rows = []
    for i, parent in enumerate(mechanics['cases']):
        source = index[parent['case_id'], parent['acceleration_cap_rad_s2']]
        row = {k: parent[k] for k in ['case_id', 'acceleration_cap_rad_s2', 'inertia_profile_id']}
        row.update(mechanical_parent_row_sha256=sha(encoded(parent)), path_parent_row_sha256=sha(encoded(source)))
        if parent['status'] == 'source_not_admitted': row['status'] = 'source_not_admitted'
        else:
            try: row.update(status='ok', result=alignment.analyse(parent, source, protocol))
            except Exception as exc: row.update(status='failed', retained_failure=type(exc).__name__ + ':' + str(exc))
        rows.append(row)
        if i % 48 == 0: print('processed mechanical rows', i + 1, 'of576', file=sys.stderr, flush=True)
    checked(digest)
    return {'version': VERSION, 'freeze_sha256': digest, 'source_contract_sha256': sha((HERE / 'source-contract.json').read_bytes()), 'cases': rows, 'physical_validation': False, 'independent_holdout': False, 'scalar_work_reintegrated': False, 'control_authority': 'none', 'limits': protocol['limits']}

def audit(digest, study_sha):
    import audit as checker
    protocol, _, _ = checked(digest); raw = (HERE / 'results/study.json').read_bytes()
    if sha(raw) != study_sha: raise ValueError('external first study differs')
    result = checker.check(load(raw), protocol); checked(digest)
    return {'version': VERSION, 'freeze_sha256': digest, 'study_sha256': study_sha, **result}

def main():
    p = argparse.ArgumentParser(); p.add_argument('action', choices=['seal', 'capture', 'audit', 'replay', 'audit-replay'])
    for name in ['freeze', 'study', 'audit']: p.add_argument('--' + name + '-sha256')
    a = p.parse_args()
    if a.action == 'seal':
        if (HERE / 'results').exists(): raise ValueError('first phase claim exists')
        sources(); print(exclusive(HERE / 'freeze.json', {'version': VERSION, 'files': {n: sha((HERE / n).read_bytes()) for n in FILES}})); return 0
    protocol, _, _ = checked(a.freeze_sha256)
    if a.action in ('capture', 'audit'):
        if a.action == 'audit' and sha((HERE / 'results/study.json').read_bytes()) != a.study_sha256: raise ValueError('external study differs before audit claim')
        exclusive(HERE / ('results/first-attempt.json' if a.action == 'capture' else 'results/first-audit-attempt.json'), {'action': a.action, 'freeze_sha256': a.freeze_sha256, 'study_sha256': a.study_sha256})
        result = build(a.freeze_sha256) if a.action == 'capture' else audit(a.freeze_sha256, a.study_sha256)
        print(exclusive(HERE / ('results/study.json' if a.action == 'capture' else 'results/independent.json'), result))
        if len(encoded(result)) > protocol['maximum_report_bytes']: raise ValueError('first report exceeds resource budget;bytes retained')
        return int(a.action == 'audit' and result['status'] != 'PASS')
    path = HERE / ('results/study.json' if a.action == 'replay' else 'results/independent.json'); raw = path.read_bytes()
    if sha(raw) != (a.study_sha256 if a.action == 'replay' else a.audit_sha256): raise ValueError('external first output differs')
    result = build(a.freeze_sha256) if a.action == 'replay' else audit(a.freeze_sha256, a.study_sha256)
    if raw != encoded(result): raise ValueError('byte-exact replay differs')
    print('PASS exact ' + a.action + ' ' + sha(raw)); return 0

if __name__ == '__main__': raise SystemExit(main())
