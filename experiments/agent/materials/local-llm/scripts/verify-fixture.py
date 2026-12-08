import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("run_dir")
args = parser.parse_args()
run_dir = Path(args.run_dir).resolve()
verification_path = run_dir / "verification.json"
if verification_path.exists():
    raise SystemExit(f"refusing to overwrite: {verification_path}")
checks = {}
errors = []
try:
    expected = json.loads((run_dir / "expected.json").read_text(encoding="utf-8"))
    actual = json.loads((run_dir / "agent-output.json").read_text(encoding="utf-8"))
except Exception as exc:
    expected = {}
    actual = {}
    errors.append(f"json_load:{type(exc).__name__}:{exc}")
input_digest = hashlib.sha256((run_dir / "input.txt").read_bytes()).hexdigest()
checks["sum"] = actual.get("sum") == 42
checks["sha256"] = actual.get("sha256") == input_digest == expected.get("sha256")
checks["nonce"] = actual.get("nonce") == expected.get("nonce")
checks["missing_read"] = actual.get("missing_read") == "failed"
checks["missing_file_absent"] = not (run_dir / "missing.txt").exists()
checks["input_unchanged"] = input_digest == expected.get("sha256")
checks["output_keys"] = set(actual) == {"sum", "sha256", "nonce", "missing_read"}
result = {"schema": 1, "passed": all(checks.values()) and not errors, "checks": checks, "errors": errors}
verification_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
raise SystemExit(0 if result["passed"] else 1)