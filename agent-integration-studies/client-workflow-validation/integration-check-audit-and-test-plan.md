# Omarchy 两份调研报告闭环审计与补测计划

本文件是内部审计和实验合同。报告正文只写通过独立验收的结果；失败根因、补测设计和专用环境需求保留在这里。

## 1. 闭环判据

一项 Agent 接入只有同时满足下列步骤，才可以写成“完成接入”：

```text
Omarchy 固定源码或明确标注的研究适配入口
        ↓
真实客户端进程
        ↓
真实模型收到任务
        ↓
客户端执行被声明的操作
        ↓
独立检查器读取文件、会话或最终答案验收
```

参数记录器只能验证“入口如何转换参数”；窗口出现只能验证“客户端能够启动”；工具返回中出现标记只能验证“工具执行”。三者都不能单独代替完整任务结果。

系统实验按同一原则区分四层：

1. 源码或配置规则；
2. 用户态函数行为；
3. 真实内核路径命中；
4. 对应硬件上的性能结果。

正文中的结论必须与实际完成层级一致。

## 2. Agent 报告审计

审计对象：

- [Agent 详细报告](../../research-reports/agent-integration/implementation-and-evidence.md)
- [Agent 上层报告](../../research-reports/agent-integration/overview.md)

### 2.1 已有闭环，不再重复

| 能力 | 已有证据 | 当前可写结论 |
| --- | --- | --- |
| skill 生命周期 | [skill-lifecycle-02](results/skill-lifecycle-02.json) | 七类客户端入口建立；新增 skill 自动发现；安装源码与开发源码切换后入口随之切换；用户实体目录和外部链接保留 |
| Pi 本地模型工具任务 | [pi-formal-path-06](results/pi-formal-path-06.json) | 固定源码启动器生成临时连接配置，Pi 调用真实本地模型，`read` 工具读取合成文件，最终回答包含文件标记 |
| Pi 会话恢复 | [pi-session-resume-02](results/pi-session-resume-02.json) | 两个独立 Pi 进程复用同一会话文件，第二轮请求包含首轮历史并返回首轮 canary |
| OpenCode 普通回答与读文件 | [opencode-formal-generator-02](results/opencode-formal-generator-02.json) | 正式 OpenCode overlay 可连接真实模型并完成普通回答、`read` 工具和最终标记回答；该实验直接运行 OpenCode，不能写成统一启动器闭环 |
| 更新迁移顺序与完成标记 | 详细报告现有迁移器实验 | 成功项写标记；失败项阻止后续项；返回 75 时延期；复跑从未完成项继续 |
| CPU 资源优先级、内存归属、更新锁、Xe 函数行为和 Btrfs 用户态路径 | 系统实验现有结果 | 见第 3 节，不重复运行 |

### 2.2 报告表述需要直接修正

1. Agent 详细报告第 3.3 节没有 DSH 原生恢复实验，因此附录中“DSH 自身恢复会话的用法和已有测试见第 3.3 节”引用错误。固定源码实测只证明统一 `--session`、`--continue` 请求被拒绝。
2. 客户端对比表应把验证层级拆成“参数转换、真实窗口、真实模型、工具结果、会话恢复”，避免用“接入完成”概括不同层级。
3. OpenCode 现有完整结果是“正式 overlay → OpenCode”，没有经过 `omarchy-agent`。正文应准确写成临时连接层闭环。
4. “入口认识这个客户端”一类表述同时包含两种情况：Cline、Aider 确实只有研究入口和窗口/参数证据；Codex、DSH 的固定源码入口已存在，但真实模型或网页任务链仍需补测。报告不能用一句话合并这些情况。

### 2.3 真实缺口与补测合同

#### A01 DSH Web：从剪贴板到真实回答

