"""Compose source turn force with explicit +body-z lift and signed attitude."""
import hashlib
import json
import math

def digest(value):
    return hashlib.sha256((json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()).hexdigest()

def mapped(vector): return [-vector[0], -vector[1], vector[2]]

def scalar_packet(result):
    return {k: result[k] for k in ['principal_inertias_kg_m2_exact', 'work_totals', 'endpoint_rotational_energy_change_J', 'positive_work_roll_only_total_J', 'sampled_max_moment_norm_Nm', 'sampled_max_abs_power_W', 'sampled_max_kinetic_energy_J', 'held_bank_counterexample_phases', 'actuator_electrical_energy_Wh', 'parent_propulsion_energy_modified', 'physical_validation', 'inertias_identified', 'sampled_peak_is_continuous_upper_bound']}

def phase_scalar_packet(phase):
    vectors = {'initial_omega_rad_s', 'final_omega_rad_s', 'sampled_max_moment_witness_Nm', 'held_bank_roll_moment_Nm'}
    return {k: v for k, v in phase.items() if k not in vectors}

def bank_state(segment, u):
    D = segment['duration_s']; delta = segment['bank_to_rad'] - segment['bank_from_rad']
    if not 0 <= u <= 1 or D <= 0: raise ValueError('bounded normalized time and positive phase duration required')
    beta = segment['bank_from_rad'] + delta * u ** 3 * (10 + u * (-15 + 6 * u))
    return beta, delta * 30 * u * u * (1 - u) ** 2 / D, delta * 60 * u * (1 - u) * (1 - 2 * u) / D ** 2

def moment(segment, u, speed, gravity, principal, sign):
    if sign not in (-1, 1) or speed <= 0 or gravity <= 0: raise ValueError('signed attitude and positive speed/gravity required')
    beta, pd, ad = bank_state(segment, u); phi, p, a = sign * beta, sign * pd, sign * ad
    w = gravity * math.tan(beta) / speed; wd = gravity * pd / (speed * math.cos(beta) ** 2)
    sn, cs = math.sin(phi), math.cos(phi); omega = [p, w * sn, w * cs]
    alpha = [a, wd * sn + w * p * cs, wd * cs - w * p * sn]; ix, iy, iz = principal; x, y, z = omega
    M = [ix * alpha[0] + (iz - iy) * y * z, iy * alpha[1] + (ix - iz) * z * x, iz * alpha[2] + (iy - ix) * x * y]
    return {'omega_rad_s': omega, 'alpha_body_rad_s2': alpha, 'moment_Nm': M, 'kinetic_energy_J': math.fsum(i * v * v for i, v in zip(principal, omega)) / 2, 'power_W': math.fsum(m * v for m, v in zip(M, omega))}

def forces(beta, heading, mass, gravity, speed):
    sb, cb, sh, ch = math.sin(beta), math.cos(beta), math.sin(heading), math.cos(heading)
    mg = mass * gravity; L = mg / cb; w = gravity * math.tan(beta) / speed
    required = [-mg * sh * math.tan(beta), mg * ch * math.tan(beta), mg]
    old = [L * sh * sb, -L * ch * sb, L * cb]
    new = [-L * sh * sb, L * ch * sb, L * cb]
    acceleration = [-speed * w * sh, speed * w * ch, 0.]
    return {'required_lift_N': required, 'old_lift_N': old, 'aligned_lift_N': new, 'point_mass_acceleration_m_s2': acceleration, 'old_force_discrepancy_norm_N': math.hypot(*(a - b for a, b in zip(old, required))), 'old_discrepancy_identity_N': 2 * mg * abs(math.tan(beta)), 'aligned_force_residual_norm_N': math.hypot(*(a - b for a, b in zip(new, required))), 'newton_residual_norm_N': math.hypot(new[0] - mass * acceleration[0], new[1] - mass * acceleration[1], new[2] - mg)}

def phase(segment, parent, mass, gravity, speed, principal, protocol):
    witnesses = []; force_residual = newton_residual = old_identity_residual = 0.
    covariance = {key: 0. for key in ['omega_rad_s', 'alpha_body_rad_s2', 'moment_Nm', 'kinetic_energy_J', 'power_W']}
    for j in range(protocol['nodes_per_phase']):
        u = j / (protocol['nodes_per_phase'] - 1); beta, _, _ = bank_state(segment, u)
        for heading in protocol['heading_probes_rad']:
            f = forces(beta, heading, mass, gravity, speed)
            force_residual = max(force_residual, f['aligned_force_residual_norm_N']); newton_residual = max(newton_residual, f['newton_residual_norm_N'])
            old_identity_residual = max(old_identity_residual, abs(f['old_force_discrepancy_norm_N'] - f['old_discrepancy_identity_N']))
            witnesses.append({'u': u, 'heading_rad': heading, 'source_bank_rad': beta, **f})
        old = moment(segment, u, speed, gravity, principal, 1); new = moment(segment, u, speed, gravity, principal, -1)
        for key in ['omega_rad_s', 'alpha_body_rad_s2', 'moment_Nm']:
            covariance[key] = max(covariance[key], *(abs(a - b) for a, b in zip(new[key], mapped(old[key]))))
        for key in ['kinetic_energy_J', 'power_W']: covariance[key] = max(covariance[key], abs(new[key] - old[key]))
    witness = max(witnesses, key=lambda w: w['old_force_discrepancy_norm_N'])
    return {'phase_index': parent['phase_index'], 'label': parent['label'], 'parent_phase_sha256': digest(parent), 'inherited_scalar_packet_sha256': digest(phase_scalar_packet(parent)), 'corrected_initial_omega_rad_s': mapped(parent['initial_omega_rad_s']), 'corrected_final_omega_rad_s': mapped(parent['final_omega_rad_s']), 'corrected_sampled_moment_witness_Nm': mapped(parent['sampled_max_moment_witness_Nm']), 'corrected_held_bank_roll_moment_Nm': None if parent['held_bank_roll_moment_Nm'] is None else -parent['held_bank_roll_moment_Nm'], 'old_lift_composition_compatible_continuously': segment['bank_from_rad'] == segment['bank_to_rad'] == 0., 'old_force_discrepancy_witness': witness, 'maximum_aligned_force_residual_N': force_residual, 'maximum_newton_residual_N': newton_residual, 'maximum_old_discrepancy_identity_residual_N': old_identity_residual, 'maximum_covariance_residual_by_quantity': covariance, 'scalar_work_reintegrated': False, 'sampled_peak_is_continuous_upper_bound': False}

def analyse(parent_row, path_row, protocol):
    parent = parent_row['result']; path = path_row['result']; mass = float(path_row['input']['parameters']['mass_kg']); gravity = float(path_row['input']['parameters']['gravity_m_s2']); speed = path['airspeed_m_s']
    from fractions import Fraction
    principal = [float(Fraction(x)) for x in parent['principal_inertias_kg_m2_exact']]
    rows = [phase(segment, old, mass, gravity, speed, principal, protocol) for segment, old in zip(path['segments'], parent['phases'])]
    return {'attitude': protocol['new_attitude'], 'body_axes': protocol['body_axes'], 'lift_axis_body': protocol['lift_axis_body'], 'parent_scalar_packet_sha256': digest(scalar_packet(parent)), 'phases': rows, 'actuator_electrical_energy_Wh': None, 'parent_propulsion_energy_modified': False, 'scalar_work_reintegrated': False, 'physical_validation': False, 'inertias_identified': False, 'attitude_tracking_or_stability_validated': False, 'sampled_peak_is_continuous_upper_bound': False}
