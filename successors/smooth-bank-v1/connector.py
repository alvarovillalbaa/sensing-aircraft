"""Quintic bank transitions and closed still-air point-mass connectors."""
import math

NODES = (.1834346424956498, .5255324099163290, .7966664774136267, .9602898564975363)
WEIGHTS = (.3626837833783620, .3137066458778873, .2223810344533745, .1012285362903763)
PARAMETERS = {'mass_kg', 'gravity_m_s2', 'density_kg_m3', 'area_m2', 'aspect_ratio', 'oswald', 'cd0', 'eta', 'auxiliary_W', 'max_power_W', 'cl_max', 'stall_margin', 'max_load_factor', 'radius_m', 'speed_min_m_s', 'speed_max_m_s'}

def smooth(u):
    return u * u * u * (10 + u * (-15 + 6 * u))

def bank(segment, time):
    a, b = segment['bank_from_rad'], segment['bank_to_rad']
    return a if a == b else a + (b - a) * smooth(time / segment['duration_s'])

def quadrature(fn, duration, panels):
    values = []
    for i in range(panels):
        mid = duration * (i + .5) / panels; half = duration / (2 * panels)
        for node, weight in zip(NODES, WEIGHTS):
            values.extend((half * weight * fn(mid - half * node), half * weight * fn(mid + half * node)))
    return math.fsum(values)

def ramp_duration(peak, rate_cap, acceleration_cap):
    if peak == 0:
        return 0.
    # Fixed upward numerical guard; it is not a material uncertainty bound.
    return max(15 * peak / (8 * rate_cap), math.sqrt(10 * math.sqrt(3) * peak / (3 * acceleration_cap))) * (1 + 1e-12)

def heading(segment, time, speed, gravity, panels):
    a, b = segment['bank_from_rad'], segment['bank_to_rad']
    return gravity * math.tan(a) * time / speed if a == b else gravity * quadrature(lambda t: math.tan(bank(segment, t)), time, panels) / speed

def advance(segment, pose, speed, gravity, panels):
    x, y, psi = pose; duration = segment['duration_s']; a = segment['bank_from_rad']; b = segment['bank_to_rad']
    delta = heading(segment, duration, speed, gravity, panels)
    if a == b:
        omega = gravity * math.tan(a) / speed
        if omega == 0:
            dx, dy = speed * duration * math.cos(psi), speed * duration * math.sin(psi)
        else:
            dx, dy = speed * (math.sin(psi + delta) - math.sin(psi)) / omega, speed * (math.cos(psi) - math.cos(psi + delta)) / omega
    else:
        dx = speed * quadrature(lambda t: math.cos(psi + heading(segment, t, speed, gravity, panels)), duration, panels)
        dy = speed * quadrature(lambda t: math.sin(psi + heading(segment, t, speed, gravity, panels)), duration, panels)
    return [x + dx, y + dy, psi + delta]

def endpoint(segments, speed, gravity, panels):
    pose = [0., 0., 0.]
    for segment in segments:
        pose = advance(segment, pose, speed, gravity, panels)
    return pose

def turn(angle, sign, speed, gravity, cap, rate, acceleration, label):
    if angle == 0:
        return []
    if angle < 0 or sign not in (-1, 1):
        raise ValueError('positive angle and signed turn required')
    def entry(peak):
        return {'duration_s': ramp_duration(peak, rate, acceleration), 'bank_from_rad': 0., 'bank_to_rad': peak, 'label': label + '-in'}
    def ramps(peak):
        return 0. if peak == 0 else 2 * heading(entry(peak), ramp_duration(peak, rate, acceleration), speed, gravity, 4)
    threshold = ramps(cap)
    if angle < threshold:
        lo, hi = 0., cap
        for _ in range(52):
            mid = (lo + hi) / 2
            if ramps(mid) < angle:
                lo = mid
            else:
                hi = mid
        peak = (lo + hi) / 2; hold = 0.
    else:
        peak = cap; hold = max(0., (angle - threshold) * speed / (gravity * math.tan(peak)))
    duration = ramp_duration(peak, rate, acceleration)
    result = [{'duration_s': duration, 'bank_from_rad': 0., 'bank_to_rad': sign * peak, 'label': label + '-in'}]
    if hold > 0:
        result.append({'duration_s': hold, 'bank_from_rad': sign * peak, 'bank_to_rad': sign * peak, 'label': label + '-hold'})
    result.append({'duration_s': duration, 'bank_from_rad': sign * peak, 'bank_to_rad': 0., 'label': label + '-out'})
    return result

