#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "usage: $0 OUTPUT_DIR [SYSTEMD_UNIT ...]" >&2
  exit 2
fi

output_dir=$1
shift
if [[ -e $output_dir ]]; then
  echo "refusing existing output path: $output_dir" >&2
  exit 2
fi
mkdir -p -- "$output_dir"

{
  printf 'captured_at_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'hostname=%s\n' "$(hostname)"
  uname -a
} >"$output_dir/system.txt"

cat /proc/meminfo >"$output_dir/proc-meminfo.txt"
for resource in cpu memory io; do
  if [[ -r /proc/pressure/$resource ]]; then
    cat "/proc/pressure/$resource" >"$output_dir/psi-$resource.txt"
  fi
done
if command -v free >/dev/null 2>&1; then
  free -b >"$output_dir/free-bytes.txt"
fi
if command -v systemctl >/dev/null 2>&1; then
  systemctl --user show --property=ControlGroup --property=CPUWeight --property=Nice --property=IOWeight --property=MemoryCurrent --property=MemoryPeak --property=CPUUsageNSec --property=OOMPolicy --property=OOMScoreAdjust "$@" >"$output_dir/systemd-user-units.txt" 2>&1 || true
  for unit in "$@"; do
    safe=${unit//[^A-Za-z0-9_.@-]/_}
    systemctl --user status --no-pager --full "$unit" >"$output_dir/unit-$safe-status.txt" 2>&1 || true
  done
fi

cgroup_root=/sys/fs/cgroup
for file in memory.events memory.pressure cpu.pressure io.pressure cpu.stat memory.current memory.peak; do
  if [[ -r $cgroup_root/$file ]]; then
    cat "$cgroup_root/$file" >"$output_dir/cgroup-root-${file//./-}.txt"
  fi
done

printf '%s\n' "metrics captured without changing system settings" >"$output_dir/complete.txt"