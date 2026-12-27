"""Release claim, immutable snapshot and integrity regressions."""

import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import release
from acquire import ROOT


class Release(unittest.TestCase):
    def test_headline_denominators(self):
        with (ROOT / "windows.csv").open() as f:
            rows = list(csv.DictReader(f))
        windows = {
            d: {
                r["cohort"]: (int(r["buyers"]), int(r["repeaters"]))
                for r in rows
                if int(r["days"]) == d
            }
            for d in (30, 60, 90, 180)
        }
        self.assertEqual(len(rows), 84)
        self.assertEqual(
            [
                (sum(n for n, k in w.values()), sum(k for n, k in w.values()))
                for w in windows.values()
            ],
            [(5659, 1304), (5438, 2069), (5249, 2462), (4933, 3077)],
        )
        a = sum(windows[90][m][1] for m in windows[180])
        b = sum(x[1] for x in windows[180].values())
        n = sum(x[0] for x in windows[180].values())
        self.assertEqual((b - a, n - a), (781, 2637))
        quality = json.loads((ROOT / "quality.json").read_text())
        self.assertEqual(sum(quality["line_disposition"].values()), 1067371)
        self.assertFalse(any(quality["violations"].values()))
        t = json.loads((ROOT / "behavior.json").read_text())["totals"]
        self.assertEqual(
            (t["buyers"], t["top_one_pct_share"], t["overlap_lines"]), (5878, 31.89, 14504)
        )
        m = json.loads((ROOT / "backtest.json").read_text())
        self.assertEqual(
            (m["test_buyers"], m["test_returns"], m["logistic"]["brier"], m["baseline"]["brier"]),
            (419, 96, 0.188592, 0.190851),
        )

    def test_immutable_versions_and_rollback(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            store = root / "versions"
            (root / "public-files.txt").write_text("notes.md\n")
            (root / "notes.md").write_text("reviewed")
            with patch.object(release, "ROOT", root):
                first = release.build(store, "v1.0.0")
                old = release.activate(store, "v1.0.0")
                release.build(store, "v1.0.0")
                (root / "notes.md").write_text("changed")
                with self.assertRaises(ValueError):
                    release.build(store, "v1.0.0")
                release.build(store, "v1.0.1")
                release.activate(store, "v1.0.1")
                self.assertEqual(release.activate(store, "v1.0.0"), old)
                (first / release.NAME / "notes.md").write_text("tampered")
                with self.assertRaises(ValueError):
                    release.verify(first, "v1.0.0")