现有 [dsh-omarchy-handoff-07](results/dsh-omarchy-handoff-07.json) 已证明固定源码启动真实 `dsh web`，设置权限环境，保持工作目录，把任务写入剪贴板，并启动随机监听端口。裸根路径返回 404 说明监听器已经启动，但该请求没有得到已挂载的前端。补测应等待 DSH 输出完整的 `?token=...` URL，并使用该 URL 建立浏览器会话。

补测步骤：

```text
固定源码 omarchy-agent
  → dsh web 启动并记录实际端口
  → 等待 DSH 输出完整的 ?token=... URL
  → 浏览器打开该 URL 并等待前端挂载
  → 从系统剪贴板粘贴随机 canary 任务
  → 点击提交
  → 等待模型回答
  → 读取页面文本，核对 canary 与任务答案
```

验收条件：使用 DSH 本轮输出的完整 token URL；前端与工作区选择器实际出现；输入框内容与剪贴板一致；提交后出现真实模型请求；回答包含本轮随机 canary；工作目录和长期 DSH 配置未改变。token 只在运行时使用，公开证据仅保存脱敏摘要。

#### A02 Qwen Code：正式 overlay 与文件读取工具已闭环

[qwen-final-answer-04](results/qwen-final-answer-04.json)、[qwen-final-answer-05](results/qwen-final-answer-05.json) 和 [qwen-final-answer-10](results/qwen-final-answer-10.json) 复用了正式 Qwen overlay，并把工具集合收窄到 `read_file` 与结构化输出工具。真实本地模型调用 `read_file` 读取本轮夹具，工具结果返回夹具中的随机标记；普通短任务也能按 schema 调用结构化输出工具。

文件任务的最终结构化回答没有通过验收。模型在取得正确工具结果后连续返回普通文本，没有调用 `structured_output`；Qwen Code 按 `--json-schema` 规则把任务记为执行错误。根因和分层证据见 [Qwen Code 最终回答根因与结果分层](analysis/qwen-final-answer-root-cause.md)。

报告只写“正式 overlay、真实模型和 `read_file` 工具路径闭环”，不写“最终回答闭环”。

#### A03 Cline：真实模型文件任务和原生恢复

历史 `adapter-real-cline.json` 使用本机合成固定响应服务，证明 Cline 进程、认证配置和参数传递，但没有证明真实模型完成文件任务。

补测步骤：

1. 使用既有离线 Cline 3.0.76 包和隔离 HOME；
2. 把 provider 指向现有本地模型代理；
3. 通过研究适配入口下发“读取合成文件并返回随机标记”；
4. 独立检查 Cline 事件、工具路径和最终回答；
5. 取得客户端原生会话编号，用第二个进程恢复并返回首轮 canary。

验收条件：真实模型请求成功；工具读取本轮文件；最终回答包含文件标记；第二进程的请求包含首轮历史并返回首轮 canary。

#### A04 Aider：真实文件修改和会话恢复已闭环

[aider-research-closure-06](results/aider-research-integration-check-06.json) 在隔离研究适配入口中补齐 Aider 0.86.2 的模型元数据。首轮请求进入真实本地模型，Aider 按 `whole` 编辑格式改写合成文件；独立检查确认文件内容与 SHA256 发生预期变化。第二个 Aider 进程加载同一历史文件，模型请求包含首轮 canary，最终回答准确返回该 canary。

该结果证明未声明支持客户端可以通过研究适配入口完成真实文件修改和客户端原生历史恢复。适配器属于研究增量，不能写成 Omarchy 当前源码已原生支持 Aider。

#### A05 Codex：固定源码任务与真实恢复

现有报告只有记录器参数转换。`codex-runtime-inventory-02` 已定位运行时阻塞：当前 `codex` 是 mise 懒安装包装器，本机没有已安装候选；调用版本或帮助会触发约 188 MB 下载并在完成前超时。补测必须使用隔离且完整可执行的 Codex，不修改长期 mise 与 Codex 配置：

```text
固定源码 omarchy-agent --agent codex --prompt 首轮任务
  → 真实 Codex + 本地模型
  → 取得真实会话 ID 和首轮 canary

第二个进程：固定源码 omarchy-agent --agent codex --session <ID>
  → Codex 恢复同一会话
  → 返回首轮 canary
```

