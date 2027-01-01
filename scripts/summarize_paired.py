"""Summarize derived question outcomes against one pinned QA manifest.

Input outcome JSONL fields: question_id, model (x/y/z), status, correct.
Only status='valid' may have boolean correct; all other states are missing.
This script reads derived records, never calls a model or reads raw responses.
It does not select the formal QA version or declare a benchmark result by itself.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.benchmark.paired_analysis import Item, summarize  # noqa: E402

MODELS = ("x", "y", "z")


def build_items(manifest: list[dict], outcomes: list[dict]) -> tuple[list[Item], dict]:
    indexed = {row["question_id"]: row for row in manifest}
    if len(indexed) != len(manifest):
        raise ValueError("duplicate manifest question ID")
    results = {}
    statuses = {model: Counter() for model in MODELS}
    for record in outcomes:
        qid, model, status = record["question_id"], record["model"], record["status"]
        if qid not in indexed or model not in MODELS:
            raise ValueError("outcome contains an unknown question or model")
        key = (qid, model)
        if key in results:
            raise ValueError("duplicate outcome; resolve attempts explicitly before analysis")
        correct = record.get("correct")
        if (status == "valid" and not isinstance(correct, bool)) or (
                status != "valid" and correct is not None):
            raise ValueError("correctness must be boolean iff status is valid")
        results[key] = correct
        statuses[model][status] += 1
    items = []
    for row in manifest:
        qid = row["question_id"]
        correct = {}
        for model in MODELS:
            key = (qid, model)
            if key not in results:
                statuses[model]["not_attempted"] += 1
            correct[model] = results.get(key)
        items.append(Item(qid, row["video_id"], correct))
    return items, {model: dict(statuses[model]) for model in MODELS}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--outcomes", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap-replicates", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=3339)
    args = parser.parse_args()
    data_root = (ROOT / "data").resolve()
    processed_root = (ROOT / "artifacts" / "processed").resolve()
    if not args.manifest.resolve().is_relative_to(data_root):
        parser.error("manifest must be under ignored data/")
    if any(not path.resolve().is_relative_to(processed_root)
           for path in (args.outcomes, args.output)):
        parser.error("outcomes and output must be under ignored artifacts/processed/")
    manifest_bytes = args.manifest.read_bytes()
    outcome_bytes = args.outcomes.read_bytes()
    manifest = [json.loads(line) for line in manifest_bytes.splitlines()]
    outcomes = [json.loads(line) for line in outcome_bytes.splitlines()]
    items, status_counts = build_items(manifest, outcomes)
    result = summarize(items, replicates=args.bootstrap_replicates, seed=args.seed)
    result["manifest_sha256"] = hashlib.sha256(manifest_bytes).hexdigest()
    result["outcomes_sha256"] = hashlib.sha256(outcome_bytes).hexdigest()
    result["status_counts"] = status_counts
    result["bootstrap_replicates"] = args.bootstrap_replicates
    result["seed"] = args.seed
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"target_questions": result["target_questions"],
                      "common_valid_questions": result["common_valid_questions"],
                      "output": str(args.output)}))


if __name__ == "__main__":
    main()
