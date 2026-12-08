# Omarchy 的 Agent 临时连接层：一次启动连接一个本地或配对模型

## 1 结论

Omarchy 的“Agent 临时连接层”解决的是一个具体问题：本地模型服务已经启动后，怎样让 Agent 客户端在**本次启动**中准确连接目标模型，同时保留用户原有的长期配置。

它增加了五步系统协作：

1. **统一模型目标。** 模型引擎把本机模型或配对机器模型整理成同一组字段：服务地址、认证文件、模型名、上下文长度、输出上限和输入类型。
2. **按客户端生成连接配置。** Pi 得到 TypeScript 扩展，OpenCode 得到 provider JSON，Qwen Code 得到供启动器读取的连接 JSON。
3. **按模型隔离临时文件。** 每个模型使用独立 overlay 文件。两个模型同时启动时，不会在 Agent 读取配置前互相覆盖。
4. **把配置注入本次进程。** 当前 Omarchy 统一启动器调用 Pi，并追加 `--extension`、`--provider`、`--model`；它不改写 Pi 的长期模型选择。
5. **连接前处理生命周期。** 本机模型未运行时先执行 warmup；`主机/模型`形式的配对模型直接使用远端端点和该主机的认证文件。

`overlay` 在本报告中指**启动时叠加配置**：它只为一次 Agent 启动补充模型连接参数。OpenAI 兼容接口是常见的 HTTP 请求格式，本身来自模型服务和客户端生态；Omarchy 的增量是把模型状态、端点、认证和不同客户端的配置方式自动接起来。

```text
普通手工接入
模型服务地址 + 模型名 + API Key
        │
        ├─ 手工写 Pi 配置
        ├─ 手工写 OpenCode 配置
        └─ 手工写 Qwen Code 配置

Omarchy 临时连接层
选择 recipe 或 host/recipe
        │
        ▼
检查模型状态 ── 本机未运行 ──→ warmup
        │
        ▼
生成统一目标
{endpoint, key file, model, context, output cap, inputs}
        │
        ├─→ Pi extension
        ├─→ OpenCode provider JSON
        └─→ Qwen launch JSON
        │
        ▼
只注入本次 Agent 进程
```

## 2 一次完整启动示例

假设用户已经设置模型 `qwen-fast`，执行：

```bash
omarchy agent --local-model qwen-fast
```

当前源码实际走下面这条路径：

```text
命令参数
  │
  ├─ use_local=true
  └─ local_model=qwen-fast
          │
          ▼
统一启动器把 Agent 选为 Pi
          │
          ▼
omarchy models status --json
          │
          ├─ active/running ───────────────┐
          │                                │
          └─ 未运行 → omarchy-models-warmup│
                                           ▼
omarchy models overlay pi qwen-fast
          │
          ├─ 第1行：overlay 文件路径
          ├─ 第2行：provider = omarchy-local
          └─ 第3行：model = qwen-fast
                                           │
                                           ▼
pi --extension <overlay> --provider omarchy-local --model qwen-fast
```

模型引擎为本机模型生成的统一目标类似：

```text
provider      = omarchy-local
base_url      = http://127.0.0.1:<稳定端口>/v1
key_path      = ~/.config/omarchy/agent-local/key
model         = qwen-fast
ctx           = 该 recipe 的上下文长度
max_tokens    = 服务端允许的输出上限
input         = [text] 或 [text, image]
```

端口不是每次随机选择。引擎从 `11435` 开始为 recipe 保存稳定端口映射，所以同一个模型再次启动仍使用同一地址。首次需要认证时，引擎生成随机密钥并把文件权限设为 `0600`，仅当前用户可读。

