"""Full-denominator paired comparisons, treating invalid outcomes as not correct.

This is the primary end-to-end estimand. Common-valid comparisons remain a
separate sensitivity analysis in paired_analysis.py.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from itertools import combinations

from src.benchmark.paired_analysis import Item, exact_paired_pvalue, holm_adjust


def _quantile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    location = (len(ordered) - 1) * fraction
    low, high = math.floor(location), math.ceil(location)
    return ordered[low] + (ordered[high] - ordered[low]) * (location - low)


def summarize_end_to_end(items: list[Item], models: tuple[str, ...] = ("x", "y", "z"),
                         *, replicates: int = 2000, seed: int = 3339,
                         include_tests: bool = True) -> dict:
    """Compare models on every target question with whole-media cluster intervals.

    Exact item-level paired tests are auxiliary: repeated questions on one
    video/audio may violate their independence assumption. Bootstrap intervals
    resample whole media clusters and retain question weighting.
    """
    if not items or replicates < 100 or len(models) < 2 or len(set(models)) != len(models):
        raise ValueError("need items, distinct models, and at least 100 bootstrap replicates")
    if len({item.question_id for item in items}) != len(items):
        raise ValueError("duplicate question ID")
    if any(not item.cluster_id or set(item.correct) != set(models) or
           any(value is not None and not isinstance(value, bool)
               for value in item.correct.values()) for item in items):
        raise ValueError("invalid item, cluster, or correctness value")
    clusters: dict[str, list[Item]] = defaultdict(list)
    for item in items:
        clusters[item.cluster_id].append(item)
    groups = list(clusters.values())
    pair_count = len(models) * (len(models) - 1) // 2
    familywise_tail = 0.05 / (2 * pair_count)
    generator = random.Random(seed)
    draws = [[generator.randrange(len(groups)) for _ in groups]
             for _ in range(replicates)]
    out = {}
    keys, pvalues = [], []
    for first, second in combinations(models, 2):
        counts = {"both_correct": 0, "only_first_correct": 0,
                  "only_second_correct": 0, "both_wrong": 0}
        cluster_sums = []
        cluster_sizes = []
        for group in groups:
            delta = 0
            for item in group:
                a, b = item.correct[first] is True, item.correct[second] is True
                key = ("both_correct" if a and b else
                       "only_first_correct" if a else
                       "only_second_correct" if b else "both_wrong")
                counts[key] += 1
                delta += int(a) - int(b)
            cluster_sums.append(delta)
            cluster_sizes.append(len(group))
        estimates = [sum(cluster_sums[index] for index in sample) /
                     sum(cluster_sizes[index] for index in sample) for sample in draws]
        difference = (counts["only_first_correct"] -
                      counts["only_second_correct"]) / len(items)
        key = f"{first}-{second}"
        out[key] = {**counts, "target_questions": len(items),
                    "target_clusters": len(groups), "end_to_end_difference": difference,
                    "cluster_bootstrap_95_interval": [_quantile(estimates, 0.025),
                                                       _quantile(estimates, 0.975)]}
        if include_tests:
            out[key]["cluster_bootstrap_familywise_95_interval"] = [
                _quantile(estimates, familywise_tail),
                _quantile(estimates, 1 - familywise_tail)]
            pvalue = exact_paired_pvalue(counts["only_first_correct"],
                                         counts["only_second_correct"])
            out[key]["exact_pvalue_auxiliary_item_independence"] = pvalue
            keys.append(key)
            pvalues.append(pvalue)
    if include_tests:
        for key, adjusted in zip(keys, holm_adjust(pvalues)):
            out[key]["holm_adjusted_pvalue_auxiliary_item_independence"] = adjusted
    return out
