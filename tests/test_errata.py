import unittest
import numpy as np
from pathlib import Path
from scripts import marker_report as mr, dave_source_risk as dr, analyze_rq3c_fine_grained as fg


class Errata(unittest.TestCase):
    def test_protocol(self):
        data = Path("tests/protocol.txt").read_bytes()
        lines = data.splitlines(keepends=True)
        frozen = b"".join(lines[:1]+lines[3:])
        for valid in (data, frozen):
            self.assertEqual(mr.protocol_digest(valid), mr.FROZEN_PROTOCOL)
        for invalid in (data+b" ", frozen[:-1], data.replace(lines[2], b"new stop"), data.replace(lines[-1], b"x")):
            with self.assertRaises(ValueError):
                mr.protocol_digest(invalid)

    def test_costs(self):
        a = np.array([[0,0,0,1,2,3],[0,0,0,1,2,1.00001],[0,0,0,2,1,3]], float)
        self.assertEqual(dr.matched_winners(a), ("X","X","Y"))
        a[1,5] = 1
        self.assertEqual(dr.matched_winners(a)[1],"XZ")
        a[0,0] = np.nan
        with self.assertRaises(ValueError):
            dr.matched_winners(a)

    def test_same_estimand(self):
        rows = [dict(cluster_id=str(i), correct=dict(x=x,y=y,z=z)) for i,(x,y,z) in
                enumerate([(True,False,True),(True,False,False),(False,True,None)])]
        r = fg.summarize_items(rows,key="demo",replicates=250)
        pair = next(v["x-y"] for v in r.values() if isinstance(v,dict) and "x-y" in v)
        self.assertEqual(pair["first_minus_second_accuracy"], 1)
        self.assertEqual(pair["cluster_bootstrap_95_interval"], [1.,1.])
