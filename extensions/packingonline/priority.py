"""Score feasible capacities and reproduce the synthetic input."""
import numpy as np

def stream(seed):
    return np.clip(np.rint(np.random.default_rng(seed).weibull(3,5000)*45),1,100).astype(int)

def priority(item,bins,mode="25.0.50.20"):
 c=bins.max()
 h=np.bincount(bins,minlength=c+1)
 limit,tolerance,pen,bonus=map(int,mode.split('.'))
 gap=bins-item
 score=-(abs(gap-40)+pen*h[gap])+bonus*(h[bins]-1)
 score[bins==c]=-200;score[gap<limit]=-300-gap[gap<limit]
 ok=gap<=tolerance;score[ok]=2000-10*gap[ok]
 return score


if __name__ == '__main__':
    import csv
    from pathlib import Path
    with (Path(__file__).parent/'streams.csv').open() as f:
        for row in csv.DictReader(f):
            items = stream(615113+int(row['j']))
            ids = np.array(row['indices'].split(),dtype=int)
            loads = np.bincount(ids, weights=items)
            assert np.count_nonzero(loads) == int(row['bins']) and loads.max() <= 100
            assert (items.sum()+99)//100 == int(row['lb'])
    print('All assignments respect capacity.')
