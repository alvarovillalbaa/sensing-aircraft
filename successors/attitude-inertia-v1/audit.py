"""Independent principal-inertia, frame, sampled requirement and work checks."""
from collections import Counter
from fractions import Fraction as F
import math
import reference

class Checks:
    def __init__(self): self.counts = Counter(); self.errors = []
    def gate(self, value, group, label):
        self.counts[group] += 1
        if not value: self.errors.append(label)
    def near(self, actual, expected, tolerance, group, label):
        self.gate(type(actual) in (int, float) and math.isfinite(actual) and math.isfinite(expected) and abs(actual - expected) <= tolerance, group, label)

def history(result, source, profile, protocol, ck):
    mass = F(source['input']['parameters']['mass_kg']); principal_exact = [mass * F(x) for x in profile['squared_radii_m2']]
    ck.gate(result['principal_inertias_kg_m2_exact'] == list(map(str, principal_exact)) and all(x > 0 for x in principal_exact) and all(2 * x <= sum(principal_exact) for x in principal_exact), 'exact_inertia_predicates', 'authored realizable principal inertia')
    ck.gate(result['actuator_electrical_energy_Wh'] is None and result['parent_propulsion_energy_modified'] is False and result['physical_validation'] is False and result['inertias_identified'] is False and result['sampled_peak_is_continuous_upper_bound'] is False, 'frame_predicates', 'history interpretation')
    path = source['result']; segments = path['segments']; principal = list(map(float, principal_exact)); speed = path['airspeed_m_s']; gravity = float(source['input']['parameters']['gravity_m_s2']); gates = protocol['gates']
    ck.gate(len(result['phases']) == len(segments), 'frame_predicates', 'complete phase denominator')
    phase_variations = []; phase_maxima = []; held = 0; endpoint_changes = []
    for index, (row, segment) in enumerate(zip(result['phases'], segments)):
        label = source['case_id'] + '/' + profile['id'] + '/' + str(index)
        ck.gate(row['phase_index'] == index and row['label'] == segment['label'] and row['duration_s'] == segment['duration_s'] and row['sampled_peak_is_continuous_upper_bound'] is False, 'frame_predicates', label + ':phase identity')
        first = reference.matrix_point(segment, 0., speed, gravity, principal); last = reference.matrix_point(segment, 1., speed, gravity, principal)
        for key, expected in [('initial_omega_rad_s', first['omega_rad_s']), ('final_omega_rad_s', last['omega_rad_s'])]:
            for actual, value in zip(row[key], expected): ck.near(actual, value, gates['frame_angular_rate_rad_s'], 'frame_transform_comparisons', label + ':' + key)
        for key, value in [('initial_kinetic_energy_J', first['kinetic_energy_J']), ('final_kinetic_energy_J', last['kinetic_energy_J'])]: ck.near(row[key], value, gates['frame_kinetic_energy_J'], 'frame_transform_comparisons', label + ':' + key)
        for j in range(protocol['independent_frame_nodes_per_phase']):
            u = j / (protocol['independent_frame_nodes_per_phase'] - 1)
            transformed = reference.matrix_point(segment, u, speed, gravity, principal)
            phi, p, a, w, wd = reference.rates(segment, u, speed, gravity)
            sn, cs = math.sin(phi), math.cos(phi); q, r = w * sn, w * cs; qd, rd = wd * sn + w * p * cs, wd * cs - w * p * sn
            moments = [principal[0] * a + (principal[2] - principal[1]) * q * r, principal[1] * qd + (principal[0] - principal[2]) * r * p, principal[2] * rd + (principal[1] - principal[0]) * p * q]
            for key, values, tol in [('omega_rad_s', [p, q, r], gates['frame_angular_rate_rad_s']), ('omega_dot_body_rad_s2', [a, qd, rd], gates['frame_angular_acceleration_rad_s2']), ('moment_Nm', moments, gates['frame_moment_Nm'])]:
                for actual, expected in zip(transformed[key], values): ck.near(actual, expected, tol, 'frame_transform_comparisons', label + ':' + key)
        n = protocol['primary_Simpson_subintervals'][-1]; points = reference.grid(segment, speed, gravity, principal, n)
        for subdivisions in protocol['primary_Simpson_subintervals']:
            stride = n // subdivisions; values = []
            for sign in [0, 1, -1]:
                terms = []
                for j in range(subdivisions + 1):
                    power = points[j * stride]['power_W']; value = power if sign == 0 else max(sign * power, 0.)
                    terms.append((1 if j in (0, subdivisions) else 4 if j % 2 else 2) * value)
                values.append(math.fsum(terms) * segment['duration_s'] / (3 * subdivisions))
            for key, expected in zip(['signed_J', 'positive_J', 'negative_magnitude_J'], values): ck.near(row['work'][str(subdivisions)][key], expected, gates['signed_phase_work_J'], 'independent_power_quadrature_comparisons', label + ':' + key)
            ck.near(row['work'][str(subdivisions)]['signed_J'], last['kinetic_energy_J'] - first['kinetic_energy_J'], gates['signed_phase_work_J'], 'endpoint_work_predicates', label + ':signed work versus endpoint energy')
        for key, expected in [('sampled_max_moment_norm_Nm', max(math.hypot(*v['moment_Nm']) for v in points)), ('sampled_max_abs_power_W', max(abs(v['power_W']) for v in points)), ('sampled_max_kinetic_energy_J', max(v['kinetic_energy_J'] for v in points))]: ck.near(row[key], expected, gates['frame_moment_Nm'], 'sampled_requirement_comparisons', label + ':' + key)
        for axis in range(3): ck.near(row['sampled_max_moment_components_abs_Nm'][axis], max(abs(v['moment_Nm'][axis]) for v in points), gates['frame_moment_Nm'], 'sampled_requirement_comparisons', label + ':component')
        witness = F(row['sampled_max_moment_witness_u_exact']); ck.gate(0 <= witness <= 1 and (witness * n).denominator == 1, 'exact_ledger_predicates', label + ':sample index')
        value = reference.matrix_point(segment, float(witness), speed, gravity, principal)
        for a0, b0 in zip(row['sampled_max_moment_witness_Nm'], value['moment_Nm']): ck.near(a0, b0, gates['frame_moment_Nm'], 'frame_transform_comparisons', label + ':reported witness')
        ck.near(math.hypot(*value['moment_Nm']), row['sampled_max_moment_norm_Nm'], gates['frame_moment_Nm'], 'sampled_requirement_comparisons', label + ':witness maximum')
        is_hold = segment['bank_from_rad'] == segment['bank_to_rad'] != 0.
        ck.gate(row['nonzero_held_bank'] == is_hold, 'frame_predicates', label + ':hold classification')
        if is_hold:
            ck.near(row['held_bank_roll_moment_Nm'], first['moment_Nm'][0], gates['frame_moment_Nm'], 'frame_transform_comparisons', label + ':nonzero hold moment')
            ck.gate(row['held_bank_roll_moment_Nm'] != 0. and first['omega_rad_s'][0] == 0., 'exact_ledger_predicates', label + ':zero roll-rate nonzero resultant moment'); held += 1
        else: ck.gate(row['held_bank_roll_moment_Nm'] is None, 'frame_predicates', label + ':no invented hold')
        delta = F(segment['bank_to_rad']) - F(segment['bank_from_rad']); D = F(segment['duration_s']); roll_only = principal_exact[0] * (F(15, 8) * delta / D) ** 2 / 2
        ck.near(row['positive_work_roll_only_J'], float(roll_only), gates['frame_kinetic_energy_J'], 'exact_ledger_predicates', label + ':roll-only primitive')
        ck.gate(0 <= row['maximum_power_identity_residual_W'] <= gates['instantaneous_power_identity_W'] and 0 <= row['maximum_gyroscopic_power_residual_W'] <= gates['instantaneous_power_identity_W'], 'power_identity_predicates', label + ':pointwise energy identities')
        variations = [reference.variation(segment, speed, gravity, principal, sub) for sub in protocol['independent_energy_variation_subintervals']]
        for key in ['positive_J', 'negative_magnitude_J']:
            ck.near(variations[-1][key], row['work'][str(n)][key], gates['independent_work_variation_J'], 'independent_energy_variation_comparisons', label + ':' + key)
            ck.near(variations[0][key], variations[-1][key], gates['independent_work_variation_J'], 'independent_energy_variation_comparisons', label + ':variation refinement')
            ck.near(row['work'][str(protocol['primary_Simpson_subintervals'][0])][key], row['work'][str(n)][key], gates['positive_negative_work_refinement_J'], 'independent_power_quadrature_comparisons', label + ':primary refinement')
        phase_variations.append(variations[-1]); phase_maxima.append(max(math.hypot(*p['moment_Nm']) for p in points))
        endpoint_changes.append(F(row['final_kinetic_energy_J']) - F(row['initial_kinetic_energy_J']))
    ck.gate(sum(endpoint_changes, F(0)) == 0 and result['endpoint_rotational_energy_change_J'] == 0., 'exact_ledger_predicates', 'connector endpoint kinetic energy telescopes exactly')
    for n in protocol['primary_Simpson_subintervals']:
        for key in ['signed_J', 'positive_J', 'negative_magnitude_J']:
            expected = math.fsum(p['work'][str(n)][key] for p in result['phases']); ck.gate(result['work_totals'][str(n)][key] == expected, 'exact_ledger_predicates', 'literal phase aggregation')
        ck.near(result['work_totals'][str(n)]['signed_J'], 0., gates['signed_connector_work_J'], 'endpoint_work_predicates', 'zero signed connector work')
    fine = str(protocol['primary_Simpson_subintervals'][-1])
    for key in ['positive_J', 'negative_magnitude_J']:
        expected = math.fsum(p[key] for p in phase_variations)
        ck.near(result['work_totals'][fine][key], expected, gates['independent_connector_work_variation_J'], 'independent_energy_variation_comparisons', 'connector work variation')
    ck.gate(result['held_bank_counterexample_phases'] == held, 'exact_ledger_predicates', 'complete held-bank counterexample count')
    ck.near(result['sampled_max_moment_norm_Nm'], max(phase_maxima), gates['frame_moment_Nm'], 'sampled_requirement_comparisons', 'connector sampled moment maximum')
    ck.gate(result['sampled_max_abs_power_W'] == max(p['sampled_max_abs_power_W'] for p in result['phases']) and result['sampled_max_kinetic_energy_J'] == max(p['sampled_max_kinetic_energy_J'] for p in result['phases']), 'exact_ledger_predicates', 'sampled connector power/energy aggregation')
    ck.gate(result['positive_work_roll_only_total_J'] == math.fsum(p['positive_work_roll_only_J'] for p in result['phases']), 'exact_ledger_predicates', 'roll-only sum')
    return {'phases': len(segments), 'held_bank_counterexample_phases': held, 'independent_positive_work_J': math.fsum(p['positive_J'] for p in phase_variations), 'independent_negative_work_magnitude_J': math.fsum(p['negative_magnitude_J'] for p in phase_variations)}

