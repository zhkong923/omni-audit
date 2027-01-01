"""Exercise the synthetic Quarter design and check published arithmetic."""
import csv
from pathlib import Path

from tools.quarter import quarter


def main():
    rows = quarter.manifest()
    answers = [{"id": row["id"], "answer": row["gold"]} for row in rows]
    result = quarter.score(rows, answers)
    if result["correct"] != [96, 96] or result["net_pp"] != 0:
        raise ValueError("Unexpected synthetic self-score")
    print("Synthetic oracle | 96 pairs | 96/96 in each arm | 0.00 pp")
    table = Path(__file__).resolve().parents[1] / "results" / "contrasts.csv"
    with table.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            change = 100 * (int(row["after"]) - int(row["before"])) / int(row["decisions"])
            if round(change, 2) != float(row["change_pp"]):
                raise ValueError(row["contrast"])
            print(f"{row['contrast']} | {change:+.2f} pp")


if __name__ == "__main__":
    main()
