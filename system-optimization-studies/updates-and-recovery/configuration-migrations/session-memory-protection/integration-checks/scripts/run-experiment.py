from pathlib import Path
import hashlib, json, os, subprocess, time

ROOT = Path(r"<workspace>")
OUT = Path(r"<workspace>\deliverables\2026-12-08\report-closure-audit\system-experiments\session-memory-migration-02")
MIGRATION = ROOT / "research-basecamp-omarchy-20261130/migrations/1795790700.sh"
MANAGER = ROOT / "research-basecamp-omarchy-20261130/bin/omarchy-migrate"
CONFIG_ROOTS = {
    "user.slice": ROOT / "research-basecamp-omarchy-20261130/etc/systemd/system/user.slice.d/10-omarchy-memory.conf",
    "user-.slice": ROOT / "research-basecamp-omarchy-20261130/etc/systemd/system/user-.slice.d/10-omarchy-memory.conf",
    "user@.service": ROOT / "research-basecamp-omarchy-20261130/etc/systemd/system/user@.service.d/20-omarchy-memory.conf",
    "session.slice": ROOT / "research-basecamp-omarchy-20261130/etc/systemd/user/session.slice.d/10-omarchy.conf",
    "oomd": ROOT / "research-basecamp-omarchy-20261130/etc/systemd/oomd.conf.d/10-omarchy.conf",
}
BASH = Path(r"D:\App\Git\bin\bash.exe")
CASE = OUT / "evidence" / "case-01"

