"""Build both articles with shell escape disabled."""
from pathlib import Path
import re
import subprocess

folder = Path(__file__).resolve().parents[1] / "report"
for name in ("main", "supplementary"):
    commands = ["pdflatex"] * 3
    if name == "main":
        commands.insert(1, "bibtex")
    for program in commands:
        args = [] if program == "bibtex" else [
            "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error"]
        subprocess.run([program, *args, name], cwd=folder, check=True, timeout=120)
    log = (folder / (name + ".log")).read_text(errors="replace")
    if re.search(r"undefined references|undefined citations|Overfull|Rerun to get", log, re.I):
        raise SystemExit(f"Check {name}.log for references or layout errors")
