"""Sensitivity study of the supplied discrete-time FIFO model.
All quantities are simulated; no Kubernetes API or physical devices are used.
Run from any directory: python scripts/sensitivity.py
"""
from pathlib import Path
import csv
import numpy as np
import matplotlib.pyplot as plt
import autoscaling_sim as sim
ROOT=Path(__file__).resolve().parents[1]
devices=np.repeat([10,50,100,10,0],[180,180,180,180,480])
cases={'Lag target':('LAG_TARGET',[15,30,60,120]),'Startup delay':('START',[5,10,30,60]),'Effective replica cap':('MAX',[2,3,6,12])}
baseline=dict(LAG_TARGET=30,START=10,MAX=12)
rows=[]
for dimension,(param,values) in cases.items():
    for value in values:
        for seed in (42,43,44):
            for k,v in baseline.items(): setattr(sim,k,v)
            setattr(sim,param,value)
            arrivals=np.random.default_rng(seed).poisson(devices*.2)
            _,m=sim.simulate(arrivals,'Lag-based','IO-bound')
            rows.append(dict(dimension=dimension,value=value,seed=seed,**m))
for k,v in baseline.items(): setattr(sim,k,v)
def write(name,rows):
    with (ROOT/'data'/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
write('sensitivity_runs.csv',rows)
agg=[]
for dimension,(_,values) in cases.items():
    for value in values:
        r=[x for x in rows if x['dimension']==dimension and x['value']==value]
        agg.append(dict(dimension=dimension,value=value,**{k:float(np.mean([x[k] for x in r])) for k in ('peak_lag','p95_completion_s','pod_seconds','lag_area','remaining','peak_ready')}))
write('sensitivity_summary.csv',agg)
fig,axs=plt.subplots(3,2,figsize=(9,7.8),layout='constrained')
for i,(dimension,(_,values)) in enumerate(cases.items()):
    a=[x for x in agg if x['dimension']==dimension]
    for j,(metric,label) in enumerate([('peak_lag','Mean peak backlog (events)'),('pod_seconds','Mean ready-worker seconds')]):
        ax=axs[i,j]; ax.plot(values,[x[metric] for x in a],marker='o',lw=1.6)
        ax.set_xlabel(dimension);ax.set_ylabel(label);ax.set_xticks(values);ax.grid(alpha=.22)
fig.savefig(ROOT/'figures'/'sensitivity.pdf')
plt.close(fig)
for a in agg: print(a)