def build(parameters, speed, spacing, acceleration, gates, rate=.3):
    if not isinstance(parameters, dict) or set(parameters) != PARAMETERS:
        raise ValueError('exact SI parameter fields required')
    if any(isinstance(v, bool) or not isinstance(v, (str, int, float)) or len(str(v)) > 128 for v in parameters.values()):
        raise ValueError('bounded numeric parameters required')
    p = {k: float(v) for k, v in parameters.items()}
    for key, value in p.items():
        if not math.isfinite(value) or abs(value) > 1e6 or (value < 0 if key == 'auxiliary_W' else value <= 0):
            raise ValueError('unsupported parameter:' + key)
    for value in (speed, spacing, acceleration, rate):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError('positive finite speed, spacing, rate and acceleration required')
    if not (.01 <= rate <= 1 and .01 <= acceleration <= 2 and p['speed_min_m_s'] <= speed <= p['speed_max_m_s'] and 0 < p['eta'] <= 1 and 0 < p['oswald'] <= 1 and p['stall_margin'] >= 1 and p['max_load_factor'] > 1):
        raise ValueError('unsupported kinematic or aerodynamic domain')
    gravity = p['gravity_m_s2']; cap = math.atan(speed * speed / (gravity * p['radius_m']))
    if cap >= 1.2:
        raise ValueError('bank cap outside the implementation domain')
    cache = {}
    def half(alpha):
        if alpha not in cache:
            cache[alpha] = turn(alpha, -1, speed, gravity, cap, rate, acceleration, 'right1') + turn(math.pi / 2 + alpha, 1, speed, gravity, cap, rate, acceleration, 'left1')
        return cache[alpha]
    def span(alpha):
        return 2 * endpoint(half(alpha), speed, gravity, 4)[1]
    base = span(0.); bracket = [0., math.pi]; signs = [base - spacing, span(math.pi) - spacing]
    if spacing >= base:
        alpha = 0.; straight = spacing - base; kind = 'two-left-turns-with-straight'
    else:
        if signs[0] < 0 or signs[1] > 0:
            return {'status': 'family_unresolved', 'reason': 'no_registered_alpha_bracket', 'alpha_bracket_rad': bracket, 'span_minus_spacing_m': signs, 'target_spacing_m': spacing, 'physical_validation': False}
        lo, hi = bracket
        for _ in range(52):
            mid = (lo + hi) / 2
            if span(mid) > spacing:
                lo = mid
            else:
                hi = mid
        bracket = [lo, hi]; signs = [span(lo) - spacing, span(hi) - spacing]
        alpha = (lo + hi) / 2; straight = 0.; kind = 'right-left-left-right-loop'
    segments = list(half(alpha))
    if straight > 0:
        segments.append({'duration_s': straight / speed, 'bank_from_rad': 0., 'bank_to_rad': 0., 'label': 'cross-track-straight'})
    segments += turn(math.pi / 2 + alpha, 1, speed, gravity, cap, rate, acceleration, 'left2') + turn(alpha, -1, speed, gravity, cap, rate, acceleration, 'right2')
    primary = endpoint(segments, speed, gravity, 4); refined = endpoint(segments, speed, gravity, 8)
    qs = p['density_kg_m3'] * speed * speed * p['area_m2'] / 2
    constant = qs * p['cd0'] * speed / p['eta'] + p['auxiliary_W']
    induced = (p['mass_kg'] * gravity) ** 2 * speed / (qs * math.pi * p['oswald'] * p['aspect_ratio'] * p['eta'])
    def energy(panels):
        return math.fsum(constant * s['duration_s'] + induced * quadrature(lambda t: 1 / math.cos(bank(s, t)) ** 2, s['duration_s'], panels) for s in segments) / 3600
    peak = max(max(abs(s['bank_from_rad']), abs(s['bank_to_rad'])) for s in segments)
    peak_rate = max((15 * abs(s['bank_to_rad'] - s['bank_from_rad']) / (8 * s['duration_s']) for s in segments), default=0.)
    peak_acceleration = max((10 * math.sqrt(3) * abs(s['bank_to_rad'] - s['bank_from_rad']) / (3 * s['duration_s'] ** 2) for s in segments), default=0.)
    load = 1 / math.cos(peak); cl = load * p['mass_kg'] * gravity / qs; power = constant + induced / math.cos(peak) ** 2
    closure = math.hypot(refined[0], refined[1] - spacing); heading_error = abs(refined[2] - math.pi)
    numerical = math.hypot(primary[0] - refined[0], primary[1] - refined[1]); E0, E1 = energy(4), energy(8)
    supported = closure <= gates['position_closure_m'] and heading_error <= gates['heading_closure_rad'] and numerical <= gates['primary_refinement_m'] and abs(E0 - E1) <= gates['energy_refinement_Wh'] and peak_rate <= rate and peak_acceleration <= acceleration and load <= p['max_load_factor'] and cl <= p['cl_max'] / p['stall_margin'] ** 2 and power <= p['max_power_W']
    duration = math.fsum(s['duration_s'] for s in segments)
    return {'status': 'model_supported' if supported else 'retained_gate_failure', 'family': kind, 'alpha_rad': alpha, 'alpha_bracket_rad': bracket, 'span_minus_spacing_m': signs, 'middle_straight_m': straight, 'airspeed_m_s': speed, 'target_spacing_m': spacing, 'rate_cap_rad_s': rate, 'acceleration_cap_rad_s2': acceleration, 'bank_cap_rad': cap, 'segments': segments, 'duration_s': duration, 'length_m': speed * duration, 'energy_Wh': E1, 'energy_primary_Wh': E0, 'peak_bank_rad': peak, 'peak_roll_rate_rad_s': peak_rate, 'peak_roll_acceleration_rad_s2': peak_acceleration, 'peak_load_factor': load, 'peak_cl': cl, 'peak_bus_power_W': power, 'endpoint_primary': primary, 'endpoint_refined': refined, 'position_closure_m': closure, 'heading_closure_rad': heading_error, 'primary_refinement_m': numerical, 'energy_refinement_Wh': abs(E1 - E0), 'physical_validation': False, 'actuation_energy_included': False, 'control_authority': 'none'}
