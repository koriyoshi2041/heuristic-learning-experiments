"""Check public-task coverage and count actions on the same game levels."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def load(n):
    with (ROOT/f'arc{n}.csv').open() as f:
        return list(csv.DictReader(f))

seen = set()
for n, count in [(1,400), (2,120)]:
    rows = load(n)
    assert [int(r['index']) for r in rows] == list(range(count))
    assert len({r['id'] for r in rows}) == count
    for r in rows:
        assert re.fullmatch('[0-9a-f]{8}',r['id']) and r['rule']
        assert int(r['exact']) == 1 and int(r['grids']) == int(r['n']) > 0
        seen.add(r['id'])
assert len(seen) == 514
rows = load(3)
base = {}
assert {int(r['seed']) for r in rows} == {0,17,1009}
for seed in [0,17,1009]:
    panel = [r for r in rows if int(r['seed']) == seed]
    pairs = {(r['game'],int(r['level'])):(int(r['actions']),int(r['sdk_reference'])) for r in panel}
    assert all(r['cleared'] == '1' for r in panel)
    assert len(panel) == len(pairs) == 183 and len({g for g,_ in pairs}) == 25
    assert all((ROOT / 'policies' / (g[:4]+'.py')).is_file() for g,_ in pairs)
    assert sum(a for a,b in pairs.values()) == 6449 and sum(b for a,b in pairs.values()) == 17135
    assert sum(a < b for a,b in pairs.values()) == 182
    if seed == 0:
        base = pairs
    else:
        assert pairs == base
print('ARC task-specific solutions: 400 + 120 tasks, 514 distinct IDs. 183 levels, 6449 vs 17135 actions.')
