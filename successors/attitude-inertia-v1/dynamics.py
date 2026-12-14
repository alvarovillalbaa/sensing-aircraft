"""Net rigid-body moments and rotational work for prescribed attitude, offline."""
from fractions import Fraction as F
import math

def inertia(mass, profile):
    m = F(str(mass)); radii = [F(x) for x in profile['squared_radii_m2']]
    values = [m * r for r in radii]
    if m <= 0 or len(values) != 3 or any(v <= 0 for v in values) or any(2 * v > sum(values) for v in values):
        raise ValueError('positive realizable principal inertias required')
    return values

def kinematics(segment, u, speed, gravity):
    duration = segment['duration_s']; delta = segment['bank_to_rad'] - segment['bank_from_rad']
    if not 0 <= u <= 1 or duration <= 0 or speed <= 0 or gravity <= 0:
        raise ValueError('bounded normalized time and positive SI inputs required')
    phi = segment['bank_from_rad'] + delta * u ** 3 * (10 + u * (-15 + 6 * u))
    rate = delta * 30 * u * u * (1 - u) ** 2 / duration
    acceleration = delta * 60 * u * (1 - u) * (1 - 2 * u) / duration ** 2
    sn, cs = math.sin(phi), math.cos(phi)
    heading_rate = gravity * math.tan(phi) / speed
    heading_acceleration = gravity * rate / (speed * cs * cs)
    omega = [rate, heading_rate * sn, heading_rate * cs]
    derivative = [acceleration, heading_acceleration * sn + heading_rate * rate * cs, heading_acceleration * cs - heading_rate * rate * sn]
    return phi, rate, acceleration, omega, derivative

def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

def point(segment, u, speed, gravity, principal):
    phi, rate, acceleration, omega, derivative = kinematics(segment, u, speed, gravity)
    momentum = [i * w for i, w in zip(principal, omega)]
    gyro = cross(omega, momentum)
    moment = [i * a + g for i, a, g in zip(principal, derivative, gyro)]
    energy = math.fsum(i * w * w for i, w in zip(principal, omega)) / 2
    power = math.fsum(m * w for m, w in zip(moment, omega))
    energy_rate = math.fsum(i * w * a for i, w, a in zip(principal, omega, derivative))
    return {'bank_rad': phi, 'bank_rate_rad_s': rate, 'bank_acceleration_rad_s2': acceleration, 'omega_rad_s': omega, 'omega_dot_body_rad_s2': derivative, 'moment_Nm': moment, 'kinetic_energy_J': energy, 'power_W': power, 'power_identity_residual_W': power - energy_rate, 'gyroscopic_power_residual_W': math.fsum(g * w for g, w in zip(gyro, omega)), 'roll_only_moment_Nm': principal[0] * acceleration}

def phase(segment, speed, gravity, principal, subdivisions):
    coarse, fine = subdivisions
    if fine != 2 * coarse or coarse < 2 or coarse % 2:
        raise ValueError('fixed even Simpson refinement required')
    points = [point(segment, j / fine, speed, gravity, principal) for j in range(fine + 1)]
    def integrate(stride, sign):
        n = fine // stride; values = []
        for j in range(n + 1):
            power = points[j * stride]['power_W']; value = power if sign == 0 else max(sign * power, 0.)
            values.append((1 if j in (0, n) else 4 if j % 2 else 2) * value)
        return math.fsum(values) * segment['duration_s'] / (3 * n)
    work = {str(n): {'signed_J': integrate(fine // n, 0), 'positive_J': integrate(fine // n, 1), 'negative_magnitude_J': integrate(fine // n, -1)} for n in subdivisions}
    peak_index = max(range(len(points)), key=lambda j: math.hypot(*points[j]['moment_Nm']))
    positive_peak = max(range(len(points)), key=lambda j: abs(points[j]['power_W']))
    beginning, end = points[0], points[-1]
    delta = segment['bank_to_rad'] - segment['bank_from_rad']; max_roll_rate = 15 * abs(delta) / (8 * segment['duration_s'])
    return {'label': segment['label'], 'duration_s': segment['duration_s'], 'work': work, 'initial_omega_rad_s': beginning['omega_rad_s'], 'final_omega_rad_s': end['omega_rad_s'], 'initial_kinetic_energy_J': beginning['kinetic_energy_J'], 'final_kinetic_energy_J': end['kinetic_energy_J'], 'sampled_max_moment_norm_Nm': math.hypot(*points[peak_index]['moment_Nm']), 'sampled_max_moment_components_abs_Nm': [max(abs(v['moment_Nm'][j]) for v in points) for j in range(3)], 'sampled_max_moment_witness_u_exact': str(F(peak_index, fine)), 'sampled_max_moment_witness_Nm': points[peak_index]['moment_Nm'], 'sampled_max_abs_power_W': abs(points[positive_peak]['power_W']), 'sampled_max_power_witness_u_exact': str(F(positive_peak, fine)), 'sampled_max_kinetic_energy_J': max(p['kinetic_energy_J'] for p in points), 'maximum_power_identity_residual_W': max(abs(p['power_identity_residual_W']) for p in points), 'maximum_gyroscopic_power_residual_W': max(abs(p['gyroscopic_power_residual_W']) for p in points), 'positive_work_roll_only_J': principal[0] * max_roll_rate * max_roll_rate / 2, 'nonzero_held_bank': segment['bank_from_rad'] == segment['bank_to_rad'] != 0., 'held_bank_roll_moment_Nm': beginning['moment_Nm'][0] if segment['bank_from_rad'] == segment['bank_to_rad'] != 0. else None, 'sampled_peak_is_continuous_upper_bound': False}

def analyse(source, profile, protocol):
    path = source['result']; speed = path['airspeed_m_s']; gravity = float(source['input']['parameters']['gravity_m_s2'])
    exact = inertia(source['input']['parameters']['mass_kg'], profile); principal = list(map(float, exact)); rows = []
    for index, segment in enumerate(path['segments']):
        rows.append({'phase_index': index, **phase(segment, speed, gravity, principal, protocol['primary_Simpson_subintervals'])})
    totals = {str(n): {k: math.fsum(r['work'][str(n)][k] for r in rows) for k in ['signed_J', 'positive_J', 'negative_magnitude_J']} for n in protocol['primary_Simpson_subintervals']}
    return {'principal_inertias_kg_m2_exact': list(map(str, exact)), 'phases': rows, 'work_totals': totals, 'endpoint_rotational_energy_change_J': rows[-1]['final_kinetic_energy_J'] - rows[0]['initial_kinetic_energy_J'], 'positive_work_roll_only_total_J': math.fsum(r['positive_work_roll_only_J'] for r in rows), 'sampled_max_moment_norm_Nm': max(r['sampled_max_moment_norm_Nm'] for r in rows), 'sampled_max_abs_power_W': max(r['sampled_max_abs_power_W'] for r in rows), 'sampled_max_kinetic_energy_J': max(r['sampled_max_kinetic_energy_J'] for r in rows), 'held_bank_counterexample_phases': sum(r['nonzero_held_bank'] and r['held_bank_roll_moment_Nm'] != 0 for r in rows), 'actuator_electrical_energy_Wh': None, 'parent_propulsion_energy_modified': False, 'physical_validation': False, 'inertias_identified': False, 'sampled_peak_is_continuous_upper_bound': False}
