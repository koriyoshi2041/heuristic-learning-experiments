"""Compare search effort under different restrictions on backward moves."""
import csv
from pathlib import Path

for split,expected in [
    ('test',(560,547,306,2187888,2067153,1763416)),
    ('ordinary',(1200,387,302,1271574,1156159,1109583))
]:
    with (Path(__file__).parent/(split+'.csv')).open() as f:
        rows=[{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)]
    assert len({r['id'] for r in rows})==len(rows)
    assert all(r['target']==r['full'] and (not r['signal'] or not r['mono']) for r in rows)
    retry=[r['mono_n']+(0 if r['mono'] else r['full_n']) for r in rows]
    actual=(len(rows),sum(not r['mono'] for r in rows),sum(r['signal'] for r in rows),
            sum(retry),sum(r['full_n'] if r['signal'] else k for r,k in zip(rows,retry)),
            sum(r['full_n'] for r in rows))
    assert actual==expected
    print(split,'requires retreat',actual[1],'of',actual[0],'expansions',actual[3:])
