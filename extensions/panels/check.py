"""Compare exact task successes across all budgets using recorded costs."""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def table(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))

rows = table('outcomes.csv')
historical = table('history.csv')
catalog = {int(r['code']):r['program'] for r in table('catalog.csv')}
assert len(rows)==len({r['id'] for r in rows})==120
assert set(Counter(r['family'] for r in rows).values())=={3}
assert len(historical)==1280 and len(catalog)==81
assert {r['donor'] for r in historical}=={r['id'] for r in historical}
assert all(r['donor']!=r['id'] for r in historical)
assert all(r['first_exact']=='0' for r in rows)
for method,early,total in [
    ('fixed',86,310),('real',119,241),('shuffled',91,287),
    ('real_pre',110,256),('shuffled_pre',83,308),
    ('count',15,660),('block',120,240),('precision',120,240),
]:
    costs=[int(r[method+'_cost']) for r in rows]
    assert all(r[method+'_state']=='pass' for r in rows)
    assert min(costs)>=2 and max(costs)<=32 and sum(costs)==total
    assert costs.count(2)==early
    print(method,'solved after two attempts:',early,'/ 120, total attempts:',total)
