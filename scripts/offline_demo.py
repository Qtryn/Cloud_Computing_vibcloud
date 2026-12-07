"""Dependency-light smoke demonstration. NOT distributed or hardware benchmark."""
import argparse,csv,json
from pathlib import Path
from vibcloud.simulator import window_messages
from vibcloud.contracts import validate,encode
from vibcloud.core import FAULTS

def run(dest):
    dest.mkdir(parents=True, exist_ok=True)
    rows=[]
    for fault in ('normal',*FAULTS):
        for mode in ('edge','raw'):
            gen=window_messages('demo',42,0,mode=mode,forced=fault); out=[d for _ in range(60) for d in next(gen)]
            for d in out: validate(d)
            rows.append(dict(scenario=fault,mode=mode,windows=60,events=sum(d['kind']=='event' for d in out),messages=len(out),payload_bytes=sum(len(encode(d)) for d in out)))
    with (dest/'offline_payload.csv').open('w',newline='') as f: w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    report=json.dumps(rows,indent=2)
    (dest/'offline-demo.json').write_text(report+'\n', encoding='utf-8')
    print(report)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('results/local-offline'))
    run(parser.parse_args().output)

if __name__=='__main__':main()
