"""Recompute the reported contrasts from the seven tables. Requires NumPy."""
from collections import defaultdict
from pathlib import Path
import csv
import hashlib
import random
import numpy as np

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def indexed(name, keys):
    raw = rows(name)
    table = {tuple(r[k] for k in keys.split()): r for r in raw}
    assert len(raw) == len(table), name
    return table


def push():
    p = indexed('push', 'seed condition method')
    seeds = sorted({s for s, c, m in p})
    faults = sorted({c for s, c, m in p} - {'normal'})
    masks = [f'm{i:02d}' for i in range(16)]
    assert len(seeds) == 96 and len(faults) == 5 and len(p) == 96 * 6 * 18
    for (s, c, m), r in p.items():
        assert int(s) == 1917920000 + 100*int(r['station']) + int(r['start'])
        assert 0 <= int(r['start']) < 3 and 0 <= int(r['station']) < 32
        assert 0 <= int(r['end']) <= 1 and int(r['end']) <= int(r['steps']) <= 50
    matched = [s for s in seeds if len({p[s,'normal',m]['command_group'] for m in masks}) == 1]
    assert len(matched) == 93
    assert all(p[s,'normal','m00']['end'] == p[s,'normal','m15']['end'] for s in seeds)
    print('Push: identical ordinary commands for all 16 masks on', len(matched), 'of 96 starts')
    for subset, ref, rng_seed in [(seeds,'m00',191795),(matched,'m00',191795),(seeds,'free',187800)]:
        counts = np.zeros((32,5),dtype=int)
        gained = lost = 0
        for s in subset:
            for c in faults:
                a,b = p[s,c,ref], p[s,c,'m15']
                delta = int(b['end']) - int(a['end'])
                gained += delta > 0
                lost += delta < 0
                counts[int(a['station'])] += [1,int(a['steps']),int(b['steps']),int(a['end']),int(b['end'])]
        assert min(counts[:,0]) > 0
        n, x, y, u, v = counts.sum(axis=0)
        assert (u,v) == {(480,'m00'):(126,401),(465,'m00'):(123,387),(480,'free'):(368,401)}[n,ref]
        target = {(480,'m00'):(6.92,21.61),(465,'m00'):(7.04,21.73),(480,'free'):(18.43,21.61)}
        assert (round(x/n,2),round(y/n,2)) == target[n,ref]
        draws = np.random.default_rng(rng_seed).integers(0,32,(20000,32))
        k, i, j, a, b = counts[draws].sum(axis=1).T
        step_draws = (j-i)/k
        if len(subset)==96:
            # Complete panels use the original mean of station means.
            step_draws = ((counts[:,2]-counts[:,1])/15)[draws].mean(axis=1)
        ci = np.percentile([step_draws,100*(b-a)/k],[2.5,97.5],axis=1).T
        expected = {(480,'m00'):[[13.53,15.93],[53.33,61.25]],
                    (465,'m00'):[[13.49,15.96],[52.83,60.65]],
                    (480,'free'):[[2.26,4.15],[2.71,11.46]]}
        assert np.array_equal(ci.round(2), expected[n,ref])
        print(f'  {ref} vs m15, {n} attempts, final {u} -> {v}, +{gained} -{lost}, steps {x/n:.3f} -> {y/n:.3f}')
        for label, d, (lo,hi) in zip(('steps','pp'),((y-x)/n,100*(v-u)/n),ci):
            print(f'    {label}: {d:+.4f} [{lo:.4f}, {hi:.4f}]')


def boxoban():
    t = indexed('boxoban', 'file level')
    assert {1000*int(f)+int(l) for f,l in t} == set(range(3332))
    scores = []
    for v in ('v0','v1','v2','v3','locked','full'):
        assert all(0 <= int(r[v+'_expanded']) <= (300 if v[0]=='v' else 120000) for r in t.values())
        scores.append({k for k,r in t.items() if int(r[v+'_solved'])})
    totals = [len(s) for s in scores]
    assert totals == [789,2161,2304,2713,805,3332]
    print('Boxoban: v0-v3',totals[:4], 'locked/full', totals[4:])
    for i in range(3):
        print(f'  v{i} to v{i+1}: +{len(scores[i+1]-scores[i])} -{len(scores[i]-scores[i+1])}')


