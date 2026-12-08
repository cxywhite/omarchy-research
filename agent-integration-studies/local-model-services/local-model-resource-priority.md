# Omarchy 本地模型资源优先级：模型满载时先保证 Agent 与交互程序响应

## 1 结论

**Omarchy 的改进是把本地模型明确划为可让路的后台服务。** 普通 Arch 安装 Podman、Ollama 或 llama.cpp 后，模型进程通常继承启动位置的默认资源规则。Omarchy 4.6 为所有托管本地模型增加专用资源组，并同时降低 CPU、磁盘 I/O 和内存不足时的保留优先级：

```ini
Slice=app-models.slice
CPUWeight=20
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=7
OOMScoreAdjust=500
```

这些参数由 Linux 内核和 systemd 执行。Omarchy 的系统增量是识别“本地模型应在竞争时给终端、浏览器、编辑器和 Agent 工具让路”，为模型建立统一服务命名与资源组，再把一组固定参数应用到每个托管模型。

官方实机记录显示，同一个16线程交互突发任务在没有模型竞争时需要395 ms。64线程模型占满CPU并与交互任务同等竞争时，任务耗时增加到1,098 ms；Omarchy降低模型服务的CPU优先级后，模型继续运行，任务耗时降至613 ms，比同等竞争时缩短44%。本项目在单核固定负载上复现同一CPU策略：前台CPU份额从50.25%提高到84.01%，前台吞吐提高65.29%；两个后台任务的持续吞吐分别下降65.82%和68.29%。这组策略通过降低后台模型的处理速度，让用户正在操作的程序更快获得CPU。

