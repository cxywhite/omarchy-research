"""Run one bounded command in the new VM and preserve its raw result."""
import argparse
import datetime
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument("label")
p.add_argument("--command", default="python -")
p.add_argument("--script", type=pathlib.Path)
p.add_argument("--timeout", type=int, default=90)
p.add_argument("--port", type=int, choices=[22404,22405,22407,22408,22409], default=22404)
a = p.parse_args()
target = ROOT / "evidence" / (a.label + ".json")
if not a.label.replace("-", "").isalnum() or target.exists():
    raise ValueError("Require a new simple evidence label")
user = "wt" if a.port == 22407 else "lab"
args = ["ssh.exe", "-F", "none", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "UserKnownHostsFile=" + str(ROOT / "access" / "known-hosts"), "-o", "ConnectTimeout=8", "-i", str(ROOT / "access" / "arch-lab-ed25519"), "-p", str(a.port), user + "@127.0.0.1", a.command]
started = datetime.datetime.now(datetime.timezone.utc).isoformat()
result = subprocess.run(args, input=a.script.read_bytes() if a.script else None, capture_output=True, timeout=a.timeout)
record = {"started_at_utc": started, "command": a.command, "script": a.script.name if a.script else None, "exit_code": result.returncode, "stdout": result.stdout.decode("utf-8", "replace"), "stderr": result.stderr.decode("utf-8", "replace")}
with target.open("x", encoding="utf-8") as output:
    json.dump(record, output, indent=2, ensure_ascii=False)
print(json.dumps({**record,"stdout":record["stdout"][:6000],"stdout_bytes":len(result.stdout)}, ensure_ascii=False, indent=2))
raise SystemExit(result.returncode)
