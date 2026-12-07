import os,time,hashlib,json
import numpy as np
from .core import *
from .contracts import make,encode

def reference_model():
    rng=np.random.default_rng(2026)
    train=np.array([features(signal(rng)) for _ in range(240)]); cal=np.array([features(signal(rng)) for _ in range(120)])
    return Baseline.fit(train,cal)

def window_messages(device,seed,prob=.05,period=30,mode='edge',forced=''):
    rng=np.random.default_rng(seed); model=reference_model(); det=Detector(model.threshold); n=0; remaining=0; fault='normal'
    while True:
        if remaining==0:
            fault=forced or (str(rng.choice(FAULTS)) if rng.random()<prob else 'normal'); remaining=6 if fault!='normal' else 1
        remaining-=1; n+=1; x=signal(rng,fault); f=features(x); score=float(model.score(f)); anomaly=det.update(score)
        extra=dict(source='synthetic',scenario=fault,threshold=model.threshold,window_seq=n)
        out=[]
        if mode=='raw': out.append(make(device,'raw',np.zeros(33),0,'pca-sim-v1',x,**extra))
        elif anomaly: out.append(make(device,'event',f,score,'pca-sim-v1',x,**extra))
        if mode=='edge' and (n==1 or n%period==0): out.append(make(device,'heartbeat',f,score,'pca-sim-v1',**extra))
        yield out

def messages(*args,**kwargs):
    for batch in window_messages(*args,**kwargs): yield batch[0] if batch else None

def main():
    import paho.mqtt.client as mqtt
    dev=os.getenv('DEVICE_ID',os.getenv('HOSTNAME','sim')); seed=int.from_bytes(hashlib.sha256(dev.encode()).digest()[:4],'big')+int(os.getenv('SEED','0'))
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id=dev); client.connect(os.getenv('MQTT_HOST','mosquitto'),1883); client.loop_start()
    interval=float(os.getenv('WINDOW_INTERVAL','1')); prob=float(os.getenv('ANOMALY_PROB','.05'))
    for batch in window_messages(dev,seed,prob,mode=os.getenv('MODE','edge'),forced=os.getenv('FORCED_FAULT','')):
        start=time.monotonic()
        for d in batch:
            payload=encode(d); info=client.publish(f"vibration/{dev}/{d['kind']}",payload,qos=1); info.wait_for_publish(timeout=10)
            if not info.is_published(): raise RuntimeError('MQTT publish not acknowledged')
            print(json.dumps({'event_id':d['event_id'],'bytes':len(payload),'kind':d['kind']}),flush=True)
        time.sleep(max(0,interval-(time.monotonic()-start)))
if __name__=='__main__': main()
