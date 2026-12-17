"""Only simulated valve state. Never connects to physical GPIO."""

import json
import os
import time
import uuid
import sqlite3
import random
import paho.mqtt.client as mqtt

device = os.environ["DEVICE_ID"]
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=device)
client.username_pw_set(device, os.environ["DEVICE_PASSWORD"])
if os.getenv("MQTT_CA"):
    client.tls_set(os.environ["MQTT_CA"])
prefix = f"h2t/smartgarden/v1/devices/{device}"
store = sqlite3.connect(
    os.getenv("SIMULATOR_DB", "simulator.db"), check_same_thread=False
)
store.execute("CREATE TABLE IF NOT EXISTS commands (id TEXT PRIMARY KEY, status TEXT)")
store.execute("CREATE TABLE IF NOT EXISTS safety (key TEXT PRIMARY KEY, value INTEGER)")
store.execute(
    "UPDATE commands SET status='FAILED' WHERE status IN ('ACKNOWLEDGED','EXECUTING')"
)
store.commit()
boot = str(uuid.uuid4())
moisture = 22.0
sequence = 0
opened = None
active = None
locked_row = store.execute("SELECT value FROM safety WHERE key='locked'").fetchone()
locked = bool(locked_row[0]) if locked_row else False


def publish(suffix, data):
    client.publish(prefix + "/" + suffix, json.dumps(data), qos=1, retain=False)


def ack(command, status):
    store.execute("INSERT OR REPLACE INTO commands VALUES (?,?)", (command, status))
    store.commit()
    publish(
        "commands/ack",
        {
            "command_id": command,
            "status": status,
            "moisture_after": moisture,
            "valve_commanded_state": False
            if status == "COMPLETED"
            else opened is not None,
            "water_measurement_quality": "SIMULATED",
        },
    )


def connected(c, u, f, r, p):
    if r.is_failure:
        return
    c.subscribe(prefix + "/commands", qos=1)
    c.subscribe(prefix + "/config/desired", qos=1)


def received(c, u, m):
    global opened, active, locked
    data = json.loads(m.payload)
    if data.get("emergency_locked"):
        locked = True
        opened = None
        store.execute("INSERT OR REPLACE INTO safety VALUES ('locked',1)")
        store.commit()
        if active:
            ack(active, "FAILED")
            active = None
        return
    id = data["command_id"]
    previous = store.execute("SELECT status FROM commands WHERE id=?", (id,)).fetchone()
    if previous:
        ack(id, previous[0])
        return
    if data["expires"] < time.time():
        ack(id, "REJECTED")
        return
    if data["kind"] in ("EMERGENCY_STOP", "STOP_WATERING"):
        locked = data["kind"] == "EMERGENCY_STOP"
        store.execute(
            "INSERT OR REPLACE INTO safety VALUES ('locked',?)", (int(locked),)
        )
        store.commit()
        opened = None
        if active:
            ack(active, "FAILED")
            active = None
        ack(id, "COMPLETED")
        return
    if (
        data["kind"] not in ("APPROVE_WATERING", "WATER_NOW")
        or locked
        or opened is not None
        or moisture >= 30
    ):
        ack(id, "REJECTED")
        return
    ack(id, "ACKNOWLEDGED")
    active = id
    opened = time.monotonic()
    ack(id, "EXECUTING")


client.on_connect = connected
client.on_message = received
client.will_set(prefix + "/availability", "offline", qos=1, retain=True)
client.connect(
    os.getenv("MQTT_HOST", "localhost"), int(os.getenv("MQTT_PORT", "1883")), 30
)
# Single-threaded callbacks and safety loop avoid shared-state races.
last_telemetry = 0
next_reconnect = time.monotonic() + 2
reconnect_attempt = 0
while True:
    client.loop(timeout=0.1)
    if not client.is_connected() and time.monotonic() >= next_reconnect:
        reconnect_attempt += 1
        next_reconnect = (
            time.monotonic()
            + min(30, 2 ** min(reconnect_attempt, 5))
            + random.uniform(0, 1)
        )
        try:
            client.reconnect()
        except OSError:
            pass
    elif client.is_connected():
        reconnect_attempt = 0
        next_reconnect = time.monotonic() + 2
    if opened is not None:
        moisture = min(65, moisture + 0.5)
        if time.monotonic() - opened >= 10 or moisture >= 60:
            opened = None
            ack(active, "COMPLETED")
            active = None
    if time.monotonic() - last_telemetry >= 2:
        last_telemetry = time.monotonic()
        sequence += 1
        publish(
            "telemetry",
            {
                "schema_version": 1,
                "event_id": str(uuid.uuid4()),
                "boot_id": boot,
                "sequence": sequence,
                "timestamp": time.time(),
                "timestamp_quality": "SYNCED",
                "moisture_percent": moisture,
                "sensor_quality": "VALID",
                "valve_commanded_state": opened is not None,
            },
        )
