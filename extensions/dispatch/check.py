"""Recompute order-weighted delivery rates by held-out split."""
import csv
import json
from pathlib import Path
import run

ROOT = Path(__file__).resolve().parent
assert json.loads((ROOT/'freeze.json').read_text()) == run.stamp()
for split, orders, targets in [
    ('test',1629,[563,871,855,1091,1275,1211,1312]),
    ('peak',2432,[421,516,515,596,863,932,1074]),
    ('small',160,[79,108,108,124,135,125,134]),
]:
    with (ROOT/f'{split}.csv').open() as f:
        panel = list(csv.DictReader(f))
    assert len(panel) == len(run.SPLITS[split]) * len(targets)
    for policy,target in zip(run.policy.versions,targets):
        rows = [r for r in panel if r['policy'] == policy.__name__]
        assert sorted(int(r['seed']) for r in rows) == list(run.SPLITS[split])
        assert sum(int(r['n']) for r in rows) == orders
        assert sum(int(r['ok']) for r in rows) == target
        assert all(0 <= int(r['ok']) <= int(r['n']) for r in rows)
        if split == 'small':
            assert all(int(r['ok']) <= int(r['oracle']) for r in rows)
    print(split, 'on time:', dict(zip([p.__name__ for p in run.policy.versions],targets)), 'of',orders)
