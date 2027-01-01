from __future__ import annotations
import hashlib
from collections import Counter, defaultdict
import numpy as np

MODELS = ("x","y","z")
SEED = 3339
REPLICATES = 10000


def cluster_bootstrap_interval(items: list[dict], a: str, b: str, *,
                               key: str, replicates: int = REPLICATES,
                               seed: int = SEED, chunk: int = 512) -> list[float] | None:
    """Question-weighted paired difference interval resampling complete clusters."""
    common = [item for item in items if item["correct"].get(a) is not None
              and item["correct"].get(b) is not None]
    if not common:
        return None
    groups: dict[str, list[dict]] = defaultdict(list)
    for item in common:
        groups[item["cluster_id"]].append(item)
    cluster_ids = sorted(groups)
    sizes = np.asarray([len(groups[cid]) for cid in cluster_ids], dtype=np.int64)
    diffs = np.asarray([
        sum(int(groups[cid][i]["correct"][a]) - int(groups[cid][i]["correct"][b])
            for i in range(len(groups[cid])))
        for cid in cluster_ids
    ], dtype=np.float64)
    rng = np.random.default_rng(int.from_bytes(
        hashlib.sha256(f"{seed}|{key}".encode("utf-8")).digest()[:8], "big"))
    values = np.empty(replicates, dtype=np.float64)
    for start in range(0, replicates, chunk):
        count = min(chunk, replicates - start)
        idx = rng.integers(0, len(cluster_ids), size=(count, len(cluster_ids)))
        values[start:start + count] = diffs[idx].sum(axis=1) / sizes[idx].sum(axis=1)
    low, high = np.percentile(values, [2.5, 97.5])
    return [float(low), float(high)]


def summarize_items(items: list[dict], *, key: str,
                    replicates: int = REPLICATES) -> dict:
    if not items:
        raise ValueError(f"empty stratum: {key}")
    n = len(items)
    common = [item for item in items
              if all(item["correct"].get(model) is not None for model in MODELS)]
    by_model = {}
    for model in MODELS:
        valid = [item for item in items if item["correct"].get(model) is not None]
        correct = sum(item["correct"][model] is True for item in valid)
        by_model[model] = {
            "valid": len(valid),
            "missing": n - len(valid),
            "correct": correct,
            "end_to_end_accuracy": correct / n,
            "conditional_accuracy": correct / len(valid) if valid else None,
        }
    pairs = {}
    for a, b in (("x", "y"), ("x", "z"), ("y", "z")):
        both = sum(item["correct"].get(a) is True and item["correct"].get(b) is True
                   for item in common)
        only_a = sum(item["correct"].get(a) is True and item["correct"].get(b) is False
                     for item in common)
        only_b = sum(item["correct"].get(a) is False and item["correct"].get(b) is True
                     for item in common)
        neither = len(common) - both - only_a - only_b
        pairs[f"{a}-{b}"] = {
            "common_valid_questions": len(common),
            "common_valid_clusters": len({item["cluster_id"] for item in common}),
            "both_correct": both,
            "only_first_correct": only_a,
            "only_second_correct": only_b,
            "both_wrong": neither,
            "first_minus_second_accuracy": (only_a - only_b) / len(common) if common else None,
            "cluster_bootstrap_95_interval": cluster_bootstrap_interval(
                common, a, b, key=f"{key}|{a}-{b}", replicates=replicates),
        }
    target_counts = Counter(sum(item["correct"].get(m) is True for m in MODELS) for item in items)
    common_counts = Counter(sum(item["correct"][m] is True for m in MODELS) for item in common)
    return {
        "questions": n,
        "source_clusters": len({item["cluster_id"] for item in items}),
        "common_valid_questions": len(common),
        "common_valid_clusters": len({item["cluster_id"] for item in common}),
        "models": by_model,
        "pairs": pairs,
        "correct_model_count_end_to_end": {str(k): target_counts.get(k, 0) for k in range(4)},
        "correct_model_count_common_valid": {str(k): common_counts.get(k, 0) for k in range(4)},
        "common_failure": {
            "all_wrong_end_to_end": target_counts.get(0, 0),
            "any_correct_end_to_end": n - target_counts.get(0, 0),
            "all_wrong_common_valid": common_counts.get(0, 0),
            "all_correct_common_valid": common_counts.get(3, 0),
            "any_correct_common_valid": len(common) - common_counts.get(0, 0),
            "at_least_two_correct_common_valid": common_counts.get(2, 0) + common_counts.get(3, 0),
        },
    }
