# Serial comparison progress — internal handoff

This is an execution record, not a public report. Preserve all existing materials.

## Current transition

- Omarchy's completed experimental copy is being saved; Arch is then being resumed.
- Active command session at this checkpoint: `39763`. Read its completion before any further VM operation.
- Only one VM may run at a time. Original `Omarchy` remains preserved in saved state.
- Use saved-state transitions. Do not shut down, reboot, reinstall, format, remove files, or change the original VM.

## Validated conditions

- Experimental VMs: `Omarchy-Resume-Comparison-20261204` and `Arch-Matched-Comparison-20261204`.
- 6 vCPU, 6144 MiB, 100% execution cap, normal VM process priority, BIOS/PIIX3, AHCI, KVM paravirtualization, VBoxSVGA/256 MiB.
- Actual kernels: Omarchy `7.2.15-1-omarchy`; historical Arch `7.2.11-arch1-1`. Both report glibc 2.44. Do not present them as identical kernel versions.
- Common interpreter: CPython 3.11.18. Omarchy now uses a byte-verified native copy at `/opt/cross-system-native311`. Arch still needs that same native copy.
- Native runtime: 1,886 files; 145,440,401 bytes; canonical manifest SHA256 `805f02a26771630144d1347c409a03fadf39b8247b398dd8d51ff384a4001910`.
- Core benchmark SHA256: `1120f117d721b18a8600fd96b263e44544918e4ea5cc5d1066188a5c85cb44f7`.
- Scripts and original interpreter are shared read-only through `lab-assets`, mounted at `/opt/cross-system-assets`.
- During each measurement, background `system.slice` and `user.slice` are temporarily assigned CPUs 0–1. Benchmark units use CPUs 2–5, 768 MiB memory cap, no swap except the explicit page-out experiment. Original slice masks are read back and restored.
- Host gate remains at 20% CPU and at least 1 GiB available RAM. It checks up to six five-second windows and records rejections. Do not relax it to make a run pass.
- Warm-up is index 0; five later samples are measurements. Preserve every sample.

## Completed Omarchy measurements

All are in `evidence/<label>.json`, with stdout containing the guest session JSON.

- `omarchy-native-clock-01`: passed native-runtime and clock check.
- `omarchy-native-full-a`, `omarchy-native-full-b`: two full blocks (CPU, four-process throughput, memory, fork/thread creation, pipe round trips, scheduling, filesystem, snapshots).
- `omarchy-bore-off-a`, `omarchy-bore-on-b`, `omarchy-bore-off-c`, `omarchy-bore-on-d`: balanced standalone BORE reversal, ten measured samples per state.
- `omarchy-cpu-bore-off`, `omarchy-cpu-bore-on`: fixed CPU work under both states.
- `omarchy-policy-final-compression`, `omarchy-policy-final-pageout`, `omarchy-policy-final-quota`, `omarchy-policy-final-ioscheduler`: one warm-up plus five measured samples each, in that order, on a fresh identical-image test volume.
- `omarchy-final-state-audit`: BORE restored to 1; test-disk scheduler restored to kyber; both background masks blank; no benchmark service running.

Omarchy's formal policy volume started at exactly 1,829,765,120 filesystem bytes, 1,212,817,408 used bytes and 512,712,704 available bytes. Mount options: Btrfs, relatime, zstd:1. Final remaining space was 405,757,952 bytes.

## Earlier Arch results

- `arch-historical-boot-02`, `arch-setup-audit-01`: independently booted historical Arch, 7.2.11 kernel.
- `arch-v2-full-block-a`: five measured samples using the same core code, but the interpreter was still executed from the shared folder.
- Rerun full Arch measurements using the native interpreter before using them as the primary comparison cohort.
- Earlier `arch-full-block-a`, pilots and clock diagnostics are retained. Version-1 source is `sources/system-bench-v1.py`; its scheduler used a multiprocessing Event. The final core uses a shared-byte stop flag.
- Removing that Event did not eliminate the large wake-up tail. Do not claim the Event was its cause.

## Safe runners

