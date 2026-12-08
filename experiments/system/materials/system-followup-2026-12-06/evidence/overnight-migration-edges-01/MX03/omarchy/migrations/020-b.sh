#!/bin/bash
printf "B\n" >> "$CASE_ROOT/trace.log"
if [[ ! -f "$CASE_ROOT/config-B" ]]; then printf "B\n" > "$CASE_ROOT/config-B"; fi
