#!/bin/bash
printf "B\n" >> "$CASE_ROOT/trace.log"
[[ -f "$CASE_ROOT/ready" ]] || exit 75
if [[ ! -f "$CASE_ROOT/config-B" ]]; then printf "B\n" > "$CASE_ROOT/config-B"; fi
