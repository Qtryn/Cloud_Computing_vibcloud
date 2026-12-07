"""Shared signal contract: 500 x 3 acceleration in g, 33 features."""
import numpy as np
FS=500
N=500
BANDS=np.array([0,10,25,50,75,100,150,200,251])
FEATURE_VERSION='axis33-v1'
FAULTS=('imbalance','misalignment','looseness','bearing','spike')
def signal(rng, fault='normal', f_rot=20):
    t=np.arange(N)/FS
    x=np.column_stack([a*np.sin(2*np.pi*f_rot*t+p)+.03*np.sin(4*np.pi*f_rot*t+p)+rng.normal(0,.012,N) for a,p in zip(rng.uniform(.08,.15,3),rng.uniform(0,6.28,3))])
    if fault=='imbalance': x+=.30*np.sin(2*np.pi*f_rot*t)[:,None]
    elif fault=='misalignment': x+=(.22*np.sin(4*np.pi*f_rot*t)+.16*np.sin(6*np.pi*f_rot*t))[:,None]
    elif fault=='looseness': x=np.clip(x+sum(.10*np.sin(2*np.pi*f_rot*k*t) for k in (.5,1,2,3,4,5,6))[:,None],-.25,.25)
    elif fault=='bearing':
        kernel=np.exp(-np.arange(40)/8)*np.sin(2*np.pi*145*np.arange(40)/FS)
        for i in range(0,N-40,41): x[i:i+40]+= .5*kernel[:,None]
    elif fault=='spike':
        i=rng.integers(0,N-4); x[i:i+4]+=1.1
    elif fault!='normal': raise ValueError(fault)
    return x.astype(np.float32)
def features(x):
    x=np.asarray(x,dtype=np.float64)
    if x.shape!=(N,3) or not np.isfinite(x).all(): raise ValueError('expected finite 500x3')
    x=x-x.mean(axis=0); result=[]
    for a in x.T:
        rms=np.sqrt(np.mean(a*a)); peak=np.max(np.abs(a))
        power=np.abs(np.fft.rfft(a*np.hanning(N)))**2/(N*np.sum(np.hanning(N)**2)); power[1:-1]*=2
        result.extend([rms,peak,peak/max(rms,1e-8)])
        result.extend(power[l:r].sum() for l,r in zip(BANDS[:-1],BANDS[1:]))
    return np.array(result,dtype=np.float32)
class Detector:
    def __init__(self,threshold,required=3): self.threshold=threshold; self.required=required; self.count=0
    def update(self,score):
        self.count=self.count+1 if score>self.threshold else 0
        return self.count>=self.required
class Baseline:
    """PCA linear reconstruction baseline; NOT the final TinyML autoencoder."""
    def __init__(self,mean,std,basis,threshold): self.mean=mean; self.std=std; self.basis=basis; self.threshold=threshold
    def score(self,x):
        z=(x-self.mean)/self.std; return np.mean((z-(z@self.basis)@self.basis.T)**2,axis=-1)
    @classmethod
    def fit(cls,train,cal):
        mean=train.mean(0); std=np.maximum(train.std(0),1e-6); _,_,v=np.linalg.svd((train-mean)/std,full_matrices=False)
        m=cls(mean,std,v[:8].T,0); m.threshold=float(np.quantile(m.score(cal),.99)); return m