def planning():
    t = indexed('mapf','map scen id method')
    jobs = {key[:3] for key in t}
    assert len(t)==288 and len(jobs)==96 and len({k[0] for k in jobs})==8
    assert all(1 <= int(r['attempts']) <= 4 and int(r['expanded']) <= 240000 for r in t.values())
    for m,expected in [('s_repair',[76,88,129]),('volume',[73,82,113]),('risk',[89,90,100])]:
        result = [sum(int(t[j+(m,)][key]) for j in jobs) for key in ('first','win','attempts')]
        assert result == expected
        print('MAPF',m,'first, final, attempts', result)
    for metric in ('first','win'):
        diffs = [int(t[j+('risk',)][metric])-int(t[j+('s_repair',)][metric]) for j in jobs]
        print(f'  risk vs s_repair {metric}: +{diffs.count(1)} -{diffs.count(-1)}')


def recovery():
    q = indexed('quadruped','seed policy')
    seeds = {k[0] for k in q}
    assert len(seeds)==40 and len(q)==120
    for m,expected in [('continue',(1,2)),('recover',(38,37)),('ease',(40,40))]:
        batch = [q[s,m] for s in seeds]
        end = sum(float(r['end_up'])>.8 and float(r['end_speed'])>.5 for r in batch)
        sustained = sum(float(r['regain_s'])>0 for r in batch)
        assert (end,sustained) == expected
        reward = sum(float(r['remaining_return']) for r in batch)/40
        print(f'Quadruped {m}: final {end}, sustained {sustained}, post-release return {reward:.2f}')


def packing():
    t = indexed('packing','name')
    assert len(t)==128
    for g,expected in [('u',[21,54]),('t',[24,64])]:
        batch = [r for (i,),r in t.items() if i.startswith(g)]
        assert len(batch)==64
        result = [sum(int(r[m])==int(r['volume']) for r in batch) for m in ('pairs','repair')]
        assert result == expected
        print('Packing',g,'pairs vs repair, at bound', result, 'total bins',
              [sum(int(r[m]) for r in batch) for m in ('pairs','repair')])


def navigation(name, task, versions, base, expected):
    groups = defaultdict(set)
    t = indexed(name,task+' v seed')
    seeds = set(random.Random(base).sample(range(10000,2**30),100))
    for (env,v,s),r in t.items():
        assert int(r['win']) == int(float(r['reward'])>0)
        if name=='minigrid':
            assert int(r['steps']) <= int(r['limit'])
        groups[env,v].add(int(s))
    assert len(groups)==len(expected)*len(versions) and all(s==seeds for s in groups.values())
    for env,counts in expected.items():
        score = [sum(int(t[env,str(v),str(s)]['win']) for s in seeds) for v in versions]
        assert score==counts
        print(env, 'versions', versions, 'wins',score)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Use regular Python, with assertions enabled.')
    for item in (ROOT/'SHA256SUMS').read_text().splitlines():
        digest,name = item.split()
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest, name
    push()
    boxoban()
    planning()
    recovery()
    packing()
    navigation('minigrid','env',[2,4],180534,{
        'MiniGrid-BlockedUnlockPickup-v0':[58,100], 'MiniGrid-ObstructedMaze-Full-v1':[84,100],
        'MiniGrid-KeyCorridorS6R3-v0':[100,100]})
    navigation('babyai','task',[1,2,3],635081,{
        'BabyAI-BossLevel-v0':[82,99,100], 'BabyAI-GoToSeq-v0':[100,100,100],
        'BabyAI-UnlockToUnlock-v0':[92,98,100], 'BabyAI-BlockedUnlockPickup-v0':[0,99,100],
        'BabyAI-KeyCorridorS6R3-v0':[100,100,100], 'BabyAI-PutNextLocal-v0':[100,100,100]})
    print('All checks passed.')
