from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import types
from pathlib import Path

ROOT = Path(r"/workspace")
OUT = ROOT / "deliverables" / "2026-12-08" / "agent-integration-closure" / "evidence" / "herdr-session-hook-closure-01"
RESULT = ROOT / "deliverables" / "2026-12-08" / "agent-integration-closure" / "results" / "herdr-session-hook-closure-01.json"
OMARCHY = ROOT / "research-basecamp-omarchy-20261130" / "bin" / "omarchy-agent-integrate-herdr"
HERDR = ROOT / "deliverables" / "2026-12-03" / "tmp" / "system-agent-workflows" / "sources" / "herdr"
TARGETS = HERDR / "src" / "integration" / "targets.rs"
CONFIG_EDIT = HERDR / "src" / "integration" / "config_edit.rs"
HOOK = HERDR / "src" / "integration" / "assets" / "codex" / "herdr-agent-state.sh"

if OUT.exists() or RESULT.exists():
    raise SystemExit("refusing to overwrite existing evidence")
OUT.mkdir(parents=True)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

omarchy = read(OMARCHY)
targets = read(TARGETS)
config_edit = read(CONFIG_EDIT)
hook = read(HOOK)

mapping = {}
for match in re.finditer(r"^\s*([a-z0-9-]+)\)\s+target=([^ ]+)\s+dir=([^;]+)\s*;;", omarchy, re.MULTILINE):
    mapping[match.group(1)] = {"target": match.group(2), "dir_expression": match.group(3).strip()}

start_marker = "python3 - <<'PY'\n"
start = hook.index(start_marker) + len(start_marker)
end = hook.index("\nPY", start)
embedded_python = hook[start:end]
(OUT / "embedded-python.txt").write_text(embedded_python, encoding="utf-8")


def run_hook_case(name: str, hook_input: dict, inherited: str | None = None) -> dict:
    input_path = OUT / f"{name}-input.json"
    input_path.write_text(json.dumps(hook_input, ensure_ascii=False, indent=2), encoding="utf-8")
    sent = []
    connections = []

    class FakeSocket:
        def __init__(self, family, kind):
            connections.append({"family": family, "kind": kind})
        def settimeout(self, value):
            connections[-1]["timeout"] = value
        def connect(self, path):
            connections[-1]["path"] = path
        def sendall(self, payload):
            sent.append(payload.decode("utf-8"))
        def recv(self, size):
            return b'{"ok":true}\n'
        def close(self):
            connections[-1]["closed"] = True

    fake_socket_module = types.SimpleNamespace(AF_UNIX=1, SOCK_STREAM=1, socket=FakeSocket)
    old_socket = sys.modules.get("socket")
    old_env = os.environ.copy()
    try:
        sys.modules["socket"] = fake_socket_module
        os.environ["HERDR_ACTION"] = "session"
        os.environ["HERDR_HOOK_INPUT_FILE"] = str(input_path)
        os.environ["HERDR_PANE_ID"] = "pane-closure-01"
        os.environ["HERDR_SOCKET_PATH"] = "/isolated/herdr-closure.sock"
        if inherited is None:
            os.environ.pop("CODEX_THREAD_ID", None)
        else:
            os.environ["CODEX_THREAD_ID"] = inherited
        try:
            exec(compile(embedded_python, str(HOOK), "exec"), {"__name__": "__main__"})
            exit_code = 0
        except SystemExit as exc:
            exit_code = int(exc.code or 0)
    finally:
        os.environ.clear()
        os.environ.update(old_env)
        if old_socket is None:
            sys.modules.pop("socket", None)
        else:
            sys.modules["socket"] = old_socket

    requests = []
    for raw in sent:
        for line in raw.splitlines():
            if line.strip():
                requests.append(json.loads(line))
    case = {"name": name, "exit_code": exit_code, "connections": connections, "requests": requests}
    (OUT / f"{name}-capture.json").write_text(json.dumps(case, ensure_ascii=False, indent=2), encoding="utf-8")
    return case

valid = run_hook_case(
    "valid-session-start",
    {
        "hook_event_name": "SessionStart",
        "session_id": "codex-session-closure-01",
        "transcript_path": "/isolated/transcript.jsonl",
        "source": "resume",
    },
)
wrong_event = run_hook_case(
    "wrong-event",
    {
        "hook_event_name": "Stop",
        "session_id": "codex-session-closure-01",
        "transcript_path": "/isolated/transcript.jsonl",
    },
)
mismatch = run_hook_case(
    "inherited-session-mismatch",
    {
        "hook_event_name": "SessionStart",
        "session_id": "codex-session-closure-01",
        "transcript_path": "/isolated/transcript.jsonl",
    },
    inherited="different-session",
)

request = valid["requests"][0] if len(valid["requests"]) == 1 else {}
checks = {
    "omarchy_codex_mapping": mapping.get("codex") == {"target": "codex", "dir_expression": "${CODEX_HOME:-$HOME/.codex}"},
    "omarchy_antigravity_name_conversion": mapping.get("agy", {}).get("target") == "antigravity-cli",
    "omarchy_cursor_name_conversion": mapping.get("cursor-agent", {}).get("target") == "cursor",
    "omarchy_precreates_directory_before_install": 'mkdir -p "$dir" || ! herdr integration install "$target"' in omarchy,
    "herdr_codex_requires_existing_config_dir": "codex config directory not found" in targets,
    "herdr_writes_managed_hook_asset": "fs::write(&hook_path, CODEX_HOOK_ASSET)" in targets,
    "herdr_registers_session_start": '"SessionStart"' in targets and "Some(\"session\")" in targets,
    "herdr_enables_codex_hooks": "build_codex_config_with_hooks" in targets and "hooks = true" in config_edit,
    "valid_event_emits_one_request": len(valid["requests"]) == 1,
    "request_method": request.get("method") == "pane.report_agent_session",
    "request_pane_id": request.get("params", {}).get("pane_id") == "pane-closure-01",
    "request_agent_session_id": request.get("params", {}).get("agent_session_id") == "codex-session-closure-01",
    "request_agent": request.get("params", {}).get("agent") == "codex",
    "request_start_source": request.get("params", {}).get("session_start_source") == "resume",
    "wrong_event_is_ignored": len(wrong_event["requests"]) == 0,
    "inherited_mismatch_is_ignored": len(mismatch["requests"]) == 0,
}

result = {
    "case": "herdr-session-hook-closure-01",
    "classification": "source-derived-isolated-hook-execution",
    "scope": "Omarchy target mapping plus exact embedded Herdr Codex hook request builder",
    "sources": {
        "omarchy_integration": {"path": str(OMARCHY), "sha256": sha256(OMARCHY)},
        "herdr_targets": {"path": str(TARGETS), "sha256": sha256(TARGETS)},
        "herdr_config_edit": {"path": str(CONFIG_EDIT), "sha256": sha256(CONFIG_EDIT)},
        "herdr_codex_hook": {"path": str(HOOK), "sha256": sha256(HOOK)},
    },
    "mapping": mapping,
    "valid_request": request,
    "cases": {
        "valid": valid,
        "wrong_event": wrong_event,
        "inherited_mismatch": mismatch,
    },
    "checks": checks,
    "all_checks_pass": all(checks.values()),
    "safety": {
        "herdr_installer_executed": False,
        "shell_hook_executed": False,
        "embedded_python_executed_exactly": True,
        "filesystem_delete_or_move_used": False,
        "reason": "The upstream installer and shell wrapper contain removal operations; the exact request-building Python block was executed with an in-memory socket.",
    },
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
if not result["all_checks_pass"]:
    raise SystemExit(1)
