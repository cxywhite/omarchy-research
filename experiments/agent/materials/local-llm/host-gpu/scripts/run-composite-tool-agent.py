import argparse
import hashlib
import json
import urllib.request
from pathlib import Path


def post(url, key, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--fixture", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    config = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    key = Path(config["api_key_file"]).read_text().strip()
    fixture = Path(args.fixture).resolve()
    output = Path(args.output).resolve()
    if output.exists():
        raise SystemExit(f"refusing existing output: {output}")
    output.mkdir(parents=True)
    trace = (output / "normalized-tool-events.jsonl").open("w", encoding="utf-8")
    def emit(item):
        trace.write(json.dumps(item, ensure_ascii=False) + "\n")
        trace.flush()

    url = f'http://{config["host"]}:{config["port"]}/v1/chat/completions'
    tool = {"type": "function", "function": {"name": "process_fixture", "description": "Process the isolated fixture: read input.txt, confirm missing.txt fails, and write the verified agent-output.json.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}}
    messages = [{"role": "system", "content": "Use the provided structured function call."}, {"role": "user", "content": "Call process_fixture now, then summarize the returned verified result."}]
    first = {"model": "qwen2.5-0.5b-instruct-q4-k-m", "messages": messages, "tools": [tool], "tool_choice": {"type": "function", "function": {"name": "process_fixture"}}, "temperature": 0, "max_tokens": 128}
    (output / "request-01.json").write_text(json.dumps(first, ensure_ascii=False, indent=2), encoding="utf-8")
    response1 = post(url, key, first)
    (output / "response-01.json").write_text(json.dumps(response1, ensure_ascii=False, indent=2), encoding="utf-8")
    message = response1["choices"][0]["message"]
    calls = message.get("tool_calls") or []
    if len(calls) != 1:
        emit({"event": "final_message", "content": message.get("content") or "", "premature": True})
        trace.close()
        raise SystemExit(2)
    call = calls[0]
    call_id = call["id"]
    arguments = json.loads(call["function"].get("arguments") or "{}")
    emit({"event": "tool_requested", "call_id": call_id, "tool": "process_fixture", "structured": True, "arguments": arguments})
    emit({"event": "tool_started", "call_id": call_id, "tool": "process_fixture"})

    raw = (fixture / "input.txt").read_bytes()
    content = raw.decode("utf-8")
    values = dict(line.split("=", 1) for line in content.splitlines() if "=" in line)
    digest = hashlib.sha256(raw).hexdigest()
    try:
        (fixture / "missing.txt").read_bytes()
        missing = "unexpectedly_present"
    except FileNotFoundError:
        missing = "failed"
        emit({"event": "tool_failed", "call_id": call_id, "tool": "process_fixture", "error_class": "ENOENT", "phase": "read_missing"})
    result_doc = {"sum": int(values["alpha"]) + int(values["beta"]), "sha256": digest, "nonce": values["nonce"], "missing_read": missing}
    target = fixture / "agent-output.json"
    if target.exists():
        raise SystemExit("refusing existing agent-output.json")
    target.write_text(json.dumps(result_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    emit({"event": "tool_completed", "call_id": call_id, "tool": "process_fixture", "role": "write_output", "phase": "write_verified_output"})
    emit({"event": "tool_result_returned", "call_id": call_id, "tool": "process_fixture"})

    assistant = {"role": "assistant", "content": message.get("content"), "tool_calls": calls}
    messages.extend([assistant, {"role": "tool", "tool_call_id": call_id, "content": json.dumps({"ok": True, "verified_result": result_doc}, ensure_ascii=False)}])
    second = {"model": "qwen2.5-0.5b-instruct-q4-k-m", "messages": messages, "temperature": 0, "max_tokens": 128}
    (output / "request-02.json").write_text(json.dumps(second, ensure_ascii=False, indent=2), encoding="utf-8")
    response2 = post(url, key, second)
    (output / "response-02.json").write_text(json.dumps(response2, ensure_ascii=False, indent=2), encoding="utf-8")
    emit({"event": "model_continued", "turn": 2})
    final_text = response2["choices"][0]["message"].get("content") or ""
    emit({"event": "final_message", "turn": 2, "content": final_text})
    trace.close()
    status = {"schema": 1, "structured_tool_call": True, "tool_result_returned": True, "model_continued": True, "agent_output_exists": target.exists(), "final_response": final_text}
    (output / "client-status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(status, ensure_ascii=False))


if __name__ == "__main__":
    main()
