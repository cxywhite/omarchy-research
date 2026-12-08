#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SUITE_V2="$SCRIPT_DIR/agent-os-cli-suite-v2.sh"
SERVICE_FILE="/etc/systemd/system/os-agent-verdict.service"

load_existing_deepseek_key() {
  python3 - "$SERVICE_FILE" <<'PY'
import shlex
import sys
from pathlib import Path

service_path = Path(sys.argv[1])
try:
    lines = service_path.read_text(encoding="utf-8").splitlines()
except (OSError, UnicodeError):
    raise SystemExit(1)

for raw_line in lines:
    line = raw_line.strip()
    if not line.startswith("Environment="):
        continue
    value = line[len("Environment="):].strip()
    try:
        entries = shlex.split(value, posix=True)
    except ValueError:
        continue
    for entry in entries:
        name, separator, secret = entry.partition("=")
        if name == "DEEPSEEK_API_KEY" and separator and secret:
            sys.stdout.write(secret)
            raise SystemExit(0)

raise SystemExit(1)
PY
}

command -v python3 >/dev/null 2>&1 || {
  printf 'ERROR: python3 is required to read the existing credential safely.\n' >&2
  exit 1
}
command -v dsh >/dev/null 2>&1 || {
  printf 'ERROR: dsh is not available in PATH.\n' >&2
  exit 1
}

credential_source=""
if [[ -n "${DEEPSEEK_API_KEY:-}" ]]; then
  credential_source="current environment"
elif [[ -r "$SERVICE_FILE" ]]; then
  existing_key=""
  if existing_key="$(load_existing_deepseek_key)" && [[ -n "$existing_key" ]]; then
    export DEEPSEEK_API_KEY="$existing_key"
    unset existing_key
    credential_source="existing os-agent-verdict service environment"
  fi
fi

if [[ -z "$credential_source" ]]; then
  printf 'ERROR: no existing DEEPSEEK_API_KEY was available for this process.\n' >&2
  exit 1
fi

printf 'Credential source: %s (value not displayed or logged)\n' "$credential_source"

if [[ "${1:-}" == "--credential-check" ]]; then
  exec dsh --profile headless 'Reply with exactly: AGENT_READY'
fi

if [[ ! -f "$SUITE_V2" ]]; then
  printf 'ERROR: expected test suite not found: %s\n' "$SUITE_V2" >&2
  exit 1
fi

exec bash "$SUITE_V2" "$@"
