from __future__ import annotations

import unittest
from datetime import UTC, datetime

from benchmark_persistence import (
    _synthetic_row,
    partition_ranges,
    percentile,
    validate_parameters,
)


class BenchmarkHelperTests(unittest.TestCase):
    def test_synthetic_rows_use_the_source_scoped_identity_tuple(self) -> None:
        row = _synthetic_row(7, datetime(2026, 12, 27, tzinfo=UTC))
        self.assertEqual(row[0], "synthetic-source-07")
        self.assertEqual(row[1], "synthetic-article-000000000007")
        self.assertEqual(row[2], "source-id-v1")
        self.assertEqual(row[3], "https://example.invalid/articles/000000000007")

    def test_percentile_uses_nearest_rank(self) -> None:
        self.assertEqual(percentile([4.0, 1.0, 3.0, 2.0], 50), 2.0)
        self.assertEqual(percentile([4.0, 1.0, 3.0, 2.0], 95), 4.0)
        self.assertEqual(percentile([4.0, 1.0, 3.0, 2.0], 99), 4.0)

    def test_percentile_returns_none_for_no_samples(self) -> None:
        self.assertIsNone(percentile([], 50))

    def test_percentile_rejects_out_of_range_values(self) -> None:
        for value in (0, -1, 100.1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                percentile([1.0], value)

    def test_partition_ranges_are_balanced_contiguous_and_complete(self) -> None:
        self.assertEqual(partition_ranges(10, 3), ((0, 4), (4, 7), (7, 10)))

    def test_partition_ranges_support_more_workers_than_rows(self) -> None:
        self.assertEqual(partition_ranges(2, 4), ((0, 1), (1, 2), (2, 2), (2, 2)))

    def test_partition_ranges_reject_invalid_values(self) -> None:
        for total, workers in ((-1, 1), (True, 1), (1, 0), (1, False)):
            with self.subTest(total=total, workers=workers), self.assertRaises(ValueError):
                partition_ranges(total, workers)

    def test_benchmark_parameters_must_be_positive_integers(self) -> None:
        validate_parameters(rows=10, batch_size=2, concurrency=2, lookup_samples=3)
        for name in ("rows", "batch_size", "concurrency", "lookup_samples"):
            values = {"rows": 10, "batch_size": 2, "concurrency": 2, "lookup_samples": 3}
            values[name] = 0
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_parameters(**values)


if __name__ == "__main__":
    unittest.main()
