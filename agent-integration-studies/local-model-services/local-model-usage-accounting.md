# Omarchy 如何判断本地模型到底用了多少：跨 Agent 客户端统一统计

## 1 这项功能解决什么问题

**一句话说明：无论用户从 Codex、Pi 还是 OpenCode 发起任务，Omarchy 都按“模型实际在哪台机器运行”统计用量，避免把本地模型算成云订阅，也避免同一段会话历史被重复计算。**

Agent 客户端是用户与模型交互、调用文件或命令工具的程序，例如 Codex、Pi 和 OpenCode。它们可以连接云模型，也可以连接用户电脑或局域网 GPU 主机上的模型。

模型用量通常以 token 记录。token 是模型处理文本时使用的计量单位；输入、输出和缓存分别产生不同的 token 记录。Omarchy 将不同客户端留下的记录汇总到同一个面板，让用户直接看到：

1. Codex 等云订阅实际用了多少；
2. 本机和局域网模型实际用了多少；
3. 哪个模型、哪一天、哪些会话产生了用量；
4. 同一会话经过分支、恢复或工具循环后是否被重复统计。

```text
用户发出任务
    |
    v
Agent 客户端
Codex / Pi / OpenCode
    |
    v
模型接口：请求发到哪个地址、使用哪个 provider 和模型
    |
    +------------------+-------------------+
    |                  |                   |
    v                  v                   v
云服务             本机模型            局域网模型主机
Codex 等           127.0.0.1           10.x / 192.168.x / gpu-box
    |                  |                   |
    +------------------+-------------------+
                       |
                       v
            Omarchy 读取客户端会话记录
            识别实际推理位置并消除重复记录
                       |
                       v
        云订阅用量 / 本地模型用量 / 第三方服务用量
```

这里的“推理”指模型真正执行计算并生成结果。Agent 客户端负责发送请求和调用工具，模型服务器负责推理；二者可能在同一台电脑，也可能分布在两台机器上。

## 2 场景一：Pi 和 OpenCode 都调用同一台本机模型

### 2.1 请求实际怎样流动

下面是一个由源码规则支持的合成示例。用户在同一台电脑上运行 Ollama，并加载 `qwen3-coder:30b`。Ollama 是本地模型运行时，负责加载模型并提供 HTTP 接口。Pi 和 OpenCode 是两个不同的 Agent 客户端，都连接本机 Ollama。

```text
Pi ------------------+
                     |
                     +--> http://127.0.0.1:11434
                     |           |
OpenCode ------------+           v
                          本机 Ollama
                          qwen3-coder:30b
                          在本机 CPU/GPU 上推理
```

Omarchy 分别读取两类客户端记录：

- Pi 把会话保存为逐行 JSON 记录；
- OpenCode 把会话保存到 SQLite 数据库。SQLite 是保存在单个文件中的嵌入式数据库，适合记录会话和消息。

两份记录都包含 provider `ollama` 和模型 `qwen3-coder:30b`。Omarchy 把 `ollama` 识别为本地运行时，因此两次请求都归入 **Local models**，再按同一个模型名汇总。

```text
示例数值

Pi 请求：       输入 100 + 输出 20  = 120 tokens
OpenCode 请求： 输入 200 + 输出 30  = 230 tokens
                                      -----------
Local / qwen3-coder:30b                350 tokens
```

这里是两次不同的真实请求，所以两个客户端的 token 都应保留。Omarchy 消除的是会话分支复制出的同一条历史记录，而不是把不同客户端发出的请求合并成一次。

### 2.2 用户能得到什么

用户不需要分别打开 Pi 的会话文件和 OpenCode 数据库。面板直接显示 `qwen3-coder:30b` 的合计用量，还可以按日期和会话查看本地模型使用情况。

这对系统管理有三项直接作用：

1. 能看出本地模型是否真正被多个 Agent 使用；
2. 能比较本地模型与云模型的使用比例；
3. 更换本地模型后，可以观察实际任务是否转移到新模型。

