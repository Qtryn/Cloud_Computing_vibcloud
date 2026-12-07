import os,uuid
from fastapi import FastAPI,HTTPException
import redis,requests
from .contracts import validate
app=FastAPI()
@app.get('/health')
def health(): return {'status':'ok'}
@app.post('/')
def alert(d:dict):
    try: validate(d)
    except ValueError as e: raise HTTPException(400,str(e))
    if d['kind']!='event': raise HTTPException(400,'event required')
    r=redis.Redis.from_url(os.getenv('REDIS_URL','redis://redis:6379/0')); key='alert:'+d['device_id']; token=uuid.uuid4().hex
    if not r.set(key,token,nx=True,ex=600): return {'status':'suppressed'}
    try:
        bot=os.getenv('TELEGRAM_BOT_TOKEN'); chat=os.getenv('TELEGRAM_CHAT_ID')
        if bot and chat:
            resp=requests.post(f'https://api.telegram.org/bot{bot}/sendMessage',json={'chat_id':chat,'text':f"Vibration anomaly: {d['device_id']} score={d['anomaly_score']:.3f}"},timeout=10); resp.raise_for_status()
            return {'status':'sent'}
        print('DRY RUN alert',d['device_id'],flush=True); return {'status':'dry-run'}
    except requests.RequestException:
        r.eval("if redis.call('get',KEYS[1])==ARGV[1] then return redis.call('del',KEYS[1]) else return 0 end",1,key,token)
        raise HTTPException(503,'notification failed')
