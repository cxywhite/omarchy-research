#!/bin/bash
printf "A\n" >> "$CASE_ROOT/trace.log"
if [[ ! -f "$CASE_ROOT/config-A" ]]; then printf "A\n" > "$CASE_ROOT/config-A"; fi