def check(report, protocol, controls=True):
    import study
    _, parent = study.sources(); ck = Checks(); rows = []
    ck.gate(report['version'] == study.VERSION and report['freeze_sha256'] == study.sha((study.HERE / 'freeze.json').read_bytes()) and report['source_contract_sha256'] == study.sha((study.HERE / 'source-contract.json').read_bytes()), 'frame_predicates', 'scientific bindings')
    ck.gate(report['physical_validation'] is False and report['independent_holdout'] is False and report['actuator_electrical_energy_identified'] is False and report['control_authority'] == 'none' and report['limits'] == protocol['limits'], 'frame_predicates', 'report interpretation')
    expected = [(source, profile) for source in parent['cases'] for profile in protocol['inertia_profiles']]
    ck.gate(len(report['cases']) == len(expected) == 576, 'frame_predicates', 'complete denominator')
    for row, (source, profile) in zip(report['cases'], expected):
        label = source['case_id'] + '/' + str(source['acceleration_cap_rad_s2']) + '/' + profile['id']
        try:
            ck.gate(row['case_id'] == source['case_id'] and row['acceleration_cap_rad_s2'] == source['acceleration_cap_rad_s2'] and row['inertia_profile_id'] == profile['id'] and row['parent_row_sha256'] == study.sha(study.encoded(source)), 'frame_predicates', label + ':ordered bound input')
            if source['status'] == 'source_not_admitted':
                ck.gate(row['status'] == 'source_not_admitted' and 'result' not in row, 'frame_predicates', label + ':source exclusion'); rows.append({'identity': label, 'status': 'source_negative_retained'}); continue
            ck.gate(row['status'] == 'ok', 'frame_predicates', label + ':complete attempt')
            if controls:
                before = len(ck.errors); result = history(row['result'], source, profile, protocol, ck)
                rows.append({'identity': label, 'status': 'verified' if len(ck.errors) == before else 'retained_denial', **result})
            else:
                # Narrow structural negatives still independently check every result/frame.
                result = row['result']; ck.gate(result['actuator_electrical_energy_Wh'] is None and result['physical_validation'] is False and result['parent_propulsion_energy_modified'] is False, 'frame_predicates', label + ':null electrical port')
                mass = F(source['input']['parameters']['mass_kg']); ck.gate(result['principal_inertias_kg_m2_exact'] == [str(mass * F(x)) for x in profile['squared_radii_m2']], 'exact_inertia_predicates', label + ':inertia binding')
        except Exception as exc: ck.errors.append(label + ':' + type(exc).__name__ + ':' + str(exc))
    return {'status': 'PASS' if not ck.errors else 'RETAINED_DENIALS', 'checks': sum(ck.counts.values()), 'checks_by_kind': dict(ck.counts), 'cases': rows, 'errors': ck.errors, 'independent_inertial_frame_and_energy_variation': controls, 'physical_validation': False, 'formal_proof_checker': False}
