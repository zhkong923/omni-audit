import unittest,tempfile
from pathlib import Path
import quarter
class StrictRows(unittest.TestCase):
    def test_duplicates(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'rows'
            for obj in [r'{"answer":"A","answer":"B"}',r'{"id":"x","id":"x"}',
                        r'{"id":"x","\u0069d":"y"}',r'{"outer":{"key":0,"key":1}}',
                        r'{"a":[{"key":null,"key":null}]}',r'{"prompt":"x","prompt":"y"}']:
                with self.subTest(obj=obj):
                    p.write_text('{}\n'+obj+'\n',encoding='utf-8-sig')
                    with self.assertRaisesRegex(ValueError,'line 2'):
                        quarter.read_rows(p)
    def test_valid(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'rows'
            p.write_text('{"id":"a","answer":null}\n\n{"id":"b","answer":"B"}\n',encoding='utf-8-sig')
            self.assertEqual(quarter.read_rows(p),[dict(id='a',answer=None),dict(id='b',answer='B')])
