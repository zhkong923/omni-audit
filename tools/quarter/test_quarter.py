import unittest
import tempfile
from collections import Counter
from pathlib import Path

import quarter as q


class TestQuarter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = q.manifest()
        cls.answers = [dict(id=r["id"], answer=r["gold"]) for r in cls.rows]

    def test_balance(self):
        base = self.rows[::2]
        self.assertEqual(Counter(r["condition"] for r in base), dict(duration=48, boundaries=48))
        for quarter in range(1, 5):
            sub = [r for r in base if r["quarter"] == quarter]
            self.assertEqual(len(set(tuple(r["order"]) for r in sub)), 24)
            self.assertEqual(Counter(r["gold"] for r in sub), dict.fromkeys("ABCD", 6))

    def test_no_change(self):
        out = q.score(self.rows, reversed(self.answers))
        self.assertEqual(out["correct"], [96, 96])
        self.assertEqual(out["ci95_pp"], [0, 0])
        self.assertEqual(out["exact_p"], 1)

    def test_paired(self):
        def answer(r):
            i = int(r["id"][1:4])
            bad = i < 14 if r["condition"] == "duration" else 14 <= i < 23
            return "ABCD"[("ABCD".index(r["gold"])+int(bad))%4]
        out = q.score(self.rows, [dict(id=r["id"], answer=answer(r)) for r in self.rows])
        self.assertEqual((out["improved"],out["regressed"]), (14,9))
        self.assertAlmostEqual(out["exact_p"], 0.4048728942871094)

    def test_invalid(self):
        answers = [dict(r, answer=None) if r["id"].endswith("-1") else r for r in self.answers]
        out = q.score(self.rows, answers)
        self.assertEqual(out["invalid"], [0,96])
        self.assertEqual(out["net_pp"], -100)
        self.assertIsNone(out["complete_pp"])

    def test_reject(self):
        for bad in [self.answers[:-1], self.answers+[self.answers[0]],
                    self.answers[1:]+[dict(id="other",answer="A")],
                    self.answers[1:]+[dict(self.answers[0],answer="AA")]]:
            with self.assertRaises(ValueError):
                q.score(self.rows, bad)

    def test_media(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"demo"
            q.export(path)
            with self.assertRaises(FileExistsError):
                q.export(path)
            (path/"tone000.wav").write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                q.manifest(path)


if __name__ == "__main__":
    unittest.main()
