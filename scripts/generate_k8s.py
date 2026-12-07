"""Generate manifests from versioned Compose stack; run from repository root."""
import json,yaml
from pathlib import Path
D=Path('deploy/k8s'); N='vibration'; IMG='vibcloud:0.1.0'
def obj(kind,name,spec=None,api='v1',**extra):
    x={'apiVersion':api,'kind':kind,'metadata':{'name':name,'namespace':N},**extra}
    if spec is not None:x['spec']=spec
    return x
def config(name,data):return obj('ConfigMap',name,data=data)
def service(name,port,target=None):return obj('Service',name,{'selector':{'app':name},'ports':[{'port':port,'targetPort':target or port}]})
def env(e):return [{'name':k,'value':str(v)} for k,v in e.items()]
common={'MQTT_HOST':'mosquitto','KAFKA_BOOTSTRAP':'kafka:9092','INFLUX_URL':'http://influxdb:8086','MINIO_ENDPOINT':'minio:9000'}
secret={'secretRef':{'name':'vibration-secrets'}}
resources={'requests':{'cpu':'100m','memory':'96Mi'},'limits':{'cpu':'1000m','memory':'512Mi'}}
def cont(name,image,cmd=None,e=None,secret_ref=False,**kw):
    return {'name':name,'image':image,'imagePullPolicy':'IfNotPresent','env':env(e or {}),**({'command':cmd} if cmd else {}),**({'envFrom':[secret]} if secret_ref else {}),**kw}
def deploy(name,c,replicas=1,volumes=None):
    return obj('Deployment',name,{'replicas':replicas,'selector':{'matchLabels':{'app':name}},'template':{'metadata':{'labels':{'app':name}},'spec':{'containers':[c],**({'volumes':volumes} if volumes else {})}}},'apps/v1')
def state(name,c,path,size,volumes=None):
    c.setdefault('volumeMounts',[]).append({'name':'data','mountPath':path})
    return obj('StatefulSet',name,{'serviceName':name,'replicas':1,'selector':{'matchLabels':{'app':name}},'template':{'metadata':{'labels':{'app':name}},'spec':{'containers':[c],**({'volumes':volumes} if volumes else {})}},'volumeClaimTemplates':[{'metadata':{'name':'data'},'spec':{'accessModes':['ReadWriteOnce'],'resources':{'requests':{'storage':size}}}}]},'apps/v1')
