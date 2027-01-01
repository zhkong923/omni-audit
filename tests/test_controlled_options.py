import unittest

from src.benchmark.controlled_options import (balanced_rotations, remap, rotated_order,
    semantic_original_letter, strip_display_prefix, normalize_dataset_choices,
    safe_to_permute)


class ControlledOptionsTest(unittest.TestCase):
    def test_every_order_is_reproducible_and_changes_letters(self):
        for n in (2, 4, 5, 8):
            order = rotated_order("fixed-item", n)
            self.assertEqual(order, rotated_order("fixed-item", n))
            self.assertEqual(set(order), set(range(n)))
            self.assertNotEqual(order, tuple(range(n)))
            for original in range(n):
                mapped = remap([f"choice{i}" for i in range(n)], "ABCDEFGH"[original], order)
                self.assertEqual(semantic_original_letter(mapped["gold_new"], order), "ABCDEFGH"[original])

    def test_duplicate_text_still_maps_by_position(self):
        order = (2, 0, 1, 3)
        mapped = remap(["same", "same", "other", "last"], "B", order)
        self.assertEqual(mapped["gold_new"], "C")
        self.assertEqual(semantic_original_letter("C", order), "B")

    def test_invalid_order_rejected(self):
        with self.assertRaises(ValueError):
            remap(["one", "two"], "A", (0, 0))

    def test_invalid_answer_is_single_letter(self):
        for bad in ("", "AB", "ABC", None):
            with self.assertRaises(ValueError):
                semantic_original_letter(bad, (1, 0))
            with self.assertRaises(ValueError):
                remap(["one", "two"], bad, (1, 0))

    def test_original_prefix_and_position_reference(self):
        self.assertEqual(strip_display_prefix("A.Ancient story", "A"), "Ancient story")
        with self.assertRaises(ValueError):
            strip_display_prefix("B. Wrong prefix", "A")
        self.assertFalse(safe_to_permute("Choose one", ["Both A and B", "Other"]))
        self.assertFalse(safe_to_permute("Which is option A?", ["One", "Two"]))
        self.assertEqual(normalize_dataset_choices(["A First", "B Second"]),
                         ["First", "Second"])
        self.assertEqual(normalize_dataset_choices(["A.First", "B.Second"]),
                         ["First", "Second"])

    def test_balanced_rotations(self):
        items = [(f"q{i}", "ABCD"[i % 4], 4) for i in range(40)]
        orders = balanced_rotations(items)
        self.assertEqual(orders, balanced_rotations(list(reversed(items))))
        positions = [orders[q].index("ABCD".index(g)) for q, g, _ in items]
        self.assertLessEqual(max(positions.count(j) for j in range(4)) -
                             min(positions.count(j) for j in range(4)), 1)


if __name__ == "__main__":
    unittest.main()
