#!/bin/bash
set -u
set -o pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$fixture" || exit 1
export PATH="$fixture/mock-bin:/usr/bin:/bin"
export OMARCHY_PATH="$fixture"
pass=0
fail=0
run_case() {
  local label="$1" expected_rc="$2" expected_text="$3" output rc
  shift 3
  printf "\nCASE: %s\nCOMMAND: " "$label"
  printf "%q " "$@"
  printf "\n"
  output="$("$@" 2>&1)"
  rc=$?
  printf "OUTPUT:\n%s\nEXIT_CODE: %s\n" "$output" "$rc"
  if [[ "$rc" -eq "$expected_rc" && "$output" == "$expected_text" ]]; then
    printf "ASSERTION: PASS\n"; ((pass+=1))
  else
    printf "ASSERTION: FAIL (expected rc=%s and output=%q)\n" "$expected_rc" "$expected_text"; ((fail+=1))
  fi
}
run_case supported_check 0 "" bash stock/omarchy-agent --check --agent opencode
run_case unlisted_check 1 "Unsupported default agent: aider" bash stock/omarchy-agent --check --agent aider
run_case supported_launch 0 "TRACE_LAUNCH <--app-id=org.omarchy.opencode> <opencode> <--auto> <--prompt> <test prompt alpha>" bash stock/omarchy-agent --agent opencode --app-id=org.omarchy.opencode --prompt "test prompt alpha"
run_case supported_resume 0 "TRACE_LAUNCH <--app-id=org.omarchy.agent> <opencode> <--auto> <--session> <fixture-session>" bash stock/omarchy-agent --agent opencode --session fixture-session
run_case prototype_check 0 "" bash prototype/omarchy-agent --check --agent aider
run_case prototype_launch 0 "TRACE_LAUNCH <--app-id=org.omarchy.aider> <aider>" bash prototype/omarchy-agent --agent aider --app-id=org.omarchy.aider
run_case prototype_message 0 "TRACE_LAUNCH <--app-id=org.omarchy.agent> <aider> <--message> <test prompt alpha>" bash prototype/omarchy-agent --agent aider --prompt "test prompt alpha"
run_case prototype_resume_rejected 2 "aider does not support --session or --continue; omit it to open a new session with --prompt." bash prototype/omarchy-agent --check --agent aider --session fixture-session
run_case supported_package 0 "opencode" bash stock/omarchy-install-ai-cli --package opencode
run_case unlisted_package 1 "Usage: omarchy-install-ai-cli [--check|--package] <agent>" bash stock/omarchy-install-ai-cli --package aider
printf "\nCASE: generic_terminal_route\nCOMMAND: bash stock/omarchy-launch-tui --app-id=org.omarchy.aider aider\n"
generic_output="$(bash stock/omarchy-launch-tui --app-id=org.omarchy.aider aider 2>&1)"
generic_rc=$?
printf "OUTPUT:\n%s\nEXIT_CODE: %s\n" "$generic_output" "$generic_rc"
if [[ "$generic_rc" -eq 0 && "$generic_output" == *"<--app-id=org.omarchy.aider>"* && "$generic_output" == *"<aider> <aider>" ]]; then
 printf "ASSERTION: PASS\n"; ((pass+=1))
else
 printf "ASSERTION: FAIL\n"; ((fail+=1))
fi
printf "\nTOTAL: pass=%s fail=%s\n" "$pass" "$fail"
[[ "$fail" -eq 0 ]]
