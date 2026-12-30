"""A-only decision program. S=0, T=1. Units: probability per job."""
from pathlib import Path
import csv, hashlib
import numpy as np

HERE = Path(__file__).resolve().parent
A = HERE / 'reference'
BITS = np.array([[0,0],[0,1],[1,0],[1,1]])
CELLS = np.arange(9)
HORIZONS = (16,48,160)
def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def save(p, rows):
    rows = list(rows)
    with p.open('w') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def audit(p, root=None):
    for line in p.read_text().splitlines():
        h, name = line.split(maxsplit=1)
        path = (root or p.parent) / name
        assert digest(path) == h, name

def cell(r, edges):
    return int(sum((3,1)[d] * np.searchsorted(edges[d],float(r[key]))
                   for d,key in enumerate(('angle','length'))))

def joint(rows, groups):
    cnt = np.zeros((9,4), int)
    assert len(rows) == len(groups)
    for r,i in zip(rows, groups):
        y,z = int(r['S']),int(r['T'])
        assert y == (float(r['ds'])<.05) and z == (float(r['dt'])<.05)
        cnt[i,2*y+z] += 1
    return cnt

def history():
    def selected(p):
        return [r for r in read(p) if r['batch'].isdigit()]
    a = selected(A/'menu.csv')
    assert len(a)==800
    edges = np.quantile([[float(r[k]) for r in a] for k in ('angle','length')],
                        [1/3,2/3],axis=1).T
    groups = [cell(r,edges) for r in a]
    labels,counts = [],[]
    for filename in "U F1 F2 F3 F4 F5 D1 D2 D3 D4 E1".split():
        p = A / (filename + ".csv")
        rows = selected(p)
        assert [(r['seed'],r['start']) for r in a]==[(r['seed'],r['start']) for r in rows]
        labels.append(p.stem)
        counts.append(joint(rows,groups))
    counts = np.stack(counts)
    assert counts.shape == (11,9,4)
    return labels, edges, counts, np.bincount(groups)/len(a)

def mask(x):
    return int(np.dot(x,1 << CELLS))

def model(counts, mix, first_policy=None):
    """Unnormalized posterior action rewards, enumerating two observed bits."""
    mass = (counts+.5)/(counts.sum(-1,keepdims=True)+2)
    rates = mass @ BITS
    def decision(weights):
        values = np.einsum('e,eia->ia', weights, rates)
        acts = (values[:,1]-values[:,0] > 1e-12).astype(int)
        return acts, values[CELLS,acts] @ mix
    if first_policy is None:
        first_policy = decision(np.ones(len(mass)))[0]
    states = {}
    for i,a in enumerate(first_policy):
        for b in range(2):
            event = BITS[:,a]==b
            like = mass[:,i,event].sum(-1)
            after1, before = decision(like)
            post = np.empty((19,2,9),int)
            immediate, gain = np.zeros(19),np.zeros(19)
            for q in range(19):
                value = 0.
                for y in range(2):
                    if q==18:
                        wt = mass[:,i,event & (BITS[:,1-a]==y)].sum(-1)
                    else:
                        wt = like*mass[:,q//2,BITS[:,q%2]==y].sum(-1)
                    post[q,y], score = decision(wt)
                    value += score
                    if y: immediate[q] = wt.sum()/like.sum()
                gain[q] = (value-before)/like.sum()
            assert gain.min()>-1e-12
            states[i,b] = dict(p=like.mean(), act=a, one=after1, post=post,
                               immediate=immediate, gain=gain, base=before/like.sum())
    return states

def select(states, mix, h=None):
    """Before-feedback policies integrate over both first outcomes, then maximize."""
    v = {k:s['gain'] if h is None else s['immediate']+h*s['gain']
         for k,s in states.items()}
    pre = np.stack([sum(states[i,b]['p']*v[i,b] for b in (0,1)) for i in CELLS])
    fixed = int((mix@pre).argmax())
    return {k:dict(adaptive=int(v[k].argmax()), precommit=int(pre[k[0]].argmax()),
                   fixed=fixed, new_only=int(v[k][:18].argmax())) for k in states},pre

def replay_counts(counts, pool, i, a, b):
    """All allowed seconds, averaged over starts with the given observed first bit."""
    observed = counts[i]*(BITS[:,a]==b)
    n = observed.sum()
    assert n>0
    mean_first = observed@BITS/n
    available = pool.sum(1)
    remaining = (pool@BITS).astype(float)
    remaining[i] -= mean_first
    available[i] -= 1
    qwin = np.r_[(remaining/available[:,None]).ravel(),mean_first[1-a]]
    assert np.all((qwin>=0)&(qwin<=1))
    sizes = counts.sum(1)
    sizes[i] -= 1
    return n/counts.sum(), qwin, sizes/sizes.sum()

def ordinary(act, freq):
    w = np.zeros(19)
    w[2*CELLS+act] = freq
    return w

def future(c, actions):
    scores = c@BITS
    return (scores[:,0].sum()+actions@(scores[:,1]-scores[:,0]))/c.sum()
