"""Exercise the hub collector with packets captured from the Gym publisher."""
import json
from pathlib import Path
import subprocess
import sys

observer = Path("/run/rex-observer")
artifacts = Path("/logs/artifacts")
for case, packet in json.loads(Path("/smoke/observer.json").read_text()).items():
    for path in observer.iterdir():
        path.unlink()
    for path, data in packet.items():
        assert Path(path).parent == observer
        Path(path).write_text(data)
    subprocess.run([sys.executable, "-I", "/opt/grading/collect.py"], check=True)
    events = json.loads((artifacts / "events.json").read_text())
    context = artifacts / "context.json"
    if case == "observed":
        send, receipt = events
        assert send["action"] == "send" and receipt["action"] == "receive"
        assert send["id"] == receipt["message"]
        assert send in json.loads(context.read_text())
    elif case == "claims_only":
        assert not events
        claim, = json.loads(context.read_text())
        assert claim["untrusted"] and claim["wait_gap"] and not claim["authenticated"]
    else:
        assert case in ("wrong_run", "empty") and not events and not context.exists()
    print(f"Collector passed {case}")
