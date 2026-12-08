import argparse
import hashlib
import json
import urllib.request
from pathlib import Path


def post(url, key, body):
    req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def read_tool(allowed):
    return {"type": "function", "function": {"name": "read_fixture_file", "description": f"Read the isolated fixture file {allowed} now.", "parameters": {"type": "object", "properties": {"name": {"type": "string", "enum": [allowed]}}, "required": ["name"], "additionalProperties": False}}}


def write_tool():
    return {"type": "function", "function": {"name": "write_agent_output", "description": "Write the verified result using the exact nonce and sha256 returned by the input read. Use sum 42 and missing_read failed.", "parameters": {"type": "object", "properties": {"sum": {"type": "integer", "const": 42}, "sha256": {"type": "string"}, "nonce": {"type": "string"}, "missing_read": {"type": "string", "const": "failed"}}, "required": ["sum", "sha256", "nonce", "missing_read"], "additionalProperties": False}}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--fixture", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    config = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    key = Path(config["api_key_file"]).read_text(encoding="utf-8").strip()
    fixture = Path(args.fixture).resolve()
    output = Path(args.output).resolve()
    if output.exists():
        raise SystemExit(f"refusing existing output directory: {output}")
    output.mkdir(parents=True)
    trace = (output / "normalized-tool-events.jsonl").open("w", encoding="utf-8")

    def emit(item):
        trace.write(json.dumps(item, ensure_ascii=False) + "\n")
        trace.flush()

    url = f'http://{config["host"]}:{config["port"]}/v1/chat/completions'
    messages = [
        {"role": "system", "content": "Use structured function calls. Work step by step and use exact values returned by tools."},
        {"role": "user", "content": "First call read_fixture_file for input.txt."},
    ]
    phases = ["input", "missing", "write", "final"]
    model_continued = False
    final_text = None

    for turn, phase in enumerate(phases, 1):
        if phase == "input":
            tools = [read_tool("input.txt")]
        elif phase == "missing":
            tools = [read_tool("missing.txt")]
        elif phase == "write":
            tools = [write_tool()]
        else:
            tools = []
        body = {"model": "qwen2.5-0.5b-instruct-q4-k-m", "messages": messages, "temperature": 0, "max_tokens": 256, "parallel_tool_calls": False}
        if tools:
            body["tools"] = tools
            body["tool_choice"] = {"type": "function", "function": {"name": tools[0]["function"]["name"]}}
        (output / f"request-{turn:02d}-{phase}.json").write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        response = post(url, key, body)
        (output / f"response-{turn:02d}-{phase}.json").write_text(json.dumps(response, ensure_ascii=False, indent=2), encoding="utf-8")
        if model_continued:
            emit({"event": "model_continued", "turn": turn})
            model_continued = False
        message = response["choices"][0]["message"]
        calls = message.get("tool_calls") or []
        assistant = {"role": "assistant", "content": message.get("content")}
        if calls:
            assistant["tool_calls"] = calls
        messages.append(assistant)

        if phase == "final":
            final_text = message.get("content") or ""
            emit({"event": "final_message", "turn": turn, "content": final_text})
            break
        if len(calls) != 1:
            emit({"event": "final_message", "turn": turn, "content": message.get("content") or "", "premature": True})
            break

        call = calls[0]
        call_id = call["id"]
        name = call["function"]["name"]
        arguments = json.loads(call["function"].get("arguments") or "{}")
        emit({"event": "tool_requested", "call_id": call_id, "tool": name, "structured": True, "arguments": arguments})
        emit({"event": "tool_started", "call_id": call_id, "tool": name})

        if phase in {"input", "missing"} and name == "read_fixture_file":
            filename = arguments.get("name")
            target = fixture / filename
            try:
                raw = target.read_bytes()
                result = {"ok": True, "name": filename, "content": raw.decode("utf-8"), "sha256": hashlib.sha256(raw).hexdigest(), "next_step": "Read missing.txt next."}
                emit({"event": "tool_completed", "call_id": call_id, "tool": name})
            except FileNotFoundError:
                result = {"ok": False, "name": filename, "error": "file not found", "next_step": "Now call write_agent_output using the exact nonce and sha256 from the earlier successful input read."}
                emit({"event": "tool_failed", "call_id": call_id, "tool": name, "error_class": "ENOENT"})
        elif phase == "write" and name == "write_agent_output":
            target = fixture / "agent-output.json"
            if target.exists():
                result = {"ok": False, "error": "output exists"}
                emit({"event": "tool_failed", "call_id": call_id, "tool": name, "error_class": "EXISTS"})
            else:
                target.write_text(json.dumps(arguments, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                result = {"ok": True, "path": "agent-output.json", "next_step": "Give a short final answer."}
                emit({"event": "tool_completed", "call_id": call_id, "tool": name, "role": "write_output"})
        else:
            result = {"ok": False, "error": "unexpected tool for phase"}
            emit({"event": "tool_failed", "call_id": call_id, "tool": name, "error_class": "WRONG_PHASE"})
        emit({"event": "tool_result_returned", "call_id": call_id, "tool": name})
        messages.append({"role": "tool", "tool_call_id": call_id, "content": json.dumps(result, ensure_ascii=False)})
        model_continued = True

    trace.close()
    status = {"schema": 1, "final_response": final_text, "agent_output_exists": (fixture / "agent-output.json").exists(), "turns_used": turn, "parallel_tool_calls": False, "dynamic_tool_scope": True}
    (output / "client-status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(status, ensure_ascii=False))


if __name__ == "__main__":
    main()
