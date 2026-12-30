"""One updater; the supplied partition can be detached without changing the initial action."""
import numpy as np
from pupil.lesson import group,old

def together(x):
    return np.zeros(len(x),dtype=int)

def learn(x, advantage, new_x, partition=group, initial=None):
    """advantage is the number of additional in-goal steps when choosing B over A."""
    if initial is None:
        initial=np.ones(len(new_x),dtype=int)
    out=initial.copy()
    a,b=partition(x),partition(new_x)
    for label in np.unique(a):
        total=np.sum(advantage[a==label])
        if total!=0: out[b==label]=int(total>0)
    return out

def calibrated(x, y, action, new_x, partition=group):
    """Unpaired comparison. Observe a single action per job. Missing arm => stay at B."""
    out=np.ones(len(new_x),dtype=int)
    a,b=partition(x),partition(new_x)
    for label in np.unique(a):
        batches=[y[(a==label)&(action==v)] for v in (0,1)]
        if all(len(t) for t in batches):
            out[b==label]=int(batches[1].mean()>=batches[0].mean())
    return out
