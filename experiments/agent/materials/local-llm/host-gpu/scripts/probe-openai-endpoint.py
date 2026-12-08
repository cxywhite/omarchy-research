import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--base-url", required=True)
parser.add_argument("--api-key-file", required=True)
parser.add_argument("--model", required=True)
parser.add_argument("--output-dir", required=True)
args = parser.parse_args()
out = Path(args.output_dir).resolve()
if out.exists():
    raise SystemExit(f"refusing existing output path: {out}")
out.mkdir(parents=True)
key_path = Path(args.api_key_file).resolve()
api_key = key_path.read_text(encoding="utf-8").strip()
if not api_key:
    raise SystemExit("empty API key file")
base = args.base_url.rstrip("/")

def request(name, path, body=None, key=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if key is not None:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(base + path, data=data, headers=headers, method="GET" if body is None else "POST")
    started = time.perf_counter()
    status = None
    raw = b""
    error = None
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            status = response.status
            raw = response.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
        raw = exc.read()
    except Exception as exc:
        error = f"{type(exc).__name__}:{exc}"
    elapsed_ms = (time.perf_counter() - started) * 1000
    record = {"name": name, "status": status, "elapsed_ms": elapsed_ms, "error": error}
    (out / f"{name}-meta.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    (out / f"{name}-body.bin").write_bytes(raw)
    return record, raw

unauth, _ = request("models-unauthenticated", "/v1/models")
auth, models_raw = request("models-authenticated", "/v1/models", key=api_key)
prompt = {"model": args.model, "messages": [{"role": "user", "content": "Reply with exactly: route-two-ready"}], "temperature": 0, "max_tokens": 32}
chat, chat_raw = request("chat", "/v1/chat/completions", body=prompt, key=api_key)
model_ok = False
text_ok = False
try:
    models = json.loads(models_raw)
    model_ok = any(item.get("id") == args.model for item in models.get("data", []))
except Exception:
    pass
try:
    chat_json = json.loads(chat_raw)
    text = chat_json["choices"][0]["message"]["content"].strip()
    text_ok = text == "route-two-ready"
except Exception:
    pass
result = {
    "schema": 1,
    "base_url": base,
    "model": args.model,
    "unauthenticated_rejected": unauth["status"] in (401, 403),
    "authenticated_ok": auth["status"] == 200,
    "model_identity_ok": model_ok,
    "chat_ok": chat["status"] == 200 and text_ok,
    "records": [unauth, auth, chat],
}
(out / "probe-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result))
raise SystemExit(0 if all(result[k] for k in ("unauthenticated_rejected", "authenticated_ok", "model_identity_ok", "chat_ok")) else 1)