"""Independent rotation-matrix momentum derivative and kinetic-energy variation."""
import math

def transpose(a): return [list(row) for row in zip(*a)]
def multiply(a, b): return [[math.fsum(x * y for x, y in zip(row, column)) for column in zip(*b)] for row in a]
def scale(a, value): return [[value * x for x in row] for row in a]
def add(*matrices): return [[math.fsum(a[i][j] for a in matrices) for j in range(3)] for i in range(3)]
def mv(a, vector): return [math.fsum(x * y for x, y in zip(row, vector)) for row in a]

def rates(segment, u, speed, gravity):
    a, b = segment['bank_from_rad'], segment['bank_to_rad']; D = segment['duration_s']; v = 1 - u
    phi = a + (b - a) * u ** 3 * (1 + 3 * v + 6 * v * v)
    p = 30 * (b - a) * (u * v) ** 2 / D
    acceleration = 60 * (b - a) * u * v * (v - u) / (D * D)
    sn, cs = math.sin(phi), math.cos(phi)
    w = gravity * sn / (speed * cs); wd = gravity * p / (speed * cs * cs)
    return phi, p, acceleration, w, wd

def matrix_point(segment, u, speed, gravity, principal):
    phi, p, acceleration, w, wd = rates(segment, u, speed, gravity); sn, cs = math.sin(phi), math.cos(phi)
    R = [[1., 0., 0.], [0., cs, -sn], [0., sn, cs]]
    X = [[0., 0., 0.], [0., 0., -1.], [0., 1., 0.]]
    Z = [[0., -1., 0.], [1., 0., 0.], [0., 0., 0.]]
    XR, ZR = multiply(X, R), multiply(Z, R)
    Rd = add(scale(ZR, w), scale(XR, p))
    Rdd = add(scale(ZR, wd), scale(multiply(Z, ZR), w * w), scale(multiply(Z, XR), 2 * w * p), scale(XR, acceleration), scale(multiply(X, XR), p * p))
    RT = transpose(R); skew = multiply(RT, Rd); derivative = add(multiply(transpose(Rd), Rd), multiply(RT, Rdd))
    omega = [skew[2][1], skew[0][2], skew[1][0]]
    alpha = [derivative[2][1], derivative[0][2], derivative[1][0]]
    momentum = [i * x for i, x in zip(principal, omega)]; derivative_momentum = [i * x for i, x in zip(principal, alpha)]
    first, second = mv(Rd, momentum), mv(R, derivative_momentum)
    inertial_derivative = [a + b for a, b in zip(first, second)]; moment = mv(RT, inertial_derivative)
    return {'omega_rad_s': omega, 'omega_dot_body_rad_s2': alpha, 'moment_Nm': moment, 'kinetic_energy_J': math.fsum(i * x * x for i, x in zip(principal, omega)) / 2}

def energy(segment, u, speed, gravity, principal):
    phi, p, _, w, _ = rates(segment, u, speed, gravity)
    return (principal[0] * p * p + w * w * (principal[1] * math.sin(phi) ** 2 + principal[2] * math.cos(phi) ** 2)) / 2

def variation(segment, speed, gravity, principal, subdivisions):
    values = [energy(segment, j / subdivisions, speed, gravity, principal) for j in range(subdivisions + 1)]
    differences = [b - a for a, b in zip(values, values[1:])]
    return {'positive_J': math.fsum(max(v, 0.) for v in differences), 'negative_magnitude_J': math.fsum(max(-v, 0.) for v in differences), 'signed_J': values[-1] - values[0]}

def grid(segment, speed, gravity, principal, subdivisions):
    """Separate Euler component expansion; power is differentiated kinetic energy."""
    points = []
    ix, iy, iz = principal
    for j in range(subdivisions + 1):
        phi, p, a, w, wd = rates(segment, j / subdivisions, speed, gravity)
        sn, cs = math.sin(phi), math.cos(phi); q, r = w * sn, w * cs
        qd, rd = wd * sn + w * p * cs, wd * cs - w * p * sn
        moment = [ix * a + (iz - iy) * q * r, iy * qd + (ix - iz) * r * p, iz * rd + (iy - ix) * p * q]
        power = ix * p * a + w * wd * (iy * sn * sn + iz * cs * cs) + w * w * (iy - iz) * sn * cs * p
        points.append({'moment_Nm': moment, 'power_W': power, 'kinetic_energy_J': (ix * p * p + w * w * (iy * sn * sn + iz * cs * cs)) / 2})
    return points
