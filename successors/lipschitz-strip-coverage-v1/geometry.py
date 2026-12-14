"""Parametric vertex proof for shared Lipschitz terrain overlap."""

from fractions import Fraction as Q
from itertools import combinations, pairwise


def scaled(row, factor):
    return tuple(x * factor for x in row)


def add(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=True))


def difference(a, b):
    return add(a, scaled(b, -1))


def unit(axis):
    return tuple(Q(i == axis) for i in range(5))


def affine_basis(rows):
    """Solve three active equations for affine functions of the camera center."""
    matrix = [list(row[:3]) + [-row[3], -row[4]] for row in rows]
    for j in range(3):
        pivot = next((i for i in range(j, 3) if matrix[i][j]), None)
        if pivot is None:
            return None
        matrix[j], matrix[pivot] = matrix[pivot], matrix[j]
        matrix[j] = scaled(matrix[j], 1 / matrix[j][j])
        for i in range(3):
            if i != j and matrix[i][j]:
                matrix[i] = difference(matrix[i], scaled(matrix[j], matrix[i][j]))
    return tuple(tuple(row[3:]) for row in matrix)


def substitute(row, variables):
    result = row[3:]
    for coefficient, value in zip(row[:3], variables, strict=True):
        result = add(result, scaled(value, coefficient))
    return result


def region_rows(q, cap, gradient):
    left, right, middle_height, camera = (unit(i) for i in range(4))
    c = scaled(unit(4), cap)
    zero = scaled(c, 0)
    middle = add(scaled(left, q), scaled(right, 1 - q))
    samples = ((left, add(difference(c, camera), left)),
               (middle, middle_height),
               (right, difference(add(c, camera), right)))
    for datum in range(4):
        order = samples[:datum] + ((zero, zero),) + samples[datum:]
        inequalities = [difference(camera, left), difference(right, camera)]
        if datum:
            inequalities.append(scaled(samples[datum - 1][0], -1))
        if datum < len(samples):
            inequalities.append(samples[datum][0])
        for (x, y), (u, v) in pairwise(order):
            size = scaled(difference(u, x), gradient)
            change = difference(v, y)
            inequalities.extend((add(size, change), difference(size, change)))
        yield inequalities, difference(add(middle, c), middle_height)


def feasible_domain(rows, variables, domain):
    low, high = domain
    for row in rows:
        slope, intercept = substitute(row, variables)
        if slope > 0:
            low = max(low, -intercept / slope)
        elif slope < 0:
            high = min(high, -intercept / slope)
        elif intercept < 0:
            return None
        if low > high:
            return None
    return low, high


def candidate_lines(q, cap, gradient, domain):
    candidates = {}
    for constraints, objective in region_rows(q, cap, gradient):
        for opt in combinations(constraints, 3):
            values = affine_basis(opt)
            if values is None:
                continue
            segment = feasible_domain(constraints, values, domain)
            if segment is not None:
                line = substitute(objective, values)
                candidates.setdefault((segment, line), values)
    return [(segment, line, v) for (segment, line), v in candidates.items()]


def apply(line, x):
    return line[0] * x + line[1]


def minimum(candidates, x):
    return min((apply(line, x), variables)
               for (lo, hi), line, variables in candidates if lo <= x <= hi)


def first_at_least(candidates, threshold, domain):
    """Invert the increasing lower envelope using the rightmost failing point."""
    low, high = domain
    if minimum(candidates, high)[0] < threshold:
        raise ValueError("reflected center leaves map")
    for (a, b), (slope, intercept), _ in candidates:
        if slope > 0 and slope * a + intercept < threshold:
            low = max(low, min(b, (threshold - intercept) / slope))
        elif slope <= 0 and slope * b + intercept < threshold:
            low = max(low, b)
    return low


def worst_profile(candidates, camera, q, cap, k):
    allowance, variables = minimum(candidates, camera)
    left, right, elevation = (apply(v, camera) for v in variables)
    middle = q * left + (1 - q) * right
    points = sorted(set(((Q(0), Q(0)), (left, (cap - camera + left) / k),
                         (right, (cap + camera - right) / k), (middle, elevation / k))))
    return allowance, points
