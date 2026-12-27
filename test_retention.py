"""Synthetic boundary fixtures only. No UCI download required."""

import unittest
from datetime import datetime, timedelta

import duckdb

from analyze import SQL, reconcile


class Retention(unittest.TestCase):
    start = datetime(2020, 1, 1, 9)

    def setUp(self):
        self.db = duckdb.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("""create table lines(sheet varchar, customer_id varchar, invoice varchar,
                         purchased_at timestamp, quantity integer, price double, stock_code varchar)""")

    def line(self, invoice, days=0, customer="A", qty=1, price=1, sheet="S1", seconds=0):
        when = self.start + timedelta(days=days, seconds=seconds)
        self.db.execute(
            "insert into lines values (?, ?, ?, ?, ?, ?, 'SKU')",
            [sheet, customer, invoice, when, qty, price],
        )

    def evaluate(self, horizon=150):
        # An anonymous line establishes the file watermark, not a buyer.
        self.line("end", horizon, customer=None)
        self.db.execute(SQL.read_text())
        reconcile(self.db)
        return self.db.execute("select * exclude(cohort) from retention").fetchall()

    def test_cumulative_horizons(self):
        for days in (30, 60, 90, 180):
            self.line("first", customer=str(days))
            self.line("second", days, customer=str(days))
        self.evaluate(horizon=220)
        self.assertEqual(
            self.db.execute("select days, buyers, repeaters from windows order by days").fetchall(),
            [(30, 4, 1), (60, 4, 2), (90, 4, 3), (180, 4, 4)],
        )

    def test_only_first_timestamp_supplies_stock_codes(self):
        self.line("one")
        self.line("one", sheet="S2")
        self.line("two", 100)
        self.line("one", customer="B")
        self.line("two", 90, customer="B")
        self.db.execute("update lines set stock_code='FUTURE' where invoice='two'")
        self.evaluate(horizon=220)
        self.db.execute((SQL.parent / "landmark.sql").read_text())
        self.assertEqual(
            self.db.execute("select customer_id,breadth,returned from landmarks").fetchall(),
            [("A", 1, 1)],
        )

    def test_exact_day_90(self):
        self.line("one")
        self.line("two", 90)
        self.assertEqual(self.evaluate(), [(1, 1, 100.0)])

    def test_day_91(self):
        self.line("one")
        self.line("two", 91)
        self.assertEqual(self.evaluate(), [(1, 0, 0.0)])

    def test_one_second_too_late(self):
        self.line("one")
        self.line("two", 90, seconds=1)
        self.assertEqual(self.evaluate(), [(1, 0, 0.0)])

    def test_invoice_lines_and_overlap(self):
        self.line("one")
        self.line("one")
        self.line("one", sheet="S2")
        self.line("one", 2)
        self.assertEqual(self.evaluate(), [(1, 0, 0.0)])
        self.assertEqual(
            self.db.execute("select sheet_count,timestamp_count from purchases").fetchall(),
            [(2, 2)],
        )

    def test_count_people_not_lines(self):
        self.line("one")
        self.line("two", 5)
        self.line("three", 10)
        self.line("four", customer="B")
        self.assertEqual(self.evaluate(), [(2, 1, 50.0)])

    def test_invalid_lines(self):
        self.line("one")
        self.line(" c123", 1)
        self.line("C999", 2)
        self.line("two", 3, qty=-1)
        self.line("three", 4, qty=0)
        self.line("four", 5, price=-1)
        self.line("five", 6, price=0)
        self.line("six", 7, customer="  ")
        self.line("", 8)
        self.assertEqual(self.evaluate(), [(1, 0, 0.0)])

    def test_simultaneous_different_invoices(self):
        self.line("one")
        self.line("two")
        self.assertEqual(self.evaluate(), [(1, 0, 0.0)])

    def test_incomplete_month_and_exact_followup(self):
        self.line("one")
        self.line("two", 90)
        self.line("three", 1, customer="B")
        self.line("four", 5, customer="B")  # early repeat does not bypass eligibility
        self.assertEqual(self.evaluate(horizon=90), [])
        self.assertEqual(
            self.db.execute("select * exclude(cohort) from coverage").fetchall(), [(2, 1, 1, False)]
        )

    def test_no_mature_buyers(self):
        self.line("one")
        self.assertEqual(self.evaluate(horizon=89), [])
        self.assertEqual(
            self.db.execute("select eligible_customers from coverage").fetchone(), (0,)
        )


if __name__ == "__main__":
    unittest.main()
