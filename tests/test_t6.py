import numpy as np,unittest
from collections import Counter
from scripts.audit_mmau_and_human_evidence import sample_counts,prepare_counts
from scripts import quarter_replay as q
class Metadata(unittest.TestCase):
 def test_relocation(self):
    from scripts.audit_submission_evidence import resolve_raw_log
    from pathlib import Path
    run=Path("artifacts/raw/dave_option_semantics_v3")
    source="old_tree/artifacts/raw/dave_option_semantics_v3/raw_inference/"
    self.assertEqual(resolve_raw_log(source+"choice.json",run),(run/"raw_inference/choice.json").resolve())
    with self.assertRaises(ValueError):resolve_raw_log(source+"../../outside",run)
    with self.assertRaises(ValueError):resolve_raw_log("wrong/raw_inference/choice.json",run)
 def test_repeated(self):
    p=prepare_counts(np.ones((7,3)),list('aaabbcd'))
    self.assertEqual(sample_counts(p),dict(n_questions=7))
    self.assertEqual(sample_counts(prepare_counts(np.ones((4,3)),list('abcd')),7),dict(n_questions=7,n_source_rows=4))
 def test_real_sizes_simulated(self):
    for n in [1000,998,987]:
        m=np.full((n,9),np.nan)
        for i in range(n):m[i,3*(i%3):3*(i%3)+3]=1
        self.assertEqual(sample_counts(prepare_counts(m,list(map(str,range(n)))))['n_questions'],n)
class SimulatedQuarter(unittest.TestCase):
 def test_balance(self):
    a=q.designs()
    self.assertEqual(len(a),96)
    self.assertEqual(Counter((v['q'],v['letter']) for v in a),Counter({(i,j):6 for i in range(4) for j in range(4)}))
    for i in range(4):
        self.assertEqual(len({tuple(v['order'])for v in a if v['q']==i}),24)
    self.assertEqual(len({q.sha(q.audio(v))for v in a}),96)
 def test_invalid(self):
    with self.assertRaises(ValueError):q.answer(dict(status_code=503))
    with self.assertRaises(ValueError):q.answer(dict(status_code=200,raw_response_base64=''))
