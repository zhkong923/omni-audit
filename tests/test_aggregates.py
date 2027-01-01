import csv
from pathlib import Path
import unittest


class PublishedContrasts(unittest.TestCase):
    def test_cross_checks(self):
        with Path("results/contrasts.csv").open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        values = {r["contrast"]: tuple(int(r[k]) for k in ("before", "after", "decisions"))
                  for r in rows}
        self.assertEqual(len(rows), 7)
        self.assertEqual(values["dave_intact_plus_wav"],
                         (19+17+24+7+5+1+4+9+1, 40+45+45+4+5+9+4+9+9, (58+13+13)*3))
        self.assertEqual(values["quarter_boundaries"], (58+56+79, 89+92+96, 96*3))
        self.assertEqual(values["tagged_sound_selection"], (5, 423, 144*3))
        steady, sweep = (values[k+"_long_minus_short"] for k in ("steady", "sweep"))
        interaction = (sweep[0]-sweep[1]) - (steady[0]-steady[1])
        self.assertEqual(interaction, 84)
        self.assertEqual(round(100*interaction/432, 2), 19.44)
        self.assertIn("1 19.44 ", Path("report/inter.dat").read_text())
        self.assertEqual(sum(int(line.split()[2]) for line in
                             Path("report/quarters.dat").read_text().splitlines()[1:]), 84)
