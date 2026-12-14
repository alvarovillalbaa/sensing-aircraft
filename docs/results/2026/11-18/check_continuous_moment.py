"""Postcapture refusal controls, FND envelopes and exact presentation readback.

This file is outside the scientific freeze. It changes no model or threshold.
"""
import argparse
from collections import Counter
from copy import deepcopy
import csv
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
STAGE = OWNER / 'successors/continuous-moment-v1'
FREEZE = 'd75df53e4d1b6225321ecc4d09ab04da5e47f3ecc563bc68bd0ba22e37606dd6'
STUDY = 'f16f6c8beef49828c2ad6b549f525ff575751f1950df8dd5eec09abec9d48600'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write('\n')


def csv_table(name, rows):
    with (OUT / name).open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (OUT / name).open(newline='') as stream:
        observed = list(csv.DictReader(stream))
    expected = [{key: str(value) for key, value in row.items()} for row in rows]
    assert observed == expected, name
    return {'rows': len(rows), 'cells_reopened': sum(map(len, expected)), 'sha256': sha(OUT / name)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['refusals', 'fnd', 'presentation'])
    args = parser.parse_args()
    assert sha(STAGE / 'freeze.json') == FREEZE and sha(STAGE / 'results/study.json') == STUDY
    sys.path.insert(0, str(STAGE))
    import study
    protocol, mechanics, paths, alignment = study.checked(FREEZE)
    report = study.load(STAGE / 'results/study.json')
    independent = study.load(STAGE / 'results/independent.json')
    assert independent['status'] == 'PASS' and independent['study_sha256'] == STUDY
    before = {str(p.relative_to(STAGE)): (sha(p), str(p.stat().st_mtime_ns))
              for p in STAGE.rglob('*') if p.is_file() and '__pycache__' not in p.parts}

    if args.mode == 'refusals':
        checks = []

        def denied(name, fn):
            try:
                fn()
            except (ValueError, KeyError) as exc:
                checks.append({'mutation': name, 'denied': True, 'exception': type(exc).__name__, 'reason': str(exc)})
            else:
                raise AssertionError('Undenied mutation: ' + name)

        variants = []

        def variant(name, change):
            bad = deepcopy(report)
            change(bad)
            variants.append((name, bad))

        variant('phase_job_removed', lambda v: v['jobs'].pop())
        variant('source_case_removed', lambda v: v['cases'].pop())
        variant('executed_coefficient_changed', lambda v: v['jobs'][0]['parameters'].__setitem__(0, '0'))
        variant('physical_validation_promoted', lambda v: v.__setitem__('physical_validation', True))
        variant('actuator_allocation_promoted', lambda v: v.__setitem__('actuator_allocation_identified', True))
        variant('electrical_energy_invented', lambda v: v.__setitem__('actuator_electrical_energy_Wh', 0))
        for name, bad in variants:
            denied(name, lambda bad=bad: study.audit_payload(bad, protocol, mechanics, paths, alignment))
        for name, change in [
            ('dyadic_leaf_removed', lambda j: j['leaves'].pop(0)),
            ('upper_bound_narrowed_to_zero', lambda j: j['peak_bounds'][0].__setitem__(1, '0')),
            ('witness_outside_phase', lambda j: j['witness_u'].__setitem__(0, '2')),
        ]:
            bad = deepcopy(report['jobs'][0]); change(bad)
            denied(name, lambda bad=bad: study.audit_worker((bad, protocol['proof'])))
        write('continuous-moment-refusals.json', {
            'status': 'PASS', 'negative_payloads': len(checks), 'checks': checks,
            'scope': 'Six immediate complete-report admission failures and three first-job certificate failures; first full independent audit covers all1072 jobs. No source mutation or claim that these probes check every metadata field.'})

    elif args.mode == 'fnd':
        sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
        from research_contracts import validate
        envelopes = []
        limits = [
            'All source paths and inertias were exposed; no new observation or independent physical confirmation.',
            'Bounds concern the exact real extension of executed binary64 coefficients and this fixed prescribed lift-aligned rigid body.',
            'Independent interval reconstruction shares the written closed-moment derivation and AD rules; no full machine-checked formal proof.',
            'Net external moment requirements do not identify aerodynamic contributions, actuator allocation, electrical energy, physical capacity or tracking.',
            'Parent propulsion energy and signed/positive work are unchanged; no whole-mission reranking, hardware action or flight authority.',
            'FND validates structure and raw-byte integrity, not scientific truth or physical qualification.',
            'Existing local runtimes only; current source export and fresh-install proof are not executed under the failed Storage Guard.'
        ]
        for label, file, schema in [('study', 'study.json', 'ae01/continuous-moment-study/1.0.0'),
                                    ('audit', 'independent.json', 'ae01/continuous-moment-audit/1.0.0')]:
            obj = {'schema_version': '0.1.0', 'artifact_id': 'ae01-continuous-moment-v1-' + label,
                   'artifact_type': 'ContinuousNetMomentEnvelope' if label == 'study' else 'ContinuousNetMomentAudit',
                   'project_id': 'AE-01', 'producer_version': '1.0.0', 'evidence_class': 'derived',
                   'payload_path': 'successors/continuous-moment-v1/results/' + file,
                   'payload_sha256': sha(STAGE / 'results' / file), 'payload_schema': schema,
                   'units': {'moment': 'N m', 'normalized_phase_time': 'dimensionless'},
                   'provenance': {'created_at': datetime.now(timezone.utc).isoformat(),
                                  'producer_revision': 'sha256:' + sha(STAGE / 'study.py'),
                                  'source_refs': ['urn:sha256:' + FREEZE, 'urn:sha256:' + sha(STAGE / 'source-contract.json')],
                                  'parent_artifact_ids': ['ae01-lift-aligned-attitude-v1']},
                   'limitations': limits}
            errors = validate(obj, 'artifact', root=OWNER)
            assert not errors, errors
            name = 'continuous-moment-' + label + '.artifact.json'
            write(name, obj); envelopes.append({'path': name, 'sha256': sha(OUT / name)})
        checks = []
        for key, value in [('payload_sha256', '0' * 64), ('payload_path', '../escape.json'), ('schema_version', '99')]:
            bad = deepcopy(obj); bad[key] = value
            errors = validate(bad, 'artifact', root=OWNER)
            assert errors
            checks.append({'mutation': key, 'denied': True, 'errors': errors})
        write('continuous-moment-fnd.json', {'status': 'PASS', 'envelopes': envelopes, 'tamper_denials': checks,
              'runtime': sys.version, 'base_python311_FND_executed': False, 'new_dependencies_or_environments': 0})

    else:
        admitted = [r for r in report['cases'] if r['status'] == 'ENCLOSED']
        case_rows = []
        for r in report['cases']:
            row = {k: r[k] for k in ['case_id', 'acceleration_cap_rad_s2', 'inertia_profile_id', 'status']}
            row['width_diagnostic'] = r.get('width_diagnostic', 'not_admitted')
            for axis, name in enumerate(['Mx', 'My', 'Mz', 'norm']):
                row[name + '_lower_Nm'] = r['peak_bounds'][axis][0] if r['status'] == 'ENCLOSED' else ''
                row[name + '_upper_Nm'] = r['peak_bounds'][axis][1] if r['status'] == 'ENCLOSED' else ''
                row[name + '_legacy_sampled_Nm'] = r['legacy_sampled_peaks_Nm'][axis] if r['status'] == 'ENCLOSED' else ''
                row[name + '_legacy_relation'] = r['legacy_peak_relations'][axis] if r['status'] == 'ENCLOSED' else 'not_admitted'
            case_rows.append(row)
        job_rows = []
        for j in report['jobs']:
            row = {'job_id': j['job_id'], 'kind': 'ramp' if j['parameters'][0] != j['parameters'][1] else 'constant_bank',
                   **dict(zip(['bank_from_rad_exact', 'bank_to_rad_exact', 'duration_s_exact', 'speed_m_s_exact',
                               'gravity_m_s2_exact', 'Ix_kg_m2_exact', 'Iy_kg_m2_exact', 'Iz_kg_m2_exact'], j['parameters'])),
                   'leaf_count': len(j['leaves']), 'width_diagnostic': j['width_diagnostic']}
            for axis, name in enumerate(['Mx', 'My', 'Mz', 'norm']):
                row[name + '_lower_Nm'], row[name + '_upper_Nm'] = j['peak_bounds'][axis]
                row[name + '_witness_u_exact'] = j['witness_u'][axis]
            job_rows.append(row)
        tables = {name: csv_table(name, rows) for name, rows in [
            ('continuous-moment-cases.csv', case_rows), ('continuous-moment-jobs.csv', job_rows)]}
        summaries = []
        for axis, name in enumerate(report['net_moment_quantities']):
            def deficit(r):
                lo = F(r['peak_bounds'][axis][0]); old = F.from_float(r['legacy_sampled_peaks_Nm'][axis])
                return (lo - old) / lo if lo else F(0)
            worst = max(admitted, key=deficit)
            summaries.append({'quantity': name, 'legacy_relations': dict(Counter(r['legacy_peak_relations'][axis] for r in admitted)),
                'minimum_case_peak_lower_Nm': min((r['peak_bounds'][axis][0] for r in admitted), key=F),
                'maximum_case_peak_upper_Nm': max((r['peak_bounds'][axis][1] for r in admitted), key=F),
                'maximum_lower_witness_deficit_fraction_exact': str(deficit(worst)),
                'maximum_lower_witness_deficit_percent_display': float(100 * deficit(worst)),
                'worst_case': {**{k: worst[k] for k in ['case_id', 'acceleration_cap_rad_s2', 'inertia_profile_id']},
                               'legacy_sampled_peak_Nm': worst['legacy_sampled_peaks_Nm'][axis],
                               'continuous_peak_bounds_Nm': worst['peak_bounds'][axis]},
                'maximum_case_relative_width_display': max(float((F(r['peak_bounds'][axis][1]) - F(r['peak_bounds'][axis][0])) / F(r['peak_bounds'][axis][0])) for r in admitted)})
        write('continuous-moment-numerical-summary.json', {'status': 'PASS', 'study_sha256': STUDY,
              'independent_sha256': sha(STAGE / 'results/independent.json'),
              'case_status': dict(Counter(r['status'] for r in report['cases'])),
              'job_width_status': dict(Counter(j['width_diagnostic'] for j in report['jobs'])),
              'case_width_status': dict(Counter(r['width_diagnostic'] for r in admitted)),
              'leaf_cells': sum(len(j['leaves']) for j in report['jobs']), 'quantities': summaries,
              'CSV_tables': tables, 'physical_uncertainty_bounds': False, 'new_measurements': 0,
              'actuator_electrical_energy_Wh': None, 'parent_propulsion_energy_modified': False,
              'scalar_work_reintegrated': False})
    assert before == {str(p.relative_to(STAGE)): (sha(p), str(p.stat().st_mtime_ns))
                      for p in STAGE.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    print('PASS', args.mode, flush=True)


if __name__ == '__main__':
    main()
