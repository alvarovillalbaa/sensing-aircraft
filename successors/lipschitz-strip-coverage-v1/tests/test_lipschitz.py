from fractions import Fraction as Q
import unittest

from audit_lipschitz import pair_limit, invert_ray
from geometry import candidate_lines, first_at_least, minimum, worst_profile
from run_lipschitz import count


class LipschitzTests(unittest.TestCase):
    def test_polygon_and_basis_agree_across_datum_orderings(self):
        domain = (Q(-28), Q(28))
        for q, g in [(Q(0), Q(1, 10)), (Q(3, 10), Q(1, 10)), (Q(3, 10), Q(0))]:
            cap = Q(10)
            table = candidate_lines(q, cap, g, domain)
            for x in map(Q, (-28, -25, -10, -2, 0, 1, 8, 17, 28)):
                exact, _ = minimum(table, x)
                self.assertEqual(exact, pair_limit(x, q, cap, g))
                self.assertEqual(first_at_least(table, exact, domain), x)

    def test_worst_profile_attains_first_width_limit(self):
        q, k, g, cap, x = Q(3, 10), Q(1, 2), Q(1, 10), Q(10), Q(-3)
        table = candidate_lines(q, cap, g, (Q(-40), Q(40)))
        y, p = worst_profile(table, x, q, cap, k)
        left = invert_ray(p, k, -1, x - cap)
        right = invert_ray(p, k, 1, x + cap)
        second = invert_ray(p, k, -1, y - cap)
        self.assertEqual(right - second, q * (right - left))

    def test_closed_flat_layout(self):
        domain = (Q(-50), Q(50))
        cap = Q(22)
        table = candidate_lines(Q(3, 10), cap, Q(0), domain)
        expected = [Q(-28), Q(14, 5), Q(28)]
        self.assertEqual(count(table, domain, cap, 128)["centres_m"], expected)


if __name__ == "__main__":
    unittest.main()
