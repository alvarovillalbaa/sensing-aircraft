"""Independent quintic extrema, Cartesian-lift RK4 and source-matched ledgers."""
from collections import Counter
from fractions import Fraction as F
import math

def integrate(segments, parameters, speed, steps):
    p = {k: float(v) for k, v in parameters.items()}; state = [0., 0., 0., 0.]; trace = []
    def rhs(y, phi):
        vertical = p['mass_kg'] * p['gravity_m_s2']; horizontal = vertical * math.tan(phi)
        qs = p['density_kg_m3'] * speed * speed * p['area_m2'] / 2
        drag = qs * p['cd0'] + (vertical * vertical + horizontal * horizontal) / (qs * math.pi * p['oswald'] * p['aspect_ratio'])
        return [speed * math.cos(y[2]), speed * math.sin(y[2]), p['gravity_m_s2'] * math.tan(phi) / speed, (drag * speed / p['eta'] + p['auxiliary_W']) / 3600]
    for segment in segments:
        duration = segment['duration_s']; a = segment['bank_from_rad']; b = segment['bank_to_rad']; dt = duration / steps
        def phi(t):
            u = t / duration; complement = 1 - u
            return a + (b - a) * u ** 3 * (1 + 3 * complement + 6 * complement ** 2)
        for j in range(steps):
            t = j * dt; k1 = rhs(state, phi(t))
            k2 = rhs([a0 + dt * b0 / 2 for a0, b0 in zip(state, k1)], phi(t + dt / 2))
            k3 = rhs([a0 + dt * b0 / 2 for a0, b0 in zip(state, k2)], phi(t + dt / 2))
            k4 = rhs([a0 + dt * b0 for a0, b0 in zip(state, k3)], phi(t + dt))
            state = [a0 + dt * math.fsum((b0, 2 * c0, 2 * d0, e0)) / 6 for a0, b0, c0, d0, e0 in zip(state, k1, k2, k3, k4)]
        trace.append(list(state))
    return state, trace

class Checks:
    def __init__(self):
        self.counts = Counter(); self.errors = []
    def gate(self, value, group, label):
        self.counts[group] += 1
        if not value:
            self.errors.append(label)
    def near(self, a, b, tolerance, label):
        self.gate(math.isfinite(a) and math.isfinite(b) and abs(a - b) <= tolerance, 'numerical_comparisons', label)

