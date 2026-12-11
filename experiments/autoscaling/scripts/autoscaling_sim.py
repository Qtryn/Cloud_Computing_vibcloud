"""Discrete-time FIFO queue model, not a Kubernetes runtime emulator.
Reproduce from project root: python scripts/autoscaling_sim.py
"""
from pathlib import Path
from collections import deque
import math,csv
import numpy as np
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
T=1200; PERIOD=15; START=10; MAX=12; RATE=8; LAG_TARGET=30; CPU_TARGET=.60
MODES=['Fixed','CPU-HPA','Lag-based']
COLORS=['#737373','#135aa0','#18806e']
def simulate(arrivals,mode,profile,initial_replicas=1):
    q=deque(); ready=desired=initial_replicas; pending=None; hist=[]; recent=[]; last_down=-999; times=[]; rows=[]; total=0
    busy_cpu=.95 if profile=='CPU-bound' else .25
    for t,a in enumerate(arrivals):
        if pending and t>=pending[0]: ready=pending[1]; pending=None
        for _ in range(int(a)): q.append(t)
        if t%PERIOD==0 and mode!='Fixed':
            cpu=float(np.mean(recent[-PERIOD:])) if recent else 0.
            if mode=='CPU-HPA':
                ratio=cpu/CPU_TARGET
                raw=desired if abs(ratio-1)<=.1 else math.ceil(ready*ratio)
            else: raw=math.ceil(len(q)/LAG_TARGET)
            raw=max(1,min(MAX,raw)); hist.append((t,raw)); hist=[(ts,v) for ts,v in hist if ts>t-60]
            proposed=raw
            if raw<desired: proposed=min(desired,max(v for _,v in hist))
            if pending is None:
                if proposed>desired:
                    desired=min(proposed,desired+4);pending=(t+START,desired)
                elif proposed<desired and t-last_down>=30:
                    desired=max(proposed,desired-max(1,math.ceil(desired*.5)));ready=desired;last_down=t
        n=min(len(q),ready*RATE)
        for _ in range(n): times.append(t-q.popleft()+1)
        total+=n
        recent.append(busy_cpu*n/(ready*RATE))
        rows.append((t,int(a),n,len(q),ready,desired,recent[-1]))
    arr=np.array(rows); assert int(arr[:,1].sum())==total+len(q)
    return arr,dict(arrivals=int(sum(arrivals)),completed=total,remaining=len(q),peak_lag=int(arr[:,3].max()),lag_area=int(arr[:,3].sum()),pod_seconds=int(arr[:,4].sum()),peak_ready=int(arr[:,4].max()),p95_completion_s=float(np.percentile(times,95)) if times else float('nan'),p99_completion_s=float(np.percentile(times,99)) if times else float('nan'),drain_s=next((t-720 for t in range(720,T) if arr[t,3]==0),-1))
def main():
    results=[]; representative={}
    for seed in (42,43,44):
        rng=np.random.default_rng(seed); devices=np.repeat([10,50,100,10,0],[180,180,180,180,480]); arrivals=rng.poisson(devices*.2)
        for profile in ('CPU-bound','IO-bound'):
            for mode in MODES:
                arr,m=simulate(arrivals,mode,profile); results.append(dict(seed=seed,profile=profile,mode=mode,**m))
                if seed==42: representative[profile,mode]=arr
                np.savetxt(ROOT/'data'/f'{profile}_{mode}_{seed}.csv',arr,delimiter=',',header='second,arrivals,completed,lag,ready,desired,cpu_utilization',comments='',fmt='%.6g')
    with (ROOT/'data'/'autoscaling_summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=results[0]);w.writeheader();w.writerows(results)
    for profile in ('CPU-bound','IO-bound'):
        fig,axs=plt.subplots(3,1,figsize=(9,6.7),sharex=True,layout='constrained')
        axs[0].plot(representative[profile,'Fixed'][:,0],np.repeat([10,50,100,10,0],[180,180,180,180,480]),color='#333333',lw=1.8);axs[0].set_ylabel('Logical devices')
        for mode,c in zip(MODES,COLORS):
            a=representative[profile,mode];axs[1].plot(a[:,0],a[:,3],label=mode,color=c,lw=1.6);axs[2].step(a[:,0],a[:,4],where='post',label=mode,color=c,lw=1.5)
        axs[1].set_yscale('symlog',linthresh=30);axs[1].set_ylabel('Queue backlog (events)\n(symlog scale)');axs[2].set_ylabel('Ready workers');axs[2].set_xlabel('Simulation time (s)');axs[2].set_ylim(0,13);axs[1].legend(ncol=3,loc='upper right',fontsize=9)
        for ax in axs:
            ax.grid(alpha=.18);ax.spines[['top','right']].set_visible(False)
            for t in (180,360,540,720): ax.axvline(t,color='gray',lw=.7,ls=':')
        fig.savefig(ROOT/'figures'/f'{profile}.pdf');plt.close(fig)
    for profile in ('CPU-bound','IO-bound'):
        for mode in MODES:
            r=[x for x in results if x['profile']==profile and x['mode']==mode]; print(profile,mode,{k:round(float(np.mean([x[k] for x in r])),2) for k in ('arrivals','completed','remaining','peak_lag','lag_area','pod_seconds','peak_ready','p95_completion_s','drain_s')})
if __name__=='__main__': main()
