"""Combine exact conflict-type checks with manual claim and explanation scores."""

import argparse
import csv
import json
from pathlib import Path
import sys

from run import ROOT, STRATEGIES, parse_output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outputs", type=Path, default=ROOT / "outputs")
    parser.add_argument("--ratings", type=Path, default=ROOT / "ratings.csv")
    args = parser.parse_args()
    with args.ratings.open(encoding="utf-8", newline="") as stream:
        ratings = {(row["pair"], row["strategy"]): row for row in csv.DictReader(stream)}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["pair", "strategy", "type_correct", "claim_correct", "quality", "notes"])
    for pair in ("1", "2", "3"):
        gold = json.loads((ROOT / "gold_labels" / f"pair{pair}.json").read_text(encoding="utf-8"))
        for strategy in STRATEGIES:
            rating = ratings[(pair, strategy)]
            path = args.outputs / f"pair{pair}_{strategy}.json"
            if not path.exists():
                writer.writerow([pair, strategy, "", "", "", "No valid model output"])
                continue
            output = parse_output(path.read_text(encoding="utf-8"))
            claim, quality = rating["claim_correct"], rating["quality"]
            if claim not in {"", "yes", "no"} or quality not in {"", "1", "2", "3", "4", "5"}:
                parser.error(f"Invalid manual rating for pair {pair}, {strategy}")
            writer.writerow([pair, strategy, output["conflict_type"] == gold["conflict_type"],
                             claim, quality, rating["notes"]])


if __name__ == "__main__":
    main()
