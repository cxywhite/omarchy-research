#!/bin/bash
set -euo pipefail
with_lock() { printf "%s\n" "$FIXTURE_STATE"; }
cmd_run() {
  if (( $# > 0 )); then
    echo "Unexpected argument: $1" >&2
    return 2
  fi

  # Atomically read and disarm under the lock, then release the lock before
  # launching the terminal so a concurrent `set` can never be mixed or wiped.
  local state_json
  state_json=$(with_lock consume_state_locked)
  if [[ -z $state_json ]]; then
    return 0
  fi

  local agent session continue_last dir prompt app_id
  local account_env_name account_env_value
  agent=$(jq -r '.agent' <<<"$state_json")
  session=$(jq -r '.session // ""' <<<"$state_json")
  continue_last=$(jq -r '.continue_last // false' <<<"$state_json")
  dir=$(jq -r '.dir // ""' <<<"$state_json")
  prompt=$(jq -r '.prompt // ""' <<<"$state_json")
  app_id=$(jq -r '.app_id // "org.omarchy.agent"' <<<"$state_json")
  account_env_name=$(jq -r '.account_env_name // ""' <<<"$state_json")
  account_env_value=$(jq -r '.account_env_value // ""' <<<"$state_json")

  if [[ -n $dir ]]; then
    if [[ ! -d $dir ]]; then
      echo "Saved working directory no longer exists: $dir" >&2
      omarchy-notification-send -u critical "$(omarchy-i18n agents.resumeDirMissing)" "$(omarchy-i18n agents.resumeDirMissingBody "$dir")" >/dev/null 2>&1 || true
      return 1
    fi
    cd -- "$dir"
  elif [[ -d $HOME/Work ]]; then
    cd -- "$HOME/Work"
  else
    cd -- "$HOME"
  fi

  local agent_args=(--agent "$agent" --app-id="$app_id")
  if [[ -n $session ]]; then
    agent_args+=(--session "$session")
  elif [[ $continue_last == "true" ]]; then
    agent_args+=(--continue)
  fi
  if [[ -n $account_env_name ]]; then
    agent_args+=("--account-home=$account_env_value")
  fi
  [[ -n $prompt ]] && agent_args+=(--prompt "$prompt")

  exec omarchy-agent "${agent_args[@]}"
}
cmd_run
