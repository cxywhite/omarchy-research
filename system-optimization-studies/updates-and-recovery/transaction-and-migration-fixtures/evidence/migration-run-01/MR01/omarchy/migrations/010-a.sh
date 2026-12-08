#!/bin/bash
set -euo pipefail
printf "A\n" >> "$CASE_ROOT/executions.log"
if [[ ! -f "$CASE_ROOT/config-a" ]]; then printf "A-config\n" > "$CASE_ROOT/config-a"; fi
