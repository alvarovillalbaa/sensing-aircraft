"""Independent lift composition, momentum derivatives and exact inherited packets."""
from collections import Counter
from fractions import Fraction as F
import math
import independent as ref

SCALARS = ['principal_inertias_kg_m2_exact', 'work_totals', 'endpoint_rotational_energy_change_J', 'positive_work_roll_only_total_J', 'sampled_max_moment_norm_Nm', 'sampled_max_abs_power_W', 'sampled_max_kinetic_energy_J', 'held_bank_counterexample_phases', 'actuator_electrical_energy_Wh', 'parent_propulsion_energy_modified', 'physical_validation', 'inertias_identified', 'sampled_peak_is_continuous_upper_bound']
VECTORS = {'initial_omega_rad_s', 'final_omega_rad_s', 'sampled_max_moment_witness_Nm', 'held_bank_roll_moment_Nm'}

class Checks:
    def __init__(self): self.counts = Counter(); self.errors = []
    def gate(self, value, group, label):
        self.counts[group] += 1
        if not value: self.errors.append(label)
    def near(self, a, b, tolerance, group, label): self.gate(type(a) in (int, float) and math.isfinite(a) and math.isfinite(b) and abs(a - b) <= tolerance, group, label)

def old_point(segment, u, speed, gravity, principal):
    beta, p, a = ref.state(segment, u); sn, cs = math.sin(beta), math.cos(beta); w = gravity * sn / (speed * cs); wd = gravity * p / (speed * cs * cs)
    v = [p, w * sn, w * cs]; ad = [a, wd * sn + w * p * cs, wd * cs - w * p * sn]; ix, iy, iz = principal; x, y, z = v
    M = [ix * ad[0] + (iz - iy) * y * z, iy * ad[1] + (ix - iz) * z * x, iz * ad[2] + (iy - ix) * x * y]
    return {'omega_rad_s': v, 'alpha_body_rad_s2': ad, 'moment_Nm': M, 'kinetic_energy_J': math.fsum(i * x * x for i, x in zip(principal, v)) / 2, 'power_W': math.fsum(m * x for m, x in zip(M, v))}

