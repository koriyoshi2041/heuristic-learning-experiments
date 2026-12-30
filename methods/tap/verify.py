"""Check the fixed interventions using only the standard library."""

import argparse
import csv
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE.parents[1] / "data" / "TAP")
    path = parser.parse_args().data
    methods = ("prior", "free", "tap0.88")
    starts = {}
    with (path / "shots.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            key = (row["table"], row["seed"], row["start"])
            by_method = starts.setdefault(key, {})
            method = row["method"]
            assert method in methods and method not in by_method
            assert int(row["win"]) == (float(row["error_cm"]) < 5)
            by_method[method] = row
    assert len(starts) == 89 and len({k[0] for k in starts}) == 10
    assert all(len(rows) == 3 for rows in starts.values())
    hits = [sum(int(rows[m]["win"]) for rows in starts.values()) for m in methods]
    assert hits == [27, 30, 89]
    gain = [
        float(rows["tap0.88"]["remaining_cm"]) - float(rows["prior"]["remaining_cm"])
        for rows in starts.values()
    ]
    assert min(gain) > 0 and round(statistics.median(gain), 4) == 5.2714
    for method, h in zip(methods, hits):
        print(f"{method}  {h}/89")
    print(
        f"Median paired increase in remaining distance  {statistics.median(gain):.4f} cm"
    )


if __name__ == "__main__":
    main()
