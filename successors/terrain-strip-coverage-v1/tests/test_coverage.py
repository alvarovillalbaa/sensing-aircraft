from fractions import Fraction as Q
import unittest

from coverage import minimum_strips


class CoverageTests(unittest.TestCase):
    def test_flat_count_matches_closed_form_and_single_strip(self):
        r = minimum_strips(Q(200), Q(100), Q(1, 2), Q(0), Q(0), Q(3, 10), 100)
        self.assertEqual(r["centres_m"], [-50, 20, 50])
        self.assertEqual((r["minimum_strips"], r["one_fewer_frontier_m"]), (3, 20))
        r = minimum_strips(Q(100), Q(100), Q(1, 2), Q(0), Q(0), Q(0), 100)
        self.assertEqual(r["centres_m"], [0])

    def test_two_slopes_need_a_third_strip_at_zero_overlap(self):
        r = minimum_strips(Q(200), Q(100), Q(1, 2), Q(1, 10), Q(0), Q(0), 100)
        self.assertEqual(r["centres_m"], [-55, Q(845, 19), 55])
        self.assertEqual(r["minimum_strips"], 3)
        cut = minimum_strips(Q(200), Q(100), Q(1, 2), Q(1, 10), Q(0), Q(0), 2)
        self.assertEqual((cut["status"], cut["frontier_m"]), ("ceiling_unresolved", Q(845, 19)))

    def test_domain_distinguishes_roll_parallel_rays_and_high_ground(self):
        for slope, roll, status in (
            (Q(0), Q(1, 2), "roll_outside_optical_domain"),
            (Q(2), Q(0), "ray_parallel_or_behind"),
            (Q(1), Q(0), "terrain_reaches_camera_datum"),
        ):
            with self.subTest(slope=slope, roll=roll):
                r = minimum_strips(Q(200), Q(100), Q(1, 2), slope, roll, Q(0), 100)
                self.assertEqual(r["status"], status)