def path(result, case, acceleration, protocol, check, equation_controls=True):
    p = {k: float(v) for k, v in case['parameters'].items()}; speed = float(case['speed_m_s']); spacing = case['spacing_m']; gates = protocol['gates']
    check.gate(result['status'] == 'model_supported' and result['physical_validation'] is False and result['actuation_energy_included'] is False and result['control_authority'] == 'none', 'frame_predicates', 'path status/evidence boundary')
    check.gate(result['airspeed_m_s'] == speed and result['target_spacing_m'] == spacing and result['rate_cap_rad_s'] == .3 and result['acceleration_cap_rad_s2'] == acceleration, 'frame_predicates', 'matched path inputs')
    cap = math.atan2(speed * speed, p['gravity_m_s2'] * p['radius_m'])
    check.near(result['bank_cap_rad'], cap, 1e-14, 'radius bank cap')
    segments = result['segments']; check.gate(1 <= len(segments) <= 13, 'frame_predicates', 'bounded phase count')
    alpha = result['alpha_rad']; straight = result['middle_straight_m']
    check.gate(0 <= alpha <= math.pi and straight >= 0, 'frame_predicates', 'family domain')
    groups = []; bank_before = 0.; peak = rate = angular_acc = duration = 0.; angles = {}; group_trace = []
    for segment in segments:
        check.gate(set(segment) == {'duration_s', 'bank_from_rad', 'bank_to_rad', 'label'}, 'frame_predicates', 'exact segment fields')
        t = segment['duration_s']; a = segment['bank_from_rad']; b = segment['bank_to_rad']; difference = F(b) - F(a)
        check.gate(math.isfinite(t) and t > 0 and math.isfinite(a) and math.isfinite(b), 'frame_predicates', 'positive finite segment')
        check.near(a, bank_before, gates['bank_continuity_rad'], 'bank continuity'); bank_before = b
        # Squared rational acceleration inequality avoids a rounded sqrt(3).
        check.gate(15 * abs(difference) <= 8 * F(.3) * F(t), 'exact_kinematic_predicates', 'whole-ramp rate')
        check.gate(F(100, 3) * difference ** 2 <= F(acceleration) ** 2 * F(t) ** 4, 'exact_kinematic_predicates', 'whole-ramp acceleration')
        peak = max(peak, abs(a), abs(b)); rate = max(rate, 15 * abs(b - a) / (8 * t)); angular_acc = max(angular_acc, 10 * math.sqrt(3) * abs(b - a) / (3 * t * t)); duration += t
        name = segment['label'] if segment['label'] == 'cross-track-straight' else segment['label'].rsplit('-', 1)[0]
        if not groups or groups[-1] != name:
            groups.append(name)
        group_trace.append(name)
        if name == 'cross-track-straight':
            check.gate(a == b == 0 and t * speed > 0, 'frame_predicates', 'straight zero bank'); check.near(t * speed, straight, 1e-9, 'straight length')
        elif segment['label'].endswith('-hold'):
            check.gate(a == b and abs(a) == result['bank_cap_rad'], 'frame_predicates', 'hold only at actual cap')
        elif segment['label'].endswith('-in'):
            check.gate(a == 0 and (b < 0 if name.startswith('right') else b > 0), 'frame_predicates', 'signed zero-bank entry')
        else:
            check.gate(segment['label'].endswith('-out') and b == 0 and (a < 0 if name.startswith('right') else a > 0), 'frame_predicates', 'signed zero-bank exit')
    wanted = ['right1', 'left1', 'left2', 'right2'] if alpha > 0 else ['left1', 'left2']
    if straight > 0:
        wanted.insert(wanted.index('left2'), 'cross-track-straight')
    check.gate(groups == wanted and result['family'] == ('two-left-turns-with-straight' if alpha == 0 else 'right-left-left-right-loop'), 'frame_predicates', 'ordered family')
    check.gate(bank_before == 0 and peak <= result['bank_cap_rad'], 'exact_kinematic_predicates', 'whole-path bank and zero exit')
    check.near(result['peak_bank_rad'], peak, 1e-14, 'reported peak bank'); check.near(result['peak_roll_rate_rad_s'], rate, 1e-12, 'reported peak rate'); check.near(result['peak_roll_acceleration_rad_s2'], angular_acc, 1e-12, 'reported peak acceleration')
    vertical = p['mass_kg'] * p['gravity_m_s2']; horizontal = vertical * math.tan(peak); lift = math.hypot(vertical, horizontal); qs = p['density_kg_m3'] * speed * speed * p['area_m2'] / 2
    load = lift / vertical; cl = lift / qs; power = (qs * p['cd0'] + lift * lift / (qs * math.pi * p['oswald'] * p['aspect_ratio'])) * speed / p['eta'] + p['auxiliary_W']
    check.gate(load <= p['max_load_factor'] and cl <= p['cl_max'] / p['stall_margin'] ** 2 and power <= p['max_power_W'], 'quasi_steady_predicates', 'all-time bank-monotone force/power')
    check.near(result['peak_load_factor'], load, 1e-12, 'load'); check.near(result['peak_cl'], cl, 1e-12, 'CL'); check.near(result['peak_bus_power_W'], power, 1e-8, 'power')
    check.near(result['duration_s'], duration, 1e-10, 'duration ledger'); check.near(result['length_m'], duration * speed, 1e-8, 'length ledger')
    ep = result['endpoint_primary']; er = result['endpoint_refined']
    check.near(result['position_closure_m'], math.hypot(er[0], er[1] - spacing), 1e-12, 'reported position closure')
    check.near(result['heading_closure_rad'], abs(er[2] - math.pi), 1e-14, 'reported heading closure')
    check.near(result['primary_refinement_m'], math.hypot(ep[0] - er[0], ep[1] - er[1]), 1e-12, 'reported refinement')
    check.near(result['energy_refinement_Wh'], abs(result['energy_Wh'] - result['energy_primary_Wh']), 1e-14, 'reported energy refinement')
    check.gate(result['position_closure_m'] <= gates['position_closure_m'] and result['heading_closure_rad'] <= gates['heading_closure_rad'] and result['primary_refinement_m'] <= gates['primary_refinement_m'] and result['energy_refinement_Wh'] <= gates['energy_refinement_Wh'], 'quasi_steady_predicates', 'primary numerical admission')
    if not equation_controls:
        return {'equation_controls_executed': False}
    coarse, _ = integrate(segments, case['parameters'], speed, protocol['independent_RK4_substeps'][0]); fine, trace = integrate(segments, case['parameters'], speed, protocol['independent_RK4_substeps'][1])
    previous = 0.
    for name, end in zip(group_trace, trace):
        angles[name] = angles.get(name, 0.) + end[2] - previous; previous = end[2]
    for name, actual in angles.items():
        expected = 0. if name == 'cross-track-straight' else -alpha if name.startswith('right') else math.pi / 2 + alpha
        check.near(actual, expected, gates['independent_heading_rad'], 'independent signed turn angle:' + name)
    closure = math.hypot(fine[0], fine[1] - spacing); refinement = math.hypot(coarse[0] - fine[0], coarse[1] - fine[1])
    check.gate(closure <= gates['independent_position_m'] and refinement <= gates['independent_refinement_position_m'], 'RK4_predicates', 'independent geometry/refinement')
    check.near(fine[2], math.pi, gates['independent_heading_rad'], 'independent heading')
    check.near(fine[3], result['energy_Wh'], gates['independent_energy_Wh'], 'independent Cartesian-lift energy')
    check.near(coarse[3], fine[3], gates['independent_energy_Wh'], 'independent energy refinement')
    for endpoint in (ep, er):
        check.gate(math.hypot(fine[0] - endpoint[0], fine[1] - endpoint[1]) <= gates['independent_position_m'], 'RK4_predicates', 'independent/primary endpoint')
        check.near(fine[2], endpoint[2], gates['independent_heading_rad'], 'independent/primary heading')
    return {'equation_controls_executed': True, 'independent_endpoint': fine[:3], 'independent_energy_Wh': fine[3], 'position_closure_m': closure, 'refinement_position_m': refinement, 'energy_discrepancy_Wh': abs(fine[3] - result['energy_Wh']), 'refinement_energy_Wh': abs(fine[3] - coarse[3]), 'segment_count': len(segments)}

