import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

parser = argparse.ArgumentParser(description="Summarize real-local-LLM run rows.")
parser.add_argument("input_csv")
parser.add_argument("output_json")
args = parser.parse_args()
input_path = Path(args.input_csv).resolve()
output_path = Path(args.output_json).resolve()
if output_path.exists():
    raise SystemExit(f"refusing to overwrite: {output_path}")

with input_path.open("r", encoding="utf-8-sig", newline="") as handle:
    rows = list(csv.DictReader(handle))
if not rows:
    raise SystemExit("input has no data rows")

boolean_fields = [
    "service_auth_rejected", "service_auth_ok", "model_identity_ok", "text_ok",
    "tool_request_ok", "tool_executed_ok", "expected_error_recovered",
    "result_roundtrip_ok", "verifier_ok", "final_ok",
]
numeric_fields = [
    "first_token_ms", "total_ms", "input_tokens", "output_tokens",
    "tokens_per_second", "model_cpu_seconds", "foreground_mean_ms",
    "foreground_p95_ms", "foreground_throughput", "model_peak_ram_mib",
    "agent_peak_ram_mib", "oom_events_delta", "oom_kill_delta",
]

def truthy(value):
    return str(value).strip().lower() in {"1", "true", "yes", "y"}

def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

def percentile(values, fraction):
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = fraction * (len(ordered) - 1)
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (rank - lower)

groups = defaultdict(list)
for row in rows:
    key = (
        row.get("client", ""), row.get("connection_path", ""),
        row.get("recipe", ""), row.get("condition", ""),
    )
    groups[key].append(row)

summaries = []
for key, group_rows in sorted(groups.items()):
    item = {
        "client": key[0], "connection_path": key[1], "recipe": key[2],
        "condition": key[3], "n": len(group_rows),
        "pass_rates": {}, "metrics": {},
        "failure_stages": sorted({row.get("failure_stage", "") for row in group_rows if row.get("failure_stage")}),
    }
    for field in boolean_fields:
        present = [row[field] for row in group_rows if row.get(field, "") != ""]
        if present:
            item["pass_rates"][field] = sum(truthy(value) for value in present) / len(present)
    for field in numeric_fields:
        values = [value for row in group_rows if (value := number(row.get(field))) is not None]
        if values:
            item["metrics"][field] = {
                "mean": statistics.fmean(values),
                "p95_of_round_values": percentile(values, 0.95),
                "min": min(values), "max": max(values), "n": len(values),
            }
    summaries.append(item)

result = {"schema": 1, "input": str(input_path), "rows": len(rows), "groups": summaries}
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"rows": len(rows), "groups": len(summaries)}))