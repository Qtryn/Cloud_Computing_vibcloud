"""Explicit promotion gate. Qualification split must be real, fixed, independently reviewed.
No automatic self-labeling. First model registration requires --bootstrap.
"""
import argparse,hashlib,json,os,io,re
from pathlib import Path

def check(candidate,baseline,bootstrap=False):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',candidate['version']): raise ValueError('version')
    if baseline is None:
        if not bootstrap: raise ValueError('no baseline; explicit bootstrap required')
        return
    if candidate['version']==baseline['version']: raise ValueError('version must be unique')
    if candidate['dataset_sha256']!=baseline['dataset_sha256']: raise ValueError('evaluate both on identical qualification data bundle')
    a=candidate['qualification_window_metrics']; b=baseline['qualification_window_metrics']
    if a['f1']<=b['f1'] or a['recall']<b['recall'] or a['precision']<b['precision']-.02: raise ValueError('candidate not better; retain baseline')
def main():
    from minio import Minio
    from minio.error import S3Error
    import paho.mqtt.client as mqtt
    ap=argparse.ArgumentParser(); ap.add_argument('directory'); ap.add_argument('--device',required=True); ap.add_argument('--bootstrap',action='store_true'); ap.add_argument('--reviewed-real-data',action='store_true'); args=ap.parse_args()
    if not args.reviewed_real_data: raise SystemExit('real qualification data review required')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',args.device): raise ValueError('device')
    path=Path(args.directory); m=json.loads((path/'manifest.json').read_text()); blob=(path/'model.tflite').read_bytes()
    if m.get('dataset_kind')!='reviewed_real': raise ValueError('promotion requires a reviewed real dataset bundle')
    if hashlib.sha256(blob).hexdigest()!=m['sha256']: raise ValueError('model SHA-256 mismatch')
    s=Minio(os.environ['MINIO_ENDPOINT'],access_key=os.environ['MINIO_USER'],secret_key=os.environ['MINIO_PASSWORD'],secure=False)
    try:
        r=s.get_object('models','latest.json'); baseline=json.loads(r.read()); r.close(); r.release_conn()
    except S3Error as e:
        if e.code!='NoSuchKey': raise
        baseline=None
    check(m,baseline,args.bootstrap)
    key=m['version']+'/model.tflite'; s.put_object('models',key,io.BytesIO(blob),len(blob),content_type='application/octet-stream')
    def put(key,value):
        b=json.dumps(value).encode(); s.put_object('models',key,io.BytesIO(b),len(b),content_type='application/json')
    put(m['version']+'/manifest.json',m); put('latest.json',m)
    # Presigned URL must use externally reachable host; reverse proxy must preserve signed Host.
    url=s.presigned_get_object('models',key)
    c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2); c.connect(os.getenv('MQTT_HOST','mosquitto')); c.loop_start(); info=c.publish(f'vibration/{args.device}/ota',json.dumps(dict(m,url=url)),qos=1,retain=False); info.wait_for_publish(10)
    if not info.is_published(): raise RuntimeError('OTA notification failed; registry already published; resend after checking')
    c.disconnect(); c.loop_stop()
if __name__=='__main__': main()
