# Omarchy 的 Agent 与本地 LLM 集成：系统优化与社区实测

## 结论

**社区已经有人在 Omarchy 上实际运行“Agent + 本地 LLM”。** 现有公开材料至少覆盖三种形态：

1. Codex 连接本机 Ollama，实际会话记录包含 `qwen3-coder:30b` 和 21,037 个本地模型 token。
2. 本地 Agent 在 Omarchy 虚拟机中调用本机模型，模型读取 Omarchy skill 后完成主题切换，耗时约2分钟。
3. OpenCode 运行在无独立显卡的 Omarchy 笔记本上，模型推理由局域网 GPU 主机完成；发布者报告可同时运行多个 Agent 会话。

Omarchy 4.6 增加了比“安装 Ollama，再手写 Agent 配置”更完整的系统层。它把模型选择、下载、运行隔离、启动与停止、Agent 连接、局域网共享、用量归类和资源优先级连成一条流程。**模型推理、Agent 工具调用和上下文能力仍由模型运行时与 Agent 客户端提供；Omarchy 优化的是部署、接入和系统共存。**

本报告把两类证据分开使用：Omarchy 4.6 发布说明和公开仓库用于说明当前产品能力；本地固定源码提交 `58a8c6aec092c4dd92fce019d941d0dc63794209` 用于逐行核对启动器、资源配置、用量采集和测试。完整的 `omarchy-local-ai` 证据快照用于分析模型目录与运行引擎；它没有 Git 元数据，因此不推断提交号。

```text
普通 Arch 上的常见手工流程

选择模型 -> 判断显存/内存是否够 -> 安装 Ollama/llama.cpp
        -> 下载模型 -> 配置服务地址和密钥 -> 修改 Agent 配置
        -> 管理进程 -> 处理端口/权限 -> 自己限制资源

Omarchy 4.6 托管流程

omarchy models use best text
        |
        +-> 按硬件和实测记录选择模型
        +-> 下载固定版本的权重和运行镜像
        +-> 在受限容器中启动模型服务
        +-> 生成本机接口、密钥和 Pi 连接层
        +-> 本地模型未运行时先预热，再打开 Agent
        +-> 在面板中启动、停止、更新、共享和查看状态
```

## 1 Omarchy 相比普通 Arch 增加了什么

### 1.1 从“用户选择模型”改为“系统按硬件推荐”

Arch 提供软件包、容器和系统服务等基础能力，但不会根据机器硬件为编码 Agent 选择本地模型。用户通常需要自己比较模型大小、量化版本、上下文长度、显存和内存。

Omarchy 的 `omarchy-local-ai` 提供模型目录。每个配方记录模型权重、固定版本的运行镜像、支持的 GPU、上下文方案、内存峰值和采样参数；推荐表再根据硬件类别与已保存的性能测量选择模型。用户可以运行：

```bash
omarchy models use best text
```

系统完成“列出适配模型、选择推荐项、下载并启动”的连续操作。这个改进减少了本地模型部署中最容易出错的硬件匹配和版本组合工作。

### 1.2 把模型服务器放入受限容器

Podman 是 Linux 上运行容器的工具。普通 Arch 用户也能自行使用 Podman；Omarchy 的增量是为本地模型统一生成限制条件。

模型以普通用户身份运行在无外网的 Podman 容器中。容器根目录和模型目录只读，移除全部 Linux capabilities（进程的额外系统权限），启用 `NoNewPrivileges`，只开放配方允许的 GPU 等设备。模型接口只发布到本机回环地址，并要求密钥；容器不挂载 Agent 工作区和用户主目录。

```text
Agent 工作区                          模型容器
代码、文档、工具                    推理运行时 + 模型权重
      |                                  |
      +---- 本机受认证的模型请求 -------->|

模型容器看不到：用户主目录、Agent 工作区、互联网
模型容器获得：允许的模型文件、指定 GPU、受限启动参数
```

这项设计解决的是模型运行时的权限边界。Agent 仍可按自身权限读写项目；模型服务器只负责接收推理请求。

### 1.3 让本地模型成为可直接启动的 Agent 后端

Omarchy 的一键本地模型入口当前主要接入 Pi。Pi 是可连接不同模型、读写文件并调用工具的终端 Agent。用户运行 `omarchy agent --local-model <recipe>` 后，Omarchy会执行以下过程：

```text
用户选择模型
    |
检查模型服务是否运行
    | 否
显示加载过程并启动模型
    |
读取 Omarchy 生成的 Pi provider、模型名和扩展
    |
以启动参数传给 Pi，不改写 Pi 的长期配置
    |
Pi 使用本地模型执行 Agent 任务
```

