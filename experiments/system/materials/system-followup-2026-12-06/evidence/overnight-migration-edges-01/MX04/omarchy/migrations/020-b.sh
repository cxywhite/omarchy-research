#!/bin/bash
printf "B\n" >> "$CASE_ROOT/trace.log"
if ( : <&3 ) 2>/dev/null; then printf "open\n" >> "$CASE_ROOT/fd3.log"; exit 92; else printf "closed\n" >> "$CASE_ROOT/fd3.log"; fi
if [[ ! -f "$CASE_ROOT/config-B" ]]; then printf "B\n" > "$CASE_ROOT/config-B"; fi
