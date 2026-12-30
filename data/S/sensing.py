"""Classify [time,22] joint residuals after subtracting an empty-hand trace."""
import numpy as np

def signals(R):
    # Ignore the first 180 ms. Velocity here means finite differences of the same encoders.
    x=R[:,9:]
    v=x-R[:,8:-1]
    return x,v

def features(R,kind):
    x,v=signals(R)
    if kind=='median':return np.median(np.abs(x),axis=(1,2))[:,None]
    if kind=='global':
        return np.column_stack([f(np.abs(b),axis=(1,2)) for b in (x,v) for f in (np.median,np.mean,np.max)])
    blocks=[]
    for b in (x,v):
        q=np.arcsinh(b/.004)
        avg=np.abs(q).mean(1)
        blocks.extend([avg,q.mean(1),q.max(1),q.min(1),np.log(.0005+np.abs(b).max(1))])
        if kind=='temporal':
            for part in np.array_split(q,3,axis=1):
                blocks.extend([part.mean(1),np.abs(part).mean(1)])
    blocks.append(np.log((np.abs(v).mean(1)+.0005)/(np.abs(x).mean(1)+.0005)))
    return np.concatenate(blocks,1)

def normalize(X,ref=None):
    if ref is None:ref=(X.mean(0),X.std(0)+1e-8)
    return np.clip((X-ref[0])/ref[1],-5,5).astype(np.float32),ref

def fit_linear(X,y):
    gram=X.T@X
    return [np.linalg.solve(gram+.20*len(X)*np.eye(X.shape[1]),X.T@(y-.5)).astype(np.float32)]

def fit_net(X,y,width=32,epochs=27,seed=601):
    # Small supervised proprioceptive classifier trained from scratch, Adam updates.
    rng=np.random.default_rng(seed)
    params=[rng.normal(0,(1.5/X.shape[1])**.5,(X.shape[1],width)).astype('f'),
             np.zeros(width,'f'),rng.normal(0,.12,width).astype('f'),np.zeros(1,'f')]
    ma=[np.zeros_like(p) for p in params];mb=[np.zeros_like(p) for p in params]
    step=0
    for epoch in range(epochs):
        order=rng.permutation(len(X))
        for lo in range(0,len(order),128):
            step+=1
            k=order[lo:lo+128]
            x=X[k];w,b,v,c=params
            t=x@w+b
            a=np.maximum(t,0)
            keep=(rng.random(a.shape)>.18).astype('f')/.82
            z=(a*keep)@v+c
            dz=(1/(1+np.exp(-np.clip(z,-30,30)))-y[k])/len(k)
            dh=(dz[:,None]*v)*keep*(t>0)
            grads=[x.T@dh+.0004*w,dh.sum(0),(a*keep).T@dz+.0004*v,np.array([dz.sum()])]
            for p,g,m,s in zip(params,grads,ma,mb):
                m*=.9;m+=.1*g;s*=.999;s+=.001*g*g
                p-=(.0025 if epoch<20 else .0009)*m/(np.sqrt(s)+1e-7)*np.sqrt(1-.999**step)/(1-.9**step)
    return params

def readout(x,params):
    if len(params)==1:return x@params[0]
    w,b,v,c=params
    return np.maximum(x@w+b,0)@v+c

def learn(R,kind,net):
    x,(mean,std)=normalize(features(R,kind))
    y=(np.arange(len(x))%2).astype('f')
    fit=fit_net if net else fit_linear
    params=fit(x,y)
    return dict(kind=kind,net=net,mean=mean.tolist(),std=std.tolist(),
                params=[np.round(p.astype(float),8).tolist() for p in params])

def predict(R,model):
    x,_=normalize(features(R,model['kind']),(np.asarray(model['mean']),np.asarray(model['std'])))
    return readout(x,[np.array(p,dtype='f') for p in model['params']])
def choose(residual,model):
    return float(predict(residual[None],model)[0])>model['threshold']

def independent_score(error,model):
    """Double-precision, explicit element-wise products and reductions, no matrix library."""
    x=features(error[None],model['kind'])[0]
    z=np.clip((x-np.array(model['mean']))/np.array(model['std']),-5.,5.)
    p=[np.asarray(a,dtype=np.float64) for a in model['params']]
    if len(p)==1:out=np.sum(z*p[0])
    else:
        w,b,v,c=p
        a=np.maximum(0.,np.sum(z[:,None]*w,0)+b)
        out=np.sum(a*v)+c[0]
    assert np.isfinite(out)
    return float(out)
