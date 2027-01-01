import json
import unittest
from scripts.rq3_review_cover import CONDITIONS, select as checked, load_items
from pathlib import Path
from tempfile import TemporaryDirectory

ITEMS = [dict(question_id=str(i), n_choices=4, gold_original="A") for i in range(4)]


def select(rows):
    return checked(rows, ITEMS)


def sample(y=0, z=0):
    rows = []
    for m, i, target, other in (("x", 0, "011", "110"), ("y", y, "100", "011"),
                                 ("z", z, "010", "111")):
        for q in range(4):
            bits = target if q == i else other if q == 3 else "000"
            for c, b in zip(CONDITIONS, bits + bits[-1]):
                for rep in ("a", "b"):
                    rows.append(dict(question_id=str(q), model=m, condition=c+"__"+rep,
                                     answer_original_semantic="A" if b == "1" else "B",
                                     answer_displayed="A" if b == "1" else "B", correct=b == "1", status="valid"))
    return rows


class ReviewCover(unittest.TestCase):
    def test_sizes(self):
        for y, z, expected in ((0, 0, 1), (1, 1, 2), (1, 2, 3)):
            chosen = select(reversed(sample(y, z)))
            self.assertEqual(len(chosen), expected)
            self.assertEqual(sorted(m for row in chosen for m in row["inspect"]), list("xyz"))

    def test_integrity(self):
        rows = sample()
        for bad in (rows[:-1], rows + rows[:1]):
            with self.assertRaises(ValueError):
                select(bad)
        for patch in (dict(status="invalid"), dict(answer_original_semantic="C"),
                      dict(correct=True), dict(condition="T__c")):
            with self.assertRaises(ValueError):
                select([dict(rows[0], **patch)] + rows[1:])

    def test_snapshot(self):
        rows = sample()
        for r in rows:
            if r["model"] == "z" and r["question_id"] == "0":
                r.update(correct=False, answer_displayed="B", answer_original_semantic="B")
        with self.assertRaisesRegex(ValueError, "snapshot"):
            select(rows)

    def test_all_wrong_false_negative(self):
        rows = sample()
        for r in rows:
            if r["question_id"] == "2":
                self.assertFalse(r["correct"])
                r.update(answer_displayed="A", answer_original_semantic="A")
        with self.assertRaisesRegex(ValueError, "Frozen gold"):
            select(rows)

    def test_wrong_score_and_conflicting_labels(self):
        rows = sample()
        for change in [dict(correct=True), dict(answer_displayed="B", answer_original_semantic="B", correct=True)]:
            with self.assertRaisesRegex(ValueError, "Frozen gold"):
                select([dict(rows[0], **change)] + rows[1:])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            checked(rows, ITEMS + [dict(ITEMS[0], gold_original="B")])
        with self.assertRaisesRegex(ValueError, "Frozen gold"):
            checked(rows, [dict(ITEMS[0], gold_original="C")] + ITEMS[1:])

    def test_digest(self):
        with TemporaryDirectory() as d:
            p = Path(d)/"plan.json"
            p.write_bytes(json.dumps({"items": ITEMS}).encode())
            self.assertEqual(load_items(p), ITEMS)
            p.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "digest"):
                load_items(p)
