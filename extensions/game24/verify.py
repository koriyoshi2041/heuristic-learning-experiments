"""Independent parser. Only positive literals and the four binary arithmetic operators."""
import ast,csv,operator,sys
from fractions import Fraction
from pathlib import Path
from collections import Counter
from statistics import median
path=Path('24.csv')
cards=[r['Puzzles'] for r in csv.DictReader((Path(sys.argv[1]) if len(sys.argv)>1 else path).open())]
ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
rows=list(csv.DictReader(open('predictions.csv')))
assert len(rows)==len(cards)==1362
def check(text,source):
    used=[]
    def evaluate(node):
        if isinstance(node,ast.Constant) and type(node.value)==int and node.value>0:
            used.append(node.value)
            return Fraction(node.value)
        assert isinstance(node,ast.BinOp) and type(node.op) in ops
        return ops[type(node.op)](evaluate(node.left),evaluate(node.right))
    assert evaluate(ast.parse(text,mode='eval').body)==24
    assert Counter(used)==Counter(map(int,source.split()))
for i,row in enumerate(rows):
    assert int(row['index'])==i and row['cards']==cards[i]
for version in ['beam5','beam10','integer','reverse']:
    for r in rows:
        if r[version]: check(r[version],r['cards'])
    for part in (rows[900:1000],rows):
        solved=sum(bool(r[version]) for r in part)
        print(f'{version:8} {solved}/{len(part)}  {solved/len(part):.2%}')
assert all(row['reverse'] for row in rows)
print('Beam 10 misses in rows [900,1000):')
for r in rows[900:1000]:
    if not r['beam10']: print(r)
print('Fraction required in complete dataset:')
for r in rows:
    if not r['integer']: print(r['index'],r['cards'],r['reverse'])
