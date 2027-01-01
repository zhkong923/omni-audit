"""Pure paired-outcome summaries for the proposed Project B analysis.

These functions never call an API or read raw model output. They accept already
audited question-level outcomes, preserving missingness as None. The bootstrap
interval assumes sampled clusters represent a broader video/audio population;
the fixed benchmark score itself is descriptive.
"""

from __future__ import annotations

import math
import random
import re
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class Item:
    question_id: str
    cluster_id: str
    correct: dict[str, bool | None]


def parse_option(text: str, choice_count: int) -> str | None:
    """Accept only one valid uppercase letter with optional terminal punctuation."""
    if not 2 <= choice_count <= 8:
        raise ValueError("choice_count must be 2..8")
    match = re.fullmatch(r"\s*([A-H])\s*[.)]?\s*", text)
    if match and match.group(1) in "ABCDEFGH"[:choice_count]:
        return match.group(1)
    return None


def exact_paired_pvalue(only_a: int, only_b: int) -> float:
    """Two-sided exact sign/McNemar p-value for discordant paired outcomes."""
    if only_a < 0 or only_b < 0:
        raise ValueError("discordant counts must be nonnegative")
    n = only_a + only_b
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(only_a, only_b) + 1)) / 2**n
    return min(1.0, 2 * tail)


def holm_adjust(pvalues: list[float]) -> list[float]:
    order = sorted(range(len(pvalues)), key=lambda index: pvalues[index])
    adjusted = [0.0] * len(pvalues)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, pvalues[index] * (len(pvalues) - rank)))
        adjusted[index] = running
    return adjusted


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    location = (len(ordered) - 1) * fraction
    low = math.floor(location)
    high = math.ceil(location)
    return ordered[low] + (ordered[high] - ordered[low]) * (location - low)


def cluster_bootstrap_difference(items: list[Item], a: str, b: str, *,
                                 replicates: int = 2000, seed: int = 3339) -> tuple[float, float]:
    """Question-weighted paired difference interval, resampling complete clusters."""
    if replicates < 100:
        raise ValueError("at least 100 bootstrap replicates required")
    if not items or any(item.correct[a] is None or item.correct[b] is None for item in items):
        raise ValueError("bootstrap requires nonempty paired valid outcomes")
    groups: dict[str, list[Item]] = defaultdict(list)
    for item in items:
        groups[item.cluster_id].append(item)
    cluster_sums = [sum(int(item.correct[a]) - int(item.correct[b]) for item in group)
                    for group in groups.values()]
    cluster_sizes = [len(group) for group in groups.values()]
    cluster_count = len(cluster_sums)
    generator = random.Random(seed)
    values = []
    for _ in range(replicates):
        sampled = [generator.randrange(cluster_count) for _ in range(cluster_count)]
        values.append(sum(cluster_sums[index] for index in sampled) /
                      sum(cluster_sizes[index] for index in sampled))
    return _percentile(values, 0.025), _percentile(values, 0.975)


def summarize(items: list[Item], models: tuple[str, ...] = ("x", "y", "z"), *,
              replicates: int = 2000, seed: int = 3339) -> dict:
    """Separate target, common-valid, and model-specific denominators."""
    if not items or len(models) < 2 or len(set(models)) != len(models):
        raise ValueError("need items and at least two distinct models")
    if len({item.question_id for item in items}) != len(items):
        raise ValueError("duplicate question ID")
    if any(not item.cluster_id or set(item.correct) != set(models) or
           any(value is not None and not isinstance(value, bool)
               for value in item.correct.values()) for item in items):
        raise ValueError("missing cluster, model, or invalid correctness value")
    common = [item for item in items if all(item.correct[model] is not None for model in models)]
    target_n = len(items)
    result = {
        "target_questions": target_n,
        "target_clusters": len({item.cluster_id for item in items}),
        "common_valid_questions": len(common),
        "common_valid_clusters": len({item.cluster_id for item in common}),
        "per_model": {}, "pairs": {},
        "interval_interpretation": "cluster superpopulation; fixed benchmark scores are descriptive",
    }
    for model in models:
        valid = [item for item in items if item.correct[model] is not None]
        right = sum(item.correct[model] is True for item in valid)
        result["per_model"][model] = {
            "valid": len(valid), "missing": target_n - len(valid), "correct": right,
            "end_to_end_accuracy": right / target_n,
            "conditional_accuracy": right / len(valid) if valid else None,
        }
    pair_keys = []
    raw_p = []
    for a, b in combinations(models, 2):
        both = sum(item.correct[a] and item.correct[b] for item in common)
        only_a = sum(item.correct[a] and not item.correct[b] for item in common)
        only_b = sum(item.correct[b] and not item.correct[a] for item in common)
        neither = len(common) - both - only_a - only_b
        lower = sum((int(item.correct[a]) if item.correct[a] is not None else 0) -
                    (int(item.correct[b]) if item.correct[b] is not None else 1)
                    for item in items) / target_n
        upper = sum((int(item.correct[a]) if item.correct[a] is not None else 1) -
                    (int(item.correct[b]) if item.correct[b] is not None else 0)
                    for item in items) / target_n
        pvalue = exact_paired_pvalue(only_a, only_b) if common else None
        pair_keys.append(f"{a}-{b}")
        if pvalue is not None:
            raw_p.append(pvalue)
        result["pairs"][f"{a}-{b}"] = {
            "both_correct": both, "only_first_correct": only_a,
            "only_second_correct": only_b, "both_wrong": neither,
            "common_valid_difference": (only_a - only_b) / len(common) if common else None,
            "missing_extreme_difference_bounds": [lower, upper],
            "cluster_bootstrap_95_interval": list(cluster_bootstrap_difference(
                common, a, b, replicates=replicates, seed=seed)) if common else None,
            "exact_pvalue_auxiliary": pvalue,
        }
    if common:
        adjusted = holm_adjust(raw_p)
        for key, pvalue in zip(pair_keys, adjusted):
            result["pairs"][key]["holm_adjusted_pvalue_auxiliary"] = pvalue
    return result