模型启动器、Agent 热键和默认 Agent 都能指向本地模型。其他兼容 OpenAI 接口的 Agent 也可以连接模型地址和密钥，但需要该客户端支持相应接口和工具调用格式。

### 1.4 把模型生命周期纳入系统界面

Omarchy 为本地模型提供 `list`、`use`、`start`、`stop`、`status`、`update`、`logs`、`share` 和 `pair` 等操作。Agent 面板显示下载、加载、停止、内存不足和错误日志状态；本地模型还可以成为默认 Agent 后端。

它还处理两个常见维护问题：

1. 系统更新不会直接重启正在服务 Agent 的模型。模型有新版运行时或权重时，面板单独提示更新。
2. 模型可以通过 Tailscale 提供给用户自己的其他机器；轻量终端运行 Agent，会话和工具留在终端，推理交给有 GPU 的主机。

### 1.5 让满负载模型给交互程序让出资源

本地模型满负载时会持续占用 CPU、存储和内存。Omarchy 把模型服务放入 `app-models.slice`。slice 是 systemd 的资源分组，可为一组进程设置 CPU 等资源优先级。

Omarchy 为模型组设置 `CPUWeight=20`，普通交互应用所在组使用权重100；模型服务同时使用 `Nice=10`、较低的 I/O 优先级和 `OOMScoreAdjust=500`。发生资源竞争时，浏览器、终端和编辑器优先获得 CPU 与 I/O；没有竞争时，模型仍可使用空闲 CPU。

官方合并记录中的测试使用64线程模型负载和16线程交互突发任务。同一个交互任务在没有模型竞争时需要395 ms；模型占满CPU并与交互任务同等竞争时增加到1,098 ms；Omarchy降低模型服务的CPU优先级后降至613 ms，比同等竞争时缩短44%。本项目独立CPU实验在三轮持续竞争中测得：前台CPU份额平均从50.25%提高到84.01%，前台吞吐提高65.29%；两个后台任务吞吐分别下降65.82%和68.29%，总吞吐变化为+0.76%。

### 1.6 统一识别本地模型的使用记录

Omarchy 的 Agent 面板会读取 Codex、Pi 和 OpenCode 的会话记录。它根据 provider 和接口地址区分云订阅与自托管模型：回环地址、私网地址、链路本地地址、局域网主机名，以及 Ollama、LM Studio、llama.cpp、vLLM 等已知运行时，都归入本地使用。

这解决了一个实际错误：早期面板曾把 Codex 连接 Ollama 的 token 算到 Codex 云订阅中。社区提供的真实记录中，`qwen3-coder:30b` 产生21,037个 token，云端模型产生31,580个 token；修复后两部分分别归类。

## 2 哪些能力不是 Omarchy 发明的

| 能力 | 原有提供者 | Omarchy 的具体增量 |
| --- | --- | --- |
| 本地模型推理 | Ollama、LM Studio、llama.cpp、vLLM 等 | 提供硬件匹配目录、固定运行组合和统一生命周期 |
| Agent 读写文件、执行命令 | Pi、Codex、OpenCode 等 Agent 客户端 | 统一启动入口、skills、默认模型和本地模型连接 |
| 容器隔离 | Podman、Linux namespace 和权限机制 | 为模型生成固定限制，并纳入安装与状态管理 |
| CPU、I/O与OOM优先级 | Linux 和 systemd | 自动把本地模型放入低优先级资源组 |
| 局域网模型接口 | OpenAI兼容接口、Tailscale、SSH | 在模型管理和Agent选择中接入共享与配对 |
| 会话与token记录 | 各Agent客户端 | 跨客户端读取记录，并区分云订阅与本地推理 |

因此，Omarchy 的特点不是新的推理算法，而是把原本分散的组件做成面向 Agent 的系统工作流。

## 3 社区实际部署与测试

### 3.1 Codex + Ollama：有真实会话记录

GitHub issue #12031 来自实际 Omarchy 机器。用户把 Codex 作为 Agent 前端，Ollama 提供本地 `qwen3-coder:30b`。其面板记录包含：

```text
本地 Ollama / qwen3-coder:30b    21,037 tokens
Codex 云模型                     31,580 tokens
合计                             52,617 tokens
```

这证明 Codex 在 Omarchy 上连接本地 Ollama 并产生了实际会话。该材料主要验证“Agent 能调用本地模型”和“Omarchy可统计本地用量”，没有提供任务正确率、生成速度或工具调用成功率。

### 3.2 本地 Agent + 本机模型：完成一次系统操作

