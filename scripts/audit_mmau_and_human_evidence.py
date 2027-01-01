import numpy as np
import math


def prepare_counts(matrix: np.ndarray, sources: list[str]):
    x = np.asarray(matrix, dtype=float)
    labels, group = np.unique(np.asarray(sources), return_inverse=True)
    g = len(labels)
    width = x.shape[1]
    mask = np.isfinite(x)
    if len(group) != len(x) or not mask.any(axis=0).all():
        raise ValueError("bad design")
    if width % 3 == 0 and not (mask == np.repeat(mask[:, ::3], 3, axis=1)).all():
        raise ValueError("unpaired models")
    counts = np.zeros((g, width), dtype=float)
    sums = np.zeros((g, width), dtype=float)
    np.add.at(counts, group, mask.astype(float))
    np.add.at(sums, group, np.nan_to_num(x, nan=0.0))
    return {
        "labels": labels, "group": group, "g": g, "width": width,
        "counts": counts, "sums": sums,
        "scores": 100.0 * sums.sum(axis=0) / counts.sum(axis=0),
    }


def rnd(x):
    return None if x is None or not math.isfinite(float(x)) else round(float(x), 4)


def music_sensitivity(ledger):
    """Compare full-denominator Z imputations and joint-valid deletion, in pp."""
    cells = [[ledger["idx"][q["id"], m] for m in ("x", "y", "z")]
             for q in ledger["qs"] if q["task"].lower() == "music"]
    if not cells or any(r["status"] != "valid" for row in cells for r in row[:2]):
        raise ValueError("Music sensitivity requires observed X and Y")
    if any(type(r["correct"]) is not bool for row in cells for r in row
           if r["status"] == "valid"):
        raise ValueError("Invalid observed correctness")
    complete = [row for row in cells if row[2]["status"] == "valid"]
    if not complete:
        raise ValueError("No jointly valid music items")
    n, nc = len(cells), len(complete)
    y = sum(row[1]["correct"] for row in cells)
    z = sum(row[2]["correct"] for row in complete)
    yc = sum(row[1]["correct"] for row in complete)
    return {
        "lower_if_failed_correct": rnd(100 * (y - z - (n - nc)) / n),
        "upper_ITT_failed_wrong": rnd(100 * (y - z) / n),
        "joint_valid_pp": rnd(100 * (yc - z) / nc),
        "counts": dict(n=n, joint_n=nc, y=y, z=z, joint_y=yc, failed_z=n-nc),
        "note": "Only missing Z scores vary at fixed n. Joint-valid deletion removes both systems' scores. These are sensitivity estimates, not confidence limits."}


def sample_counts(p, original_n=None):
    n=len(p["group"])
    if original_n is None:
        return {"n_questions":n}
    return {"n_questions":original_n, "n_source_rows":n}
