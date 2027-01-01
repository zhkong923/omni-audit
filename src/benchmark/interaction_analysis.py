"""Cluster-aware interaction of paired model gaps across audio classes."""

from __future__ import annotations

import math
import random
from collections import defaultdict

from src.benchmark.paired_analysis import Item


def _quantile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def gap_interaction(items: list[Item], labels: dict[str, str], model_a: str,
                    model_b: str, first: str, second: str, *,
                    replicates: int = 2000, seed: int = 3339) -> dict:
    """Estimate (A-B gap in first class) minus (A-B gap in second class).

    Resampling whole clusters preserves multiple questions per video/audio. Only
    questions with both model outcomes valid enter either class gap.
    """
    if replicates < 100 or first == second:
        raise ValueError("need distinct classes and at least 100 bootstrap replicates")
    groups: dict[str, dict[str, list[int]]] = defaultdict(lambda: {first: [], second: []})
    for item in items:
        label = labels[item.question_id]
        if label not in (first, second):
            continue
        a, b = item.correct[model_a], item.correct[model_b]
        if a is not None and b is not None:
            groups[item.cluster_id][label].append(int(a) - int(b))
    cluster_rows = list(groups.values())
    observed_sum = {label: sum(sum(group[label]) for group in cluster_rows) for label in (first, second)}
    observed_n = {label: sum(len(group[label]) for group in cluster_rows) for label in (first, second)}
    if min(observed_n.values()) == 0:
        return {"estimate": None, "cluster_bootstrap_95_interval": None,
                "first_n": observed_n[first], "second_n": observed_n[second],
                "first_clusters": sum(bool(group[first]) for group in cluster_rows),
                "second_clusters": sum(bool(group[second]) for group in cluster_rows)}
    estimate = observed_sum[first] / observed_n[first] - observed_sum[second] / observed_n[second]
    cluster_summaries = [(sum(group[first]), len(group[first]),
                          sum(group[second]), len(group[second])) for group in cluster_rows]
    generator = random.Random(seed)
    values = []
    for _ in range(replicates):
        sampled = [cluster_summaries[generator.randrange(len(cluster_summaries))]
                   for _ in cluster_summaries]
        n_first = sum(row[1] for row in sampled)
        n_second = sum(row[3] for row in sampled)
        if n_first and n_second:
            values.append(sum(row[0] for row in sampled) / n_first -
                          sum(row[2] for row in sampled) / n_second)
    interval = ([_quantile(values, 0.025), _quantile(values, 0.975)]
                if len(values) >= 100 else None)
    return {"estimate": estimate,
            "cluster_bootstrap_95_interval": interval,
            "first_n": observed_n[first], "second_n": observed_n[second],
            "first_clusters": sum(bool(group[first]) for group in cluster_rows),
            "second_clusters": sum(bool(group[second]) for group in cluster_rows),
            "successful_bootstrap_replicates": len(values)}