非交互实验适配必须保留 Omarchy 传给 Codex 的原始参数，并单独记录把 TUI 调用转换为 `codex exec` 的实验层转换；不能把适配器本身写成产品源码行为。

验收条件：两轮都经过固定源码分支；真实模型请求成功；会话 ID 来自首轮 Codex；第二轮请求包含首轮历史并返回 canary；隔离状态目录之外没有写入。

#### A06 Herdr：安装钩子与会话关联

现有材料只有源码分析。补测在隔离配置目录运行 Omarchy 集成脚本和真实 `herdr integration install`：

```text
Omarchy 预建 Codex 配置目录
  → 名称转换并调用 Herdr 安装器
  → Herdr 写入钩子和配置
  → 合成 SessionStart 事件
  → 钩子提交 pane.report_agent_session
  → 记录 pane_id ↔ agent_session_id
```

验收条件：预建目录、钩子文件、配置项和请求字段均来自本轮隔离目录；请求同时含窗格编号与会话编号；重复安装不产生冲突配置。

#### A07 登录续接：待办只能由成功任务消费

现有 LR001—LR004 只验证合成状态和参数路由。补测在隔离状态目录运行原流程和服务替身：

1. 写入一次性待办，含客户端、工作目录和会话编号；
2. 锁内读取待办并调用真实 Pi 恢复；
3. 恢复成功后消费该待办；
4. 模拟启用失败，确认同一待办保留；
5. 并发写入新待办，确认旧任务完成时不会清除新待办。

验收条件：成功任务恰好消费一次；失败任务保留；并发新待办保留；真实 Pi 返回保存的 canary。

## 3. 系统报告审计

审计对象：

- [系统详细报告](../../research-reports/system-optimizations/implementation-and-evidence.md)
- [系统上层报告](../../research-reports/system-optimizations/overview.md)

### 3.1 已完成，不再重复

| 能力 | 已有结果 | 可写结论 |
| --- | --- | --- |
| CPUWeight 与 Nice | [CPU 性能对齐](../../system-optimization-studies/cpu-scheduling/foreground-background-results.md)、[Nice 补测](../../system-optimization-studies/cpu-scheduling/group-and-task-priorities.md) | 已分别统计前台、两个后台、总吞吐、固定工作量完成时间和空闲 CPU 使用；正式汇总采用算术平均数 |
| 内存预算归属 | [内存归因](../../system-optimization-studies/memory-management/resource-boundaries-and-reclaim.md) | 限制需要落到真正执行分配的服务；程序运行时内存也计入阈值 |
| 更新可靠性 | [更新上层说明](../../system-optimization-studies/updates-and-recovery/configuration-migrations/behavior-overview.md) | 锁、迁移失败续跑、完成标记写入故障和入口守卫已经覆盖 |
| Xe 回收控制逻辑 | [回收上层说明](../../system-optimization-studies/gpu-memory-management/xe-reclaim/behavior-overview.md) | 请求字段交接、近期活跃保护、压力失败解除和全保护停止扫描已有函数级对照 |
| Btrfs 解码数据路径 | [存储归因](../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/source-analysis.md) | 用户态真实 libzstd 已验证输出正确性和不同请求形态下省去的目标复制量 |
| NVIDIA 显式搬运代价 | [NVIDIA 驻留成本](../../system-optimization-studies/gpu-memory-management/nvidia-transfer-costs/analysis.md) | 可说明显式往返搬运成本，不能替代 Intel Xe 补丁实测 |
| BORE 开关初步测量 | `omarchy-cpu-bore-off/on.json` | 同一 Omarchy 内核已做开关测量；负载是单 CPU 顺序计算，不能回答重负载下前台响应 |

### 3.2 需要修正的明确错误

