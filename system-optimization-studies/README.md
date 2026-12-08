# System Optimization Studies

Start with the system change being investigated, then inspect its implementation, controlled workload, per-run measurements, and analysis.

| Research area | Main question |
| --- | --- |
| [CPU scheduling](cpu-scheduling/README.md) | How do group weights and task priorities trade foreground responsiveness against background work? |
| [Memory management](memory-management/README.md) | How are allocation semantics preserved and resource policies attached to the actual executing service? |
| [GPU memory management](gpu-memory-management/README.md) | When can reclaim avoid unnecessary data movement or repeated scans? |
| [Driver build and compatibility](driver-build-and-compatibility/README.md) | How are AMD changes and NVIDIA module delivery integrated into the kernel packages? |
| [Storage data paths](storage-data-paths/README.md) | Which request shapes benefit from direct decompression? |
| [Updates and recovery](updates-and-recovery/README.md) | How do update locks, migration postconditions, completion markers, and snapshots interact? |
| [Cross-system baselines](cross-system-baselines/README.md) | Which behavior belongs to Linux mechanisms, distribution policies, or application services? |
| [Shared kernel and service fixtures](kernel-and-service-fixtures/README.md) | Where are shared inputs, runners, and mixed-case measurements retained? |

Read the [overview](../research-reports/system-optimizations/overview.md) and [implementation and evidence](../research-reports/system-optimizations/implementation-and-evidence.md) for the integrated findings. Use the [system reproduction guide](../reproduction-guides/system-benchmarks/environment-setup.md) to prepare an isolated test environment.

<!-- Citation anchors. -->
<a id="原始记录与脱敏"></a>
<a id="系统实验实现逐轮结果与本地复测"></a>
