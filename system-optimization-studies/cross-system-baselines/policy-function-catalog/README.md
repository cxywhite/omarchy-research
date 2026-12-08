# Policy and Resource-Control Experiment Catalog

The E-series tests inspect system mechanisms and Omarchy policy functions. The M-series uses actual workloads and application-service execution. Stable case identifiers connect the reports to the recorded outputs.

## Omarchy policy behavior

| Case | Question | Recorded output |
| --- | --- | --- |
| <a id="E10"></a>E10 | Model-service scheduling and resource-policy readback | [Output](evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E11"></a>E11 | Update sequencing and injected failure paths | [Output](evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E12"></a>E12 | Snapshot root-parameter selection and rejection | [Output](evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E13"></a>E13 | Capacity rules, explicit profiles, and device branches | [Output](evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E14"></a>E14 | Migration completion records after restoration | [Output](evidence/5a5a5468deae-guest-migration-recovery-v2-relay-v2-output.txt) |

## Underlying resource mechanisms

| Case | Question | Recorded output |
| --- | --- | --- |
| <a id="E01"></a>E01 | Memory soft-threshold events | [Output](evidence/4b9a79740101-guest-resource-tests-v2-output.txt) |
| <a id="E02"></a>E02 | File cloning and copy-on-write behavior | [Output](evidence/4b9a79740101-guest-resource-tests-v2-output.txt) |
| <a id="E03"></a>E03 | Model capacity checks | [Output](evidence/245b746eef5e-guest-function-tests-v2-output.txt) |
| <a id="E04"></a>E04 | OOM candidate scope and corrected tests | [Output](evidence/58f107fb04a5-guest-diagnostics-output.txt) |
| <a id="E05"></a>E05 | Task and thread count limits | [Output](evidence/4b9a79740101-guest-resource-tests-v2-output.txt) |
| <a id="E06"></a>E06 | Agno concurrency limit scope | [Output](evidence/245b746eef5e-guest-function-tests-v2-output.txt) |
| <a id="E07"></a>E07 | AIOS request time-slice propagation | [Output](evidence/245b746eef5e-guest-function-tests-v2-output.txt) |
| <a id="E08"></a>E08 | Snapshot contents and read-only behavior | [Output](evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |
| <a id="E09"></a>E09 | Compressed-file range reads | [Output](evidence/85447da1d38e-guest-supplement-tests-v1-relay-v2-output.txt) |

## Actual workloads and services

| Case | Question | Evidence |
| --- | --- | --- |
| <a id="M04"></a>M04 | Readback after actual page-out | [Record 1](evidence/aa5f9ce04079-omarchy-policy-final-pageout.json); [Record 2](evidence/182937c4016c-arch-policy-final-pageout.json) |
| <a id="M05"></a>M05 | Compressed data extents | [Record 1](evidence/45a3bacf65e5-omarchy-compressed-extents-audit.json); [Record 2](evidence/d053daca4e9c-arch-compressed-extents-audit.json) |
| <a id="M07"></a>M07 | CPU quotas and identical computation results | [Record 1](evidence/2f2fafb6788d-omarchy-policy-final-quota.json); [Record 2](evidence/6c7b0efc965c-arch-policy-final-quota.json) |
| <a id="M08"></a>M08 | Actual Agno workflow execution and persisted records | [Record 1](evidence/e7b02f911421-arch-agno-tasks-01.json); [Record 2](evidence/7b4c6b2a87ad-arch-agno-completion-audit.json) |
| <a id="M09"></a>M09 | Snapshot content preservation and read-only properties | [Record 1](evidence/cc97727b23cb-omarchy-native-full-a.json); [Record 2](evidence/26dafeadb7ca-omarchy-native-full-b.json); [Record 3](evidence/826019975627-arch-native-full-a.json); [Record 4](evidence/c47fc0e10611-arch-native-full-b.json); [Record 5](evidence/e15b001f2c3c-arch-agno-native-full.json) |

## Methods and diagnosis

- [Supplementary methods and results](supplementary-results.md)
- [Function-fixture diagnosis and corrections](troubleshooting.md)
- [Cross-system diagnosis and retests](matched-troubleshooting.md)
- [Cross-system implementation and evidence map](../arch-omarchy-agentos/analysis/matched-evidence-map.md)
- [System implementation and evidence](../../../research-reports/system-optimizations/implementation-and-evidence.md)

<!-- Citation anchors. -->
<a id="m04-实际换出后读回"></a>
<a id="m05-压缩数据区段"></a>
<a id="m07-cpu-配额与计算结果"></a>
<a id="m08-真实-agno-agentos-工作流"></a>
<a id="m09-快照旧内容与只读属性"></a>
<a id="omarchy-行为与系统基础"></a>
<a id="方法修复和源码检查"></a>
<a id="系统实验索引"></a>
<a id="跨系统与实际服务对照"></a>
