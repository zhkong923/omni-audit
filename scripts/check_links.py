"""Resolve local Markdown targets from the document that names them."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
for doc in root.rglob("*.md"):
    if any(part.startswith(".") for part in doc.relative_to(root).parts):
        continue
    for href in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
        if href.startswith(("https://", "#")):
            continue
        target = (doc.parent / href.split("#")[0]).resolve()
        if not target.is_relative_to(root) or not target.exists():
            raise SystemExit(f"Broken link in {doc.name}: {href}")
