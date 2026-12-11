"""Static capacity controls for the FIFO simulation; not runtime data."""
from pathlib import Path
import numpy as np
import csv
import autoscaling_sim as sim
ROOT=Path(__file__).resolve().parents[1]
devices=np.repeat([10,50,100,10,0],[180,180,180,180,480])
rows=[]
for replicas in (3,6):
    for seed in (42,43,44):
        arrivals=np.random.default_rng(seed).poisson(devices*.2)
        _,m=sim.simulate(arrivals,'Fixed','IO-bound',initial_replicas=replicas)
        rows.append(dict(replicas=replicas,seed=seed,**m))
with (ROOT/'data'/'fixed_capacity_runs.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for n in (3,6):
    r=[x for x in rows if x['replicas']==n]
    print(n,{k:float(np.mean([x[k] for x in r])) for k in ('peak_lag','p95_completion_s','pod_seconds','remaining','lag_area')})
