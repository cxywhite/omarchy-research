#!/bin/bash
set -euo pipefail
printf "B\n" >> "$CASE_ROOT/executions.log"
if [[ ! -f "$CASE_ROOT/config-b" ]]; then printf "B-config\n" > "$CASE_ROOT/config-b"; fi
[[ -f "$CASE_ROOT/dependency-ready" ]] || exit 42
