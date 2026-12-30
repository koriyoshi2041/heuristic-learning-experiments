"""Supply boards only to solver. Check each slide and score afterwards."""
import subprocess, random, sys, time, json, pathlib, collections

def valid(b):
    return sorted(b)==list(range(16)) and (sum(a>c for i,a in enumerate(b) for c in b[i+1:]) + b.index(0)//4 + b.index(0)%4)%2==0

def inputs(split):
    if split=='korf':
        lines=pathlib.Path('test_full.txt').read_text().strip().splitlines()
        assert len(lines)==200
        for i in range(0,len(lines),2):
            idx,n,*_=map(int,lines[i].split())
            assert idx==i//2+1
            yield list(map(int,lines[i+1].split())),n
    else:
        rng=random.Random(int(split))
        for _ in range(100):
            while True:
                b=rng.sample(range(16),16)
                if valid(b):
                    yield b,None
                    break
def check(b,moves):
    b=b[:]
    for m in moves:
        z=b.index(0)
        k=z+dict(U=-4,D=4,L=-1,R=1)[m]
        assert 0<=k<16 and abs(z//4-k//4)+abs(z%4-k%4)==1
        b[k],b[z]=b[z],b[k]
    assert b==list(range(16))

if __name__=='__main__':
    split,version,budget=sys.argv[1:4]
    cases=list(inputs(split))
    assert all(valid(b) for b,_ in cases)
    t0=time.perf_counter()
    proc=subprocess.Popen(['nice','-n','14','./solve',version,budget],stdout=subprocess.PIPE,stdin=subprocess.PIPE,text=True)
    proc.stdin.write(''.join(' '.join(map(str,b))+'\n' for b,_ in cases))
    proc.stdin.close()
    rows=[]
    name=f'{split}-v{version}-{budget}.jsonl'
    with open(name,'w') as f:
        for i,line in enumerate(proc.stdout):
            b,optimal=cases[i]
            moves,count,bound,ms=line.split()
            ok=moves!='-'
            if ok: check(b,moves)
            row=dict(id=i+1,board=b,moves=moves if ok else None,steps=len(moves) if ok else None,optimal=optimal,expanded=int(count),bound=int(bound),ms=float(ms))
            rows.append(row)
            f.write(json.dumps(row)+'\n')
            f.flush()
            if (i+1)%10==0: print(i+1,sum(r['steps'] is not None for r in rows),round(time.perf_counter()-t0,2),flush=True)
    assert proc.wait()==0 and len(rows)==len(cases)
    print(name,'Solved',sum(r['steps'] is not None for r in rows),'of',len(rows),'expanded',sum(r['expanded'] for r in rows),'max',max(r['expanded'] for r in rows))
    if split=='korf':
        print('optimal',sum(r['optimal']==r['steps'] for r in rows),'differences',[(r['id'],r['optimal'],r['steps']) for r in rows if r['steps']!=r['optimal']])
