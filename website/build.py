"""Export exactly the reviewed academic page and its three pinned media files."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"
FILES = ("index.html", "style.css", "study.js", "media/film39.jpg",
         "media/film39.vtt", "media/film39.mp4")


def read(path):
    for part in (path, *path.parents):
        if part == ROOT:
            break
        if part.is_symlink():
            raise ValueError("Links are forbidden")
    if not path.is_file() or path.stat().st_size >= 24 * 1024 ** 2:
        raise ValueError(path.name)
    return path.read_bytes()


PDFS = {"paper.pdf": "Paper", "supplementary.pdf": "Supplementary material"}
MARKER = b"<!-- approved publications -->"


def publications():
    pins = json.loads(read(WEB / "publications.json"))
    if not isinstance(pins, dict) or (pins and pins.keys() != PDFS.keys()):
        raise ValueError("Expected both approved PDFs or neither")
    return pins


def add_publications(payload):
    pins = publications()
    if not pins:
        return
    links = []
    for name, label in PDFS.items():
        data = read(ROOT / "publications" / name)
        if not data.startswith(b"%PDF-") or hashlib.sha256(data).hexdigest() != pins[name]:
            raise ValueError("Review required for " + name)
        payload[name] = data
        links.append(f'<a href="{name}" download>{label} (PDF)&nbsp;↓</a>')
    html = payload["index.html"]
    if html.count(MARKER) != 1:
        raise ValueError("Expected one publication slot")
    block = "<p>" + " &middot; ".join(links) + "</p>"
    payload["index.html"] = html.replace(MARKER, block.encode())


def stage(destination):
    approved = json.loads(read(WEB / "manifest.json"))
    if set(approved) != set(FILES):
        raise ValueError("Unexpected manifest entries")
    payload = {}
    for name in FILES:
        source = ROOT / "video/site" if name.startswith("media/") else WEB
        data = read(source / name)
        if hashlib.sha256(data).hexdigest() != approved[name]:
            raise ValueError("Review required for " + name)
        payload[name] = data
    add_publications(payload)
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "media").mkdir()
    for name, data in payload.items():
        with (destination / name).open("xb") as output:
            output.write(data)
    for name, data in sorted(payload.items()):
        print(hashlib.sha256(data).hexdigest(), name)
    print(len(payload), "files,", sum(map(len, payload.values())), "bytes")


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
