import os,time,json,io,hashlib
from .contracts import decode

def main():
    from confluent_kafka import Consumer
    from influxdb_client import InfluxDBClient,Point,WritePrecision
    from influxdb_client.client.write_api import SYNCHRONOUS
    from minio import Minio
    import requests
    topic=os.getenv('TOPIC','vibration-events'); group=os.getenv('GROUP','vibration-processor')
    c=Consumer({'bootstrap.servers':os.getenv('KAFKA_BOOTSTRAP','kafka:9092'),'group.id':group,'auto.offset.reset':'earliest','enable.auto.commit':False,'max.poll.interval.ms':300000})
    db=InfluxDBClient(url=os.getenv('INFLUX_URL','http://influxdb:8086'),token=os.environ['INFLUX_TOKEN'],org='vibration'); write=db.write_api(write_options=SYNCHRONOUS)
    s=Minio(os.getenv('MINIO_ENDPOINT','minio:9000'),access_key=os.environ['MINIO_USER'],secret_key=os.environ['MINIO_PASSWORD'],secure=False)
    c.subscribe([topic]); raw_model=None
    if topic=='vibration-raw':
        from .simulator import reference_model
        from .core import features,Detector
        raw_model=reference_model(); detectors={}
    work=int(os.getenv('CPU_WORK','0')); delay=float(os.getenv('IO_DELAY','0'))
    try:
        while True:
            msg=c.poll(1)
            if msg is None: continue
            if msg.error(): raise RuntimeError(msg.error())
            d=decode(msg.value()); kind=d['kind']; start=time.perf_counter()
            is_anomaly=kind=='event'
            if kind=='raw':
                f=features(d['raw']); d['features']=f.tolist(); d['anomaly_score']=float(raw_model.score(f)); d['threshold']=raw_model.threshold
                det=detectors.setdefault(d['device_id'],Detector(raw_model.threshold)); is_anomaly=det.update(d['anomaly_score'])
            if work: hashlib.pbkdf2_hmac('sha256',msg.value()[:256],b'benchmark',work)
            if delay: time.sleep(delay)
            if kind in ('event','raw'):
                bucket='samples' if kind=='event' else 'raw'
                s.put_object(bucket,f"{d['device_id']}/{d['event_id']}.json",io.BytesIO(msg.value()),len(msg.value()),content_type='application/json')
            p=Point('vibration').tag('device_id',d['device_id']).tag('kind',kind).tag('source',d.get('source','unknown')).field('score',float(d['anomaly_score'])).field('model_version',d['model_version']).field('event_id',d['event_id']).field('threshold',float(d.get('threshold',0))).field('is_anomaly',int(is_anomaly)).time(d['timestamp_ms'],WritePrecision.MS)
            for i,v in enumerate(d['features']): p.field(f'f{i:02}',float(v))
            write.write(bucket='vibration',record=p)
            latency=time.time_ns()//1000000-d['timestamp_ms']
            telemetry=Point('delivery').tag('device_id',d['device_id']).tag('kind',kind).field('e2e_ms',int(latency)).field('event_id',d['event_id']).time(d['timestamp_ms'],WritePrecision.MS)
            write.write(bucket='vibration',record=telemetry)
            if kind=='event' and os.getenv('ALERT_URL'):
                r=requests.post(os.environ['ALERT_URL'],json=d,timeout=30); r.raise_for_status()
            c.commit(message=msg,asynchronous=False)
            print(json.dumps({'event_id':d['event_id'],'device_id':d['device_id'],'kind':kind,'e2e_ms':latency,'processing_ms':(time.perf_counter()-start)*1000,'topic':msg.topic(),'partition':msg.partition(),'offset':msg.offset()}),flush=True)
    finally: c.close(); db.close()
if __name__=='__main__': main()
