import json
import os
import runpy
from pathlib import Path

state = json.loads(Path("/tmp/h2t-verification.json").read_text())
os.environ["DEVICE_ID"] = state["device"]["id"]
os.environ["DEVICE_PASSWORD"] = state["device"]["mqtt_password"]
os.environ["SIMULATOR_DB"] = "/tmp/h2t-simulator-" + state["device"]["id"] + ".db"
runpy.run_path("/app/simulator/main.py", run_name="__main__")