def phase(row, old, segment, source, principal, protocol, ck, controls):
    import study
    gates = protocol['gates']; mass = float(source['input']['parameters']['mass_kg']); gravity = float(source['input']['parameters']['gravity_m_s2']); speed = source['result']['airspeed_m_s']; label = source['case_id'] + '/' + str(old['phase_index'])
    ck.gate(row['phase_index'] == old['phase_index'] and row['label'] == old['label'] and row['parent_phase_sha256'] == study.sha(study.encoded(old)), 'exact_parent_binding_predicates', label + ':phase binding')
    ck.gate(row['inherited_scalar_packet_sha256'] == study.sha(study.encoded({k: v for k, v in old.items() if k not in VECTORS})), 'exact_scalar_invariance_predicates', label + ':inherited scalar packet')
    for new_key, old_key in [('corrected_initial_omega_rad_s', 'initial_omega_rad_s'), ('corrected_final_omega_rad_s', 'final_omega_rad_s'), ('corrected_sampled_moment_witness_Nm', 'sampled_max_moment_witness_Nm')]:
        expected = [-old[old_key][0], -old[old_key][1], old[old_key][2]]
        ck.gate(study.encoded(row[new_key]) == study.encoded(expected), 'exact_vector_mapping_predicates', label + ':' + new_key)
    expected_hold = None if old['held_bank_roll_moment_Nm'] is None else -old['held_bank_roll_moment_Nm']
    ck.gate(row['corrected_held_bank_roll_moment_Nm'] == expected_hold and row['scalar_work_reintegrated'] is False and row['sampled_peak_is_continuous_upper_bound'] is False, 'exact_vector_mapping_predicates', label + ':hold/null/peak semantics')
    compatible = segment['bank_from_rad'] == segment['bank_to_rad'] == 0.
    ck.gate(row['old_lift_composition_compatible_continuously'] == compatible, 'analytic_composition_predicates', label + ':whole-phase zero-bank condition')
    if not controls: return {'old_incompatible': not compatible}
    maximum_old = maximum_new = maximum_newton = 0.
    for j in range(protocol['nodes_per_phase']):
        u = j / (protocol['nodes_per_phase'] - 1); beta, _, _ = ref.state(segment, u); prior = old_point(segment, u, speed, gravity, principal)
        for heading in protocol['heading_probes_rad']:
            lift, required = ref.force(beta, heading, mass, gravity, speed, -1); old_lift, _ = ref.force(beta, heading, mass, gravity, speed, 1)
            residual = math.hypot(*(a - b for a, b in zip(lift, required))); old_residual = math.hypot(*(a - b for a, b in zip(old_lift, required)))
            maximum_new = max(maximum_new, residual); maximum_old = max(maximum_old, old_residual)
            ck.gate(residual <= gates['force_balance_N'], 'independent_force_predicates', label + ':lift direction')
            ck.near(old_residual, 2 * mass * gravity * abs(math.tan(beta)), gates['old_force_discrepancy_identity_N'], 'independent_force_predicates', label + ':old opposing-force identity')
            current = ref.moment(segment, u, speed, gravity, principal, heading)
            for key, tolerance in [('omega_rad_s', gates['angular_rate_rad_s']), ('alpha_body_rad_s2', gates['angular_acceleration_rad_s2']), ('moment_Nm', gates['moment_Nm'])]:
                expected = [-prior[key][0], -prior[key][1], prior[key][2]]
                for a, b in zip(current[key], expected): ck.near(a, b, tolerance, 'independent_momentum_frame_comparisons', label + ':' + key)
            for key, tolerance in [('kinetic_energy_J', gates['kinetic_energy_J']), ('power_W', gates['power_W'])]: ck.near(current[key], prior[key], tolerance, 'independent_scalar_covariance_comparisons', label + ':' + key)
    witness = row['old_force_discrepancy_witness']; beta, _, _ = ref.state(segment, witness['u']); ck.near(witness['source_bank_rad'], beta, 1e-12, 'independent_force_predicates', label + ':witness bank')
    lift, required = ref.force(beta, witness['heading_rad'], mass, gravity, speed, -1); old_lift, _ = ref.force(beta, witness['heading_rad'], mass, gravity, speed, 1)
    for key, expected in [('aligned_lift_N', lift), ('required_lift_N', required), ('old_lift_N', old_lift)]:
        for a, b in zip(witness[key], expected): ck.near(a, b, gates['force_balance_N'], 'independent_force_predicates', label + ':' + key)
    ck.near(witness['old_force_discrepancy_norm_N'], maximum_old, gates['force_balance_N'], 'independent_force_predicates', label + ':reported old witness maximum')
    ck.gate(compatible or maximum_old > gates['force_balance_N'], 'independent_force_predicates', label + ':retained nonzero-bank incompatibility')
    for key, tolerance in [('maximum_aligned_force_residual_N', gates['force_balance_N']), ('maximum_newton_residual_N', gates['force_balance_N']), ('maximum_old_discrepancy_identity_residual_N', gates['old_force_discrepancy_identity_N'])]: ck.gate(0 <= row[key] <= tolerance, 'reported_residual_predicates', label + ':' + key)
    for key, tolerance in [('omega_rad_s', gates['angular_rate_rad_s']), ('alpha_body_rad_s2', gates['angular_acceleration_rad_s2']), ('moment_Nm', gates['moment_Nm']), ('kinetic_energy_J', gates['kinetic_energy_J']), ('power_W', gates['power_W'])]: ck.gate(0 <= row['maximum_covariance_residual_by_quantity'][key] <= tolerance, 'reported_residual_predicates', label + ':covariance:' + key)
    witness_moment = ref.moment(segment, float(F(old['sampled_max_moment_witness_u_exact'])), speed, gravity, principal)
    for a, b in zip(row['corrected_sampled_moment_witness_Nm'], witness_moment['moment_Nm']): ck.near(a, b, gates['moment_Nm'], 'independent_momentum_frame_comparisons', label + ':corrected parent moment witness')
    return {'old_incompatible': not compatible, 'maximum_new_force_residual_N': maximum_new, 'maximum_old_force_discrepancy_N': maximum_old}

