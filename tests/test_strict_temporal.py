"""Regression checks for strict UTC holdout and cross-cutoff relistings."""
import unittest
from pathlib import Path

import pandas as pd

from src.data.splitter import create_temporal_split


class StrictTemporalTests(unittest.TestCase):
    def assert_safe(self, parts):
        times = [pd.to_datetime(p.published_at, utc=True) for p in parts]
        self.assertLess(times[0].max(), times[1].min())
        self.assertLess(times[1].max(), times[2].min())
        groups = [set(p.property_group_id) for p in parts]
        self.assertFalse(groups[0] & groups[1])
        self.assertFalse(groups[0] & groups[2])
        self.assertFalse(groups[1] & groups[2])

    def test_long_relisting_and_equal_cutoff(self):
        rows = [(f"g{i}", f"2026-12-{i+1:02}T00:00:00+00:00") for i in range(10)]
        rows += [("g0", "2026-12-10T00:00:00+00:00"), ("tie", "2026-12-07T00:00:00+00:00"),
                 ("undated", None), (None, "2026-12-03T00:00:00+00:00")]
        frame = pd.DataFrame(rows, columns=["property_group_id", "published_at"])
        parts = create_temporal_split(frame, .55, .18)
        self.assert_safe(parts)
        all_groups = set(pd.concat(parts).property_group_id)
        self.assertNotIn("g0", all_groups)
        self.assertNotIn("undated", all_groups)
        self.assertEqual(sum(map(len, parts)), 10)

    def test_frozen_timestamped_snapshot(self):
        root = Path(__file__).resolve().parents[1] / "data" / "processed"
        old = [pd.read_parquet(root / f"temporal_{name}.parquet") for name in ("train", "val", "test")]
        parts = create_temporal_split(pd.concat(old, ignore_index=True))
        self.assert_safe(parts)
        self.assertEqual(tuple(map(len, parts)), (362, 78, 81))
        self.assertEqual(sum(map(len, old)) - sum(map(len, parts)), 10)

    def test_rejects_degenerate_input(self):
        frame = pd.DataFrame({"property_group_id": ["a", "b", "c"], "published_at": ["2026-12-01"] * 3})
        with self.assertRaises(ValueError):
            create_temporal_split(frame, .34, .33)
        with self.assertRaises(ValueError):
            create_temporal_split(frame, .9, .3)


if __name__ == "__main__":
    unittest.main()
