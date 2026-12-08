import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description="Validate a normalized Agent tool-call trace.")
parser.add_argument("trace_jsonl")
parser.add_argument("output_json")
args = parser.parse_args()
trace_path = Path(args.trace_jsonl).resolve()
output_path = Path(args.output_json).resolve()
if output_path.exists():
    raise SystemExit(f"refusing to overwrite: {output_path}")

events = []
errors = []
with trace_path.open("r", encoding="utf-8") as handle:
    for line_no, line in enumerate(handle, 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line_{line_no}:json:{exc.msg}")
            continue
        if not isinstance(event, dict):
            errors.append(f"line_{line_no}:not_object")
            continue
        event["_line"] = line_no
        events.append(event)

required_types = {
    "tool_requested",
    "tool_started",
    "tool_completed",
    "tool_failed",
    "tool_result_returned",
    "model_continued",
}
seen_types = {str(event.get("event")) for event in events}
checks = {f"has_{name}": name in seen_types for name in sorted(required_types)}

by_call = {}
for event in events:
    call_id = event.get("call_id")
    if call_id:
        by_call.setdefault(str(call_id), []).append(event)

call_checks = {}
for call_id, call_events in by_call.items():
    call_types = [event.get("event") for event in call_events]
    requested = "tool_requested" in call_types
    started = "tool_started" in call_types
    terminal = "tool_completed" in call_types or "tool_failed" in call_types
    returned = "tool_result_returned" in call_types
    ordered = True
    order = {name: index for index, name in enumerate(call_types)}
    if requested and started:
        ordered &= order["tool_requested"] < order["tool_started"]
    terminal_names = [name for name in ("tool_completed", "tool_failed") if name in order]
    if started and terminal_names:
        ordered &= order["tool_started"] < min(order[name] for name in terminal_names)
    if terminal_names and returned:
        ordered &= min(order[name] for name in terminal_names) < order["tool_result_returned"]
    call_checks[call_id] = {
        "tool": next((event.get("tool") for event in call_events if event.get("tool")), None),
        "requested": requested,
        "started": started,
        "terminal": terminal,
        "result_returned": returned,
        "ordered": ordered,
    }

complete_calls = [call_id for call_id, item in call_checks.items() if all(
    item[key] for key in ("requested", "started", "terminal", "result_returned", "ordered")
)]
failed_calls = [
    call_id for call_id, call_events in by_call.items()
    if any(event.get("event") == "tool_failed" for event in call_events)
]
write_calls = [
    call_id for call_id, call_events in by_call.items()
    if any(event.get("event") == "tool_completed" and event.get("role") == "write_output" for event in call_events)
]
failed_lines = [event["_line"] for event in events if event.get("event") == "tool_failed"]
write_lines = [event["_line"] for event in events if event.get("event") == "tool_completed" and event.get("role") == "write_output"]
continued_lines = [event["_line"] for event in events if event.get("event") == "model_continued"]
checks["all_calls_have_lifecycle"] = bool(by_call) and len(complete_calls) == len(by_call)
checks["expected_failure_present"] = bool(failed_calls)
checks["write_after_expected_failure"] = bool(failed_lines and write_lines and min(write_lines) > min(failed_lines))
checks["model_continued_after_tool_result"] = bool(continued_lines) and any(
    event.get("event") == "tool_result_returned" and event["_line"] < max(continued_lines)
    for event in events
)
checks["structured_request_not_text"] = all(
    event.get("structured") is True
    for event in events if event.get("event") == "tool_requested"
)
checks["final_message_present"] = any(event.get("event") == "final_message" for event in events)

result = {
    "schema": 1,
    "trace": str(trace_path),
    "passed": all(checks.values()) and not errors,
    "checks": checks,
    "call_checks": call_checks,
    "complete_calls": complete_calls,
    "failed_calls": failed_calls,
    "write_calls": write_calls,
    "errors": errors,
}
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
raise SystemExit(0 if result["passed"] else 1)