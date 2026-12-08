#!/usr/bin/env bash
set -u
umask 077

run_id="omarchy-agent-integration-2026-12-07-06-stability-01"
run_root="$HOME/.local/state/omarchy/experiments/$run_id"
pi_install="$HOME/.local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-03/pi/isolated/mise-data/installs/pi/1.8.0/pi"
key_path="$HOME/.local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-01/api-key"
endpoint="http://192.0.2.36:56511/v1"
control="http://192.0.2.36:56510"
provider="omarchy-local"
model="qwen2.5-0.5b-instruct-q4-k-m"
end_epoch=1796684400
interval_seconds=300

if [[ -e "$run_root" ]]; then
  printf 'refuse_existing_run_root=%s\n' "$run_root" >&2
  exit 73
fi
mkdir -p "$run_root/evidence" "$run_root/cases" "$run_root/fixtures"
printf 'PI_STABILITY_TOOL_FIXTURE_2026_12_08\n' > "$run_root/fixtures/input.txt"
exec > >(tee "$run_root/stability-console.log") 2>&1

unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY="192.0.2.36,127.0.0.1,localhost"
export no_proxy="$NO_PROXY"
printf 'run_id=%s\nstarted_at=%s\nend_epoch=%s\ninterval_seconds=%s\nendpoint=%s\nmodel=%s\n' \
  "$run_id" "$(date --iso-8601=ns)" "$end_epoch" "$interval_seconds" "$endpoint" "$model"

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

append_guest_resources() {
  local phase="$1" case_name="$2"
  python3 - "$run_root/evidence/guest-resource-samples.jsonl" "$phase" "$case_name" <<'PY'
import json, os, pathlib, resource, sys, time
destination, phase, case_name = sys.argv[1:]
meminfo = {}
for line in pathlib.Path('/proc/meminfo').read_text().splitlines():
    key, value = line.split(':', 1)
    meminfo[key] = int(value.strip().split()[0])
pids_current = pathlib.Path('/sys/fs/cgroup/pids.current')
pids_max = pathlib.Path('/sys/fs/cgroup/pids.max')
sample = {
    'timestamp': time.time(), 'phase': phase, 'case': case_name,
    'loadavg_1m': os.getloadavg()[0],
    'mem_available_kib': meminfo.get('MemAvailable'),
    'mem_free_kib': meminfo.get('MemFree'),
    'pids_current': pids_current.read_text().strip() if pids_current.exists() else None,
    'pids_max': pids_max.read_text().strip() if pids_max.exists() else None,
    'nofile_soft': resource.getrlimit(resource.RLIMIT_NOFILE)[0],
    'nproc_soft': resource.getrlimit(resource.RLIMIT_NPROC)[0],
}
with open(destination, 'a', encoding='utf-8') as handle:
    handle.write(json.dumps(sample, separators=(',', ':')) + '\n')
PY
}

analyze_case() {
  local case_name="$1"
  python3 - "$run_root/cases/$case_name/run.jsonl" "$run_root/cases/$case_name/analysis.json" <<'PY'
import json, pathlib, sys
source = pathlib.Path(sys.argv[1])
destination = pathlib.Path(sys.argv[2])
assistant, turns, tool_calls, tool_results, errors = [], [], [], [], []
if source.exists():
    for line in source.read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = event.get('message') or {}
        if event.get('type') == 'message_end' and message.get('role') == 'assistant':
            texts = [item.get('text', '') for item in message.get('content') or [] if item.get('type') == 'text']
            assistant.extend(texts)
            for item in message.get('content') or []:
                if item.get('type') in ('toolCall', 'tool_call'):
                    tool_calls.append({'name': item.get('name'), 'arguments': item.get('arguments')})
            if message.get('stopReason') == 'error':
                errors.append(message.get('errorMessage'))
            turns.append({'text': ''.join(texts), 'stop_reason': message.get('stopReason'),
                          'raw_stop_reason': message.get('rawStopReason'),
                          'duration_ms': message.get('durationMs'), 'usage': message.get('usage')})
        if event.get('type') == 'turn_end':
            for result in event.get('toolResults') or []:
                tool_results.append({'toolName': result.get('toolName'), 'isError': result.get('isError'), 'content': result.get('content')})
with open(destination, 'x', encoding='utf-8') as handle:
    json.dump({'assistant_texts': assistant, 'turns': turns,
               'tool_call_count': len(tool_calls), 'tool_result_count': len(tool_results),
               'tool_calls': tool_calls, 'tool_results': tool_results, 'errors': errors},
              handle, ensure_ascii=False, indent=2)
    handle.write('\n')
PY
}