来源：[Omarchy 模型资源组](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/app-models.slice#L1)、[模型服务参数](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf#L1)、[官方 PR #20095](https://github.com/omacom/omarchy/pull/20095)。

## 2 普通 Arch 与 Omarchy 的差别

Arch Linux 提供 Linux 内核、systemd、Podman 和推理引擎软件包。管理员可以手工创建 cgroup（资源组）、设置 nice 值或编写 systemd 单元，但发行版不会自动判定某个进程是“本地模型”，也不会统一替所有 Agent 后端设置让路规则。

```text
普通 Arch 手工部署

Agent ──请求──> Ollama / llama.cpp / Podman
                   |
                   `─ 继承启动位置的默认 CPU、I/O、OOM 规则
                      管理员自行决定是否分组、选什么参数

Omarchy 托管部署

Agent ──请求──> omarchy-agent-local-model-<模型>.service
                           |
                           +─ 统一进入 app-models.slice
                           +─ CPU 组权重 20
                           +─ 服务进程 Nice 10
                           +─ I/O 使用 best-effort 低优先级
                           `─ 内存耗尽时提高模型被回收的顺序
```

改动前，Omarchy 的模型服务直接运行在 `app.slice`，使用 `CPUWeight=100`、`Nice=0` 及默认 I/O、OOM 优先级，与交互应用直接竞争。PR #20095 新增 `app-models.slice` 和服务前缀 drop-in；前缀配置会匹配所有 `omarchy-agent-local-model-*.service`。这使新模型配方无需重复编写资源参数。

`app-models.slice` 仍位于 `app.slice` 下面，因此模型仍属于应用范围，也继续处在 Omarchy 为 `app.slice` 设置的 systemd-oomd 处置范围。systemd-oomd 是读取 Linux 压力统计并按策略终止资源组的用户态服务。

来源：[PR 变更说明](https://github.com/omacom/omarchy/pull/20095)、[应用组 OOM 策略](../../source-snapshots/omarchy/58a8c6aec092/default/systemd/user/app.slice.d/10-oomd.conf#L1)。

## 3 四项参数分别解决什么问题

### 3.1 `CPUWeight=20`：先在组之间分 CPU

`CPUWeight` 是 systemd 对 Linux cgroup v2 CPU 权重的配置入口。它在同级资源组同时需要 CPU 时决定相对份额；没有竞争者时，低权重组仍可使用空闲 CPU。

Omarchy 把模型组设为20，普通应用的默认权重为100。这里的20与100是相对权重，不是20%的硬上限。浏览器、终端和模型下面还可能有多层资源组，实际份额由同级组及层级共同决定。

```text
app.slice
|
+-- 交互应用 scope（默认权重100）
|
`-- app-models.slice（权重20）
    +-- 模型A服务
    `-- 模型B服务

有竞争：模型组先让出较多 CPU
无竞争：模型组继续使用空闲 CPU
```

来源：[模型组配置](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/app-models.slice#L1)、[systemd 资源控制说明](../../source-snapshots/systemd/2a622db7ddbe/man/systemd.resource-control.xml#L187)。

### 3.2 `Nice=10`：模型任务在 CPU 调度时继续让路

`Nice` 是 Linux 任务的 CPU 调度优先级。普通任务通常为0，数值越大越谦让。Omarchy 为模型服务统一设置10，使模型的运行线程在同一调度竞争中低于普通交互任务。

`CPUWeight` 先表达“模型组与其他应用组”的关系，`Nice` 再表达“模型任务本身”的调度优先级。两者组合，使模型服务即使出现多个工作线程，也保持后台角色。

### 3.3 I/O 优先级：模型加载权重时让出磁盘

`IOSchedulingClass=best-effort` 把模型放入尽力服务类，`IOSchedulingPriority=7` 是该类的最低优先级。模型启动时需要读取数 GiB 到数十 GiB 权重；这组参数让终端、编辑器和其他普通 I/O 在磁盘竞争时优先处理。

I/O 优先级由 Linux I/O 调度路径执行。Omarchy 做的是把相同策略自动应用到全部托管模型服务。正式性能验收应分别记录模型冷启动时间、交互文件读写延迟、磁盘吞吐和所用 I/O 调度器。

### 3.4 `OOMScoreAdjust=500`：内存耗尽时优先牺牲模型

OOM 是系统内存耗尽。Linux 内核的 OOM killer 会选择进程终止以释放内存；`OOMScoreAdjust` 会调整进程的候选评分，正值越大越容易被选中。Omarchy 给模型服务设置500，使模型比普通交互程序更适合作为释放内存的对象。

这与 systemd-oomd 是两条相关但不同的路径：内核 OOM killer 使用进程评分；systemd-oomd 根据压力策略处理资源组。Omarchy 把模型放在 `app.slice` 之下，同时保留应用范围的 systemd-oomd 管理。

来源：[模型服务四项参数](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf#L5)、[应用组 OOM 策略](../../source-snapshots/omarchy/58a8c6aec092/default/systemd/user/app.slice.d/10-oomd.conf#L14)。

## 4 具体场景：前台 Agent 与两个后台模型同时工作

假设前台 Agent 正在读取仓库、运行检查，后台模型A与模型B持续推理。三者被限制在同一逻辑 CPU 上，便于观察竞争关系。

```text
前台：Agent 工具任务       Nice 0，普通应用组
后台A：本地模型服务        Nice 10，模型组权重20
后台B：本地模型服务        Nice 10，模型组权重20
```

本项目使用相同整数运算模拟三项 CPU 工作。每个计算块的工作量相同；三轮结果用算术平均数汇总。

### 4.1 持续竞争八秒

| 指标 | 普通组权重100、后台Nice10/10 | Omarchy参数：组权重20、后台Nice10/10 | 变化 |
| --- | ---: | ---: | ---: |
| 前台 CPU 份额 | 50.25% | 84.01% | +33.76个百分点 |
| 前台吞吐 | 1.410百万次/秒 | 2.331百万次/秒 | +65.29% |
| 后台A吞吐 | 0.658百万次/秒 | 0.225百万次/秒 | -65.82% |
| 后台B吞吐 | 0.683百万次/秒 | 0.217百万次/秒 | -68.29% |
| 三项合计吞吐 | 2.752百万次/秒 | 2.773百万次/秒 | +0.76% |

总吞吐基本相近，工作分配发生明显改变。前台获得更多 CPU，两个模型服务在前台忙碌期间主动让路。

相同计算块的平均耗时也显示同一结果：前台从35.32 ms降到21.46 ms；后台A从75.75 ms增到206.29 ms；后台B从72.44 ms增到204.30 ms。

### 4.2 每项任务固定完成1,000万次运算

| 角色 | 普通组权重100 | Omarchy参数组权重20 | 变化 |
| --- | ---: | ---: | ---: |
| 前台完成时间 | 6.778秒 | 3.892秒 | -42.58% |
| 后台A完成时间 | 9.720秒 | 9.520秒 | -2.06% |
| 后台B完成时间 | 9.857秒 | 9.444秒 | -4.19% |
| 全部任务完成 | 9.857秒 | 9.586秒 | -2.75% |

后台在持续竞争阶段更慢，但前台完成后退出，释放的 CPU 被后台继续使用。因此固定总工作量实验中，两个后台最终完成时间没有增加。这个结果说明资源优先级适合交互任务具有突发性、后台推理可以随后追赶的个人电脑场景。

实验依据：[CPU 性能对齐报告](../../system-optimization-studies/cpu-scheduling/foreground-background-results.md)、[三角色完整指标](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/analysis/per-role-metrics.md)、[60份原始来源校验](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/validation/calculation-audit.json)。

## 5 官方实机测试说明什么

PR #20095 在 `cph-b395` 上运行64线程模型负载，再执行16线程交互突发任务：

```text
无模型竞争                    395 ms
模型与交互任务同组          1,098 ms
模型进入低权重专用组          613 ms
```

低优先级模型组把竞争造成的额外等待从703 ms降到218 ms，交互任务相对同组竞争缩短44.17%。613 ms仍高于395 ms空闲基线，因为模型仍在使用CPU；策略目标是降低争用造成的交互延迟，而不是让竞争消失。

官方记录使用真实多线程饱和负载，本项目实验使用固定单核合成运算。两组证据分别说明多核交互突发与可复算的三角色分配结果，方向一致：模型负载越满，专用低权重组越能改善前台响应。

来源：[PR #20095 测试原文](https://github.com/omacom/omarchy/pull/20095)。

## 6 配置如何进入已有系统

Omarchy 的迁移脚本先确认资源组和服务 drop-in 已由设置包安装，再让用户级 systemd 重新加载配置。若模型正在运行，脚本提示用户重启模型以应用新优先级，不会在推理过程中强制重启服务。

```text
设置包提供 slice 与 drop-in
          |
迁移脚本检查文件存在
          |
systemctl --user daemon-reload
          |
已有模型正在运行？
    +-----+-----+
   是           否
提示稍后重启    新启动模型直接采用新规则
```

这一步体现了 Omarchy 的生命周期衔接：资源策略不是一份孤立示例配置，而是随系统升级进入所有托管模型，同时避免中断当前推理。

来源：[资源策略迁移](../../source-snapshots/omarchy/58a8c6aec092/migrations/1795600968.sh#L1)。

## 7 技术归属

| 能力 | 原有提供者 | Omarchy 的具体工作 |
| --- | --- | --- |
| CPU 组权重 | Linux cgroup v2、systemd | 新建统一模型子组并选择权重20 |
| 进程 nice 值 | Linux 调度器、systemd | 给全部托管模型服务统一设置10 |
| I/O 优先级 | Linux I/O 调度、systemd | 模型服务固定为best-effort类优先级7 |
| 内核 OOM 候选评分 | Linux OOM killer | 模型服务固定增加500，优先释放模型 |
| 压力下终止应用组 | Linux PSI、systemd-oomd | 模型保留在app.slice的管理范围内 |
| 已有系统升级 | systemd重载、包安装 | 检查配置、重载用户管理器、运行中模型只提示不强制重启 |

因此，这项工作是 Omarchy 的系统级资源策略与集成优化。底层调度机制来自 Linux/systemd；Omarchy 自己完成的是服务识别、统一分组、参数组合、安装迁移和与模型生命周期的连接。

## 8 对灵玑 OS 的借鉴与验收指标

灵玑 OS 可以把本地模型定义为独立系统服务类别，并同时验收用户体验和后台代价：

1. **前台 Agent 指标**：工具调用总耗时、首 token 时间、终端输入延迟、编辑器文件读取P95。
2. **每个模型服务指标**：生成 token/秒、首 token 时间、CPU时间、冷启动时间、固定提示集完成时间。
3. **整机指标**：总CPU吞吐、磁盘交互延迟、内存压力PSI、交换量、OOM时被终止对象。
4. **竞争结束后的追赶能力**：前台任务退出后，模型恢复吞吐所需时间与整批任务完成时间。
5. **真实工具调用验收**：模型不仅返回文字，还要让 Agent 成功读取隔离目录、调用工具、写入预期结果并由独立程序核对。

建议以三组对照建立参数：默认同组、仅模型分组、模型分组加进程/I/O/OOM参数。每组至少重复三轮，分别报告前台、每个后台服务和整机总量。这样能够判断交互收益来自哪一层配置，也能看到模型吞吐、加载速度和内存处置的代价。

## 9 证据索引

- [固定 Omarchy 源码：模型组](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/app-models.slice)
- [固定 Omarchy 源码：模型服务参数](../../source-snapshots/omarchy/58a8c6aec092/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf)
- [固定 Omarchy 源码：迁移脚本](../../source-snapshots/omarchy/58a8c6aec092/migrations/1795600968.sh)
- [固定 Omarchy 源码：应用 OOM 范围](../../source-snapshots/omarchy/58a8c6aec092/default/systemd/user/app.slice.d/10-oomd.conf)
- [官方合并记录与实机数字](https://github.com/omacom/omarchy/pull/20095)
- [本项目 CPU 完整指标报告](../../system-optimization-studies/cpu-scheduling/foreground-background-results.md)
- [每角色平均值、范围与分位数](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/analysis/per-role-metrics.md)
- [原始记录校验](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/validation/calculation-audit.json)