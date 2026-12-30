"""Count optimal plans and work in the single-tower benchmark."""
import csv
from pathlib import Path

with (Path(__file__).parent / 'scores.csv').open() as f:
    rows=list(csv.DictReader(f))
all_ids = {int(r['id']) for r in rows}
assert len(rows)==6*88 and len(all_ids)==88
for name,solutions,hits,work in [
    ('gn1',88,37,4026),('gn4',88,43,16109),('anchored',73,73,59358),
    ('order',88,88,3893),('directed',88,88,3893)
]:
    sample=[r for r in rows if r['name']==name]
    assert len(sample)==88 and {int(r['id']) for r in sample}==all_ids
    assert sum(int(r['win']) for r in sample)==solutions
    assert sum(int(r['macros'])==int(r['opt']) for r in sample)==hits
    assert sum(int(r['work']) for r in sample)==work
    print(name,hits,'optimal plans / 88, work:',work)
locked=[r for r in rows if r['name']=='lock']
assert len(locked)==88 and sum(int(r['win']) for r in locked)==41
