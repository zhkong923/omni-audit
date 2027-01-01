"""Compare an authorized local plan with this standalone exporter. No uploads."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import quarter

EXPECTED = "c1c5847036d754561f3ec631c52e0591408bfc89a522b0e15361d92d3c6d7d13"


def verify(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("Unexpected time-confirmation plan digest")
    items = json.loads(raw, object_pairs_hook=quarter.unique_object)["items"]
    rows = quarter.manifest()
    if len(items) != len(rows):
        raise ValueError("Plan length differs")
    for i, (it, row) in enumerate(zip(items, rows)):
        arm, = it["conditions"]
        source = (it["question_id"], arm, it["prompts"]["original"], it["gold_original"],
                  it["modalities"][arm]["sha256"], list(it["spec"]["order"]))
        current = (row["id"], row["condition"], row["prompt"], row["gold"],
                   row["sha256"], [q-1 for q in row["order"]])
        if source != current:
            raise ValueError(f"Mismatch at index {i}")
    print(f"Matched {len(rows)} inputs and {len(rows)//2} audio pairs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    verify(parser.parse_args().plan)