源码依据：[统一启动器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent#L37)、[本地模型引擎：端点与认证](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L219)、[本地模型引擎：目标转换](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6397)。

## 3 Omarchy 如何适配不同 Agent

模型引擎已经实现 Pi、OpenCode 和 Qwen Code 三种 overlay 生成器。三者连接的是同一模型服务，但客户端接受配置的方式不同，因此不能共用一份配置文件。

| Agent 客户端 | 客户端原有能力 | Omarchy 生成什么 | 认证怎样传入 | 当前统一启动器是否调用 |
| --- | --- | --- | --- | --- |
| Pi | 可通过扩展注册 provider，并在启动时指定 provider 和 model | TypeScript provider 扩展 | 扩展保存读取密钥文件的命令，不保存密钥正文 | **是** |
| OpenCode | 可通过配置定义 OpenAI 兼容 provider | provider JSON | `apiKey` 使用文件引用 | 当前 `--local-model` 路径未调用 |
| Qwen Code | 可通过参数指定 OpenAI 兼容地址和模型，通过环境变量接收密钥 | 含地址、模型、限制和 `keyFile` 的 JSON | 启动器读取 `keyFile` 后设置环境变量 | 当前 `--local-model` 路径未调用 |

当前版本的实际产品路径是“本地模型统一在 Pi 中打开”。OpenCode 和 Qwen Code 的生成器属于模型引擎已实现的客户端适配能力；当前 `omarchy-agent` 只调用 `overlay pi`。这一区分能避免把“引擎能够生成”写成“统一启动器已经提供入口”。

源码依据：[overlay 生成器](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6528)、[当前 Pi 注入路径](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent#L361)、[官方手册](../../source-snapshots/omarchy/58a8c6aec092/manual/17-ai.md#L118)。

### 3.1 Pi：扩展注册完整模型能力

Pi 是可扩展的终端 Agent 客户端。Omarchy 不只传入服务地址，还把模型能力写入临时扩展：

```text
模型名称          → Pi 模型选择器显示名称
上下文长度        → contextWindow
输出上限          → maxTokens
是否接收图片      → input
本地推理费用      → 0
服务地址          → baseUrl
认证文件          → apiKey 读取命令
```

生成的扩展结构可简化为：

```typescript
pi.registerProvider("omarchy-local", {
  apiKey: "!cat -- ~/.config/omarchy/agent-local/key",
  api: "openai-completions",
  models: [{
    id: "qwen-fast",
    baseUrl: "http://127.0.0.1:11435/v1",
    contextWindow: 131072,
    maxTokens: 16384,
    input: ["text"]
  }]
})
```

这里的关键优化是**能力随模型一起注入**。用户无需另外告诉 Agent 该模型能放多少上下文、能输出多少 token、能否读取图片。overlay 还会保留同一 provider 下其他已配置模型，因此本次指定 `qwen-fast` 后，Pi 的模型选择器仍能切换到其他本地模型。

源码依据：[Pi 模型与 provider 生成](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6443)、[Pi 单次 overlay](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6528)。

### 3.2 OpenCode：把模型变成一次性的 provider

OpenCode 是支持多家模型提供方的终端 Agent。Omarchy 为它生成符合 OpenCode 配置结构的 provider：

```json
{
  "provider": {
    "omarchy-local": {
      "npm": "@ai-sdk/openai-compatible",
      "options": {
        "baseURL": "http://127.0.0.1:11435/v1",
        "apiKey": "<redacted>"
      },
      "models": {
        "qwen-fast": {
          "limit": {"context": 131072, "output": 16384},
          "modalities": {"input": ["text"], "output": ["text"]}
        }
      }
    }
  }
}
```

它把 OpenCode 已有的“自定义 OpenAI 兼容 provider”能力自动化。Omarchy 负责从正在运行的 recipe 取得准确参数、生成文件并返回 provider/model 标识；OpenCode 负责实际对话和工具调用。

源码依据：[OpenCode overlay](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6566)。

### 3.3 Qwen Code：配置文件只传位置，密钥通过环境变量进入

Qwen Code 是终端编码 Agent，可通过启动参数连接 OpenAI 兼容服务。Omarchy 生成的 JSON 不含密钥正文：

```json
{
  "baseUrl": "http://127.0.0.1:11435/v1",
  "model": "qwen-fast",
  "name": "Qwen Fast",
  "keyFile": "~/.config/omarchy/agent-local/key",
  "contextWindow": 131072,
  "maxTokens": 16384
}
```

这一适配把“读取哪个密钥文件”交给启动器，再由启动器把密钥放入客户端要求的环境变量。这样生成文件和命令行都不出现密钥正文。

源码依据：[Qwen Code overlay](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6589)、[引擎接口说明](../../source-snapshots/omarchy-local-ai/snapshot-7e6/docs/engine.md#L277)。

## 4 为什么每个模型使用独立 overlay

如果所有启动共用一个 `current-local-model.json`，两个接近同时发生的启动会竞争：

```text
启动 A：写 model-a ───────────────┐
                                  ├─ 共用文件最后变成 model-b
启动 B：写 model-b ───────────────┘
                                  │
Pi A 稍后读取共用文件 ────────────┘ → 错连 model-b
```

Omarchy 使用模型名组成文件名：

```text
~/.config/omarchy/agent-local/overlays/
├── pi-model-a.ts
├── pi-model-b.ts
├── opencode-model-a.json
└── qwen-model-a.json
```

配对模型再加入主机名，例如 `pi-box--big-model.ts`。单独文件把并发启动从“抢同一个当前配置”改成“每次启动读取自己的固定文件”。

源码依据：[按模型生成 overlay 文件](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6535)。

## 5 本机模型与配对机器模型使用同一入口

配对机器模型用 `host/recipe` 表示，例如：

```bash
omarchy agent --local-model box/big-model
```

斜杠让启动器和模型引擎选择远端分支：

```text
box/big-model
    │
    ├─ 不在本机 warmup
    ├─ 检查 box 已配对
    ├─ 检查 big-model 正在远端运行
    ├─ endpoint = https://box.<tailnet>/local-ai/big-model/v1
    ├─ key file = ~/.config/omarchy/agent-local/remotes/box.key
    └─ provider = omarchy-local-box
```

Tailscale 是把用户设备组成加密私有网络的工具；Omarchy 用它发布远端模型地址。配对时，SSH 负责首次取得远端主机信息和认证材料，之后 overlay 使用已保存的端点与密钥文件。不同远端主机拥有不同 provider 和密钥，避免把一台机器的认证用于另一台机器。

```text
Pi
 ├─ omarchy-local          → 本机模型 → 本机 key
 ├─ omarchy-local-box      → box 模型 → box.key
 └─ omarchy-local-spark    → spark模型 → spark.key
```

源码依据：[远端目标转换](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6408)、[远端认证文件](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L5981)、[统一启动器的本机与远端分支](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent#L343)。

## 6 与长期配置的边界

Omarchy 同时提供两种连接方式，用途不同：

1. **长期发现。** Pi 的常驻扩展列出本机已经设置的文本模型和已配对主机的模型，使普通 `pi` 和模型选择器能够找到它们。模型清单变化时，引擎更新这个扩展。
2. **本次定向启动。** `omarchy agent --local-model ...` 每次重新生成对应 overlay，并显式指定 provider 和 model，保证新窗口直接进入用户点选的模型。

```text
常驻扩展：回答“有哪些模型可以选？”
临时 overlay：回答“这个窗口现在必须打开哪一个？”
```

两者结合后，模型列表可以长期可见，单次启动又不会依赖客户端上一次选择的模型。

源码依据：[Pi 常驻扩展同步](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6500)、[Pi 临时 overlay](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6528)。

## 7 哪些是现有技术，哪些是 Omarchy 的增量

| 层次 | 来源 | 具体能力 |
| --- | --- | --- |
| 模型通信协议 | 现有生态 | OpenAI 兼容 HTTP 接口、模型名和 API Key |
| Agent 客户端 | Pi、OpenCode、Qwen Code | 接受扩展、provider 配置、启动参数或环境变量，并执行对话与工具调用 |
| 本地模型运行 | Omarchy 集成并约束现有运行时 | 通过容器运行不同模型服务，对外提供兼容接口 |
| 临时连接层 | **Omarchy 新增** | 从当前模型状态生成统一目标，按客户端输出 overlay，并注入一次启动 |
| 生命周期衔接 | **Omarchy 新增** | 未运行先 warmup，已运行不重复启动，配对模型交给远端主机 |
| 配对路由 | **Omarchy 新增** | 把 `host/recipe` 转换成该主机的端点、provider 和认证文件 |
| 并发与凭据处理 | **Omarchy 优化** | 每个模型独立 overlay；生成文件保存密钥文件引用，不保存密钥正文 |

这一设计的突出价值是**降低 Agent 与模型运行层之间的适配工作量**。新增模型 recipe 后，连接参数由统一目标生成；新增 Agent 客户端时，主要工作集中在两个位置：

```text
1. 模型引擎：新增 client_overlay(target)
2. 统一启动器：把 overlay 转换成该客户端的参数或环境变量
```

模型下载、端口分配、认证生成、上下文限制、远端配对和 warmup 不需要在每个 Agent 适配器中重新实现。

## 8 源码测试覆盖了什么

本地留存的 `omarchy-local-ai` 测试对临时连接层做了以下专项检查：

1. Pi 常驻扩展为每个模型登记不同端点，并从文件读取密钥。
2. 单次 Pi overlay 把指定模型放在第一位，同时保留同 provider 的其他模型。
3. OpenCode overlay 保留上下文、输出限制和图片输入能力。
4. Qwen Code overlay包含端点、模型、限制和 `keyFile`，不包含密钥正文。
5. 配对模型使用独立 provider、远端 tailnet 地址和对应主机的密钥文件。
6. 未配对模型、未运行模型和图像模型不能作为 Agent 文本模型启动。

Omarchy 主仓库的启动器测试还检查了：`--local-model` 在没有默认 Agent 时仍能打开 Pi；生成的 extension、provider 和 model 会进入 Pi 启动参数；warmup 会启动停止状态的模型、等待已在加载的模型，并在启动失败时返回原因。

测试依据：[本地模型引擎测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L1209)、[统一启动器测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/default-agent-test.sh#L158)。

## 9 对灵玑 OS 的借鉴

灵玑 OS 可以参考这套“统一目标 + 客户端适配器 + 单次注入”结构：

```text
ModelTarget
├── endpoint
├── credential_ref
├── model_id
├── context_window
├── max_output
├── input_modalities
└── locality: local | remote
        │
        ├─ adapter/codex
        ├─ adapter/pi
        ├─ adapter/opencode
        └─ adapter/qwen
```

建议把适配验收设为一次完整的真实工具调用，而不只验证模型能回答文本：

```text
启动 Agent
   → 连接指定本地模型
   → Agent 读取测试目录中的文件
   → Agent 调用工具创建测试输出
   → 校验输出内容与工具调用记录
```

该验收能同时覆盖模型连接、上下文传递、工具协议、权限环境和结果落盘。一个适配器只有完成这条链路，才能说明它从“能聊天”进入“能作为系统 Agent 工作”。

灵玑 OS 还可以保留 Omarchy 的三个具体做法：

1. 凭据在统一目标中使用文件引用，适配器只在客户端要求的位置读取。
2. 每次启动使用独立配置文件，避免并发任务互相切换模型。
3. 本机与远端模型使用同一 `ModelTarget`，把网络差异留在目标解析层，不扩散到每个 Agent 客户端。