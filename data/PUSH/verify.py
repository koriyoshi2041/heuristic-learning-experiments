"""Apply the old partition to 32 feedback sets and the same 128 held-out jobs."""
from pathlib import Path
import csv
import numpy as np
from receive import learn, together, old

def read(name):
    with (Path(__file__).parent/"confirm"/(name+".csv")).open() as f:
        return list(csv.DictReader(f))

for result in read("primary"):
    records = read(result["env"])
    assert len(records) == len({r["start"] for r in records}) == 256
    x = np.array([[float(r[k]) for k in ("x","y","dx","dy","L")] for r in records])
    score = np.array([[int(r[k]) for k in "AB"] for r in records])
    assert np.all((score>=0)&(score<=50))
    def evaluate(action):
        return score[128+np.arange(128),action].mean()
    pooled, grouped = [], []
    for i in range(0,128,4):
        sl = slice(i,i+4)
        gain = score[sl,1]-score[sl,0]
        pooled.append(evaluate(learn(x[sl],gain,x[128:],together)))
        grouped.append(evaluate(learn(x[sl],gain,x[128:])))
    observed = [evaluate(old(x[128:])), np.mean(pooled), np.mean(grouped)]
    np.testing.assert_allclose(observed,[float(result[k]) for k in ("old","pooled","learned")])
    print(result["env"], "old, pooled, grouped", *(round(float(k),3) for k in observed))
