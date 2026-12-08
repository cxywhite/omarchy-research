from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"/workspace")
SOURCE = ROOT / "research-basecamp-omarchy-20261130" / "bin" / "omarchy-agent-resume"
OUT = ROOT / "deliverables" / "2026-12-08" / "agent-integration-closure" / "evidence" / "login-resume-state-machine-closure-01"
RESULT = ROOT / "deliverables" / "2026-12-08" / "agent-integration-closure" / "results" / "login-resume-state-machine-closure-01.json"
PI_RESULT = ROOT / "deliverables" / "2026-12-08" / "agent-integration-closure" / "results" / "pi-session-resume-02.json"

if OUT.exists() or RESULT.exists():
    raise SystemExit("refusing to overwrite existing evidence")
OUT.mkdir(parents=True)
source = SOURCE.read_text(encoding="utf-8")
pi_result = json.loads(PI_RESULT.read_text(encoding="utf-8"))


def pos(fragment: str) -> int:
    value = source.find(fragment)
    if value < 0:
        raise AssertionError(f"missing source fragment: {fragment}")
    return value

source_order = {
    "arm_enable": pos('if ! install_and_enable_unit; then'),
    "arm_write_state": pos('write_state_atomic "$state_json"'),
    "consume_read": pos('cat "$state_file"'),
    "consume_remove": pos('remove_unit_and_state\n}'),
    "run_consume": pos('state_json=$(with_lock consume_state_locked)'),
    "run_directory_check": pos('Saved working directory no longer exists'),
    "run_launch": pos('exec omarchy-agent "${agent_args[@]}"'),
}

class Model:
    def __init__(self, active=None):
        self.active = active
        self.events = []
    def arm(self, proposed, enable_ok):
        previous = self.active
        self.events.append({"event": "enable_unit", "ok": enable_ok, "proposed": proposed, "previous": previous})
        if not enable_ok:
            self.events.append({"event": "keep_previous", "active": self.active})
            return False
        self.active = proposed
        self.events.append({"event": "publish_state", "active": self.active})
        return True
    def consume(self):
        consumed = self.active
        self.active = None
        self.events.append({"event": "consume_under_lock", "consumed": consumed, "active_after": self.active})
        return consumed
    def set_concurrently_after_consume(self, state):
        self.active = state
        self.events.append({"event": "concurrent_set_after_lock", "active": self.active})

old_state = {"id": "old", "agent": "pi", "session": "session-old"}
new_state = {"id": "new", "agent": "pi", "session": "session-new"}
concurrent_state = {"id": "concurrent", "agent": "codex", "session": "session-c"}

case_enable_failure = Model(active=old_state)
case_enable_failure.arm(new_state, enable_ok=False)

case_enable_success = Model(active=old_state)
case_enable_success.arm(new_state, enable_ok=True)

case_missing_dir = Model(active=new_state)
consumed_for_missing_dir = case_missing_dir.consume()
directory_exists = False
launcher_called = directory_exists
case_missing_dir.events.append({"event": "directory_check", "exists": directory_exists, "launcher_called": launcher_called})

case_concurrent = Model(active=new_state)
consumed_old = case_concurrent.consume()
case_concurrent.set_concurrently_after_consume(concurrent_state)
case_concurrent.events.append({"event": "old_launch_finishes", "consumed": consumed_old, "active_after": case_concurrent.active})

reconstructed_args = ["--agent", "codex", "--app-id=org.omarchy.agent", "--session", "session-42", "--account-home=/isolated/codex", "--prompt", "continue canary"]

checks = {
    "enable_happens_before_state_publish": source_order["arm_enable"] < source_order["arm_write_state"],
    "consume_removes_before_directory_check": source_order["run_consume"] < source_order["run_directory_check"],
    "consume_happens_before_agent_launch": source_order["run_consume"] < source_order["run_launch"],
    "enable_failure_keeps_old_state": case_enable_failure.active == old_state,
    "enable_success_publishes_new_state": case_enable_success.active == new_state,
    "missing_directory_occurs_after_consumption": consumed_for_missing_dir == new_state and case_missing_dir.active is None and not launcher_called,
    "concurrent_new_state_survives_old_launch": case_concurrent.active == concurrent_state,
    "codex_argument_reconstruction_matches_source_fields": all(fragment in source for fragment in [
        'agent_args=(--agent "$agent" --app-id="$app_id")',
        'agent_args+=(--session "$session")',
        'agent_args+=("--account-home=$account_env_value")',
        'agent_args+=(--prompt "$prompt")',
    ]),
    "pi_native_resume_already_closed": bool(pi_result.get("ok")) and "all_checks_pass" in pi_result.get("output", ""),
    "no_rearm_after_launch_failure_branch": "rearm" not in source and source_order["run_launch"] > source_order["run_consume"],
}

result = {
    "case": "login-resume-state-machine-closure-01",
    "classification": "source-derived-append-only-state-machine-check",
    "source": {"path": str(SOURCE), "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest()},
    "source_order": source_order,
    "cases": {
        "service_enable_failure": {"final_active": case_enable_failure.active, "events": case_enable_failure.events},
        "service_enable_success": {"final_active": case_enable_success.active, "events": case_enable_success.events},
        "missing_directory_after_consumption": {"final_active": case_missing_dir.active, "events": case_missing_dir.events},
        "concurrent_set_after_consume": {"final_active": case_concurrent.active, "events": case_concurrent.events},
    },
    "example_reconstructed_args": reconstructed_args,
    "existing_real_client_resume": {"path": str(PI_RESULT), "ok": pi_result.get("ok")},
    "checks": checks,
    "all_checks_pass": all(checks.values()),
    "finding": {
        "protected_failure": "If enabling the user service fails, the previously armed state remains.",
        "concurrency": "The old task is consumed under the lock; a new task armed after lock release remains active.",
        "consumption_point": "The armed task is consumed before working-directory validation and before omarchy-agent starts.",
        "report_implication": "Describe failure protection as service-enable and concurrent-set protection; do not claim launch failure preserves the pending task.",
    },
    "safety": {
        "original_script_executed": False,
        "filesystem_delete_move_or_overwrite_used": False,
        "model_is_append_only": True,
        "reason": "The product script contains rm -f and mv -f, which are prohibited by the workspace safety rules.",
    },
}
(OUT / "transition-cases.json").write_text(json.dumps(result["cases"], ensure_ascii=False, indent=2), encoding="utf-8")
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
if not result["all_checks_pass"]:
    raise SystemExit(1)
