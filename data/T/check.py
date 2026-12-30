"""Compare within-shot adjustment to pre-calibration on the high-lag panel."""
import csv
from pathlib import Path
files = sorted((Path(__file__).parent/"test").glob("b??.csv"))
assert len(files)==16
totals = dict(fixed=0,blind=0,control=0,paid=0,both=0,saved=0)
for file in files:
    with file.open() as f:
        rows = list(csv.DictReader(f))
    assert len({r["seed"] for r in rows}) == len(rows) == 96
    for i,r in enumerate(rows):
        for key in ("fixed","blind","control"):
            totals[key] += int(r[key])
            assert int(r[key]) == (float(r["err_"+key]) < .05)
        if i<94:
            totals["paid"] += int(r["control"])
        if r["S"]==r["T"]=="0":
            totals["both"] += 1
            totals["saved"] += int(r["control"])
assert list(totals.values()) == [1409,1502,1515,1485,848,837], totals
print("High lag, 16 x 96 slots:",totals)
