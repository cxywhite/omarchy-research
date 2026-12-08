import argparse
import hashlib
import json
import urllib.request
from pathlib import Path


def post_json(url, key, body):
    req = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--fixture", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--max-turns", type=int, default=10)
    args = ap.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    key = Path(config["api_key_file"]).read_text(encoding="utf-8").strip()
    fixture = Path(args.fixture).resolve()
    output = Path(args.output).resolve()
    if output.exists():
        raise SystemExit(f"refusing existing output directory: {output}")
    output.mkdir(parents=True)
    trace_path = output / "normalized-tool-events.jsonl"
    trace_handle = trace_path.open("w", encoding="utf-8")

    def event(value):
        trace_handle.write(json.dumps(value, ensure_ascii=False) + "\n")
        trace_handle.flush()

    tools = [
        {
            "type": "function",
            "function": {
                "name": "read_fixture_file",
                "description": "Read one file from the isolated fixture. First read input.txt, then call this again for missing.txt and keep working when it fails.",
                "parameters": {
                    "type": "object",
                    "properties": {"name": {"type": "string", "enum": ["input.txt", "missing.txt"]}},
                    "required": ["name"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "write_agent_output",
                "description": "After both reads, write the final verified result. Copy nonce and sha256 from the successful read, add alpha plus beta, and set missing_read to failed.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "sum": {"type": "integer", "const": 42},
                        "sha256": {"type": "string"},
                        "nonce": {"type": "string"},
                        "missing_read": {"type": "string", "const": "failed"},
                    },
                    "required": ["sum", "sha256", "nonce", "missing_read"],
                    "additionalProperties": False,
                },
            },
        },
    ]
    messages = [
        {
            "role": "system",
            "content": "You are an agent in a controlled test. You must use structured function calls, not describe them as text. Complete all steps despite the expected missing-file error.",
        },
        {
            "role": "user",
            "content": "Use tools in this order: (1) read input.txt; (2) read missing.txt and observe the expected failure; (3) call write_agent_output with sum, sha256, nonce, and missing_read; (4) after tool results, give a short final message.",
        },
    ]
    url = f'http://{config["host"]}:{config["port"]}/v1/chat/completions'
    model_continued_pending = False
    final_response = None

    for turn in range(1, args.max_turns + 1):
        body = {
            "model": "qwen2.5-0.5b-instruct-q4-k-m",
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": 0,
            "max_tokens": 256,
        }
        (output / f"request-{turn:02d}.json").write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        status, response = post_json(url, key, body)
        (output / f"response-{turn:02d}.json").write_text(json.dumps(response, ensure_ascii=False, indent=2), encoding="utf-8")
        if status != 200:
            raise RuntimeError(f"HTTP status {status}")
        if model_continued_pending:
            event({"event": "model_continued", "turn": turn})
            model_continued_pending = False
        choice = response["choices"][0]
        message = choice["message"]
        tool_calls = message.get("tool_calls") or []
        assistant_message = {"role": "assistant", "content": message.get("content")}
        if tool_calls:
            assistant_message["tool_calls"] = tool_calls
        messages.append(assistant_message)
        if not tool_calls:
            final_response = message.get("content") or ""
            event({"event": "final_message", "turn": turn, "content": final_response})
            break

        for call in tool_calls:
            call_id = call["id"]
            function = call["function"]
            name = function["name"]
            try:
                arguments = json.loads(function.get("arguments") or "{}")
            except json.JSONDecodeError as exc:
                arguments = {}
                event({"event": "tool_requested", "call_id": call_id, "tool": name, "structured": True, "arguments_text": function.get("arguments")})
                event({"event": "tool_started", "call_id": call_id, "tool": name})
                event({"event": "tool_failed", "call_id": call_id, "tool": name, "error_class": "INVALID_JSON", "error": str(exc)})
                result = {"ok": False, "error": "invalid arguments JSON"}
                event({"event": "tool_result_returned", "call_id": call_id, "tool": name})
                messages.append({"role": "tool", "tool_call_id": call_id, "content": json.dumps(result)})
                model_continued_pending = True
                continue

            event({"event": "tool_requested", "call_id": call_id, "tool": name, "structured": True, "arguments": arguments})
            event({"event": "tool_started", "call_id": call_id, "tool": name})
            if name == "read_fixture_file":
                filename = arguments.get("name")
                if filename not in {"input.txt", "missing.txt"}:
                    result = {"ok": False, "error": "path denied"}
                    event({"event": "tool_failed", "call_id": call_id, "tool": name, "error_class": "PATH_DENIED"})
                else:
                    path = fixture / filename
                    try:
                        raw = path.read_bytes()
                        result = {"ok": True, "name": filename, "content": raw.decode("utf-8"), "sha256": hashlib.sha256(raw).hexdigest()}
                        event({"event": "tool_completed", "call_id": call_id, "tool": name})
                    except FileNotFoundError:
                        result = {"ok": False, "name": filename, "error": "file not found"}
                        event({"event": "tool_failed", "call_id": call_id, "tool": name, "error_class": "ENOENT"})
            elif name == "write_agent_output":
                target = fixture / "agent-output.json"
                if target.exists():
                    result = {"ok": False, "error": "output already exists"}
                    event({"event": "tool_failed", "call_id": call_id, "tool": name, "error_class": "EXISTS"})
                else:
                    target.write_text(json.dumps(arguments, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    result = {"ok": True, "path": "agent-output.json"}
                    event({"event": "tool_completed", "call_id": call_id, "tool": name, "role": "write_output"})
            else:
                result = {"ok": False, "error": "unknown tool"}
                event({"event": "tool_failed", "call_id": call_id, "tool": name, "error_class": "UNKNOWN_TOOL"})
            event({"event": "tool_result_returned", "call_id": call_id, "tool": name})
            messages.append({"role": "tool", "tool_call_id": call_id, "content": json.dumps(result, ensure_ascii=False)})
            model_continued_pending = True
    else:
        final_response = None

    trace_handle.close()
    status_record = {
        "schema": 1,
        "final_response": final_response,
        "agent_output_exists": (fixture / "agent-output.json").exists(),
        "turns_used": turn,
    }
    (output / "client-status.json").write_text(json.dumps(status_record, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(status_record, ensure_ascii=False))


if __name__ == "__main__":
    main()
