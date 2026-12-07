"""Record real K8s observations. Requires kubectl; no fabricated measurements."""
import argparse,subprocess,json,time,csv
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--context',required=True);p.add_argument('--mode',required=True,choices=['fixed','hpa','keda']);p.add_argument('--run',required=True);p.add_argument('--seconds',type=int,default=180);p.add_argument('--interval',type=int,default=10);a=p.parse_args();root=Path('results')/a.run;root.mkdir(parents=True,exist_ok=False)
k=['kubectl','--context',a.context,'-n','vibration'];
def run(*args):return subprocess.run(k+list(args),capture_output=True,text=True,timeout=30,check=False)
def req(*args):return subprocess.check_output(k+list(args),text=True,timeout=30)
with (root/'samples.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['epoch_s','mode','target_devices','ready_devices','desired_processors','ready_processors','consumer_lag','lag_available']);
    for phase,n in enumerate([10,50,100,10]):
        req('scale','deployment/vib-sim',f'--replicas={n}'); deadline=time.monotonic()+a.seconds
        while time.monotonic()<deadline:
            tick=time.time(); stamp=f'{phase}-{int(tick)}'; dep=json.loads(req('get','deploy','processor','vib-sim','-o','json')); by={d['metadata']['name']:d for d in dep['items']}; pr=by['processor']; sim=by['vib-sim']
            r=run('exec','kafka-0','--','/opt/kafka/bin/kafka-consumer-groups.sh','--bootstrap-server','kafka:9092','--describe','--group','vibration-processor');(root/(stamp+'-lag.txt')).write_text(r.stdout+r.stderr)
            lines=[x.split() for x in r.stdout.splitlines() if 'vibration-events' in x]; vals=[int(x[5]) for x in lines if len(x)>5 and x[5].isdigit()]; valid=r.returncode==0 and len(vals)==12
            w.writerow([tick,a.mode,n,sim['status'].get('readyReplicas',0),pr['spec']['replicas'],pr['status'].get('readyReplicas',0),sum(vals) if valid else '',valid]);f.flush()
            for label,args in [('top-pods',('top','pods','--containers')),('top-nodes',('top','nodes')),('hpa',('get','hpa','-o','yaml'))]:
                r=run(*args);(root/(stamp+'-'+label+'.txt')).write_text(r.stdout+r.stderr)
            time.sleep(max(0,a.interval-(time.time()-tick)))
    r=run('logs','-l','app=processor','--all-containers=true','--prefix=true','--tail=-1','--max-log-requests=20');(root/'processor-surviving-pods.log').write_text(r.stdout+r.stderr)
