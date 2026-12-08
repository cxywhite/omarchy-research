#!/bin/bash
printf "C\n" >> "$CASE_ROOT/trace.log"
if [[ ! -f "$CASE_ROOT/config-C" ]]; then printf "C-config\n" > "$CASE_ROOT/config-C"; fi
