import os,time
from minio import Minio
s=Minio(os.getenv('MINIO_ENDPOINT','minio:9000'),access_key=os.environ['MINIO_USER'],secret_key=os.environ['MINIO_PASSWORD'],secure=False)
for n in range(60):
    try:
        for b in ('samples','raw','models'):
            if not s.bucket_exists(b): s.make_bucket(b)
        break
    except Exception:
        if n==59: raise
        time.sleep(2)
