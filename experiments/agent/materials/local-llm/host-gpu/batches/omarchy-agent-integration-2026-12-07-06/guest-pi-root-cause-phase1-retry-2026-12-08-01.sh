#!/usr/bin/env bash
set -u
umask 077

run_id="omarchy-agent-integration-2026-12-07-06-retry-01"
run_root="$HOME/.local/state/omarchy/experiments/$run_id"
pi_install="$HOME/.local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-03/pi/isolated/mise-data/installs/pi/1.8.0/pi"
pi_bin="$pi_install/pi"
key_path="$HOME/.local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-01/api-key"
endpoint="http://192.0.2.36:56506/v1"
control="http://192.0.2.36:56508"
provider="omarchy-local"
model="qwen2.5-0.5b-instruct-q4-k-m"

if [[ -e "$run_root" ]]; then
  printf 'refuse_existing_run_root=%s\n' "$run_root" >&2
  exit 73
fi
mkdir -p "$run_root/evidence" "$run_root/cases" "$run_root/fixtures"
printf 'PI_TOOL_FIXTURE_2026_12_07\n' > "$run_root/fixtures/input.txt"
exec > >(tee "$run_root/phase1-console.log") 2>&1

printf 'run_id=%s\nstarted_at=%s\nendpoint=%s\nmodel=%s\n' \
  "$run_id" "$(date --iso-8601=ns)" "$endpoint" "$model"

unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY="192.0.2.36,127.0.0.1,localhost"
export no_proxy="$NO_PROXY"

tree_metadata_hash() {
  local target="$1"
  if [[ ! -e "$target" ]]; then printf 'ABSENT'; return; fi
  find "$target" -xdev -printf '%P|%y|%s|%T@|%m\n' 2>/dev/null | LC_ALL=C sort | sha256sum | awk '{print $1}'
}

write_long_term_snapshot() {
  local target="$1"
  {
    printf 'pi_tree=%s\n' "$(tree_metadata_hash "$HOME/.pi")"
    printf 'opencode_tree=%s\n' "$(tree_metadata_hash "$HOME/.config/opencode")"
    printf 'mise_tree=%s\n' "$(tree_metadata_hash "$HOME/.config/mise")"
    stat -c 'pi_agent_dir=mode:%a,size:%s,mtime:%Y' "$HOME/.pi/agent" 2>/dev/null || printf 'pi_agent_dir=absent\n'
  } > "$target"
}

write_resources() {
  local target="$1"
  {
    date --iso-8601=ns
    free -b
    printf 'tasks_current='; cat /sys/fs/cgroup/pids.current 2>/dev/null || true
    printf 'tasks_max='; cat /sys/fs/cgroup/pids.max 2>/dev/null || true
    printf 'nofile='; ulimit -n
    printf 'nproc='; ulimit -u
    ps -u "$(id -u)" -o pid=,ppid=,nlwp=,rss=,vsz=,stat=,comm= | awk '$7 ~ /^(opencode|bun|mise|pi|node|bash)$/ {print}'
  } > "$target"
}

write_long_term_snapshot "$run_root/evidence/long-term-before.txt"
write_resources "$run_root/evidence/resources-before.txt"

{
  printf 'bwrap='; command -v bwrap || true
  printf 'python3='; command -v python3 || true
  printf 'curl='; command -v curl || true
  printf 'timeout='; command -v timeout || true
  printf 'pi_binary='; [[ -x "$pi_bin" ]] && echo yes || echo no
  printf 'key_readable='; [[ -r "$key_path" ]] && echo yes || echo no
  printf 'unprivileged_userns_clone='; cat /proc/sys/kernel/unprivileged_userns_clone 2>/dev/null || echo unavailable
} > "$run_root/evidence/capabilities.txt"

if ! command -v bwrap >/dev/null 2>&1; then
  printf 'phase1_result=bwrap_unavailable\n' | tee "$run_root/evidence/phase1-result.txt"
elif [[ ! -x "$pi_bin" || ! -r "$key_path" ]]; then
  printf 'phase1_result=required_input_unavailable\n' | tee "$run_root/evidence/phase1-result.txt"
