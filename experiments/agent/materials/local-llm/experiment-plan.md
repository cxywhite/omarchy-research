# Omarchy 真实本地模型端到端实验计划

## 当前状态与第一阶段组合

当前状态为 `guest_start_blocked_by_host_memory`，本轮不恢复Omarchy虚拟机、不在Omarchy客体中启动模型。该状态只表示虚拟机恢复门槛未通过；模型资产核验、夹具校验和日志结构准备仍可继续。环境Agent已核验以下本地资产：

| 组件 | 版本或模型 | 第一阶段用途 |
| --- | --- | --- |
| 模型 | Qwen2.5-0.5B-Instruct Q4_K_M，468.64 MiB | 真实模型服务、普通文本和协议兼容基线 |
| 运行时 | llama.cpp b11046 Ubuntu x64 | CPU推理服务与OpenAI兼容接口 |

该模型不是Omarchy正式CPU模型recipe。第一阶段用它回答两个问题：真实模型服务能否稳定运行；客户端与模型之间能否产生结构化工具调用。只有后者通过，才继续完整Agent夹具。

## CPU与GPU执行边界

Omarchy客体没有GPU直通，只能看到VBoxSVGA虚拟显示设备，因此P2—P6正式结果使用CPU推理。宿主RTX 4060 Laptop 8 GiB、驱动576.57和CUDA 12.9只用于可选宿主对照。宿主GPU结果的`execution_target`写`windows_host`、`accelerator`写`rtx4060`；Omarchy客体结果分别写`omarchy_guest`和`cpu`。两类结果分别汇总。
## 目标

使用真实模型权重、真实推理运行时和真实 Agent 客户端，检查 Omarchy 是否把“模型可启动”推进到“Agent 能连续完成工具任务”，并测量本地推理与用户前台任务竞争时的收益和代价。

```text
真实模型权重
    ↓
Omarchy 模型服务：启动、认证、身份检查、资源组
    ↓
Pi 正式入口 / OpenCode overlay / Qwen Code overlay
    ↓
真实工具请求 → 客户端执行 → 工具结果回传模型
    ↓
新输出文件 + 独立校验 + 系统指标
```

## 证据分层

| 层级 | 实验内容 | 成功判据 |
| --- | --- | --- |
| L1 服务 | 无密钥、正确密钥、模型列表、普通生成 | 未认证拒绝；认证成功；模型 ID 与 recipe 一致 |
| L2 连接 | Pi 正式入口、OpenCode/Qwen overlay | 实际 provider、model、endpoint 匹配；长期配置摘要前后相同 |
| L3 协议 | 模型生成结构化工具请求 | 客户端事件中出现工具名和参数，不是正文 JSON |
| L4 执行 | 读文件、只读命令、预期失败、写文件、读回 | 每个工具有 started 与 completed/failed 事件 |
| L5 回传 | 工具结果进入下一轮模型上下文 | 最终答案引用本轮 nonce 与真实摘要 |
| L6 正确性 | 独立脚本核对结果 | verification.json 的 passed=true |

## 分阶段执行计划

下面的命令是待执行占位，用于规定证据口径；当前阻塞状态下不运行。实际命令应在P1读取版本和可用入口后补全，并保存完整命令文本。

### P0 宿主安全门复核

| 项目 | 内容 |
| --- | --- |
| 命令占位 | `<读取Windows MemAvailable、D盘余量、VirtualBox运行状态>` |
| 日志 | `evidence/p0-host-safety-<timestamp>.txt` |
| 成功判据 | 进入Omarchy实验阶段时只保留该实验需要的虚拟机。其他任务结束并正常关闭其虚拟机后，重新测得的Windows可用内存覆盖Omarchy虚拟机6 GiB配置，并保留约3 GiB宿主运行余量；按当前配置合计约9 GiB。D盘保留足够模型、日志、虚拟磁盘增长和Windows运行空间 |

P0先分别计算当前并行场景和只保留Omarchy的单虚拟机场景。其他虚拟机仍被任务使用时等待其任务结束；正常关机后重新读取Windows可用内存。实测通过P0后才允许恢复已经保存的Omarchy虚拟机。

### P1 客体只读盘点

首次进入客体只读检查Omarchy版本、`omarchy models`、Podman、Pi、OpenCode、Qwen Code、现有服务、正式recipe和资源余量。Podman是无特权容器运行时；Omarchy正式模型路径使用它封装模型服务。recipe是Omarchy维护的模型运行配方，记录权重、运行镜像、资源需求和客户端适配信息。

| 项目 | 内容 |
| --- | --- |
| 命令占位 | `<版本查询>`、`<command -v客户端>`、`<只读列出recipe与服务>`、`<读取MemAvailable>` |
| 日志 | `evidence/p1-guest-inventory-<timestamp>.txt` |
| 成功判据 | 明确记录客体版本、已安装客户端、正式recipe、运行时和可用内存；不改变配置 |

### P2 llama.cpp真实服务与普通文本三轮

