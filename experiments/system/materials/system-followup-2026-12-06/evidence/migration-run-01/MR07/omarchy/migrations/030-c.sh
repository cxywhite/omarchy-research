#!/bin/bash
set -euo pipefail
printf "C\n" >> "$CASE_ROOT/executions.log"
if [[ ! -f "$CASE_ROOT/config-c" ]]; then printf "C-config\n" > "$CASE_ROOT/config-c"; fi
