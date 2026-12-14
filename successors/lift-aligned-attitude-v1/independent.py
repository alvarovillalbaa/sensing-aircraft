"""Independent active rotation, inertial angular momentum and turn acceleration."""
import math

def T(a): return [list(row) for row in zip(*a)]
def mm(a, b): return [[math.fsum(x * y for x, y in zip(row, column)) for column in zip(*b)] for row in a]
def mv(a, v): return [math.fsum(x * y for x, y in zip(row, v)) for row in a]
def add(*values): return [[math.fsum(a[i][j] for a in values) for j in range(3)] for i in range(3)]
def scale(a, k): return [[k * x for x in row] for row in a]

def state(segment, u):
    v = 1 - u; delta = segment['bank_to_rad'] - segment['bank_from_rad']; D = segment['duration_s']
    beta = segment['bank_from_rad'] + delta * u ** 3 * (1 + 3 * v + 6 * v * v)
    return beta, 30 * delta * (u * v) ** 2 / D, 60 * delta * u * v * (v - u) / (D * D)

def rotation(beta, heading, sign):
    sn, cs, sh, ch = math.sin(sign * beta), math.cos(sign * beta), math.sin(heading), math.cos(heading)
    return mm([[ch, -sh, 0.], [sh, ch, 0.], [0., 0., 1.]], [[1., 0., 0.], [0., cs, -sn], [0., sn, cs]])

def force(beta, heading, mass, gravity, speed, sign):
    R = rotation(beta, heading, sign); lift = mv(R, [0., 0., mass * gravity / math.cos(beta)])
    tangent_derivative = [-math.sin(heading), math.cos(heading), 0.]; heading_rate = gravity * math.sin(beta) / (speed * math.cos(beta))
    demanded = [mass * speed * heading_rate * x for x in tangent_derivative]; demanded[2] += mass * gravity
    return lift, demanded

def moment(segment, u, speed, gravity, principal, heading=0.):
    beta, source_rate, source_acceleration = state(segment, u); phi, p, a = -beta, -source_rate, -source_acceleration
    w = gravity * math.sin(beta) / (speed * math.cos(beta)); wd = gravity * source_rate / (speed * math.cos(beta) ** 2)
    Rx = [[1., 0., 0.], [0., math.cos(phi), -math.sin(phi)], [0., math.sin(phi), math.cos(phi)]]
    Rz = [[math.cos(heading), -math.sin(heading), 0.], [math.sin(heading), math.cos(heading), 0.], [0., 0., 1.]]
    X = [[0., 0., 0.], [0., 0., -1.], [0., 1., 0.]]; Z = [[0., -1., 0.], [1., 0., 0.], [0., 0., 0.]]
    R = mm(Rz, Rx); B = mm(Rz, mm(X, Rx))
    Rd = add(scale(mm(Z, R), w), scale(B, p))
    Rdd = add(scale(mm(Z, R), wd), scale(mm(Z, mm(Z, R)), w * w), scale(mm(Z, B), 2 * w * p), scale(B, a), scale(mm(Rz, mm(X, mm(X, Rx))), p * p))
    A = mm(T(R), Rd); Ad = add(mm(T(Rd), Rd), mm(T(R), Rdd)); omega = [A[2][1], A[0][2], A[1][0]]; alpha = [Ad[2][1], Ad[0][2], Ad[1][0]]
    H = [i * x for i, x in zip(principal, omega)]; Hd = [i * x for i, x in zip(principal, alpha)]; d1, d2 = mv(Rd, H), mv(R, Hd)
    M = mv(T(R), [x + y for x, y in zip(d1, d2)])
    return {'omega_rad_s': omega, 'alpha_body_rad_s2': alpha, 'moment_Nm': M, 'kinetic_energy_J': math.fsum(i * x * x for i, x in zip(principal, omega)) / 2, 'power_W': math.fsum(m * x for m, x in zip(M, omega))}
