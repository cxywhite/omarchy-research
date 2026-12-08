#!/usr/bin/env bash
record() { printf '%s\n' "$*" >> "$CASE_ROOT/evidence/boundary-calls.log"; }
id() { [[ "${1:-}" == "-u" ]] && { printf '1000\n'; return 0; }; return 1; }
systemctl() {
  record "systemctl $*"
  case "$*" in
    "show -p MemoryLow --value user.slice") cat "$CASE_ROOT/runtime/user.slice.low" ;;
    "show -p MemoryLow --value user-1000.slice") cat "$CASE_ROOT/runtime/user-1000.slice.low" ;;
    "show -p MemoryLow --value user@1000.service") cat "$CASE_ROOT/runtime/user@1000.service.low" ;;
    "--user show-environment") return 0 ;;
    "--user show -p MemoryLow --value session.slice") cat "$CASE_ROOT/runtime/session.slice.low" ;;
    "is-active --quiet systemd-oomd.service") return 0 ;;
    "daemon-reload")
      for pair in "user.slice:user.slice.d/10-omarchy-memory.conf" "user-1000.slice:user-.slice.d/10-omarchy-memory.conf" "user@1000.service:user@.service.d/20-omarchy-memory.conf"; do
        unit=${pair%%:*}; rel=${pair#*:};
        value=$(sed -n 's/^MemoryLow=//p' "$CASE_ROOT/etc/systemd/system/$rel" | tail -n 1)
        [[ "$value" == "768M" ]] || return 31
        printf '805306368\n' > "$CASE_ROOT/runtime/$unit.low"
      done
      return 0 ;;
    "--user daemon-reload")
      value=$(sed -n 's/^MemoryLow=//p' "$CASE_ROOT/etc/systemd/user/session.slice.d/10-omarchy.conf" | tail -n 1)
      [[ "$value" == "768M" ]] || return 32
      printf '805306368\n' > "$CASE_ROOT/runtime/session.slice.low"
      return 0 ;;
    "try-restart systemd-oomd.service")
      grep -Fqx 'DefaultMemoryPressureLimit=60%' "$CASE_ROOT/etc/systemd/oomd.conf.d/10-omarchy.conf" || return 33
      grep -Fqx 'DefaultMemoryPressureDurationSec=10s' "$CASE_ROOT/etc/systemd/oomd.conf.d/10-omarchy.conf" || return 34
      printf '60.00%%\n10s\n' > "$CASE_ROOT/runtime/oomd-effective.txt"
      return 0 ;;
  esac
  return 35
}
sudo() { [[ "${1:-}" == "systemctl" ]] || return 36; shift; systemctl "$@"; }
oomctl() { cat "$CASE_ROOT/runtime/oomd-effective.txt" | awk 'NR==1 {print "Default Memory Pressure Limit: " $0} NR==2 {print "Default Memory Pressure Duration: " $0}'; }
omarchy-i18n() { printf '%s\n' "$*"; }
omarchy-notification-dismiss() { record "notification-dismiss $*"; return 0; }
export -f id systemctl sudo oomctl omarchy-i18n omarchy-notification-dismiss record