一名社区用户在16 GB M5 MacBook的 Omarchy 虚拟机中运行 `Qwen3.6-35B-A3B Q4_K_M`。模型文件约22 GB，由基于 llama.cpp 的 BigMoeOnEdge 从SSD流式加载。用户把 Omarchy skill 提供给本地 Agent，并提交“让桌面呈现80年代风格”的任务。

公开结果显示，Agent读取skill、检查已有主题、选择Retro 82并切换，约2分钟完成。这是“本地模型读取Omarchy系统知识并执行工具”的直接案例；任务较短，未形成可重复的编码基准。

### 3.3 OpenCode + 局域网模型：终端与推理解耦

另一名用户在无独立GPU的 ThinkPad T480 上运行 Omarchy 和 OpenCode。OpenCode会话保存在T480，模型请求通过一个 OpenAI兼容地址发往局域网或远端GPU主机：家中双RTX 5090运行Qwen3.8-27B，办公室四张RTX PRO 6000运行DeepSeek V4 Flash。

```text
ThinkPad T480                         GPU主机
Omarchy + OpenCode                   Qwen / DeepSeek
会话、代码、工具调用   --模型请求-->  推理
                    <--生成结果--
```

发布者报告在5090主机上同时运行多个Agent会话时没有明显排队。该案例验证了“Omarchy作为Agent终端，模型放在另一台机器”的部署形态；路由系统来自第三方 Autonomous Grid，不是Omarchy的实现。

### 3.4 OpenCode + Ollama：也有工具调用兼容失败

OpenCode issue #7083 的用户在 Omarchy 和RTX 4070 Ti上测试 Ollama，模型包括Qwen2.5-Coder 7B/32B和CodeLlama 34B。模型能够返回工具调用JSON，但OpenCode没有继续执行工具；切换云模型后相同项目能正常生成AGENTS.md。

这个案例说明“模型接口能返回文字”不等于“Agent工作流完整可用”。本地模型必须正确遵循客户端的工具调用协议，模型能力和运行时兼容性会直接影响结果。Omarchy 4.6 的模型目录、配方和启动后接口检查减少部署组合错误，但Agent任务质量仍取决于所选模型。

## 4 对灵玑 OS 的借鉴

值得借鉴的是一条完整的系统链，而不是单独预装 Ollama：

1. 建立带硬件条件、内存峰值、上下文和实测速度的模型目录。
2. 用受限容器运行模型，不向推理服务挂载用户主目录和工作区。
3. 为不同Agent生成临时连接层，避免直接改写各客户端的长期配置。
4. 把模型启动、预热、错误、日志、更新和共享纳入统一状态管理。
5. 为模型服务设置低于交互应用的资源优先级，并测量前台响应与模型吞吐的代价。
6. 将云订阅、本机模型和局域网模型的用量分别记录。
7. 验收时至少测试一次真实工具调用，不能只检查模型是否能回复文本。

## 5 来源

### Omarchy源码与官方材料

- [Omarchy 4.6.0发布说明](https://github.com/omacom/omarchy/releases/tag/v4.6.0)
- [Omarchy AI手册源码](../../source-snapshots/omarchy/58a8c6aec092/manual/17-ai.md)
- [omarchy-agent启动器](../../source-snapshots/omarchy/retrieved-8d379aa85890/bin/omarchy-agent)
- [omarchy-local-ai模型引擎](https://github.com/omacom/omarchy-local-ai)
- [本地模型引擎安全与状态约定](../../source-snapshots/omarchy-local-ai/retrieved-74c18833a637/docs/engine.md)
- [本地模型资源隔离PR #20095](https://github.com/omacom/omarchy/pull/20095)
- 本地固定源码：[仓库内固定源码](../../source-snapshots/omarchy/58a8c6aec092/README.md)，提交 `58a8c6aec092c4dd92fce019d941d0dc63794209`

### 社区部署记录

- [Codex + Ollama真实会话及用量记录，Omarchy issue #12031](https://github.com/omacom/omarchy/issues/12031)
- [本地模型用量分类设计与真实汇总，Omarchy issue #12033](https://github.com/omacom/omarchy/issues/12033)
- [16 GB MacBook上的本地Agent系统操作](https://www.reddit.com/r/omarchy/comments/1xx3019/my_16_gb_macbook_runs_a_22_gb_model_and_i_asked/)
- [Omarchy/OpenCode连接局域网GPU模型](https://www.reddit.com/r/LocalAIServers/comments/1vzplp5/i_code_with_qwen3827b_on_my_potato_t480/)
- [Omarchy上OpenCode/Ollama工具调用失败，OpenCode issue #7083](https://github.com/anomalyco/opencode/issues/7083)

