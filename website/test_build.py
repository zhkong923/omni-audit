import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import shutil

import build


class Export(unittest.TestCase):
    def make_test_link(self, path):
        try:
            path.symlink_to("other")
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows requires permission to create this test symlink")
            raise

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "site"
            build.stage(target)
            self.assertEqual({p.relative_to(target).as_posix() for p in target.rglob("*")
                              if p.is_file()}, set(build.FILES) | set(build.publications()))
            with self.assertRaises(FileExistsError):
                build.stage(target)

    def test_publications(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            web = root / "website"
            web.mkdir()
            docs = root / "publications"
            docs.mkdir()
            lock = web / "publications.json"
            data = {name: b"%PDF-TEST-ONLY " + name.encode() for name in build.PDFS}
            pins = {name: hashlib.sha256(raw).hexdigest() for name, raw in data.items()}
            for name, raw in data.items():
                (docs / name).write_bytes(raw)
            with patch.object(build, "WEB", web), patch.object(build, "ROOT", root):
                payload = {"index.html": build.MARKER}
                lock.write_text("{}")
                build.add_publications(payload)
                self.assertEqual(payload, {"index.html": build.MARKER})
                for invalid in ([], {"paper.pdf": pins["paper.pdf"]},
                                {**pins, "../other.pdf": ""}, {**pins, "paper.pdf": "0"*64}):
                    lock.write_text(json.dumps(invalid))
                    with self.assertRaises(ValueError):
                        build.add_publications(payload.copy())
                lock.write_text(json.dumps(pins))
                build.add_publications(payload)
                for name in pins:
                    self.assertEqual(payload[name], data[name])
                    self.assertIn(f'href="{name}" download'.encode(), payload["index.html"])
                source = docs / "paper.pdf"
                source.rename(docs / "other")
                with self.assertRaises(ValueError):
                    build.add_publications({})
                with self.subTest(symlink=source.name):
                    self.make_test_link(source)
                    with self.assertRaisesRegex(ValueError, "Links"):
                        build.add_publications({})

    def test_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            web = root / "website"
            web.mkdir()
            for name in ("index.html", "manifest.json"):
                shutil.copyfile(build.WEB / name, web / name)
            with patch.object(build, "WEB", web), patch.object(build, "ROOT", root):
                file = web / "index.html"
                file.write_text("modified")
                with self.assertRaisesRegex(ValueError, "Review required"):
                    build.stage(root / "site")
                file.rename(web / "other")
                with self.subTest(symlink=file.name):
                    self.make_test_link(file)
                    with self.assertRaisesRegex(ValueError, "Links"):
                        build.stage(root / "site")
                lock = web / "manifest.json"
                lock.write_text(json.dumps({"../bad": ""}))
                with self.assertRaisesRegex(ValueError, "Unexpected"):
                    build.stage(root / "site")
                self.assertFalse((root / "site").exists())


if __name__ == "__main__":
    unittest.main()
