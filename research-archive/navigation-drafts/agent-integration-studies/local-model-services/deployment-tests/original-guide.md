# 真实本地模型实验

本目录保存Omarchy真实本地模型的环境交接、实验计划、隔离夹具、逐轮日志与分析。固定响应接口实验不计入这里的真实模型结果。

## 当前状态

当前状态为 `guest_start_blocked_by_host_memory`。Windows总内存为15.74 GiB，本轮复核时可用内存为4.26 GiB；Omarchy虚拟机配置6 GiB内存，另一个VirtualBox虚拟机仍在运行。9 GiB不是模型的内存要求，而是恢复虚拟机时的安全估算：6 GiB客体配置加约3 GiB Windows运行余量。当前可用内存低于虚拟机配置值，因此暂不恢复Omarchy；模型资产核验、实验夹具和日志格式准备可以继续。

```text
环境Agent：安全门、资产、客体盘点
                 │
                 ▼
      environment-handoff.md
                 │
                 ▼
实验Agent：服务 → 协议 → 工具 → 资源 → 用量
```

环境Agent已核验本地存在Qwen2.5-0.5B-Instruct Q4_K_M和llama.cpp b11046。第一阶段复用这两项资产，只把它作为真实模型兼容路径基线；它不是Omarchy正式CPU模型recipe。普通文本生成成功只说明模型服务可用，Agent可用仍须通过结构化工具请求、真实工具执行、结果回传和独立校验。

宿主有RTX 4060 Laptop 8 GiB，但Omarchy虚拟机只有VBoxSVGA虚拟显示设备和3D加速，没有PCI/GPU直通。因此Omarchy客体正式实验采用CPU路径。若补充Windows宿主GPU实验，结果标记为host_control，不归因于Omarchy客体的系统优化。

- [experiment-plan.md](../../../../../agent-integration-studies/local-model-services/deployment-tests/experiment-plan.md)：P0—P6执行顺序、指标、日志和安全门。
- [pitfalls.md](../../../../../agent-integration-studies/local-model-services/deployment-tests/pitfalls.md)：资源估算错误、根因、复核数据和修正方法。
- [coordination/environment-handoff.md](coordination/environment-handoff.md)：环境Agent的宿主状态、可复用资产和即时约束。
- [coordination/environment-request.md](coordination/environment-request.md)：实验Agent向环境Agent提出的环境需求。
- `scripts/`：夹具创建、独立文件校验、结构化工具链校验、Linux资源快照和三轮汇总脚本。
- `runs/`：每个客户端、模型和轮次的原始记录。
- `evidence/`：版本、服务状态、资源组和用量统计证据。
- `analysis/`：汇总计算与归因。
- [result-template.md](../../../../../agent-integration-studies/local-model-services/deployment-tests/result-template.md)：每个实验的条件、逐轮结果、平均值、P95、失败根因和复测模板。
- [evidence/tool-event-schema.md](evidence/tool-event-schema.md)：Pi、OpenCode等客户端原始事件的统一验收格式。
- `run-summary-header.csv`：逐轮汇总字段。

本轮没有恢复虚拟机、启动模型或下载资产。安全门通过后，先执行只读客体盘点，再按计划逐阶段运行。不得删除、覆盖或清理已有模型、服务和用户配置。