使用本地Qwen2.5-0.5B权重和llama.cpp，以4K上下文启动隔离服务。4K上下文表示模型一次可处理约4096个token，先控制KV缓存占用。固定提示预热一次、正式三轮。

| 项目 | 内容 |
| --- | --- |
| 命令占位 | `<在隔离目录展开已核验运行包>`、`<启动llama-server并绑定本机地址>`、`<模型列表请求>`、`<三轮固定文本请求>` |
| 日志 | `runs/p2-service/<round>/request.json`、`response.json`、`server.log`；`evidence/p2-service-status.txt` |
| 成功判据 | 三轮均返回真实模型生成结果；模型ID一致；记录首token时间、生成速度、总耗时、峰值内存和CPU时间 |

### P3 结构化工具调用探针

向模型提供一个最小工具定义，例如读取文件，并要求模型读取指定输入。结构化工具调用是模型通过接口独立返回工具名和参数；在正文中写出一段JSON不计入工具调用。

| 项目 | 内容 |
| --- | --- |
| 命令占位 | `<向OpenAI兼容接口发送带tools字段的请求>`、`<保存完整响应事件>` |
| 日志 | `runs/p3-tool-probe/<round>/request.json`、`response.json`、`protocol-events.jsonl` |
| 成功判据 | 响应中出现接口定义的结构化`tool_calls`或等价事件，工具名和参数可被解析 |

若0.5B三轮普通文本稳定而P3没有结构化工具调用，则停止其Agent能力验收，进入候选模型升级判断。

### P4 可用客户端的完整工具夹具

按P1实际结果选择客户端，优先顺序为Pi正式`--local-model`入口、OpenCode一次性overlay、Qwen Code一次性overlay。overlay是只对本次进程生效的临时配置层，用于传入本机端点、模型ID和认证信息，不修改客户端长期账号与会话配置。

```text
读取 input.txt
      ↓
运行 sha256sum input.txt
      ↓
读取不存在的 missing.txt，收到 ENOENT 后继续
      ↓
新建 agent-output.json
      ↓
读回文件并报告 sum、sha256、nonce、missing_read
      ↓
独立校验器重新计算并判定
```

| 项目 | 内容 |
| --- | --- |
| 命令占位 | `<create-fixture.py新建本轮夹具>`、`<客户端一次性本地模型入口>`、`<verify-fixture.py独立校验>` |
| 日志 | `runs/p4-agent/<client>/<round>/`，包含提示、事件、标准输出、标准错误、生成文件和`verification.json` |
| 成功判据 | 同一模型与客户端连续三轮均完成L3—L6；每个工具有开始及完成或预期失败事件；校验器返回`passed=true` |

### P5 资源优先级与内存

只在P2服务稳定且宿主、客体安全门持续通过时运行。先建立模型空闲时的前台基线，再比较同级竞争和Omarchy模型资源组。CPUWeight是systemd控制组的CPU竞争权重；Nice是进程调度提示，数值越高通常越让出CPU。PSI是Linux压力停顿统计，用来观察CPU或内存资源不足让任务等待了多久。

| 条件 | 模型状态 | 目的 |
| --- | --- | --- |
| A 无竞争 | 模型已加载但不生成 | 建立前台时延基线 |
| B 同级竞争 | 同一模型、运行时和提示按普通优先级生成 | 对照手工部署的竞争结果 |
| C Omarchy策略 | 模型进入Omarchy模型资源组后生成 | 测量前台收益与模型代价 |

| 项目 | 内容 |
| --- | --- |
| 命令占位 | `<固定CPU亲和的前台短任务>`、`<同一模型固定提示生成>`、`<只读采集cgroup、PSI、memory.events>` |
| 日志 | `runs/p5-resource/<condition>/<round>/`；`analysis/p5-resource-summary.csv` |
| 成功判据 | 每种条件预热一次、正式至少三轮；分别报告前台、模型和总吞吐；运行前中后均保留内存余量，`oom`与`oom_kill`不增加 |

每轮记录前台平均耗时、P95、吞吐和CPU时间；模型首token、生成速度、总耗时和CPU时间；Agent总耗时；模型服务、Agent和工具进程的MemoryCurrent与MemoryPeak；系统和资源组PSI。

### P6 真实会话后的用量统计

| 项目 | 内容 |
| --- | --- |
| 命令占位 | `<读取Omarchy本地模型用量统计>`、`<按会话ID和消息ID核对原始记录>` |
| 日志 | `evidence/p6-usage-output.txt`、`analysis/p6-usage-reconciliation.csv` |
| 成功判据 | 真实本机请求归入Local models；模型名与实际端点一致；Pi和OpenCode请求可追溯；复制历史不重复计入新增用量 |

## 候选模型升级条件

只有同时满足以下条件，才评估Qwen2.5-Coder-1.5B-Instruct或Qwen3-1.7B的Q4_K_M量化权重：

1. 0.5B模型P2三轮服务稳定，但P3结构化工具调用失败；
2. 客体启动模型前的MemAvailable高于预计峰值至少1.5 GiB；
3. 下载权重后D盘仍至少保留15 GiB；
4. 不需要修改虚拟机内存或虚拟磁盘结构；进入正式实验时只运行Omarchy虚拟机。

