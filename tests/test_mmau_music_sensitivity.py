import unittest
from scripts.audit_mmau_and_human_evidence import music_sensitivity


def ledger(pairs):
    qs = [dict(task="music", id=i) for i in range(len(pairs))]
    idx = {(i, m): dict(correct=a, status="valid" if a is not None else "error")
           for i, (y, z) in enumerate(pairs) for m, a in zip("xyz", (False, y, z))}
    return dict(qs=qs, idx=idx)


class Music(unittest.TestCase):
    def test_frozen_counts(self):
        r = music_sensitivity(ledger([(True, True)]*242 + [(True, False)]*16
                                     + [(False, False)]*74 + [(True, None)]*2))
        self.assertEqual(r["upper_ITT_failed_wrong"], round(1800/334, 4))
        self.assertEqual(r["lower_if_failed_correct"], round(1600/334, 4))
        self.assertEqual(r["joint_valid_pp"], round(1600/332, 4))

    def test_deletion_can_change_numerator(self):
        r = music_sensitivity(ledger([(True, False), (False, None)]))
        self.assertEqual((r["upper_ITT_failed_wrong"],r["lower_if_failed_correct"],r["joint_valid_pp"]),
                         (50.,0.,100.))

    def test_complete(self):
        r = music_sensitivity(ledger([(False, True)]))
        for k in ("upper_ITT_failed_wrong", "lower_if_failed_correct", "joint_valid_pp"):
            self.assertEqual(r[k], -100.)

    def test_invalid(self):
        for pairs in ([], [(True, None)], [(None, True)], [(1,False)]):
            with self.assertRaises(ValueError):
                music_sensitivity(ledger(pairs))