- `scripts/lab-ssh.py`: bounded SSH command, optional script stdin, exclusive evidence filename. Allowed ports include 22407 (Omarchy) and 22408 (historical Arch).
- `scripts/run-benchmark.py LABEL --port PORT --mode MODE --repetitions 5`: validates VM exclusivity/hardware/host idle, captures host samples and raw guest output. Modes: full, scheduler, cpu, clock, compression, pageout, quota, ioscheduler. `--bore 0/1` applies only to the core scheduler/CPU modes and restores the original.
- `scripts/copy-native-runtime.py`: execute through root guest Python stdin. Creates a new native runtime only; refuses existing target; verifies all file bytes.
- `scripts/fresh-policy-volume.py --port PORT`: creates a new policy disk from the verified December image, preserves/unmounts the previous test disk, hot-attaches the new disk, mounts it. Refuses existing output/ledger.
- `scripts/prepare-guest-volume.py`: verifies the exact test filesystem UUID, root UUID difference and Btrfs type before mounting. Added bounded read-only waiting for block discovery after hotplug.

## Actual resolved preparation issues

1. A powered-on disk attach returned an error after it had already attached the disk. Read-back established success; do not repeat it blindly.
2. A virtual CPU's idle ticks were incompletely accounted. The idle gate now divides busy ticks by measured wall time and records accounting coverage.
3. The Omarchy desktop kept significant background load. Its cloned, automatically started session was gracefully logged out. The installed Hyprland requires `hl.dispatch(hl.dsp.exit())`; legacy `dispatch exit` failed without exiting.
4. Python executed directly from the Omarchy shared folder failed in the full systemd unit. A native, byte-identical interpreter copy solved the full-unit execution. A standalone `env` launcher check had passed but was insufficient; retain both failed records.
5. Python 3.11's mmap build lacks MADV_COLD/PAGEOUT symbolic exports. The running Linux header explicitly defines 20/21. The probe uses those verified ABI values; corrected page-out tests passed.
6. `udevadm settle` returned before a just-hotplugged block device was probe-ready. The new medium was attached correctly; subsequent read-back verified `/dev/sdb3`. Only the mount stage was resumed after inspection. The mount helper now waits boundedly for the exact UUID.

## Next execution sequence

1. Complete transition session 39763 and confirm only historical Arch is running.
2. Copy/verify the identical native runtime in Arch, then clock probe and full block A.
3. Actually start Agno AgentOS on Arch, inspect its API schema, run bounded synthetic tasks and verify responses/persistence.
4. Run the identical full system block with that service active. Finish the service gracefully using its new fixture marker, then run Arch full block B.
5. Attach a fresh Arch policy volume using the prepared helper. Verify the exact same initial filesystem space and options as Omarchy.
6. Run compression, pageout, quota, ioscheduler in the same order and repetition count.
7. Analyze raw samples; verify all masks and runtime policy settings restored, final VM states, script/runtime checksums and retained original materials.
8. Write Chinese conclusions with purpose, actual method, result and meaning. Formal materials omit local paths, private identifiers and internal filenames. Formatting remains paused.

## Agno preparation (not yet executed)

- Real source: Agno 3.1.12; commit `9195f9e2a293c1997bf186f45fcdc3ff47520bf2`.
- `guest-assets/agno-py314` contains source and verified dependencies for system Python 3.14. Historical Arch has Python 3.14.9.
- `guest-assets/agno-server.py`: actual AgentOS with SQLite-backed Workflow, telemetry/tracing disabled, no LLM calls.
- `guest-assets/agentos-lifecycle.py`: serves only guest loopback port 7777, graceful exit when a new `finish.signal` appears in its test directory, maximum 600 seconds.
- Create an exclusive fixture directory `/mnt/cross-system-volume/agentos-session-01`. Start a new bounded transient unit there, with CPUs 0–1 and a 512 MiB cap. Do not install into global Python.
- `guest-assets/agentos-client.py schema` inspects the actual API. `run` executes direct and HTTP CPU/memory/file/control-inspection tasks. It restricts its working directory to the fixture and CPU 0.
- Native system benchmarks still use common Python 3.11.18. The application workflow comparison uses the same Python 3.14.9 on both direct and served paths. Keep these two measurement categories distinct.
- Validate the actual API schema before relying on the prepared request shape. Capture startup errors and fix from their real cause.
- Do not call this a new kernel or claim model reasoning was tested.
