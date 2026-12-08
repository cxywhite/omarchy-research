# Omarchy 本地模型统一生命周期：从一次部署到持续可用

## 结论

**Omarchy 的系统增量，是把本地模型从“用户自己维护的一个推理进程”变成“系统能够选择、安装、启动、验收、连接 Agent、观察、更新、停止和共享的受管服务”。** Linux、systemd、Podman、Tailscale 和 OpenAI 兼容接口提供底层能力；Omarchy 编写模型目录、状态文件、命令入口、服务生成器、验收逻辑、失败恢复和 Agent 连接流程，把这些能力连成一个生命周期。

最直观的差别是：普通 Arch 用户用 Ollama 或 Podman 部署模型时，需要自己回答“选哪个模型、端口有没有冲突、服务是否真的加载了目标模型、Agent 如何连接、更新失败后如何恢复”等问题。Omarchy 用一组命令和一个状态模型处理这些步骤。

```text
普通 Arch / 手工 Podman

选模型 -> 下载权重 -> 写容器参数 -> 写 systemd unit -> 启动
  |          |              |               |             |
用户判断   用户校验磁盘     用户处理设备/密钥   用户维护服务     用户测试接口

Omarchy 托管流程

omarchy models use best text
        |
        +-> 机器画像与目录选型
        +-> 固定版本权重、镜像与文件校验
        +-> 生成每模型独立的 Quadlet unit
        +-> 等待模型健康
        +-> 检查“无密钥拒绝、有密钥成功、模型身份正确”
        +-> 保存 manifest 与观测数据
        +-> 状态面板、Agent overlay、日志和共享入口同时更新
```

这里的 **Quadlet** 是 Podman 提供的 systemd 配置格式，用声明文件生成用户服务。**manifest** 是 Omarchy 保存的模型安装清单，记录实际使用的 recipe、runtime、镜像、权重文件、GPU、上下文和观测结果。

## 1 普通 Arch 与 Omarchy 的工作量差别

普通 Arch 可以安装 Ollama、llama.cpp、Podman 和 systemd，但 Arch 不会为编码 Agent 自动生成以下工作流。Omarchy 把这些步骤收进 `omarchy models`：

| 阶段 | 普通 Arch / 手工 Ollama、Podman | Omarchy 增加的处理 |
| --- | --- | --- |
| 选型 | 用户比较模型、量化、上下文和内存 | 按机器画像筛选 recipe，并说明不适配原因 |
| 下载 | 用户下载权重和镜像 | 固定 revision 与镜像摘要，续传、校验、展示进度 |
| 服务定义 | 用户写命令、端口、设备、挂载和密钥 | 每个模型生成独立 Quadlet unit、稳定端口和受限容器参数 |
| 启动 | 用户启动进程并观察日志 | 串行进行内存准入，等待 systemd 报告健康 |
| 服务验收 | 用户手工请求接口 | 自动检查认证、响应和实际模型身份 |
| Agent 接入 | 用户编辑不同客户端的长期配置 | 为 Pi 生成启动时 overlay；启动 Agent 前先预热模型 |
| 状态 | 用户分别查进程、容器和日志 | 统一输出安装、下载、加载、运行、停止、失败和更新状态 |
| 更新 | 用户自己判断权重、镜像和参数差异 | 比较 manifest 与新目录，只下载变化项，保留原运行状态 |
| 失败恢复 | 用户找回旧 unit、旧镜像和旧参数 | 新配置验收失败时恢复旧 unit；原服务曾运行则重新启动 |
| 停止 | 用户停止服务并判断是否有人在用 | 可保留正在被 Agent 或远端请求使用的模型，并释放权重缓存 |
| 共享 | 用户配置网络、TLS、密钥和远端客户端 | 用 Tailscale、SSH 配对和受认证代理发布模型，纳入同一状态 |

这套生命周期属于 **Omarchy 的系统编排与策略优化**。模型推理算法、容器机制、服务管理和虚拟专网仍分别来自模型运行时、Podman、systemd 与 Tailscale。

