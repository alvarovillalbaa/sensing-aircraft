from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest


sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_center_error import audit_layout
from center_error import allowance, layout


class StripCenterErrorTests(unittest.TestCase):
    def test_both_extreme_offsets_reduce_the_greedy_step(self):
        reach = lambda position: position + 5
        result = layout(Q(10),Q(4),Q(1),20,reach)
        self.assertEqual(result["centres_m"],[-7,-4,-1,2,5,7])
        audit_layout(result,Q(10),Q(4),Q(1),20,reach,Counter())

    def test_exact_grid_threshold(self):
        def check(error, ceiling):
            return layout(Q(10),Q(4),error,ceiling,lambda position:position+5)
        result = allowance(1000,4,check)
        self.assertEqual(result["maximum_tested_pass_mm"],375)
        self.assertEqual(result["next_mm"],376)
        self.assertEqual(result["next"]["status"],"more_than_strip_limit")
        audit_layout(result["next"],Q(10),Q(4),Q(376,1000),4,lambda position:position+5,Counter())

    def test_edge_and_progress_exclusions_are_distinct(self):
        self.assertEqual(layout(Q(10),Q(1),Q(1),20,lambda x:x+6)["status"],"edge_unreachable")
        card = layout(Q(10),Q(4),Q(1),20,lambda x:x+2)
        self.assertEqual(card["status"],"no_forward_step")
        audit_layout(card,Q(10),Q(4),Q(1),20,lambda x:x+2,Counter())
