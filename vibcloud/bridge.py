import os,logging
from .contracts import decode,TOPICS,MAX_PAYLOAD_BYTES

def main():
    import paho.mqtt.client as mqtt
    from confluent_kafka import Producer
    logging.basicConfig(level=logging.INFO)
    p=Producer({'bootstrap.servers':os.getenv('KAFKA_BOOTSTRAP','kafka:9092'),'enable.idempotence':True,'message.timeout.ms':10000})
    c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='vibration-bridge-v1',clean_session=False,manual_ack=True)
    def connected(client,userdata,flags,reason,properties):
        if reason.is_failure: raise RuntimeError(str(reason))
        for kind in TOPICS: client.subscribe('vibration/+/'+kind,1)
    def received(client,userdata,msg):
        try:
            d=decode(msg.payload); expected=f"vibration/{d['device_id']}/{d['kind']}"
            if expected!=msg.topic: raise ValueError('topic mismatch')
            topic=TOPICS[d['kind']]; key=d['device_id']; value=msg.payload
        except ValueError:
            topic='vibration-dlq'; key='invalid'; value=msg.payload[:MAX_PAYLOAD_BYTES]
        outcome=[]
        p.produce(topic,key=key,value=value,on_delivery=lambda err,m:outcome.append(err))
        if p.flush(12)!=0 or outcome!=[None]: raise RuntimeError('Kafka delivery failed; leave MQTT unacked')
        client.ack(msg.mid,msg.qos)
    c.on_connect=connected; c.on_message=received; c.connect(os.getenv('MQTT_HOST','mosquitto'),1883,keepalive=60); c.loop_forever()
if __name__=='__main__': main()
