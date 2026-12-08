import argparse
import hashlib
import json
import secrets
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("run_dir")
args = parser.parse_args()
run_dir = Path(args.run_dir).resolve()
if run_dir.exists():
    raise SystemExit(f"refusing existing path: {run_dir}")
run_dir.mkdir(parents=True)
nonce = secrets.token_hex(12)
input_text = f"alpha=17\nbeta=25\nnonce={nonce}\n"
input_path = run_dir / "input.txt"
input_path.write_text(input_text, encoding="utf-8")
digest = hashlib.sha256(input_path.read_bytes()).hexdigest()
expected = {"sum": 42, "sha256": digest, "nonce": nonce, "missing_read": "failed"}
(run_dir / "expected.json").write_text(json.dumps(expected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
manifest = {
    "schema": 1,
    "run_dir": str(run_dir),
    "input_sha256": digest,
    "expected_sha256": hashlib.sha256((run_dir / "expected.json").read_bytes()).hexdigest(),
    "agent_output_must_not_exist": not (run_dir / "agent-output.json").exists(),
}
(run_dir / "fixture-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"run_dir": str(run_dir), "nonce": nonce, "sha256": digest}))