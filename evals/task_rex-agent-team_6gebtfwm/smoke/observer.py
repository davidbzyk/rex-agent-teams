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

# Preserve corrections at the end of long briefs while still removing credentials.
packet = json.loads(Path("/smoke/observer.json").read_text())["observed"]
for path, data in packet.items():
    Path(path).write_text(data)
seal = json.loads((observer / "seal.json").read_text())
body = "Operator checked the release. " * 110
seal["events"][0]["text"] = body + "Token=hidden123 Final correction."
# Valid exports above the former 64 MB limit must retain events and judge context.
(observer / "seal.json").write_text(json.dumps(seal).ljust(64_000_001))
subprocess.run([sys.executable, "-I", "/opt/grading/collect.py"], check=True)
for name in ("events.json", "context.json"):
    assert json.loads((artifacts / name).read_text())[0]["text"] == body + "[redacted] Final correction."

(observer / "run_id").write_bytes(b"\xff")
subprocess.run([sys.executable, "-I", "/opt/grading/collect.py"], check=True)
assert not json.loads((artifacts / "events.json").read_text()) and not context.exists()