源码依据：[Omarchy 命令入口](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-models#L3)、[本地模型手册](../../source-snapshots/omarchy/58a8c6aec092/manual/17-ai.md#L96)、[生命周期引擎入口](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6667)。

## 2 一条完整的模型上线流程

以文本模型 `example-model` 为例，用户执行：

```bash
omarchy models use example-model
```

系统依次完成以下动作：

```text
[1] 读取 catalog 与机器画像
       |
       +-- 不兼容 --> 直接说明 GPU、内存或运行时原因
       |
       v
[2] 锁住模型管理操作
       |
       +-- 防止两个 start/use 同时通过内存检查
       v
[3] 下载缺失权重 + 拉取固定镜像
       |
       +-- 权重与镜像可并行获取
       +-- 中断后复用已经完整取得的文件
       v
[4] 生成候选 manifest 与 Quadlet unit
       |
       +-- 内存暂时不足 --> 保存为“已安装、已停止”
       v
[5] 启动候选服务并等待健康
       |
       v
[6] 接口验收
       +-- 无密钥必须 401/403
       +-- 有密钥必须 200
       +-- /v1/models 必须返回 example-model
       |
       +-- 失败 --> 恢复旧 unit 和旧运行状态
       v
[7] 预热并记录加载时间、内存、GPU 占用
       |
       v
[8] 提交新 manifest、刷新状态与 Pi 模型列表
```

关键改进是“**先验收候选服务，再提交新配置**”。下载完成不代表上线完成；模型需要同时通过 systemd 健康状态、认证检查和模型身份检查。只有这些步骤成功后，新的 manifest 才成为当前安装。

源码依据：[互斥锁与 manifest](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L3741)、[`use` 主流程](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L3994)、[下载与激活](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4114)、[接口验收](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2662)。

## 3 下载与安装：下载完成和模型可运行分开处理

Omarchy 把权重文件和推理镜像视为两个独立输入。缺少两者时，引擎可以同时下载权重并拉取容器镜像；任一侧失败会停止另一侧。模型文件按固定 revision 展开，下载后校验大小与哈希，再组装成不可变 fileset。

**fileset** 是一组已核验模型文件的版本标识。更新时，新旧 fileset 可以暂时并存；新版本成功上线后，manifest 指向新的 fileset。这使旧配置在候选服务验收失败时仍有恢复依据。

内存不足不会把成功下载的模型误报为失败。首次安装发现当前空闲内存不够时，Omarchy仍保存 unit 与 manifest，并把模型标为停止状态。用户停止其他模型后再执行：

```bash
omarchy models start example-model
```

这项处理把“已经取得模型”和“现在有资源运行模型”分开，避免几十 GiB 下载因为临时内存竞争而重做。

源码依据：[文件校验与 fileset](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L1656)、[并行拉取与安装](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4114)、[内存不足时保存停止态](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4196)。

## 4 启动：每个模型有独立服务、端口与状态

Omarchy 为每个 recipe 生成独立用户服务，例如：

```text
omarchy-agent-local-model-example-model.service
127.0.0.1:<稳定端口>/v1
```

不同模型可以在内存允许时并行运行。稳定端口由 recipe 分配并保存，Agent 重启后不需要重新发现地址。生成的 unit 带有容器健康探针、启动超时、失败重启和启动/停止回调；回调把结果写入统一状态文件。

systemd 提供服务启动、停止、重启和日志机制；Podman Quadlet 把容器变成 systemd 用户服务。Omarchy 的增量是根据 recipe 生成精确 unit，为每个模型分配稳定端口，并把服务事件转成面板可读的模型状态。

源码依据：[unit 生成与健康探针](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2049)、[稳定端口](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2260)、[启动等待](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L3926)。

## 5 两层验收：服务健康与 Agent 工具调用

Omarchy 当前源码完成的是第一层“模型服务验收”：

1. 服务没有密钥时必须拒绝请求。
2. 带正确密钥时必须正常响应。
3. OpenAI 兼容模型列表必须包含目标 recipe；图像和音乐 runtime 则检查各自的模型就绪状态。

```text
错误端口上的旧服务       -> 模型身份不匹配 -> 拒绝提交
没有真正启用认证的服务   -> 匿名请求成功   -> 拒绝提交
模型仍在加载或启动失败   -> 健康检查失败   -> 恢复旧配置
```

第二层应是“Agent 适配验收”：让 Pi、Codex、OpenCode 等客户端实际调用一次文件或命令工具，并核对结果。服务能返回文字，只证明推理接口通；真实工具调用还会经过模型的工具协议、Agent 的解析和执行器。Omarchy 当前 `post_start_checks` 没有执行这一层。

灵玑 OS 可以把两层组合成模型准入门槛：

```text
服务验收通过
   |
   v
Agent 在隔离测试目录读取 input.txt
   |
   v
调用写文件工具生成 output.txt
   |
   v
独立校验脚本检查内容和退出状态
   |
   +-- 成功：标记“可用于该 Agent”
   +-- 失败：保留模型服务，但不进入该 Agent 的推荐目录
```

源码依据：[服务接口验收](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2641)、[Pi overlay 输出](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6610)、[Omarchy Agent 启动器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent#L344)。

## 6 Agent 启动前预热与临时连接

模型已安装但未运行时，`omarchy agent --local-model <recipe>` 先调用 warmup。warmup 读取统一状态：模型已经加载就立即继续；模型正在加载就接着等待；模型停止则启动它，并用历史加载时间展示进度。启动完成后才打开 Agent。

随后 Omarchy 生成模型连接信息，并作为启动参数传给 Pi：

```text
用户：omarchy agent --local-model example-model
                     |
                     +-> omarchy-models-warmup example-model
                     |      └-> 等待 active/running
                     |
                     +-> omarchy-models overlay pi example-model
                     |      ├-> extension 路径
                     |      ├-> provider 名
                     |      └-> model 名
                     |
                     └-> pi --extension ... --provider ... --model ...
```

连接只作用于这一次启动，不改写 Pi 的长期配置。固定 Omarchy 源码的统一启动器当前明确调用 Pi overlay；本地引擎证据快照还实现了 OpenCode 与 Qwen overlay 生成函数，但固定启动器没有在本地模型分支调用它们。因此主流程应表述为“托管入口直接接入 Pi”，其他客户端属于引擎具备连接生成能力或可按 OpenAI 兼容接口手工接入。

源码依据：[预热脚本](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-models-warmup#L13)、[Agent 本地模型分支](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent#L344)、[overlay 生成器](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6607)。

## 7 状态：把进程状态翻译为用户可理解的模型状态

`omarchy models status --json` 汇总 manifest、systemd 服务、安装进度、更新差异、错误原因、端点、上下文和资源观测。面板读取同一个 `status.json`，因此命令行和图形入口看到的是同一组状态。

```text
用户操作         统一状态
--------         --------
开始下载   ->    installing / downloading
加载权重   ->    activating / loading
通过健康检查 ->  active / running
用户停止   ->    deactivating / stopping -> inactive
异常退出   ->    failed + 最后错误 + 日志入口
目录变化   ->    update: weights / runtime / settings
```

状态写入使用独立文件锁。一个较早开始的状态采集不能覆盖较晚操作已经写入的新状态。每次状态刷新还会同步 Pi 扩展和远端共享信息。

源码依据：[统一状态写入](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4647)、[`status` 命令](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4788)、[面板生命周期测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/local-models-test.sh#L10)。

## 8 停止：正在使用的模型可以被保护

普通 `stop` 会停止目标服务、记录释放内存所需时间，并要求内核尽快回收空闲权重页。`stop --unless-used` 增加使用状态判断：Agent 进程可以通过共享文件锁持有模型；共享代理在一次已认证远端请求期间也持有模型，并记录最近使用它的远端机器。

```text
后台节省内存任务：omarchy models stop --unless-used
                         |
             +-----------+-----------+
             |                       |
       没有 Agent/远端使用       正被 Agent 或远端使用
             |                       |
           停止                    保持运行
```

Agent 崩溃或正常退出后，标准输入关闭，共享锁自动释放，不会永久把模型标为使用中。这是 Omarchy 建立在文件锁和 systemd 之上的生命周期策略。

源码依据：[停止与释放](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4931)、[模型 hold](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4966)、[共享请求 hold](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L5902)。

## 9 模型更新：下载新版本时旧服务继续工作

`omarchy models update` 比较已保存 manifest 与新 catalog，将变化分为 runtime、weights 和 settings。未变化的文件继续复用。更新下载阶段不会先停止旧服务；进入激活阶段后才重启该模型，因此旧服务在下载新权重和镜像期间继续处理请求。

```text
旧模型运行中
     |
     +---- 新权重/镜像下载 ----> 旧模型仍服务
                                  |
                            候选文件准备完成
                                  |
                         停旧服务、启候选服务
                                  |
                    +-------------+-------------+
                    |                           |
              验收成功                     验收失败
                    |                           |
          保存新 manifest              恢复旧 unit 并重启
```

更新还保留原运行状态：更新前停止的模型在更新完成后会再次停止；更新前运行的模型则运行新版本。更新属于维护动作，不会改变用户最后选择的默认本地模型。

这不是容器运行时自动提供的事务更新。Omarchy 自己保存旧 unit 文本、原运行状态和旧 manifest，并组织“下载、短暂切换、验收、提交或回退”的顺序。

源码依据：[更新命令](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4843)、[候选服务激活与回退](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L3940)、[文件集提交](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4196)。

## 10 系统更新：目录刷新与模型重启解耦

Omarchy 系统更新通过包分发新的模型目录和引擎。已经设置的模型继续使用 manifest 中保存的 runtime、权重、参数和 unit；系统更新本身不执行 `omarchy models update`，也不自动重启模型。面板比较新 catalog 与旧 manifest 后显示单独的模型更新入口。

这项设计避免系统包更新在 Agent 任务进行中切换模型。用户明确执行模型更新时，才进入上一节的短暂停服与回退流程。

引擎还可以修复旧 unit 的回调路径和旧的会话顺序配置。修复写入下一次启动使用的 unit；当前运行的模型继续沿用其启动时已经加载的配置。

```text
omarchy update
   |
   +-> 新 catalog / 新引擎到达
   +-> 当前模型继续按旧 manifest 和已加载 unit 运行
   +-> status 显示“runtime / weights / settings 有更新”

用户稍后执行 omarchy models update
   |
   +-> 才切换模型版本
```

源码依据：[手册中的更新语义](../../source-snapshots/omarchy/58a8c6aec092/manual/17-ai.md#L108)、[unit 回调修复](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L3883)、[更新差异展示](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4788)。

## 11 日志：把“安装失败”和“模型运行失败”放在同一入口

`omarchy models logs <recipe>` 先显示最近一次简短错误，再依次读取：

1. 后台安装或更新 transient unit 的 journal；
2. 模型服务 unit 的 journal；
3. 双机模型另一台机器上的 Podman 日志。

**journal** 是 systemd 收集的服务日志。Omarchy 的增量是知道一个模型生命周期涉及哪些本机与远端 unit，并按 recipe 汇总到一个命令，避免用户分别查 systemd、Podman 和 SSH 远端。

源码依据：[日志汇总](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6620)、[后台 setup unit](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L4074)。

## 12 共享与配对：远端模型进入同一生命周期视图

Tailscale 是把用户设备组成加密私有网络的工具。Omarchy 用 `share` 把本机模型通过 Tailscale Serve 暴露给自己的其他机器；`pair` 通过 SSH 取得对端主机名、接口地址和模型密钥，并把对端模型加入网络状态与 Pi 模型列表。

```text
GPU 主机                                  轻量终端
omarchy models share model-a             omarchy models pair gpu-box
        |                                         |
本机受认证代理 + Tailscale Serve  <---->  保存对端 key 与模型清单
        |                                         |
跟踪成功请求和最近客户端                  Pi 选择 gpu-box/model-a
```

共享代理只把已设置为共享的 recipe 转发到其稳定回环端口；认证成功的请求才计为“正在使用”。远端模型离线、加载、运行或停止会进入同一网络状态。Omarchy 没有发明 Tailscale 或 SSH，它增加了模型发布、密钥交换、使用跟踪和 Agent 列表同步。

源码依据：[共享命令](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L5682)、[共享代理](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L5730)、[配对命令](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6271)。

## 13 归因：哪些是现有机制，哪些是 Omarchy 的优化

| 层次 | 现有提供者 | Omarchy 的具体工作 |
| --- | --- | --- |
| 推理服务 | llama.cpp、vLLM 等 runtime | 固定 runtime 与 recipe 组合，统一生成启动参数 |
| 模型与镜像分发 | Hugging Face、OCI registry、Podman | 固定版本、校验、续传、并行进度和 fileset 提交 |
| 服务管理 | systemd | 每模型生成 unit、状态回调、错误归类和统一命令 |
| 容器服务 | rootless Podman、Quadlet | 生成受限容器、稳定端口、健康探针和设备映射 |
| 私有网络 | Tailscale、SSH | 模型共享、配对、密钥交换和远端状态汇总 |
| Agent 客户端 | Pi 等 | 启动前预热与临时 overlay，不改客户端长期配置 |
| 生命周期可靠性 | 文件锁、原子文件写入等 Linux 能力 | 设计串行准入、候选验收、运行状态保持和失败回退 |

因此可以准确称为 Omarchy 特点的是：**以 Agent 使用为目标的本地模型统一生命周期和状态编排**。其中“旧服务下载期间继续运行、候选失败恢复旧 unit、系统更新不自动重启模型、按真实使用保护模型不被停止”是明确的流程优化。底层推理、容器、systemd 和网络能力属于集成的现有技术。

## 14 已有源码测试覆盖

本地测试脚本覆盖了以下生命周期路径：

1. 面板只接受合法生命周期状态，损坏状态文件不会覆盖最近一次有效状态。
2. 安装、加载、运行、停止和失败会显示不同状态。
3. 后台安装缺少 Podman 组件时使用系统安装入口；认证取消会停止设置流程。
4. 安装完成与移除会同步模型启动器。
5. 分享前检查 SSH 服务；停止分享不触发安装流程。
6. 状态写入、共享模型清单与远端离线状态按模型更新。

本专题完成的是源码核对，没有在当前 Windows 宿主上启动 Omarchy 虚拟机。虚拟机部署安全门的独立报告已经确认：当前宿主可用内存低于 Omarchy 虚拟机配置，并且另一台对照虚拟机正在运行，因此本轮没有恢复虚拟机或下载模型。

测试依据：[Omarchy 本地模型 Shell 测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/local-models-test.sh#L10)、[omarchy-local-ai 引擎测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh)、[虚拟机部署安全门](../../research-archive/deployment-planning/vm-feasibility.md)。

## 15 对灵玑 OS 的借鉴

灵玑 OS 可以按以下顺序建设本地模型生命周期：

1. **模型目录与机器画像。** 先确定可运行组合，再允许下载。
2. **不可变部署清单。** 保存权重 revision、镜像摘要、启动参数、设备和上下文。
3. **每模型独立服务。** 给每个模型稳定端口、服务名、健康探针和状态回调。
4. **候选上线与回退。** 下载期间保持旧服务；候选通过认证和模型身份检查后才提交。
5. **Agent 临时连接。** 在启动参数中注入 provider、endpoint、key 和 model，减少客户端配置污染。
6. **使用感知停止。** 后台释放内存时保留正在被本机 Agent 或远端请求使用的模型。
7. **系统升级与模型更新分离。** 系统更新只刷新目录和程序，模型切换由独立操作触发。
8. **真实工具调用验收。** 针对每个“模型 × runtime × Agent”组合，在隔离目录执行读文件、写文件和结果校验；只有完整成功才进入 Agent 推荐目录。

可以把最终状态设计成两层：

```text
服务状态：installed -> loading -> healthy -> failed
Agent适配：untested  -> text-ok -> tool-call-ok -> recommended
```

这样，“服务已经运行”和“模型可以可靠完成 Agent 工作”不会被同一个绿色状态混在一起。

## 16 版本与证据范围

本专题使用两类本地证据：

- Omarchy 固定源码目录：提交 `58a8c6aec092c4dd92fce019d941d0dc63794209`，其 `version` 文件为 `4.0.0.alpha`；报告引用该快照中的命令包装、Agent 启动器、手册和测试。
- `omarchy-local-ai` 证据快照：保存了完整引擎、目录、文档和测试，但本地归档没有 Git 元数据；报告只把它作为归档时点的源码事实，不给它推断提交号。

固定 Omarchy 启动器的本地模型分支直接使用 Pi。引擎证据快照包含 Pi、OpenCode 和 Qwen overlay 生成器；这些生成器在该快照中存在，不代表固定 Omarchy 启动器已经为三者提供同等的一键入口。