def job(name,c):return obj('Job',name,{'backoffLimit':8,'template':{'metadata':{'labels':{'app':name}},'spec':{'restartPolicy':'OnFailure','containers':[c]}}},'batch/v1')
def app(name,module,extra=None,res=None):return cont(name,IMG,['python','-m',module],{**common,**(extra or {})},True,resources=res or resources)
def dump(name,items): (D/name).write_text(yaml.safe_dump_all(items,sort_keys=False))
compose=yaml.safe_load(Path('compose.yaml').read_text())['services']; kafkaenv=compose['kafka']['environment']; kafkaenv={**kafkaenv,'KAFKA_LOG_DIRS':'/tmp/kraft-combined-logs'}
# Separate bootstrap phases; scripts wait for services and jobs before workloads.
infra=[config('mosquitto-config',{'mosquitto.conf':Path('deploy/mosquitto.conf').read_text()}),service('mosquitto',1883),state('mosquitto',cont('mosquitto',compose['mosquitto']['image'],volumeMounts=[{'name':'config','mountPath':'/mosquitto/config/mosquitto.conf','subPath':'mosquitto.conf'}]),'/mosquitto/data','1Gi',[{'name':'config','configMap':{'name':'mosquitto-config'}}]),service('kafka',9092),state('kafka',cont('kafka',compose['kafka']['image'],e=kafkaenv,resources={'requests':{'cpu':'500m','memory':'1Gi'},'limits':{'memory':'2Gi'}}),'/tmp/kraft-combined-logs','8Gi')]
def ref(name,key):return {'name':name,'valueFrom':{'secretKeyRef':{'name':'vibration-secrets','key':key}}}
c=cont('influxdb',compose['influxdb']['image'],e={'DOCKER_INFLUXDB_INIT_MODE':'setup','DOCKER_INFLUXDB_INIT_USERNAME':'admin','DOCKER_INFLUXDB_INIT_ORG':'vibration','DOCKER_INFLUXDB_INIT_BUCKET':'vibration'});c['env'] += [ref('DOCKER_INFLUXDB_INIT_PASSWORD','MINIO_PASSWORD'),ref('DOCKER_INFLUXDB_INIT_ADMIN_TOKEN','INFLUX_TOKEN')]
infra += [service('influxdb',8086),state('influxdb',c,'/var/lib/influxdb2','5Gi')]
c=cont('minio',compose['minio']['image'],args=['server','/data','--console-address',':9001']); c['env'] += [ref('MINIO_ROOT_USER','MINIO_USER'),ref('MINIO_ROOT_PASSWORD','MINIO_PASSWORD')]
infra += [service('minio',9000),state('minio',c,'/data','8Gi'),service('redis',6379),deploy('redis',cont('redis',compose['redis']['image']))]
dump('01-infra.yaml',infra)
cmd='until /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list; do sleep 3; done; for t in vibration-events vibration-heartbeat vibration-raw vibration-dlq; do /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic "$t" --partitions 12 --replication-factor 1 || exit 1; done'
dump('02-init.yaml',[job('topics',cont('topics',compose['kafka']['image'],['/bin/sh','-ec',cmd])),job('buckets',app('buckets','vibcloud.init_storage'))])
alert=cont('alert',IMG,['uvicorn','vibcloud.alert:app','--host','0.0.0.0','--port','8080'],{},True,resources=resources)
apps=[deploy('bridge',app('bridge','vibcloud.bridge')),service('alert',8080),deploy('alert',alert),deploy('processor',app('processor','vibcloud.processor',{'ALERT_URL':'http://alert:8080/'})),deploy('heartbeat',app('heartbeat','vibcloud.processor',{'TOPIC':'vibration-heartbeat','GROUP':'vibration-heartbeat-processor'})),deploy('vib-sim',app('vib-sim','vibcloud.simulator',{'ANOMALY_PROB':'.05'}, {'requests':{'cpu':'15m','memory':'40Mi'},'limits':{'cpu':'300m','memory':'160Mi'}}),0)]
paths={'datasources':'deploy/grafana/provisioning/datasources/influx.yaml','providers':'deploy/grafana/provisioning/dashboards/default.yaml','dashboard':'deploy/grafana/dashboards/overview.json'}
apps.append(config('grafana-config',{Path(v).name:Path(v).read_text() for v in paths.values()}))
mounts=[{'name':'config','mountPath':'/etc/grafana/provisioning/datasources/influx.yaml','subPath':'influx.yaml'},{'name':'config','mountPath':'/etc/grafana/provisioning/dashboards/default.yaml','subPath':'default.yaml'},{'name':'config','mountPath':'/var/lib/grafana/dashboards/overview.json','subPath':'overview.json'}]
c=cont('grafana',compose['grafana']['image'],volumeMounts=mounts);c['env'] += [ref('GF_SECURITY_ADMIN_PASSWORD','GRAFANA_PASSWORD'),ref('INFLUX_TOKEN','INFLUX_TOKEN')]
apps += [service('grafana',3000),deploy('grafana',c,volumes=[{'name':'config','configMap':{'name':'grafana-config'}}])];dump('03-apps.yaml',apps)
behavior={'scaleDown':{'stabilizationWindowSeconds':60,'policies':[{'type':'Percent','value':50,'periodSeconds':30}]},'scaleUp':{'stabilizationWindowSeconds':0,'policies':[{'type':'Pods','value':4,'periodSeconds':15}]}}
dump('hpa.yaml',[obj('HorizontalPodAutoscaler','processor-cpu',{'scaleTargetRef':{'apiVersion':'apps/v1','kind':'Deployment','name':'processor'},'minReplicas':1,'maxReplicas':12,'metrics':[{'type':'Resource','resource':{'name':'cpu','target':{'type':'Utilization','averageUtilization':60}}}],'behavior':behavior},'autoscaling/v2')])
dump('keda.yaml',[obj('ScaledObject','processor-lag',{'scaleTargetRef':{'name':'processor'},'minReplicaCount':1,'maxReplicaCount':12,'pollingInterval':15,'advanced':{'horizontalPodAutoscalerConfig':{'behavior':behavior}},'triggers':[{'type':'kafka','metadata':{'bootstrapServers':'kafka:9092','consumerGroup':'vibration-processor','topic':'vibration-events','lagThreshold':'30','offsetResetPolicy':'earliest','allowIdleConsumers':'false'}}]},'keda.sh/v1alpha1')])
# Knative uses a separate name; requires serving + networking installed first.
k=cont('alert',IMG,['uvicorn','vibcloud.alert:app','--host','0.0.0.0','--port','8080'],{},True,resources=resources,ports=[{'containerPort':8080}]);k.pop('imagePullPolicy')
dump('knative.yaml',[obj('Service','alert-faas',{'template':{'metadata':{'annotations':{'autoscaling.knative.dev/min-scale':'0','autoscaling.knative.dev/max-scale':'10'}},'spec':{'containers':[k]}}},'serving.knative.dev/v1')])
# Ingress restriction on storage only; full network policy and TLS still required for public deployment.
pol=[]
for target,clients,port in [('influxdb',['processor','heartbeat','grafana','raw'],8086),('minio',['processor','heartbeat','buckets','raw','retrain','registry'],9000)]:
    pol.append(obj('NetworkPolicy',target+'-ingress',{'podSelector':{'matchLabels':{'app':target}},'policyTypes':['Ingress'],'ingress':[{'from':[{'podSelector':{'matchLabels':{'app':c}}} for c in clients],'ports':[{'protocol':'TCP','port':port}]}]},'networking.k8s.io/v1'))
dump('network-policy.yaml',pol)
