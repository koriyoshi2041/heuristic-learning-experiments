"""Verify matched lap counts and the separate extension."""
import csv
import random
from pathlib import Path
from statistics import mean

seeds = random.Random(72943).sample(range(10000, 2**30), 100)
with (Path(__file__).parent/'scores.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len(rows)==124
for mode,n,hits,score in [(0,24,17,893.27),(4,24,24,922.32),(4,100,99,920.58)]:
    panel = [r for r in rows if int(r['version'])==mode and (n==100 or r['split']=='test')]
    assert [int(r['seed']) for r in panel]==seeds[:n]
    assert all(1<=int(r['steps'])<=1000 for r in panel)
    assert sum(int(r['lap']) for r in panel)==hits
    assert abs(mean(float(r['score']) for r in panel)-score)<.01
    print(mode,hits,'/',n,'laps, mean score',score)
