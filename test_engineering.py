"""Synthetic overlap, leakage and release-gate tests; no private data fixtures."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

import duckdb
import numpy as np

from acquire import ROOT
from behavior import describe
from contracts import audit
from evaluate import require_separation, write_calibration


class Engineering(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.db.execute("""create table lines(sheet varchar,customer_id varchar,invoice varchar,
          purchased_at timestamp,quantity integer,price double,stock_code varchar);
          insert into lines values ('A','X','01','2020-01-03',2,3.5,'s'),('A','X','01','2020-01-03',2,3.5,'s'),
          ('B','X','01','2020-01-03',2,3.5,'s'),('A','X','02','2020-02-02',1,5,'s'),
          ('B',NULL,'last','2020-12-30',1,1,'s')""")
        for name in ("retention.sql", "bi.sql"):
            self.db.execute((ROOT / name).read_text())

    def test_overlap_preserves_within_sheet_copies(self):
        b = describe(self.db)
        self.assertEqual((b["totals"]["gross_gbp"], b["totals"]["unadjusted_gbp"]), (19, 26))
        self.assertEqual((b["totals"]["invoices"], b["intervals"]["median_days"]), (2, 30))
        self.assertEqual(b["sensitivity"][0], {"label": "Reference", "buyers": 1, "repeaters": 1})

    def test_quality_warning_does_not_block(self):
        report = audit(self.db)
        self.assertFalse(any(report["violations"].values()))
        rule = next(r for r in report["rules"] if r["rule_id"] == "identity_coverage")
        self.assertEqual(
            (rule["status"], rule["severity"], rule["affected_records"]), ("FAIL", "WARNING", 1)
        )

    def test_duplicate_outcome_blocks_and_records_failure(self):
        self.db.execute("insert into outcomes select * from outcomes limit 1")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "failure.json"
            with self.assertRaisesRegex(ValueError, "Quality gate"):
                audit(self.db, path)
            rule = next(
                r
                for r in json.loads(path.read_text())["rules"]
                if r["rule_id"] == "duplicate_outcomes"
            )
            self.assertEqual(
                (rule["status"], rule["severity"], rule["observed"]), ("FAIL", "BLOCKER", 1)
            )

    def test_missing_coverage_counts_unaccounted_outcomes_as_blockers(self):
        self.db.execute("delete from coverage")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "failure.json"
            with self.assertRaisesRegex(ValueError, "Quality gate"):
                audit(self.db, path)
            report = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(report["violations"]["unbalanced_coverage"], 1)
        rule = next(r for r in report["rules"] if r["rule_id"] == "unbalanced_coverage")
        self.assertEqual((rule["status"], rule["severity"]), ("FAIL", "BLOCKER"))

    def test_missing_window_count_is_a_blocker(self):
        self.db.execute("create temp table staging_windows as select * from windows")
        self.db.execute("update staging_windows set repeaters = null where days = 30")
        self.db.execute("create or replace temp view windows as select * from staging_windows")

        with self.assertRaisesRegex(ValueError, "'cross_window_errors': 1"):
            audit(self.db)

    def test_calibration_edges_and_empty_bands(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bins.csv"
            write_calibration(path, np.array([0, 1, 1]), np.array([0.2, 0.3, 1.0]))
            with path.open(newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([int(r["buyers"]) for r in rows], [0, 1, 1, 0, 1])
            self.assertEqual(rows[0]["observed_rate"], "")
            self.assertEqual(rows[-1]["observed_rate"], "1.000000")

    def test_equal_split_boundary_is_leakage(self):
        with self.assertRaises(ValueError):
            require_separation("2011-03-01", "2011-03-01")
