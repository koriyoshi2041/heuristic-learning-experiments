"""Recount common-offset and wrist-offset tests with paired response swapping."""
import csv
from pathlib import Path
with (Path(__file__).parent/"holdout/swapped.csv").open() as f:
    rows = list(csv.DictReader(f))
seeds = set(r["seed"] for r in rows)
assert len(rows)==48 and len(seeds)==24
assert {(r["seed"],r["group"]) for r in rows}=={(s,g) for s in seeds for g in ("wrist","common")}
own, swapped = [sum(r[k]=="True" for r in rows) for k in ("own_ok","swapped_ok")]
assert (own,swapped)==(48,1)
print("Cube: actual vs swapped contact",own,swapped,"out of",len(rows))