def check(report, protocol, equation_controls=True):
    import study
    inputs, parent = study.sources()[1:]; ck = Checks(); rows = []
    ck.gate(set(report) == {'version', 'freeze_sha256', 'source_contract_sha256', 'cases', 'physical_validation', 'independent_holdout', 'actuation_energy_included', 'control_authority', 'limits'}, 'frame_predicates', 'exact report frame')
    ck.gate(report['version'] == study.VERSION and report['freeze_sha256'] == study.sha((study.HERE / 'freeze.json').read_bytes()) and report['source_contract_sha256'] == study.sha((study.HERE / 'source-contract.json').read_bytes()), 'frame_predicates', 'external scientific bindings')
    ck.gate(report['physical_validation'] is False and report['independent_holdout'] is False and report['actuation_energy_included'] is False and report['control_authority'] == 'none' and report['limits'] == protocol['limits'], 'frame_predicates', 'report evidence boundary')
    expected = [(case, cap) for case in inputs['cases'] for cap in protocol['acceleration_caps_rad_s2']]
    ck.gate(len(report['cases']) == len(expected) == 288, 'frame_predicates', 'complete denominator')
    parent_rows = {row['case_id']: row for row in parent['cases']}
    for row, (case, acceleration) in zip(report['cases'], expected):
        label = case['case_id'] + '/' + str(acceleration)
        try:
            ck.gate(row['case_id'] == case['case_id'] and row['input'] == case and row['acceleration_cap_rad_s2'] == acceleration, 'frame_predicates', label + ':ordered input identity')
            origin = parent_rows[case['case_id']]
            if case['source_status'] != 'model_feasible':
                ck.gate(row['status'] == 'source_not_admitted' and 'result' not in row and case['speed_m_s'] is None, 'frame_predicates', label + ':source exclusion')
                rows.append({'case_id': case['case_id'], 'acceleration_cap_rad_s2': acceleration, 'status': 'source_negative_retained'}); continue
            ck.gate(row['status'] == 'ok' and origin['status'] == 'ok' and origin['result']['status'] == 'model_supported', 'frame_predicates', label + ':complete matched attempt')
            before = len(ck.errors); result = path(row['result'], case, acceleration, protocol, ck, equation_controls)
            comparison = {'duration_change_s': row['result']['duration_s'] - origin['result']['duration_s'], 'length_change_m': row['result']['length_m'] - origin['result']['length_m'], 'energy_change_Wh': row['result']['energy_Wh'] - origin['result']['energy_Wh']}
            ck.gate(row['matched_parent_difference'] == comparison, 'frame_predicates', label + ':matched parent difference')
            rows.append({'case_id': case['case_id'], 'acceleration_cap_rad_s2': acceleration, 'status': 'verified' if len(ck.errors) == before else 'retained_denial', **result})
        except Exception as exc:
            ck.errors.append(label + ':' + type(exc).__name__ + ':' + str(exc))
    return {'status': 'PASS' if not ck.errors else 'RETAINED_DENIALS', 'checks': sum(ck.counts.values()), 'checks_by_kind': dict(ck.counts), 'cases': rows, 'errors': ck.errors, 'independent_quintic_extrema_rational_checks': True, 'independent_RK4_geometry_and_energy': equation_controls, 'physical_validation': False, 'formal_proof_checker': False}
