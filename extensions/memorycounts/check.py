"""Verify the matched initial score functions and recorded first-pass results."""
import csv
import json
from pathlib import Path
from rule import Rebased,Change

ROOT=Path(__file__).resolve().parent
for split,targets in [('B',[243,227,236,248,233,246]),('D',[230,214,227,235,230,233])]:
    src=json.loads((ROOT/f'{split}_prior.json').read_text())
    state=Rebased('learn',0)
    state.num=src['num']
    state.s=src['sums']
    assert state.weights()==src['weights']
    for nums in ([0,0],[64,64],state.num[::-1]):
        assert Change(state,nums).weights()==state.weights()
    with (ROOT/f'{split}.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert len({(r['map'],r['id'],r['method']) for r in rows})==len(rows)
    for method,target in zip(['new0','new2','old0','old2','erased','constant'],targets):
        subset=[r for r in rows if r['phase']=='read' and r['method']==method]
        assert len(subset)==384 and len({r['map'] for r in subset})==48
        assert {int(r['id']) for r in subset}==set(range(2,10))
        assert sum(int(r['first']) for r in subset)==target
        print(split,method,'first pass',target,'after retries',sum(int(r['win']) for r in subset),'of 384')