else
  analyze_case() {
    local case_name="$1"
    python3 - "$run_root/cases/$case_name/run.jsonl" "$run_root/cases/$case_name/analysis.json" <<'PY'
import json, pathlib, sys

source = pathlib.Path(sys.argv[1])
destination = pathlib.Path(sys.argv[2])
assistant = []
turns = []
tool_calls = 0
tool_results = 0
if source.exists():
    for line in source.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = event.get("message") or {}
        if event.get("type") == "message_end" and message.get("role") == "assistant":
            texts = [item.get("text", "") for item in message.get("content") or [] if item.get("type") == "text"]
            assistant.extend(texts)
            tool_calls += sum(1 for item in message.get("content") or [] if item.get("type") in ("toolCall", "tool_call"))
            turns.append({
                "text": "".join(texts),
                "stop_reason": message.get("stopReason"),
                "raw_stop_reason": message.get("rawStopReason"),
                "duration_ms": message.get("durationMs"),
                "usage": message.get("usage"),
            })
        if event.get("type") == "turn_end":
            tool_results += len(event.get("toolResults") or [])
destination.write_text(json.dumps({
    "assistant_texts": assistant, "turns": turns,
    "tool_call_count": tool_calls, "tool_result_count": tool_results,
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
  }

  run_case() {
    local case_name="$1" reserve_mode="$2" field_mode="$3" max_tokens="$4" prompt="$5" tools_mode="$6"
    local case_root="$run_root/cases/$case_name"
    mkdir -p "$case_root/home" "$case_root/agent" "$case_root/sessions" "$case_root/work" \
      "$case_root/xdg-config" "$case_root/xdg-data" "$case_root/xdg-state" "$case_root/xdg-cache"

    if [[ "$reserve_mode" == "low" ]]; then
      python3 - "$case_root/agent/settings.json" "$provider/$model" <<'PY'
import json, sys
path, model_key = sys.argv[1:]
with open(path, "x", encoding="utf-8") as handle:
    json.dump({"compaction": {"enabled": True, "modelOverrides": {model_key: {"reserveTokens": 512, "keepRecentTokens": 1024}}}}, handle, indent=2)
    handle.write("\n")
PY
    fi

    python3 - "$case_root/overlay.ts" "$endpoint" "$model" "$field_mode" "$max_tokens" <<'PY'
import sys
path, endpoint, model, field_mode, max_tokens = sys.argv[1:]
compat = ', "compat": {"maxTokensField": "max_tokens"}' if field_mode == "max_tokens" else ''
source = f'''export default function (pi) {{
  pi.registerProvider("omarchy-local", {{
    "name": "Omarchy isolated Pi root-cause experiment",
    "apiKey": "<redacted>",
    "api": "openai-completions",
    "models": [{{
      "type": "chat", "id": "{model}", "name": "Qwen2.5 0.5B Instruct Q4_K_M",
      "baseUrl": "{endpoint}", "reasoning": false, "input": ["text"],
      "cost": {{"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0}},
      "contextWindow": 4096, "maxTokens": {int(max_tokens)}{compat}
    }}]
  }});
}}
'''
with open(path, "x", encoding="utf-8") as handle:
    handle.write(source)
PY

    local inside_case="/run/experiment/cases/$case_name"
    local tool_args=(--no-tools)
    if [[ "$tools_mode" == "read" ]]; then tool_args=(--tools read); fi
    local start_ns end_ns rc
    start_ns="$(date +%s%N)"
    bwrap \
      --ro-bind / / --dev-bind /dev /dev --proc /proc --tmpfs /tmp --tmpfs /run \
      --bind "$case_root/home" /home/test-user \
      --bind "$run_root" /run/experiment \
      --ro-bind "$pi_install" /run/pi-runtime \
      --ro-bind "$key_path" /run/omarchy-key \
      --chdir "$inside_case/work" \
      --setenv HOME /home/test-user \
      --setenv XDG_CONFIG_HOME "$inside_case/xdg-config" \
      --setenv XDG_DATA_HOME "$inside_case/xdg-data" \
      --setenv XDG_STATE_HOME "$inside_case/xdg-state" \
      --setenv XDG_CACHE_HOME "$inside_case/xdg-cache" \
      --setenv PI_CODING_AGENT_DIR "$inside_case/agent" \
      --setenv PI_CODING_AGENT_SESSION_DIR "$inside_case/sessions" \
      --setenv NO_PROXY "$NO_PROXY" --setenv no_proxy "$no_proxy" \
      timeout --signal=TERM 90 /run/pi-runtime/pi \
        --agent-dir "$inside_case/agent" --session-dir "$inside_case/sessions" \
        --no-session --no-mcp --no-skills --no-context-files \
        --extension "$inside_case/overlay.ts" \
        --provider "$provider" --model "$model" --mode json --print \
        "${tool_args[@]}" "$prompt" \
        </dev/null > "$case_root/run.jsonl" 2> "$case_root/run.stderr"
    rc=$?
    end_ns="$(date +%s%N)"
    printf 'case=%s\nreserve_mode=%s\nfield_mode=%s\nmax_tokens=%s\nrc=%s\nelapsed_ms=%s\n' \
      "$case_name" "$reserve_mode" "$field_mode" "$max_tokens" "$rc" "$(( (end_ns-start_ns)/1000000 ))" \
      > "$case_root/status.txt"
    analyze_case "$case_name"
    printf 'completed_case=%s rc=%s elapsed_ms=%s\n' "$case_name" "$rc" "$(( (end_ns-start_ns)/1000000 ))"
  }

  prompt='Reply with exactly this text and nothing else: PI_MATRIX_OK'
  run_case baseline-default-default default auto 64 "$prompt" none
  run_case reserve-low-field-default low auto 64 "$prompt" none
  run_case reserve-default-field-max-tokens default max_tokens 64 "$prompt" none
  run_case reserve-low-field-max-tokens low max_tokens 64 "$prompt" none
  printf 'phase1_result=matrix_completed\n' | tee "$run_root/evidence/phase1-result.txt"
fi

write_long_term_snapshot "$run_root/evidence/long-term-after.txt"
write_resources "$run_root/evidence/resources-after.txt"
if cmp -s "$run_root/evidence/long-term-before.txt" "$run_root/evidence/long-term-after.txt"; then
  printf 'long_term_metadata_unchanged=true\n' > "$run_root/evidence/long-term-comparison.txt"
else
  printf 'long_term_metadata_unchanged=false\n' > "$run_root/evidence/long-term-comparison.txt"
fi
printf 'finished_at=%s\n' "$(date --iso-8601=ns)"

tar -C "$(dirname "$run_root")" -czf - "$(basename "$run_root")" \
  | curl --noproxy "*" -fsS -X POST --data-binary @- "$control/upload/phase1-retry"