源码依据：[本地模型 collector](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-local#L72)、[Pi 会话读取](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py#L957)、[OpenCode 数据库读取](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py#L1260)。

## 3 场景二：Agent 在笔记本上，模型在局域网 GPU 主机上

### 3.1 轻量终端与推理主机分开

用户可以在 Omarchy 笔记本上运行 Codex、Pi 或 OpenCode，把模型请求发送到局域网中的 GPU 主机。例如：

```text
Omarchy 笔记本                         局域网 GPU 主机

Pi / OpenCode                          qwen3-coder
会话、项目文件、工具调用               模型权重与推理
      |                                     ^
      +---- http://192.0.2.10:8000/v1 -------+
```

请求从笔记本上的 Agent 客户端发出，模型计算发生在 `192.0.2.10`。Omarchy 将回环地址、私网地址、链路本地地址和常见局域网主机名识别为用户控制的硬件，因此这类请求也归入 **Local models**。

常见判断结果如下：

```text
http://127.0.0.1:11434/v1       -> 本机模型
http://192.0.2.10:8000/v1        -> 局域网模型
http://gpu-box:8080/v1           -> 局域网模型
http://server.home:11434/v1      -> 局域网模型
https://api.openrouter.ai/api/v1 -> OpenRouter 云服务
```

如果 Pi 或 OpenCode 的会话只保存 provider 名称，没有保存地址，用户可把自建网关登记为本地 provider：

```json
{"providers":["homelab","my-gateway"]}
```

Omarchy 配对机器上的模型使用 `omarchy-local-<host>` 名称，也进入同一本地模型归类。

### 3.2 为什么这个结果有用

这项归类让系统分清“任务在哪台设备发起”和“推理在哪台设备完成”。用户可以在无独立显卡的笔记本上保留会话与工具环境，把大模型放到另一台 GPU 主机，同时在一个面板中看到这部分自托管用量。

它还可以帮助定位路由错误。例如，用户希望请求进入局域网模型，但统计持续出现在某个云 provider 下，就可以检查 Agent 的模型地址和 provider 配置。

源码依据：[自托管地址判断](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py#L1547)、[地址归属判断](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py#L1575)、[用户登记与配对机器 provider](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-local#L123)。

## 4 场景三：Codex 作为前端，本机 Ollama 实际完成推理

### 4.1 社区真实问题

社区用户使用 Codex 作为 Agent 客户端，同时把一部分请求发给本机 Ollama。旧统计器看到会话来自 Codex，就把本地模型与 Codex 云模型一起显示在 Codex 页：

```text
修复前的 Codex 页

qwen3-coder:30b   21,037 tokens   <- 本机 Ollama 完成
云端模型           31,580 tokens   <- Codex 云端完成
---------------------------------------------------
合计               52,617 tokens   <- 全部显示为 Codex 用量
```

Omarchy 后续读取 Codex 会话中的 provider 和模型路由，把数据拆分为：

```text
Codex 云订阅                  Local models
31,580 tokens                 21,037 tokens
       \                       /
        +---- 合计 52,617 ----+
```

总量没有改变，改变的是归属。用户仍然使用 Codex 界面，但 `qwen3-coder:30b` 的模型计算发生在本机，所以 21,037 token 归入 Local models。

社区依据：[Codex 把 Ollama 用量算入订阅的问题 #12031](https://github.com/omacom/omarchy/issues/12031)、[Local models 页设计与实机拆分 #12033](https://github.com/omacom/omarchy/issues/12033)。

### 4.2 Omarchy 怎样识别

Codex rollout 是 Codex 保存的一份会话事件记录。其中：

1. `session_meta` 记录本轮使用的 provider；
2. `turn_context` 记录模型；
3. `token_usage_record` 记录一次响应的 token。

provider 是客户端用于标识模型来源或路由的名称。Omarchy 结合 provider 和模型接口地址判断实际归属。

下面是简化记录：

```json
{"type":"session_meta","payload":{"model_provider":"box"}}
{"type":"turn_context","payload":{"model":"qwen3-coder:30b"}}
{"type":"token_usage_record","payload":{"usage":{"input_tokens":9000,"output_tokens":900}}}
```

若 Codex 配置中的 `box.base_url` 指向 `http://192.0.2.10:8000/v1`，9,900 token 归入 Local models。若地址指向 OpenRouter、DeepSeek 等已知云服务，则进入对应服务的统计。

源码依据：[Codex 记录扫描](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-local#L257)、[Codex 路由归属](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py#L2973)、[不同 Codex 路由的分区测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/agent-usage-partition-test.sh#L1380)。

## 5 Omarchy 怎样避免重复计算

### 5.1 会话分支复制的历史只算一次

Agent 可以从已有会话创建分支。分支会复制父会话的历史，如果直接把两个文件相加，同一回复会计算两次。

Pi 和 OMP 使用以下身份识别同一回复：

- 有 `responseId` 时，使用 provider、`responseId` 和时间；
- 其他带消息 id 的记录，使用消息 id 和时间；
- prompt 的副本跟随实际回答它的回复。

prompt 是用户主动输入的一次任务或问题。模型在完成一个 prompt 时可能多次调用工具并继续推理；这些步骤产生的 token 都保留，但 prompt 数仍为 1。

```text
用户输入一次
   |
模型请求 1：决定调用工具  ---- token 计入
   |
工具返回
   |
模型请求 2：整理最终回答  ---- token 计入
   |
结果：prompt = 1，两个模型请求的 token 全部保留
```

源码依据：[Pi 消息身份与去重键](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py#L808)、[Pi/OMP 跨分支扫描](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py#L957)。

### 5.2 OpenCode 按 fork 时间排除复制记录

<p style="font-size: 1.2em; font-weight: 700;">fork 是从已有会话创建新分支。Omarchy 排除 fork 创建前从父会话复制来的消息，只统计分支创建后的新请求。</p>

**源码如何实现。** 对新版 OpenCode 数据库，统计器把消息记录与分支会话连接，读取分支来源和分支创建时间：消息时间早于分支创建时间时跳过，等于或晚于创建时间时保留。对旧版数据库，统计器比较消息 JSON 中的原始创建时间与新会话创建时间，使用相同规则排除复制历史。迁移后同时出现在新旧消息表中的同一条记录，再按消息 ID 去重。

```text
父会话：问题 A -> 回答 A
                 |
                 +---- fork ----> 复制的问题 A / 回答 A：不重复统计
                                  新问题 B / 回答 B：正常统计
```

源码依据：[OpenCode 只读扫描与 fork 排除](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py#L1260)、[OpenCode fork 测试夹具](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/agent-usage-shared-test.sh#L769)。

### 5.3 云 provider 与 Local models 只领取一次

<p style="font-size: 1.2em; font-weight: 700;">Omarchy 为 Codex、OpenRouter、DeepSeek、Ollama Cloud、Qwen 等建立专用统计器。Local models 只接收这些专用统计器之外的自托管请求。</p>

**源码如何实现。** Local models 维护 `CLAIMED_PROVIDERS` 集合，记录已经由专用统计器领取的 provider 标识。分类时先从本地候选中排除这些标识，再接收本机回环地址、私网地址、配对主机，以及 Ollama、llama.cpp、LM Studio、vLLM 等本地运行时的记录。分区测试逐项检查每个 provider 只进入一个统计器，并核对全部统计器的 token 总和与有效输入一致。

两个具体例子：

```text
provider=ollama, model=qwen3-coder:30b -> Local models
provider=ollama, model=glm-4.6:cloud   -> Ollama Cloud
```

带 `:cloud` 或 `-cloud` 标签的模型由 Ollama 云端执行，因此归入 Ollama Cloud。源码测试还会检查：即使用户把一个云 provider 名称写进本地配置，也只能由云 provider 的统计器领取一次。

源码依据：[Codex 统计器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-codex)、[OpenRouter 统计器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-openrouter)、[DeepSeek 统计器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-deepseek)、[Ollama Cloud 统计器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-ollama)、[Qwen 统计器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-qwen)、[Local models 的 provider 分区](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-local#L81)、[provider 只归一处的测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/agent-usage-partition-test.sh#L1176)。

## 6 统计结果怎样进入面板

collector 是 Omarchy 编写的用量采集脚本。每个 collector 负责一类归属，例如 Codex、OpenRouter 或 Local models，并输出相同格式的 JSON 记录。

```text
Codex / Pi / OpenCode 等原始会话
              |
              v
各客户端读取器：读出时间、模型、provider、token、消息身份
              |
              v
归属规则：云订阅 / 第三方服务 / 本机或局域网模型
              |
              v
去重：会话分支、重复回复、工具循环中的 prompt
              |
              v
collector 输出统一 JSON
              |
              v
Omarchy 面板显示日期、模型、会话、prompt 和 token
```

普通刷新可复用 20 秒内的扫描结果，避免面板和后台更新同时重复读取大量会话。只刷新账户限额时可复用 15 分钟；用户强制刷新时重新扫描。

若某一会话来源本轮未能完整读取，这次结果不会写入扫描缓存，下次刷新会重新读取。更新器只有在 collector 成功输出合法 JSON 后才替换面板记录，并限制同时运行两个 collector，减少集中扫描对前台程序的影响。

源码依据：[缓存时间与完整扫描条件](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py#L51)、[用量更新器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-update#L7)、[面板读取统一记录](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/Main.qml#L6)。

## 7 普通 Arch 已有什么，Omarchy 增加了什么

Arch Linux 提供文件系统、Python、SQLite 和软件包环境。Codex、Pi、OpenCode 等客户端各自保存会话，Ollama、llama.cpp 和 vLLM 等运行时各自提供模型接口。用户可以手工读取这些记录。

Omarchy 在此基础上增加以下系统规则和源码实现：

1. **跨客户端读取。** 用共享解析器读取 Codex rollout、Pi/OMP JSONL 和 OpenCode SQLite；Kimi Code、Qwen Code、Hermes、Mistral Vibe 复用各自读取器。
2. **按实际推理位置归类。** 回环、私网、链路本地和局域网主机归入 Local models；已知云端点归入对应 provider。
3. **统一识别常见本地运行时。** 会话没有地址时，根据 Ollama、LM Studio、llama.cpp、vLLM、LocalAI 等 provider 名称判断。
4. **只归一处。** 云 provider 优先领取自己的记录，Local models 接收自托管补集。
5. **跨分支去重。** 根据消息身份、响应身份、父会话和 fork 时间排除复制历史。
6. **统一输出。** 每个 collector 输出同一 JSON 结构，面板自动发现记录并汇总。
7. **缓存与失败处理。** 完整扫描才进入缓存，合法 JSON 才替换面板记录。

```text
普通 Arch 手工方式

Pi 文件 --------> 用户自己看
OpenCode DB ----> 用户自己查
Codex rollout --> 用户自己分析
各客户端数字彼此分开

Omarchy 增加的系统层

各客户端记录 -> 统一读取 -> 判断实际推理位置 -> 去重 -> 一个面板展示
```

底层文件、SQLite、网络地址和锁由 Linux 及各应用提供。Omarchy 的系统优化是归属规则、跨客户端读取器、去重测试、更新器和统一展示流程。

源码依据：[collector 设计说明](../../source-snapshots/omarchy/58a8c6aec092/docs/agent-usage-collectors.md)、[本地模型 collector](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-local)、[共享解析模块](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py)。

## 8 源码测试怎样确认没有漏算或重复

Omarchy 的分区测试为每类客户端和 provider 写入带唯一标记的 token，然后运行所有 collector，检查每个标记最终出现在哪里。

```text
给一条测试 token 指定预期归属
              |
              v
运行全部 collectors
              |
     +--------+---------+-----------+
     |                  |           |
出现 1 次且归属正确   出现 2 次    没出现或归属错误
通过                 重复统计     漏算或错误归类
```

测试覆盖以下重点：

1. 每个已声明 provider 的 token 只由对应 collector 计算一次；
2. Pi 和 OpenCode 分支复制的历史不重复计算；
3. 所有 collector 的 token 总和等于测试输入的有效 token；
4. Codex 指向 OpenAI、Z.ai、OpenRouter、DeepSeek、Qwen、Ollama Cloud 和本地 GPU 主机时，分别进入正确归属；
5. 一个 Codex 会话从云模型切换到本地模型后，每个 prompt 跟随实际回答它的模型。

源码依据：[分区测试总断言](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/agent-usage-partition-test.sh#L830)、[Codex 云模型与本地模型切换测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/agent-usage-partition-test.sh#L2415)、[共享读取器测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/agent-usage-shared-test.sh#L1)。

## 9 对灵玑 OS 的借鉴

灵玑 OS 可以采用相同的核心原则：**统计实际执行推理的模型服务，而不是只统计用户打开了哪个 Agent 客户端。**

建议保留以下统一记录：

```text
一次模型用量记录
├─ Agent 客户端：Codex / Pi / OpenCode
├─ 会话与消息身份：用于去重
├─ provider 与模型：说明请求走哪条路
├─ 模型接口地址：判断本机、局域网或云服务
├─ 输入、输出和缓存 token
├─ 实际归属：云订阅 / 第三方服务 / 自托管模型
└─ 发生时间：用于按天和周期汇总
```

实现顺序可以是：

1. 先为主要 Agent 客户端建立只读解析器；
2. 再建立统一的本机、局域网和云端点分类规则；
3. 为每个云 provider 声明归属范围，Local models 接收剩余自托管请求；
4. 用消息身份和 fork 关系去除复制历史；
5. 用“所有 collector 合计等于有效输入”同时检查漏算和重复；
6. 将用量统计与模型适配验收配合使用：用量记录说明请求确实发生，真实工具调用测试说明 Agent 完成了任务。

## 10 主要源码与公开材料

- [本地模型 collector](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-local)
- [共享 collector 解析与归属模块](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/collectors.py)
- [collector 设计说明](../../source-snapshots/omarchy/58a8c6aec092/docs/agent-usage-collectors.md)
- [跨 collector 分区测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/agent-usage-partition-test.sh)
- [共享读取器与缓存测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/agent-usage-shared-test.sh)
- [用量更新器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent-usage-update)
- [面板数据入口](../../source-snapshots/omarchy/58a8c6aec092/shell/plugins/agents/Main.qml)
- [Codex 与 Ollama 归因错误 #12031](https://github.com/omacom/omarchy/issues/12031)
- [Local models 页设计与实机 token 拆分 #12033](https://github.com/omacom/omarchy/issues/12033)

本地固定源码提交：`58a8c6aec092c4dd92fce019d941d0dc63794209`。
