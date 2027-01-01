"""Synthetic paired outcomes; no benchmark data or model calls."""

import unittest

from src.benchmark.paired_analysis import (
    Item, cluster_bootstrap_difference, exact_paired_pvalue,
    holm_adjust, parse_option, summarize,
)
from scripts.summarize_paired import build_items


class PairedAnalysisTests(unittest.TestCase):
    def test_strict_option_parser_obeys_actual_choice_count(self):
        self.assertEqual(parse_option(" H) ", 8), "H")
        self.assertIsNone(parse_option("H", 4))
        self.assertIsNone(parse_option("The answer is A", 4))
        self.assertIsNone(parse_option("a", 4))

    def test_missingness_and_common_denominator_are_separate(self):
        rows = [
            Item("q1", "video1", {"x": True, "y": False, "z": True}),
            Item("q2", "video1", {"x": False, "y": True, "z": False}),
            Item("q3", "video2", {"x": None, "y": True, "z": True}),
        ]
        summary = summarize(rows, replicates=100, seed=1)
        self.assertEqual(summary["target_questions"], 3)
        self.assertEqual(summary["target_clusters"], 2)
        self.assertEqual(summary["common_valid_questions"], 2)
        self.assertEqual(summary["per_model"]["x"]["valid"], 2)
        self.assertEqual(summary["per_model"]["y"]["valid"], 3)
        self.assertEqual(summary["pairs"]["x-y"]["common_valid_difference"], 0)
        self.assertEqual(summary["pairs"]["x-y"]["missing_extreme_difference_bounds"],
                         [-1 / 3, 0])

    def test_cluster_resampling_keeps_question_weight(self):
        rows = [
            Item("q1", "a", {"x": True, "y": False}),
            Item("q2", "a", {"x": True, "y": False}),
            Item("q3", "b", {"x": False, "y": True}),
        ]
        first = cluster_bootstrap_difference(rows, "x", "y", replicates=200, seed=7)
        second = cluster_bootstrap_difference(rows, "x", "y", replicates=200, seed=7)
        self.assertEqual(first, second)
        self.assertLessEqual(first[0], 1 / 3)
        self.assertGreaterEqual(first[1], 1 / 3)

    def test_auxiliary_exact_test_and_holm(self):
        self.assertEqual(exact_paired_pvalue(0, 0), 1)
        self.assertEqual(exact_paired_pvalue(4, 0), 0.125)
        self.assertEqual(holm_adjust([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_derived_outcomes_preserve_missing_and_reject_duplicate_attempts(self):
        manifest = [{"question_id": "v:q0", "video_id": "v"}]
        records = [{"question_id": "v:q0", "model": "x", "status": "valid", "correct": True},
                   {"question_id": "v:q0", "model": "y", "status": "http_error", "correct": None}]
        items, statuses = build_items(manifest, records)
        self.assertEqual(items[0].correct, {"x": True, "y": None, "z": None})
        self.assertEqual(statuses["z"]["not_attempted"], 1)
        with self.assertRaisesRegex(ValueError, "duplicate outcome"):
            build_items(manifest, records + [records[0]])


if __name__ == "__main__":
    unittest.main()