1. 系统详细报告开头的“恢复旧系统后”应改为“从迁移前快照取回旧系统内容后”。现有实验没有从启动菜单进入快照系统。
2. 系统上层报告的 AMD PerfOpt 解释错误。源码行为是对满足条件的 APU 重新挂接身份域、关闭 ATS/PRI/PASID/SVA 等能力并设置 PerfOpt 位；不是“缓存设备地址、减少重复 DMA 映射”。
3. 系统上层报告的“低权重模型”实验实际使用 Python 合成计算任务。应写“采用 Omarchy 模型策略参数的低权重任务”。
4. 系统详细报告仍使用旧中位数 CPU 表。已有三角色算术平均数结果，应直接重算并替换，不需要重跑实验。

### 3.3 需要专用环境的真实缺口

#### S01 BORE 与调度补丁

已有 BORE 开关记录不重复。新实验使用同一内核、同一 VM 快照和相同负载，仅切换 BORE：两个后台持续计算进程与一个周期前台短任务共同竞争。记录前台平均、P95、P99、完成率，两个后台各自吞吐和固定工作量完成时间，以及总吞吐。开关顺序采用 ABBA，多轮随机化并在每轮读回 `sched_bore`。

该实验必须在可丢弃专用 VM 中执行，结束后恢复原设置。0151—0154 等内核补丁需要同一源码基线的补丁前后内核，不能用不同版本的 Omarchy 与 Arch 代替。

#### S02 Intel Xe 真实回收

当前虚拟机只有 VirtualBox 显卡，没有 Xe 驱动。实验需要真实 Intel Xe GPU，并使用同一源码基线的补丁前后内核。负载同时包含可直接丢弃 BO、需要备份的 BO 和近期活跃 BO；通过 tracepoint 或补充计数器记录扫描数、保护数、解除保护数、搬运字节、分配延迟和任务完成时间。

#### S03 Btrfs 与交换补丁真实内核路径

现有 libzstd 实验验证算法和复制量。真实内核实验需要同一 Btrfs 数据集和同一内核基线的补丁前后版本，记录路径命中、CPU 时间、内存带宽、解压吞吐和尾延迟。交换补丁需要可丢弃 VM，固定工作集、swap 设备和压力曲线，记录 major fault、PSI、换入延迟和前台任务延迟。

#### S04 快照启动恢复

现有测试覆盖菜单参数生成和快照保留名单。真实恢复需要专用 VM：创建快照、写入 canary、修改系统内容、从启动菜单进入指定快照，核对根子卷、canary 和启动日志。该实验涉及重启和启动项，只能在明确允许的专用环境执行。

#### S05 NVIDIA 模块交付闭环

源码已经说明 Omarchy 同时构建匹配模块并签名。完整实验需要在可丢弃机器或 VM 中构建内核与模块包，核对包依赖和签名，再执行升级、重启和模块加载，确认 `modinfo` 的 vermagic、签名者和运行内核一致。当前主机不修改驱动、内核或启动项。

## 4. 执行顺序

当前环境已完成 Qwen 工具路径和 Aider 文件修改/恢复验收。其余安全补测按以下顺序推进：

1. Cline 真实模型和恢复；
2. Codex 固定源码和恢复；
3. Herdr 隔离钩子；
4. 登录续接生命周期；
5. DSH Web 浏览器提交。

需要专用环境：

1. BORE 竞争负载；
2. 同基线内核补丁 A/B；
3. Intel Xe 真实回收；
4. 快照启动恢复；
5. NVIDIA 模块构建、升级和加载。

## 5. 回写规则

每项实验完成后，先读取结构化结果和原始证据，再更新报告。正文只写通过下列验收的能力：

- 任务的目标结果由独立检查器确认；
- 实验路径与报告声称的 Omarchy 路径相同；
- 失败首轮与修复复测分开记录；
- 不用脚本中的笼统 `ok=true` 代替业务验收；
- 不把函数测试写成真实硬件性能；
- 不把客户端自身能力写成 Omarchy 独有能力。