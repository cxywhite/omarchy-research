# Omarchy Agent 与本地 LLM 系统调研

## 结论入口

[总览：Omarchy 的系统优化与社区实测](../../agent-integration-studies/local-model-services/agent-local-llm-analysis.md)先回答 Omarchy 相比普通 Arch 增加了什么、社区是否真实运行过 Agent 与本地模型，以及哪些能力值得灵玑 OS 借鉴。

Omarchy 的主要系统增量是把原本分散的模型选择、受限运行、Agent 连接、生命周期、资源调度和用量统计连成一条受管工作流。当前统一本地模型入口正式接入 Pi；OpenCode 与 Qwen Code 的 overlay 生成器已存在于模型引擎，但固定启动器尚未提供同等的一键路径。

```text
硬件画像与实测目录
        ↓
选择 recipe、runtime 与上下文
        ↓
受限容器启动并通过服务验收
        ↓
临时 overlay 接入 Agent
        ↓
统一生命周期、资源优先级与用量统计
        ↓
真实工具调用验收：读、命令、失败恢复、写、读回、独立校验
```

## 四个专题

1. [本地模型受管接入](../../agent-integration-studies/local-model-services/managed-local-llm-agent-integration-overview.md)：把维护者整理的模型选型与部署经验变成一条系统流程，统一完成硬件匹配、受限运行、Agent 临时连接以及启动、更新、日志和失败恢复。
2. [本地模型资源优先级](../../agent-integration-studies/local-model-services/local-model-resource-priority.md)：CPU、I/O 与 OOM 策略，以及前台收益、后台代价和总吞吐。
3. [本地模型用量统计](../../agent-integration-studies/local-model-services/local-model-usage-accounting.md)：跨客户端识别本机与局域网模型、归属计费方、消除 fork 重复记录。
4. [真实工具调用验收](../../agent-integration-studies/local-model-services/real-tool-call-acceptance.md)：从服务健康到最终任务正确的六层判据和可复现测试夹具。

## 本地虚拟机部署

[虚拟机部署可行性检查](../deployment-planning/vm-feasibility.md)记录了宿主机、Omarchy VM 与磁盘资源。检查时宿主仅约 4.20 GiB 可用内存，Omarchy VM 配置为 6 GiB，另一台 Arch VM 正在运行，D 盘约剩 27.26 GiB，因此没有恢复 VM 或下载模型。资源条件满足后，按报告中的只读盘点、模型选择、部署、服务验收、Agent 连接、真实工具调用与性能记录流程继续。

## 证据

- [持久化 omarchy-local-ai 源码快照](../../source-snapshots/omarchy-local-ai/snapshot-7e6/README.md)
- [虚拟机只读清单](../../agent-integration-studies/local-model-services/evidence/vm-deployment/host-and-vm-inventory.txt)
- [交叉审查记录](../../agent-integration-studies/local-model-services/validation/cross-report-review.md)

所有历史副本与原始记录均保留；本目录没有执行删除、移动、虚拟机恢复、模型下载或系统修改。
## 本地模型受管接入的详细依据

“本地模型受管接入”专题由硬件感知目录、受限模型运行、Agent 临时连接和统一生命周期四部分源码分析共同支撑；上层报告统一说明用户流程与系统改进，详细报告保留实现和证据。