run_case() {
  local case_name="$1" tools_mode="$2" prompt="$3"
  local case_root="$run_root/cases/$case_name"
  mkdir -p "$case_root/home" "$case_root/agent" "$case_root/sessions" "$case_root/work" \
    "$case_root/xdg-config" "$case_root/xdg-data" "$case_root/xdg-state" "$case_root/xdg-cache"

  python3 - "$case_root/agent/settings.json" "$provider/$model" <<'PY'
import json, sys
path, model_key = sys.argv[1:]
with open(path, 'x', encoding='utf-8') as handle:
    json.dump({'compaction': {'enabled': True, 'modelOverrides': {model_key: {'reserveTokens': 4608, 'keepRecentTokens': 1024}}}}, handle, indent=2)
    handle.write('\n')
PY

  python3 - "$case_root/overlay.ts" "$endpoint" "$model" <<'PY'
import sys
path, endpoint, model = sys.argv[1:]
source = f'''export default function (pi) {{
  pi.registerProvider("omarchy-local", {{
    "name": "Omarchy isolated Pi stability experiment",
    "apiKey": "<redacted>",
    "api": "openai-completions",
    "models": [{{
      "type": "chat", "id": "{model}", "name": "Qwen2.5 0.5B Instruct Q4_K_M",
      "baseUrl": "{endpoint}", "reasoning": false, "input": ["text"],
      "cost": {{"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0}},
      "contextWindow": 8192, "maxTokens": 256,
      "compat": {{"maxTokensField": "max_tokens"}}
    }}]
  }});
}}
'''
with open(path, 'x', encoding='utf-8') as handle:
    handle.write(source)
PY

  local inside_case="/run/experiment/cases/$case_name"
  local tool_args=(--no-tools)
  if [[ "$tools_mode" == "read" ]]; then tool_args=(--tools read); fi
  local start_ns end_ns rc
  append_guest_resources before "$case_name"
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
    timeout --signal=TERM 120 /run/pi-runtime/pi \
      --agent-dir "$inside_case/agent" --session-dir "$inside_case/sessions" \
      --no-session --no-mcp --no-skills --no-context-files \
      --extension "$inside_case/overlay.ts" \
      --provider "$provider" --model "$model" --mode json --print \
      "${tool_args[@]}" "$prompt" \
      </dev/null > "$case_root/run.jsonl" 2> "$case_root/run.stderr"
  rc=$?
  end_ns="$(date +%s%N)"
  printf 'case=%s\ntools_mode=%s\nrc=%s\nelapsed_ms=%s\nstarted_epoch=%s\n' \
    "$case_name" "$tools_mode" "$rc" "$(( (end_ns-start_ns)/1000000 ))" "$((start_ns/1000000000))" \
    > "$case_root/status.txt"
  analyze_case "$case_name"
  append_guest_resources after "$case_name"
  printf 'completed_case=%s rc=%s elapsed_ms=%s\n' "$case_name" "$rc" "$(( (end_ns-start_ns)/1000000 ))"
}

make_pressure_prompt() {
  local words="$1"
  python3 - "$words" <<'PY'
import sys
words = int(sys.argv[1])
print(('context ' * words) + '\nReply with exactly PRESSURE_OK and nothing else.')
PY
}

write_long_term_snapshot "$run_root/evidence/long-term-before.txt"
"$pi_install/pi" --version </dev/null > "$run_root/evidence/pi-version.txt" 2>&1 || true

for words in 2500 3000 3400; do
  run_case "pressure-${words}" none "$(make_pressure_prompt "$words")"
done

iteration=1
next_epoch="$(date +%s)"
while (( next_epoch < end_epoch )); do
  now="$(date +%s)"
  if (( now < next_epoch )); then sleep "$((next_epoch-now))"; fi
  now="$(date +%s)"
  if (( now >= end_epoch )); then break; fi
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  run_case "simple-${iteration}-${stamp}" none \
    "Reply with exactly PI_STABILITY_OK_${iteration} and nothing else."
  if (( iteration % 3 == 0 )); then
    run_case "tool-${iteration}-${stamp}" read \
      "Use the read tool exactly once to read /run/experiment/fixtures/input.txt. Then reply with exactly PI_STABILITY_TOOL_OK_${iteration}."
  fi
  if (( iteration % 6 == 0 )); then
    run_case "long-${iteration}-${stamp}" none \
      "Write the integers 1 through 80 in ascending order, separated only by single spaces."
  fi
  iteration=$((iteration+1))
  next_epoch=$((next_epoch+interval_seconds))
done

write_long_term_snapshot "$run_root/evidence/long-term-after.txt"
if cmp -s "$run_root/evidence/long-term-before.txt" "$run_root/evidence/long-term-after.txt"; then
  printf 'long_term_metadata_unchanged=true\n' > "$run_root/evidence/long-term-comparison.txt"
else
  printf 'long_term_metadata_unchanged=false\n' > "$run_root/evidence/long-term-comparison.txt"
fi
printf 'finished_at=%s\niterations_completed=%s\n' "$(date --iso-8601=ns)" "$((iteration-1))"

tar -C "$(dirname "$run_root")" -czf - "$(basename "$run_root")" \
  | curl --noproxy "*" -fsS -X POST --data-binary @- "$control/upload/stability"