def check(report, protocol, controls=True):
    import study
    _, mechanics, paths = study.sources(); ck = Checks(); results = []
    ck.gate(report['version'] == study.VERSION and report['freeze_sha256'] == study.sha((study.HERE / 'freeze.json').read_bytes()) and report['source_contract_sha256'] == study.sha((study.HERE / 'source-contract.json').read_bytes()), 'frame_predicates', 'scientific binding')
    ck.gate(report['physical_validation'] is False and report['independent_holdout'] is False and report['scalar_work_reintegrated'] is False and report['control_authority'] == 'none' and report['limits'] == protocol['limits'], 'frame_predicates', 'report interpretation')
    ck.gate(len(report['cases']) == len(mechanics['cases']) == 576, 'frame_predicates', 'full denominator')
    path_index = {(row['case_id'], row['acceleration_cap_rad_s2']): row for row in paths['cases']}
    for row, parent in zip(report['cases'], mechanics['cases']):
        label = parent['case_id'] + '/' + str(parent['acceleration_cap_rad_s2']) + '/' + parent['inertia_profile_id']
        try:
            source = path_index[parent['case_id'], parent['acceleration_cap_rad_s2']]
            ck.gate(all(row[k] == parent[k] for k in ['case_id', 'acceleration_cap_rad_s2', 'inertia_profile_id']) and row['mechanical_parent_row_sha256'] == study.sha(study.encoded(parent)) and row['path_parent_row_sha256'] == study.sha(study.encoded(source)), 'exact_parent_binding_predicates', label + ':ordered source identity')
            if parent['status'] == 'source_not_admitted':
                ck.gate(row['status'] == 'source_not_admitted' and 'result' not in row, 'frame_predicates', label + ':source exclusion'); results.append({'identity': label, 'status': 'source_negative_retained'}); continue
            ck.gate(row['status'] == 'ok', 'frame_predicates', label + ':complete attempt'); value = row['result']; old = parent['result']; before = len(ck.errors)
            ck.gate(value['attitude'] == protocol['new_attitude'] and value['body_axes'] == protocol['body_axes'] and value['lift_axis_body'] == [0, 0, 1], 'frame_predicates', label + ':explicit lift/attitude contract')
            ck.gate(value['parent_scalar_packet_sha256'] == study.sha(study.encoded({k: old[k] for k in SCALARS})), 'exact_scalar_invariance_predicates', label + ':scalar source packet')
            ck.gate(value['actuator_electrical_energy_Wh'] is None and all(value[k] is False for k in ['parent_propulsion_energy_modified', 'scalar_work_reintegrated', 'physical_validation', 'inertias_identified', 'attitude_tracking_or_stability_validated', 'sampled_peak_is_continuous_upper_bound']), 'frame_predicates', label + ':physical/port/peak limits')
            ck.gate(len(value['phases']) == len(old['phases']) == len(source['result']['segments']), 'frame_predicates', label + ':full phase denominator')
            principal = [float(F(x)) for x in old['principal_inertias_kg_m2_exact']]
            phases = [phase(p, q, segment, source, principal, protocol, ck, controls) for p, q, segment in zip(value['phases'], old['phases'], source['result']['segments'])]
            results.append({'identity': label, 'status': 'verified' if len(ck.errors) == before else 'retained_denial', 'phase_count': len(phases), 'old_incompatible_phases': sum(p['old_incompatible'] for p in phases), 'maximum_new_force_residual_N': max((p.get('maximum_new_force_residual_N', 0.) for p in phases), default=0.), 'maximum_old_force_discrepancy_N': max((p.get('maximum_old_force_discrepancy_N', 0.) for p in phases), default=0.)})
        except Exception as exc: ck.errors.append(label + ':' + type(exc).__name__ + ':' + str(exc))
    return {'status': 'PASS' if not ck.errors else 'RETAINED_DENIALS', 'checks': sum(ck.counts.values()), 'checks_by_kind': dict(ck.counts), 'cases': results, 'errors': ck.errors, 'independent_force_and_momentum_controls': controls, 'inherited_work_reintegrated': False, 'physical_validation': False, 'formal_proof_checker': False}
