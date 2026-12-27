"""Synthetic event-time examples and a separate regression on public aggregates."""

import unittest
from datetime import timedelta

import duckdb

from acquire import ROOT
from report import load_rows
from survival import estimate, load_curve


def step(days, events, censored, matched_events, risk, matched_total=2):
    return timedelta(days=days), events, censored, matched_events, risk, matched_total


class Survival(unittest.TestCase):
    def test_exact_time_and_tied_censor(self):
        # Synthetic: censor one before the event, one at the event, one remaining.
        rows = estimate([step(2, 0, 1, 0, 4), step(30, 1, 1, 1, 3), step(210, 0, 1, 0, 1)])
        self.assertAlmostEqual(rows[0]["km_next_30"], 1 / 3)
        self.assertEqual(rows[1]["at_risk"], 1)
        self.assertAlmostEqual(rows[-1]["km_cumulative"], 1 / 3)

    def test_censoring_is_not_a_purchase(self):
        rows = estimate([step(0, 0, 1, 0, 4), step(15, 0, 1, 0, 3), step(200, 0, 2, 0, 2)])
        self.assertEqual(rows[0]["at_risk"], 3)
        self.assertEqual(rows[-1]["km_cumulative"], 0)

    def test_conditional_and_cumulative_are_distinct(self):
        rows = estimate(
            [step(30, 1, 0, 1, 4, 4), step(30.001, 1, 0, 1, 3, 4), step(200, 0, 2, 0, 2, 4)]
        )
        self.assertEqual(rows[0]["events"], 1)
        self.assertAlmostEqual(rows[1]["km_next_30"], 1 / 3)
        self.assertEqual(rows[1]["km_cumulative"], 0.5)

    def test_bad_risk_count(self):
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            estimate([step(15, 0, 1, 0, 3), step(20, 1, 0, 1, 3)])

    def test_sql_ties_and_matched_flag(self):
        with duckdb.connect(":memory:") as con:
            con.execute("""create view bounds as select timestamp '2021-01-01' observed_through;
                create view outcomes as select *,date_trunc('month',first_at) as cohort from (values
                (timestamp '2020-01-01',timestamp '2020-01-31'),
                (timestamp '2020-12-02',null),
                (timestamp '2020-01-02',null)) t(first_at,next_at);""")
            con.execute((ROOT / "survival.sql").read_text())
            self.assertEqual(
                con.execute("""select events,censored,matched_events,at_risk,matched_total
                from risk_steps order by elapsed limit 1""").fetchone(),
                (1, 1, 1, 3, 2),
            )

    def test_public_snapshot(self):
        rows = load_curve(load_rows())
        self.assertEqual(rows[3]["at_risk"], 2797)
        self.assertEqual(rows[3]["events"], 361)
        self.assertEqual(rows[3]["matched_events"], 336)
        self.assertAlmostEqual(rows[-1]["km_cumulative"], 0.6325397952)
