"""Verify scores, move counts and all available paths at 4M expansions."""
import csv
from pathlib import Path
import bench

boards = list(bench.inputs('286954'))
with (Path(__file__).parent/'scores.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 600
for split, totals in [('korf',[52,87,100]), ('286954',[60,88,98])]:
    for mode,total in zip([1,2,4],totals):
        panel = [r for r in rows if r['split']==split and int(r['mode'])==mode]
        assert sorted(int(r['id']) for r in panel) == list(range(1,101))
        assert sum(bool(r['steps']) for r in panel) == total
        for r in panel:
            assert 0 <= int(r['expanded']) <= 4000000
            if not r['steps']:
                assert int(r['expanded']) == 4000000
            elif split=='korf':
                assert r['steps'] == r['optimal']
            else:
                assert len(r['moves']) == int(r['steps'])
                bench.check(boards[int(r['id'])-1][0],r['moves'])
    print(split, 'solutions per 100 boards', totals)