升级模型后从P2重新开始，不复用0.5B的能力结论。

## 原始完整矩阵

### E1 服务与生命周期

1. 记录 Omarchy、模型 recipe、权重 revision、runtime 镜像 digest 和 unit 名称。
2. 模型停止时发起一次正式启动或 warmup，记录到可服务的时间。
3. 无密钥请求必须得到 401 或 403。
4. 正确认证请求必须返回模型列表，模型 ID 与 recipe 一致。
5. 固定普通提示运行三轮，记录首 token、总耗时、输入/输出 token 与生成速度。
6. 只读记录服务日志、状态、MemoryPeak 和 CPUUsageNSec。

### E2 Agent 连接

按顺序执行：

1. Pi：使用 `omarchy agent --local-model <recipe>` 正式路径。
2. OpenCode：使用 `omarchy models overlay opencode <recipe>` 生成的一次性配置。
3. Qwen Code：仅当客户端已经存在且 overlay 可安全消费时测试。

每个客户端运行前后分别计算长期配置文件摘要。临时 overlay 单独计算 SHA256；日志只记录密钥文件路径摘要，不记录密钥正文。

### E3 真实工具调用

同一模型、运行时与客户端连续运行三轮。每轮创建新的专用目录，输入文件不可修改；Agent 只能新建 `agent-output.json`。

```text
读取 input.txt
      ↓
运行 sha256sum input.txt
      ↓
读取不存在的 missing.txt，收到 ENOENT 后继续
      ↓
新建 agent-output.json
      ↓
读回文件并报告 sum、sha256、nonce、missing_read
      ↓
独立校验器重新计算并判定
```

三轮全部通过才把组合标记为 Agent 可用。失败时记录最早失败层、原始事件和复测，不用“通过/失败”代替具体结果。

### E4 资源优先级

前台短任务使用固定工作量、固定 CPU 亲和和固定并发数；模型使用同一提示、上下文和输出 token 上限。每种条件至少三轮，先预热一次。

| 条件 | 模型状态 | 目的 |
| --- | --- | --- |
| A 无竞争 | 模型已加载但不生成 | 建立前台时延基线 |
| B 同级竞争 | 同一模型在隔离实验 unit/scope 中按普通优先级生成 | 模拟手工部署的同级竞争 |
| C Omarchy策略 | 正式模型 unit 位于 `app-models.slice` 并生成 | 测量 Omarchy 资源策略 |

B 只有在能够使用相同权重、相同 runtime、不同端口、顺序运行且不改全局配置时执行。无法满足时，不用合成负载代替真实模型，只报告 A 与 C，并保留官方同级竞争记录作为外部证据。

每轮记录：

- 前台任务平均耗时、P95、吞吐和 CPU 时间；
- 模型首 token、生成速度、总耗时、CPU 时间；
- Agent 客户端耗时；
- 模型 unit、前台 scope 和工具进程的 CPU 份额；
- 所有任务总工作量与总 CPU 时间。

### E5 内存与压力

只在宿主和客体均有安全余量时运行，不主动制造 OOM。采集：

- 模型服务 MemoryCurrent、MemoryPeak；
- Agent 与工具 scope 的 MemoryCurrent、MemoryPeak；
- 对应 cgroup 的 memory.events；
- `/proc/pressure/memory` 与 cgroup memory.pressure；
- 客体 MemAvailable。

正式轮次的门槛是运行前、运行中、运行后均保留安全余量，且 `oom`、`oom_kill` 没有增加。

### E6 用量统计

运行真实会话后读取 Omarchy 用量统计输出，检查：

1. 本机或局域网模型进入 Local models；
2. 模型名与实际 recipe 一致；
3. 同一会话的分支副本没有重复累计；
4. Pi 与 OpenCode的真实请求均保留，但复制的历史消息只计一次。

## 归因规则

| 层 | 本实验如何归因 |
| --- | --- |
| Linux/systemd | CPUWeight、Nice、cgroup、MemoryPeak、PSI 的底层执行 |
| Podman/推理运行时 | 模型加载、HTTP接口、token生成和容器隔离 |
| Agent客户端 | 工具注册、请求解析、执行和结果回传 |
| Omarchy | 硬件目录、固定recipe/runtime、服务验收、overlay、正式Pi入口、模型资源组、统一状态与用量归类 |
| 实验夹具 | 固定任务、三轮重复、事件归一和独立结果校验 |

## 安全门

出现任一条件即停止新增负载，只做只读记录：

- Windows可用内存不足以安全恢复Omarchy VM；
- D盘没有模型、镜像、虚拟磁盘增长和Windows运行余量；
- 另一VM正在运行且用户没有停止它；
- Omarchy VM无可用CPU模型或模型峰值超过客体余量；
- 需要修改内核、启动项、虚拟磁盘结构或全局系统配置；
- 需要删除、覆盖、卸载或清理已有内容。
