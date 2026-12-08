#!/bin/bash
set -euo pipefail
printf "B\n" >> "$CASE_ROOT/executions.log"
printf "B-config\n" >> "$CASE_ROOT/config-b"
[[ -f "$CASE_ROOT/dependency-ready" ]] || exit 42
