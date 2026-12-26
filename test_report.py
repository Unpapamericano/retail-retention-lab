"""Synthetic contract failures plus regression checks against real public aggregates."""

import unittest
from datetime import date

from report import DAYS, load_rows, validate


class Report(unittest.TestCase):
    month = date(2020, 1, 1)

    def test_denominator_drift(self):
        with self.assertRaisesRegex(ValueError, "denominator"):
            validate([(self.month, 30, 10, 3), (self.month, 60, 9, 4)])

    def test_reject_decreasing_cumulative_counts(self):
        with self.assertRaisesRegex(ValueError, "cumulative"):
            validate([(self.month, 30, 10, 5), (self.month, 60, 10, 4)])

    def test_reject_impossible_rate(self):
        with self.assertRaisesRegex(ValueError, "Invalid"):
            validate([(self.month, 30, 10, 11)])

    def test_real_fixed_cohort_snapshot(self):
        fixed = [row for row in load_rows() if 180 in row]
        self.assertEqual(len(fixed), 18)
        self.assertEqual(sum(r["buyers"] for r in fixed), 4933)
        self.assertEqual([sum(r[d] for r in fixed) for d in DAYS], [1121, 1856, 2296, 3077])

    def test_real_primary_snapshot(self):
        mature = [row for row in load_rows() if 90 in row]
        self.assertEqual(len(mature), 21)
        self.assertEqual(sum(r["buyers"] for r in mature), 5249)
        self.assertEqual(sum(r[90] for r in mature), 2462)
