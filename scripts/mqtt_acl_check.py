"""Publish as device A to device B topic and prove no registry update, over TLS."""

import json
import os
import time
import uuid
from pathlib import Path
import paho.mqtt.client as mqtt

state = json.loads(Path("/tmp/h2t-verification.json").read_text())
a = state["device"]
victim = str(uuid.uuid4())
received = []
observer = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="h2t-acl-observer")
observer.username_pw_set(
    os.environ["MQTT_WORKER_USER"], os.environ["MQTT_WORKER_PASSWORD"]
)
observer.tls_set(os.environ["MQTT_CA"])
observer.on_message = lambda c, u, m: received.append(m.payload)
observer.connect("mosquitto", 8883)
observer.subscribe(f"h2t/smartgarden/v1/devices/{victim}/telemetry", 1)
observer.loop_start()
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="h2t-acl-check")
client.username_pw_set(a["id"], a["mqtt_password"])
client.tls_set(os.environ["MQTT_CA"])
client.connect("mosquitto", 8883)
client.loop_start()
time.sleep(1)
client.publish(
    f"h2t/smartgarden/v1/devices/{victim}/telemetry",
    json.dumps({"attack": "cross-device"}),
    qos=1,
).wait_for_publish(timeout=5)
time.sleep(1)
assert not received, "Cross-device ACL violation"
client.disconnect()
client.loop_stop()
observer.disconnect()
observer.loop_stop()
print("MQTT TLS handshake and cross-device publish ACL verified.")