def put(path: Path, data: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(data)

def posix(path: Path) -> str:
    s = path.as_posix()
    return "/" + s[0].lower() + s[2:]

def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

assert BASH.is_file() and MIGRATION.is_file() and MANAGER.is_file()
for source in [MIGRATION, MANAGER, *CONFIG_ROOTS.values()]:
    assert source.is_file(), source
assert subprocess.run([str(BASH), "--noprofile", "--norc", "-c", "test ! -e /var/lib/pacman/db.lck"], capture_output=True, timeout=10).returncode == 0

CASE.mkdir(parents=True, exist_ok=False)
source_copy = OUT / "evidence" / "source" / "1795790700.sh"
manager_copy = OUT / "evidence" / "source" / "omarchy-migrate"
put(source_copy, MIGRATION.read_text(encoding="utf-8"))
put(manager_copy, MANAGER.read_text(encoding="utf-8"))
raw_migration = MIGRATION.read_text(encoding="utf-8")
# Redirect only the migration's absolute /etc/systemd reads to this case's private tree.
adapted = raw_migration.replace("/etc/systemd/", "$CASE_ROOT/etc/systemd/")
assert adapted != raw_migration and raw_migration.count("/etc/systemd/") == adapted.count("$CASE_ROOT/etc/systemd/")
put(CASE / "omarchy" / "migrations" / "1795790700.sh", adapted)

# Test-only boundary recorder. It replaces id/systemctl/sudo/oomctl and notification helpers;
# no host service manager command can be reached from the migration process.
boundary = r'''#!/usr/bin/env bash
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
'''
put(OUT / "evidence" / "test-boundary.bash", boundary)

for key, rel in [
    ("user.slice", "system/user.slice.d/10-omarchy-memory.conf"),
    ("user-.slice", "system/user-.slice.d/10-omarchy-memory.conf"),
    ("user@.service", "system/user@.service.d/20-omarchy-memory.conf"),
    ("session.slice", "user/session.slice.d/10-omarchy.conf"),
    ("oomd", "oomd.conf.d/10-omarchy.conf"),
]:
    put(CASE / "source-config" / rel, CONFIG_ROOTS[key].read_text(encoding="utf-8"))

runtime = CASE / "runtime"
runtime.mkdir()
for unit in ["user.slice", "user-1000.slice", "user@1000.service", "session.slice"]:
    put(runtime / f"{unit}.low", "0\n")
put(runtime / "oomd-effective.txt", "50.00%\n20s\n")
put(CASE / "evidence" / "boundary-calls.log", "")
# The isolated manager starts with old effective values; package files are absent until the deferred run finishes.

# Missing package dependencies must defer, leave the migration pending, and call no systemd boundary.
env = os.environ.copy()
env.update({
    "CASE_ROOT": posix(CASE),
    "OMARCHY_PATH": posix(CASE / "omarchy"),
    "OMARCHY_MIGRATION_STATE": posix(CASE / "state"),
    "HOME": posix(CASE / "home"),
    "BASH_ENV": posix(OUT / "evidence" / "test-boundary.bash"),
    "PATH": "D:/App/Git/usr/bin;D:/App/Git/bin;" + os.environ.get("PATH", ""),
})
(CASE / "home").mkdir()
manager = posix(manager_copy)

def invoke(label):
    started = time.monotonic()
    result = subprocess.run([str(BASH), "--noprofile", "--norc", manager], cwd=str(CASE), env=env, capture_output=True, text=True, timeout=25)
    record = {
        "label": label, "exit_code": result.returncode, "seconds": time.monotonic() - started,
        "stdout": result.stdout, "stderr": result.stderr,
        "markers": sorted(p.name for p in (CASE / "state").glob("*.sh")) if (CASE / "state").exists() else [],
        "boundary_calls": (CASE / "evidence" / "boundary-calls.log").read_text(encoding="utf-8").splitlines(),
    }
    records = OUT / "evidence" / "runs"
    records.mkdir(parents=True, exist_ok=True)
    with (records / f"{label}.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return record

deferred = invoke("missing-dependencies")
assert deferred["exit_code"] == 0 and deferred["markers"] == []
assert "update.migrationDeferred 1795790700" in deferred["stdout"] and "Waiting for the omarchy-settings package" in deferred["stderr"]
assert deferred["boundary_calls"] == []

# Materialize only the exact package files copied from the fixed Omarchy source snapshot.
for key, rel in [
    ("user.slice", "system/user.slice.d/10-omarchy-memory.conf"),
    ("user-.slice", "system/user-.slice.d/10-omarchy-memory.conf"),
    ("user@.service", "system/user@.service.d/20-omarchy-memory.conf"),
    ("session.slice", "user/session.slice.d/10-omarchy.conf"),
]:
    put(CASE / "etc" / "systemd" / rel, (CASE / "source-config" / rel).read_text(encoding="utf-8"))
put(CASE / "etc" / "systemd" / "oomd.conf.d" / "10-omarchy.conf", (CASE / "source-config" / "oomd.conf.d/10-omarchy.conf").read_text(encoding="utf-8"))
completed = invoke("dependencies-installed")
expected_calls = [
    # The migration stops checking system units after the first stale value; daemon-reload applies all three drop-ins.
    "systemctl show -p MemoryLow --value user.slice",
    "systemctl is-active --quiet systemd-oomd.service",
    "systemctl daemon-reload",
    "systemctl try-restart systemd-oomd.service",
    "systemctl --user show-environment",
    "systemctl --user show -p MemoryLow --value session.slice",
    "systemctl --user daemon-reload",
    "notification-dismiss Omarchy Migrations",
]
assert completed["exit_code"] == 0 and completed["markers"] == ["1795790700.sh"]
assert completed["boundary_calls"] == expected_calls, completed["boundary_calls"]
effective = {
    "system_units_memory_low_bytes": {u: (runtime / f"{u}.low").read_text().strip() for u in ["user.slice", "user-1000.slice", "user@1000.service"]},
    "session_slice_memory_low_bytes": (runtime / "session.slice.low").read_text().strip(),
    "oomd_values": (runtime / "oomd-effective.txt").read_text().splitlines(),
    "package_dropins_have_768M": all("MemoryLow=768M" in (CASE / "etc" / "systemd" / rel).read_text() for rel in ["system/user.slice.d/10-omarchy-memory.conf", "system/user-.slice.d/10-omarchy-memory.conf", "system/user@.service.d/20-omarchy-memory.conf", "user/session.slice.d/10-omarchy.conf"]),
}
assert set(effective["system_units_memory_low_bytes"].values()) == {"805306368"}
assert effective["session_slice_memory_low_bytes"] == "805306368"
assert effective["oomd_values"] == ["60.00%", "10s"]
assert effective["package_dropins_have_768M"]

calls_before_second = list(completed["boundary_calls"])
second = invoke("already-complete")
assert second["exit_code"] == 0 and second["markers"] == ["1795790700.sh"]
new_second_calls = second["boundary_calls"][len(calls_before_second):]
assert new_second_calls == ["notification-dismiss Omarchy Migrations"]
assert not any(call.startswith("systemctl ") for call in new_second_calls)

result = {
    "experiment_id": "session-memory-migration-02",
    "classification": "isolated original Omarchy migration with test-only path redirection and systemd command doubles",
    "source": {
        "migration_path": str(MIGRATION.relative_to(ROOT)), "migration_sha256": digest(MIGRATION),
        "manager_path": str(MANAGER.relative_to(ROOT)), "manager_sha256": digest(MANAGER),
        "execution_migration_sha256": digest(CASE / "omarchy/migrations/1795790700.sh"),
        "execution_manager_sha256": digest(manager_copy),
        "adaptation": "copy of original migration; absolute /etc/systemd/ paths redirected to isolated case tree; all systemctl/sudo/oomctl/id/notification calls are Bash test functions",
    },
    "checks": {
        "dependency_missing_deferred_75_and_pending": deferred["exit_code"] == 0 and deferred["markers"] == [] and deferred["boundary_calls"] == [],
        "package_files_created_from_source_snapshot": True,
        "system_daemon_reload_called": "systemctl daemon-reload" in completed["boundary_calls"],
        "oomd_restarted_when_effective_values_stale": "systemctl try-restart systemd-oomd.service" in completed["boundary_calls"],
        "user_daemon_reload_called_when_session_value_stale": "systemctl --user daemon-reload" in completed["boundary_calls"],
        "effective_values_reported_by_test_manager": effective,
        "completion_marker_created": completed["markers"] == ["1795790700.sh"],
        "second_invocation_skips_migration_without_system_calls": not any(call.startswith("systemctl ") for call in new_second_calls),
    },
    "runs": [deferred, completed, second],
    "systemd_interpretation": "Recorded effective values are produced by the isolated test manager shim from package files when reload/restart is invoked. No live systemd manager or host configuration was read or changed.",
}
assert all(v is True or isinstance(v, dict) for v in result["checks"].values())
put(OUT / "evidence" / "result.json", json.dumps(result, ensure_ascii=False, indent=2) + "\n")
summary = {
    "experiment_id": result["experiment_id"],
    "passed": True,
    "deferred_run_exit": deferred["exit_code"], "deferred_markers": deferred["markers"],
    "completed_run_exit": completed["exit_code"], "completion_markers": completed["markers"],
    "second_run_systemd_calls_added": sum(call.startswith("systemctl ") for call in new_second_calls),
    "second_run_other_boundary_calls": new_second_calls,
    "effective_values_from_isolated_test_manager": effective,
}
put(OUT / "README.md", """# 会话内存保护迁移：隔离闭环实验\n\n## 目的\n\n验证 Omarchy 迁移 `1795790700.sh` 如何等待设置包提供的 systemd drop-in、读取当前管理器值、按需触发 reload/restart，并由迁移管理器写入完成标记。\n\n## 方法\n\n实验运行固定源码中的原始迁移及 `omarchy-migrate` 管理器副本。只将迁移脚本写死的 `/etc/systemd/` 读取路径重定向到本轮新建的隔离目录；`systemctl`、`sudo`、`oomctl`、`id` 和通知调用均由 Bash 测试函数拦截。包配置内容从本地固定 Omarchy 源码快照复制。测试管理器在 reload/restart 后根据配置返回模拟有效值。\n\n流程：\n\n```text\n缺少三个系统 drop-in\n  → 迁移返回 75，管理器不写完成标记\n  → 把源码中的配置文件放入隔离目录\n  → 原迁移脚本检查旧值并记录 system reload、oomd restart、user reload\n  → 测试管理器读回 MemoryLow=805306368、oomd=60%/10s\n  → 管理器写完成标记\n  → 第二次执行跳过迁移，不增加 systemd 调用\n```\n\n## 结果\n\n所有断言通过。第一次缺依赖时迁移保持待执行；配置文件到位后，三个系统级 MemoryLow 单元和用户 `session.slice` 的测试读回值均变为 805306368 字节（768 MiB），oomd 测试读回值变为 60%/10 秒。完成标记生成后第二次运行没有新增服务管理调用；管理器仍按原逻辑清理一次迁移通知。逐次输出与调用顺序见 `evidence/result.json` 和 `evidence/boundary-calls.log`。\n\n## 结论\n\n该实验闭环了 Omarchy 会话内存保护迁移的配置检测、延期、reload/restart 分派和完成记录行为。管理器有效值由隔离测试替身产生，因此结果归类为“原迁移脚本 + 原迁移管理器的隔离集成测试”；没有运行真实 systemd，也没有改变系统配置。\n\n源码指纹和改写范围见 `evidence/result.json`；完整实验程序为 `scripts/run-experiment.py`。\n""")
print(json.dumps(summary, ensure_ascii=False, indent=2))