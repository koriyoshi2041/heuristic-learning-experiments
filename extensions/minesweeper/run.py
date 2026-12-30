import os
for k in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from board import Board, BoardState, BoardGenerationSettings, BoardSolver
import ctypes as c,sys,random,time,json,collections
version,master,n=map(int,sys.argv[1:4])
rng=random.Random(master)
seeds=rng.sample(range(1<<31),n)
if version>=0:
    policy=c.CDLL('./solver.so').act
    policy.restype=c.c_int
class Masked(Board):
    def open_cell(self,cell):
        super().open_cell(cell)
        self.mask[cell.y*30+cell.x]=cell.neighbor_mine_count
    def flag_cell(self,cell):
        super().flag_cell(cell)
        self.mask[cell.y*30+cell.x]=10
def run(seed):
    cfg=BoardGenerationSettings(99,seed,None,True)
    if version<0:
        b=Board()
        b.configure_and_solve(30,16,cfg,BoardSolver.ScipyLinalgLstsq if version==-1 else BoardSolver.ScipyOptimizeLsqLinear)
        return dict(seed=seed,win=b.state==BoardState.Won,opened=b.opened_cells)
    b=Masked()
    start=b.configure(30,16,cfg)
    b.unknown_cell_lookup={(a.x,a.y):[a,0] for row in b.grid for a in row}
    b.mask=(c.c_ubyte*480)(*([9]*480))
    b.open_at(*start)
    trace=[]
    out=(c.c_int*480)()
    info=(c.c_double*8)()
    while b.state!=BoardState.Lost and b.opened_cells<381:
        m=policy(b.mask,version,out,info)
        assert m>0
        before=b.opened_cells
        for j in range(m):
            idx=abs(out[j])-1
            if b.mask[idx]!=9: continue
            if out[j]<0:b.flag_at(idx%30,idx//30)
            else:b.open_at(idx%30,idx//30)
            if b.state==BoardState.Lost:break
        trace.append([before,list(out[:m]),[round(f,6) for f in info]])
        assert len(trace)<=480
    return dict(seed=seed,start=start,win=b.state!=BoardState.Lost and b.opened_cells==381,opened=b.opened_cells,trace=trace)
starttime=time.time()
wins=0
name=f'{master}-v{version}.jsonl'
offset=0
if '--resume' in sys.argv:
    done=[json.loads(s) for s in open(name)]
    offset=len(done)
    assert [r['seed'] for r in done]==seeds[:offset]
    wins=sum(r['win'] for r in done)
with open(name,'a' if offset else 'w') as f:
    for i,seed in enumerate(seeds[offset:],offset+1):
        r=run(seed)
        wins+=r['win']
        f.write(json.dumps(r,separators=(',',':'))+'\n')
        if i%100==0 or i==n:print(version,i,wins,round(time.time()-starttime,2),flush=True)
