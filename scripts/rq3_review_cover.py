"""Validate a synthetic four-case review design and find a minimum cover."""

import json
import hashlib
from itertools import combinations



CONDITIONS = ("T", "A", "AV", "V_silent_track")
# Correctness in text, audio, audiovisual order, synthetic test cases.
TARGETS = {"x": "011", "y": "100", "z": "010"}
FROZEN = {"x": ["000", "000", "011", "110"],
          "y": ["000", "000", "011", "100"],
          "z": ["000", "000", "010", "111"]}


PIN = "3888a215918f3b2733d1cc956e22ad6bd4bca96632fa2c34c5c370ca3d667987"


def gold_map(items):
    gold = {}
    for item in items:
        q = item["question_id"]
        answer = item["gold_original"]
        if (not isinstance(q, str) or not q or q in gold or
                item["n_choices"] != 4 or answer not in tuple("ABCD")):
            raise ValueError("Duplicate question or invalid gold")
        gold[q] = answer
    if len(gold) != 4:
        raise ValueError("Need four frozen labels")
    return gold


def load_items(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Frozen plan digest mismatch")
    return json.loads(raw)["items"]


def select(rows, items):
    cells = {}
    gold = gold_map(items)
    for r in rows:
        q, m = r["question_id"], r["model"]
        c, _, rep = r["condition"].rpartition("__")
        key = (q, m, c, rep)
        a, ok = r["answer_original_semantic"], r["correct"]
        if (not isinstance(q, str) or not q or m not in TARGETS or
                c not in CONDITIONS or rep not in ("a", "b") or key in cells or
                r["status"] != "valid" or type(ok) is not bool or
                a not in tuple("ABCD")):
            raise ValueError("Invalid or duplicate cell")
        cells[key] = (a, ok)
        if q not in gold or a != r["answer_displayed"] or ok != (a == gold[q]):
            raise ValueError("Frozen gold or displayed answer mismatch")
    ids = sorted({k[0] for k in cells})
    if len(cells) != 96 or len(ids) != 4:
        raise ValueError("Expected exactly four complete cases")
    patterns = {}
    for q in ids:
        patterns[q] = {}
        for m in TARGETS:
            v = [cells[q, m, c, "a"] for c in CONDITIONS]
            if v != [cells[q, m, c, "b"] for c in CONDITIONS] or v[2] != v[3]:
                raise ValueError("Repeat or silent control disagrees")
            patterns[q][m] = "".join(str(int(ok)) for a, ok in v[:3])
    if any(sorted(p[m] for p in patterns.values()) != FROZEN[m] for m in TARGETS):
        raise ValueError("Section 7 snapshot mismatch. Reconcile before selection.")
    for size in range(1, 4):
        for subset in combinations(ids, size):
            if all(any(patterns[q][m] == t for q in subset) for m, t in TARGETS.items()):
                return [{"question_id": q,
                         "inspect": [m for m in TARGETS if patterns[q][m] == TARGETS[m]],
                         "patterns_T_A_AV": patterns[q]} for q in subset]
    raise ValueError("No cover")
