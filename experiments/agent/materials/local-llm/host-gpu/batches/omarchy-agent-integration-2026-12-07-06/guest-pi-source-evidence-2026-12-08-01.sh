#!/usr/bin/env bash
set -u
umask 077

run_id="omarchy-agent-integration-2026-12-07-06-source-evidence-01"
run_root="$HOME/.local/state/omarchy/experiments/$run_id"
pi_install="$HOME/.local/state/omarchy/experiments/omarchy-agent-integration-2026-12-07-03/pi/isolated/mise-data/installs/pi/1.8.0/pi"
pi_bin="$pi_install/pi"
control="http://192.0.2.36:56512"

if [[ -e "$run_root" ]]; then
  printf 'refuse_existing_run_root=%s\n' "$run_root" >&2
  exit 73
fi
mkdir -p "$run_root/isolated-home" "$run_root/xdg-config" "$run_root/xdg-data" "$run_root/xdg-state" "$run_root/xdg-cache"
exec > >(tee "$run_root/source-evidence-console.log") 2>&1
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY="192.0.2.36,127.0.0.1,localhost"
export no_proxy="$NO_PROXY"

printf 'started_at=%s\n' "$(date --iso-8601=ns)"
sha256sum "$pi_bin" > "$run_root/pi-binary-sha256.txt"
stat -c 'path=%n\nsize=%s\nmtime=%y\nmode=%a' "$pi_bin" > "$run_root/pi-binary-stat.txt"

LC_ALL=C strings "$pi_bin" | grep -n -m 1 -B 8 -A 45 'function clampMaxTokensToContext' > "$run_root/clamp-max-tokens-source-snippet.txt"
clamp_rc=$?
LC_ALL=C strings "$pi_bin" | grep -n -m 1 -B 8 -A 30 'CONTEXT_SAFETY_TOKENS' > "$run_root/context-safety-constants-source-snippet.txt"
constants_rc=$?

bwrap \
  --ro-bind / / --dev-bind /dev /dev --proc /proc --tmpfs /tmp --tmpfs /run \
  --bind "$run_root/isolated-home" /home/test-user \
  --ro-bind "$pi_install" /run/pi-runtime \
  --setenv HOME /home/test-user \
  --setenv XDG_CONFIG_HOME /home/test-user/xdg-config \
  --setenv XDG_DATA_HOME /home/test-user/xdg-data \
  --setenv XDG_STATE_HOME /home/test-user/xdg-state \
  --setenv XDG_CACHE_HOME /home/test-user/xdg-cache \
  /run/pi-runtime/pi --version </dev/null > "$run_root/pi-version-isolated.txt" 2>&1
version_rc=$?

printf 'clamp_search_rc=%s\nconstants_search_rc=%s\nversion_rc=%s\nfinished_at=%s\n' \
  "$clamp_rc" "$constants_rc" "$version_rc" "$(date --iso-8601=ns)" > "$run_root/status.txt"

tar -C "$(dirname "$run_root")" -czf - "$(basename "$run_root")" \
  | curl --noproxy "*" -fsS -X POST --data-binary @- "$control/upload/source-evidence"
