# Matched cross-system experiments — completed

Date: 2026-12-04 (Asia/Shanghai).

## Completion-time state

- All 19 formal benchmark blocks completed: one warm-up and five measured rounds per block, 95 measured rounds in total.
- The three tested states were Omarchy, Arch Linux, and the same Arch VM with an actual Agno AgentOS service.
- Agno completed 16 workflow calls and matching direct calls. SQLite contains 16 session records and 16 run records.
- At completion, the original Omarchy VM and both experimental VMs were saved, with no VM running. The AgentOS lab service exited normally before the VM was saved. Check live ownership and state before continuing.
- Final validation passed. Earlier stage-2 handoff notes are historical; their pending work has been completed. Do not replay completed stages.

## Read these results

- [AI lab access quickstart](../../../../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/analysis/ai-lab-access-quickstart.md) — SSH targets, permissions, troubleshooting, and handoff.
- [Current second report](../../deliverables/2026-12-04/system-comparison/drafts/system-report-content-v4.md)
- [Purpose, method, result and interpretation](../../../../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/analysis/matched-system-experiments.md)
- [Raw evidence and analysis index](../../../../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/analysis/matched-evidence-map.md)
- [Individual measured metrics](../../../../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/analysis/matched-samples-v1.csv)
- [Verified compressed extents](../../../../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/analysis/compressed-extents-v1.csv)
- [Troubleshooting and retests](../../../../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/analysis/matched-troubleshooting.md)
- [Final completion validation](../../../../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/validation/completion-v1.json)

## Important context for continuation

- Running kernels: Omarchy 7.2.15-1-omarchy; Arch 7.2.11-arch1-1. The earlier Linux 7.3.6 source comparison is a separate evidence cohort.
- The common benchmark runtime is byte-identical CPython 3.11.18. Agno and its corresponding direct-call comparison both use Python 3.14.9.
- BORE attribution uses the standalone off A / on B / off C / on D blocks, ten measured rounds per state. Do not mix full-suite scheduler samples into that A/B cohort.
- The BORE result is the median of per-round P99 values. All capped rounds remain in the data.
- The original `allocated_bytes` compression metric uses st_blocks. Actual encoded extent sizes are recorded separately and are the basis for storage conclusions.
- Old test disks remain in `machines/`. Agno database and file fixtures are retained on `arch-test-volume.vdi`; the currently attached Arch policy disk is a different preserved volume. Do not recreate the original fixture merely because it is absent from the currently attached volume.
- Guest graphics are virtual VBoxSVGA. Physical Xe paths belong to the fixed source analysis.
- No Word files were modified. The first Agent report remains unchanged; the second report has a new Markdown content revision. Prior reports and drafts are retained.
- No file deletion, formatting, kernel upgrade, shutdown or reboot was performed during this continuation. All new scripts and useful evidence use persistent directories.
