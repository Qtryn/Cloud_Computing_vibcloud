"""Export persisted delivery observations from Influx; run from trusted host with port-forward."""
import argparse,os,csv,statistics,json
from influxdb_client import InfluxDBClient
p=argparse.ArgumentParser();p.add_argument('--start',required=True,help='RFC3339 UTC');p.add_argument('--stop',required=True);p.add_argument('--out',required=True);a=p.parse_args()
# Validate dates before interpolating query.
from datetime import datetime
for v in (a.start,a.stop): assert datetime.fromisoformat(v.replace('Z','+00:00')).tzinfo is not None
q=f'from(bucket:"vibration") |> range(start: time(v: {json.dumps(a.start)}), stop: time(v: {json.dumps(a.stop)})) |> filter(fn:(r)=>r._measurement=="delivery" and r._field=="e2e_ms")'
with InfluxDBClient(url=os.getenv('INFLUX_URL','http://127.0.0.1:8086'),token=os.environ['INFLUX_TOKEN'],org='vibration') as c:
    rows=[(r.get_time().isoformat(),r.values['device_id'],r.values['kind'],r.get_value()) for t in c.query_api().query(q) for r in t.records]
with open(a.out,'x',newline='') as f:w=csv.writer(f);w.writerow(['timestamp','device_id','kind','e2e_ms']);w.writerows(rows)
for kind in sorted(set(r[2] for r in rows)):
    vals=sorted(r[3] for r in rows if r[2]==kind);print(kind,'n',len(vals),'p50',statistics.median(vals),'p95',vals[max(0,__import__('math').ceil(.95*len(vals))-1)],'negative clock samples',sum(v<0 for v in vals))
