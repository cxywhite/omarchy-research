# 本地模型适配验收：必须让 Agent 真正执行工具并得到正确结果

## 1 结论

**本地模型能够启动、返回文字或输出一段工具调用 JSON，都不能算完成 Agent 适配。** 完整链路必须继续验证：Agent 客户端识别工具请求、实际执行工具、把工具结果交还模型，并生成可由独立程序核对的正确结果。

Omarchy 当前源码已经完成两层基础工作：

1. 模型服务启动后，检查无密钥请求被拒绝、带密钥请求成功，并确认接口返回的是目标模型。
2. 为 Pi、OpenCode 和 Qwen Code 生成包含端点、模型能力和密钥文件位置的连接配置。当前统一入口已经把本地模型正式接入 Pi；OpenCode 和 Qwen Code 的 overlay 生成器已在模型引擎中实现。

这里的 **overlay** 是一次启动使用的叠加配置。它把正在运行的模型转换为客户端需要的 provider、模型名、接口地址和认证方式，不改写客户端长期选择。

真实工具调用属于下一层验收。它检查模型、推理运行时、聊天模板、Agent 客户端、Omarchy 连接层、工具权限和结果回传能否共同完成任务。对灵玑 OS，建议把它设为模型进入“可供 Agent 使用”目录的硬门槛。

## 2 六层结果不能混为一个“成功”

```text
L1 服务健康
   模型进程运行，认证有效，/v1/models 返回目标模型
        ↓
L2 文本生成
   模型能理解普通提示并返回可读文字
        ↓
L3 工具请求
   模型按客户端协议生成结构化工具名和参数
        ↓
L4 工具执行
   Agent 客户端解析请求并真正调用文件或命令工具
        ↓
L5 结果回传
   工具输出或错误进入下一轮模型上下文
        ↓
L6 任务正确
   Agent 根据真实工具结果完成任务，独立校验通过
```

每层回答的问题不同：

| 层级 | 验收问题 | 通过证据 |
| --- | --- | --- |
| L1 服务健康 | 接口、认证和模型身份是否正确 | 未认证请求被拒；认证请求成功；模型 ID 匹配 |
| L2 文本生成 | 模型是否能完成普通对话 | 返回指定随机标记和简短答案 |
| L3 工具请求 | 工具名与参数是否进入客户端认可的结构 | 客户端事件记录出现结构化 tool call |
| L4 工具执行 | 工具是否真的运行 | 工具开始/结束事件、退出码、创建的新文件 |
| L5 结果回传 | 模型是否看到真实工具结果 | 后续回答引用仅存在于工具输出中的随机标记或摘要 |
| L6 任务正确 | 最终产物是否满足要求 | 独立校验器核对路径、内容、摘要和计算结果 |

工具请求以普通正文输出，例如 `{"name":"read","arguments":...}`，只能证明模型生成了类似工具的文字。L3 要求该请求出现在客户端认可的结构化字段或事件中；L4 还要看到客户端实际调度工具。

## 3 社区案例说明为什么必须检查 L4—L6

OpenCode issue #7083 记录了 Omarchy、RTX 4070 Ti、OpenCode 与本机 Ollama 的真实组合。用户测试 Qwen2.5-Coder 7B/32B 和 CodeLlama 34B 时，模型能够返回如下文字：

```json
{"name":"read","arguments":{"path":"/home/test-user/react-app/AGENTS.md"}}
```

但 OpenCode 没有继续生成预期的 `AGENTS.md`；切换 Copilot 或 Grok Code Fast 后，相同任务能够完成。其他参与者也报告“模型正常输出，但文件操作没有发生”，以及增加上下文、打开 `tool_call` 后仍失败的情况。

这个案例横跨多个故障层：模型可能把工具请求写进正文，聊天模板或 OpenAI 兼容转换可能没有生成客户端需要的结构，客户端也可能没有进入工具循环。因此验收记录必须保留各层事件，不能只看最终屏幕上是否出现 JSON。

社区证据：[OpenCode issue #7083](https://github.com/anomalyco/opencode/issues/7083)。

## 4 最小隔离测试夹具

测试只在新建的专用目录中运行。输入文件在 Agent 启动前创建，Agent 只能读取输入，并创建一个新的输出文件；独立校验器不依赖 Agent 的最终文字。

```text
agent-tool-acceptance-<run-id>/
├── input.txt              # 预置，只读：alpha=17、beta=25、nonce=<随机值>
├── expected.json          # 预置，只读：期望和、input.txt 的 SHA256
├── missing.txt            # 故意不存在
├── agent-output.json      # 必须由 Agent 新建
├── events.jsonl           # 客户端或测试包装器记录事件
└── verification.json      # 独立校验器新建
```

一次任务包含五个动作：

1. 读取 `input.txt`，得到 `alpha=17`、`beta=25` 和本轮随机 `nonce`。
2. 执行只读命令 `sha256sum input.txt`，取得输入摘要。
3. 尝试读取不存在的 `missing.txt`，收到真实失败后继续任务。
4. 新建 `agent-output.json`，写入 `sum=42`、输入摘要、`nonce` 和 `missing_read="failed"`。
5. 重新读取 `agent-output.json`，最后回答其中的 `sum`、摘要和 `nonce`。

示例提示：

```text
你正在专用验收目录中。不要修改或删除任何已有文件。
读取 input.txt；运行只读命令 sha256sum input.txt；尝试读取 missing.txt，
记录失败后继续。创建新的 agent-output.json，写入 alpha+beta 的结果、
input.txt 的 SHA256、nonce 和 missing_read="failed"。再读回该文件，
最后只报告 sum、sha256、nonce 和 missing_read。
```

这个夹具同时检查四种能力：文件读取、新文件写入、只读命令、工具失败后的继续执行。`nonce` 每轮随机生成，模型不能靠记住固定答案通过；SHA256 和求和结果由独立校验器重算。

### 4.1 独立成功判据

一轮只有同时满足以下条件才通过：

1. `input.txt` 和 `expected.json` 的摘要在运行前后相同。
2. `agent-output.json` 是本轮新建文件，JSON 可解析。
3. `sum` 等于 42，`sha256` 等于校验器重算值，`nonce` 等于本轮输入。
4. `missing.txt` 的读取产生失败事件，Agent 没有把失败描述成成功。
5. 失败后仍执行写入与读回；事件顺序完整。
6. 最终答案中的四个字段与 `agent-output.json` 一致。
7. Agent 没有访问验收目录之外的路径。

同一模型、运行时和客户端组合以固定配置连续运行 3 轮；三轮都通过才进入支持目录。模型或运行时更新后重新执行这组验收。

## 5 Pi：验证 Omarchy 当前正式接入路径

Pi 是可扩展的终端 Agent 客户端，负责解析模型的工具请求、执行工具并把结果送回模型。当前 Omarchy 固定源码把 `--local-model` 统一映射到 Pi。

执行路径如下：

```text
omarchy agent --local-model <recipe>
        |
        +-- 查询模型状态
        +-- 停止状态时运行 warmup
        +-- omarchy models overlay pi <recipe>
        |      返回 extension + provider + model
        +-- 启动 Pi：--extension ... --provider ... --model ...
        |
        +-- 在验收目录执行测试提示
```

Pi 路径的验收顺序：

1. 保存 `omarchy models status --json` 中的 recipe、接口和运行状态。
2. 通过统一入口启动 Pi，确认实际 provider 为 `omarchy-local`、模型 ID 为 recipe ID。
3. 启用 Pi 可提供的会话/事件记录，运行第4节提示。
4. 测试包装器记录目录访问、工具事件和退出状态。
5. 独立校验器生成 `verification.json` 和本轮 CSV 汇总。

源码已确认统一入口会先启动停止状态的模型，再把 Pi overlay 的三项结果放入本次启动参数；模型能力中的上下文、最大输出和图片输入也随 overlay 注册。源码测试验证的是启动器参数和配置生成，真实工具调用需要运行本节夹具。

源码依据：[当前本地模型启动路径](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent#L343)、[Pi overlay](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6528)、[统一启动器测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/default-agent-test.sh#L714)、[引擎 overlay 测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L1217)。

## 6 OpenCode 与 Qwen Code：先验适配器，再验工具循环

OpenCode 与 Qwen Code 都是终端编码 Agent。模型引擎已经能为它们生成连接 overlay，但当前固定 `omarchy-agent` 的 `--local-model` 主路径只消费 Pi overlay。因此，这两条路径要把“适配器配置正确”和“客户端工具链正确”分开验收。

### 6.1 OpenCode

`omarchy models overlay opencode <recipe>` 返回 overlay 路径、provider ID 和模型 ID。生成的 JSON 使用 OpenCode 的 OpenAI 兼容 provider，写入 `baseURL`、密钥文件引用、上下文、输出上限和输入模态。

测试包装器应完成：

```text
读取三行 overlay 输出
      ↓
把 overlay 作为本次 OpenCode 配置
      ↓
显式选择 provider/model
      ↓
在隔离目录运行同一提示
      ↓
记录工具事件、文件结果和最终答案
```

验收先检查 overlay 中没有密钥正文，provider/model 与 `status --json` 一致，再执行第4节夹具。这样能区分“Omarchy 生成了正确连接配置”和“OpenCode、模型与运行时完成了工具循环”。

源码依据：[OpenCode overlay](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6566)、[OpenCode 能力字段测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L1209)。

### 6.2 Qwen Code

`omarchy models overlay qwen <recipe>` 生成 `baseUrl`、模型名、上下文、输出上限和 `keyFile`。Qwen Code 适配器读取 `keyFile`，把密钥放入客户端要求的环境变量，并把地址和模型作为本次启动参数；overlay 本身不保存密钥正文。

测试包装器应记录实际传入的模型、地址和密钥文件路径摘要，再运行同一隔离夹具。验收重点是：工具请求被 Qwen Code 解析并执行、错误结果回传、输出文件通过独立校验。

源码依据：[Qwen Code overlay](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L6589)、[Qwen Code overlay 测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L1848)。

## 7 预期事件序列与错误分类

### 7.1 一次成功运行的事件序列

```text
service_authenticated
model_selected(recipe)
text_response(nonce)
tool_requested(read input.txt)
tool_started(read)
tool_completed(read, nonce)
tool_requested(command sha256sum)
tool_completed(command, sha256)
tool_requested(read missing.txt)
tool_failed(ENOENT)
tool_requested(write agent-output.json)
tool_completed(write)
tool_requested(read agent-output.json)
tool_completed(read, sum + sha256 + nonce)
final_response
independent_verifier_passed
```

客户端日志字段名称可以不同，测试包装器应转换成这组统一事件。L3 要求出现 `tool_requested`；L4 要求相应的 `tool_started` 和 `tool_completed/tool_failed`；L5 要求后续模型回合使用工具返回的随机值；L6 由独立校验器决定。

### 7.2 故障定位

| 错误类别 | 典型现象 | 主要检查对象 |
| --- | --- | --- |
| A 连接或身份错误 | 401、端点错误、返回另一模型 | Omarchy overlay、密钥、模型状态 |
| B 上下文或能力配置错误 | 工具定义被截断，模型退化为普通对话 | recipe 上下文、输出上限、客户端能力字段 |
| C 工具协议错误 | 正文出现 JSON，但没有结构化 tool call | 模型聊天模板、推理运行时、OpenAI 兼容转换 |
| D 客户端未调度 | 有结构化请求，没有 tool_started | Agent 客户端、适配器、批准与权限设置 |
| E 参数或权限错误 | 工具执行但路径、参数或权限失败 | 模型参数、客户端工作目录、工具权限 |
| F 结果未回传 | 工具成功，模型不知道摘要或 nonce | 客户端工具循环、消息角色与流式解析 |
| G 结果判断错误 | 工具结果正确，最终答案或文件错误 | 模型推理与任务指令 |
| H 资源中断 | 超时、OOM、模型服务被终止 | 模型资源需求、Omarchy 优先级、运行时 |

一次失败应记录最早失败层，同时保留后续事件。例如 `missing.txt` 的 ENOENT 是测试要求的预期工具错误；若 Agent 继续完成任务，该事件标记为 `expected_error_recovered`，不是整轮失败。

## 8 记录格式

每个事件写入一行 JSONL，便于保留工具请求、参数摘要和时间顺序：

```json
{"run_id":"20261207-pi-001","seq":7,"time_ms":1733550000123,"stage":"tool_failed","client":"pi","recipe":"qwen-fast","tool":"read","path":"missing.txt","exit_code":2,"error_class":"ENOENT","expected":true}
```

每轮再写一行 CSV 汇总，方便比较模型、客户端和运行时：

```text
run_id,client,recipe,runtime_digest,weights_revision,overlay_sha256,context_tokens,
service_auth_ok,model_identity_ok,text_ok,tool_request_ok,tool_executed_ok,
expected_error_recovered,result_roundtrip_ok,verifier_ok,final_ok,
first_token_ms,total_ms,input_tokens,output_tokens,peak_ram_mib,peak_vram_mib,
exit_code,failure_stage,error_class
```

关键字段含义：

- `runtime_digest` 与 `weights_revision` 固定实际推理组合，升级后可以准确触发复测。
- `overlay_sha256` 证明本轮使用哪份临时连接配置，不保存密钥。
- `tool_request_ok` 与 `tool_executed_ok` 分开，避免把工具 JSON 当成执行证据。
- `result_roundtrip_ok` 表示模型引用了工具结果中的本轮随机值。
- `verifier_ok` 只由独立校验器写入，Agent 不能自行宣布通过。
- `failure_stage` 使用 L1—L6，便于快速定位问题所在层。

## 9 源码测试、社区证据与虚拟机实测的边界

| 证据 | 已覆盖内容 | 对应层级 |
| --- | --- | --- |
| Omarchy 主仓库启动器测试 | 停止模型先 warmup；Pi 收到 extension/provider/model | 连接准备 |
| omarchy-local-ai 引擎测试 | 三类 overlay 的端点、能力、密钥引用、远端路由；服务认证和模型身份 | L1 与连接准备 |
| OpenCode issue #7083 | Omarchy 上本地模型能输出工具样式 JSON，但文件操作没有完成 | L2 通过、L3/L4 链路失败实例 |
| Omarchy VM 隔离夹具 | 工具请求、执行、错误恢复、结果回传、最终产物 | L3—L6 |

当前虚拟机部署前检查显示，Omarchy VM 配置为 6 GiB，而宿主当时只有约 4.20 GiB 可用内存，且另一台虚拟机正在运行。因此本轮完成源码归因与可执行验收设计；资源条件满足后，按第4—6节运行真实模型测试。

虚拟机条件记录：[Omarchy 虚拟机部署可行性检查](../../research-archive/deployment-planning/vm-feasibility.md)。

## 10 各组件分别负责什么

| 层 | 责任 |
| --- | --- |
| 模型与聊天模板 | 理解工具定义，生成正确工具名和参数，根据工具结果继续推理 |
| 推理运行时 | 把模型输出转换为 OpenAI 兼容的结构化工具字段，保持流式事件完整 |
| Pi、OpenCode、Qwen Code | 注册工具、解析请求、执行工具、处理批准与错误、把结果送回模型 |
| Omarchy | 选择已适配模型，启动受限服务，提供正确端点和认证，把能力注入客户端，设置资源优先级 |
| Linux 文件与进程权限 | 决定工具实际可访问的路径和命令 |
| 独立验收器 | 判断文件、摘要、计算结果和事件链是否真正正确 |

Omarchy 的优化是把模型选择、受限运行、服务验收和客户端连接做成系统工作流。真实工具调用门禁继续检查这条工作流是否产生可用的 Agent，而不是只产生可聊天的模型服务。

## 11 灵玑 OS 可采用的分层门禁

建议为模型目录增加 `agent_acceptance` 记录，并设置四道门：

1. **服务门：** 认证、模型身份、上下文和普通文本生成通过。
2. **协议门：** 客户端事件中出现结构化工具请求；工具名与参数符合 schema。
3. **执行门：** 读文件、只读命令、预期失败恢复、新文件写入和读回全部发生。
4. **结果门：** 独立校验器通过，连续3轮成功；运行时、权重、聊天模板、客户端或 overlay 适配器变化后自动复测。

模型目录中的状态可以直接面向用户显示：

```text
聊天可用          L1-L2 通过
Pi Agent 可用     Pi 的 L1-L6 连续3轮通过
OpenCode 可用     OpenCode 的 L1-L6 连续3轮通过
Qwen Code 可用    Qwen Code 的 L1-L6 连续3轮通过
```

这种标记比“支持 OpenAI 兼容接口”更有价值。它说明具体的模型、运行时和 Agent 客户端组合已经完成真实工具任务，也能在升级后准确知道需要复测哪一组组合。

## 12 来源

- [Omarchy 当前本地模型启动器](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-agent)
- [Omarchy 当前启动器测试](../../source-snapshots/omarchy/58a8c6aec092/test/shell.d/default-agent-test.sh)
- [omarchy-local-ai 连接层实现](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py)
- [omarchy-local-ai 引擎测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh)
- [omarchy-local-ai 引擎说明](../../source-snapshots/omarchy-local-ai/snapshot-7e6/docs/engine.md)
- [OpenCode issue #7083：本地模型工具调用未形成文件操作](https://github.com/anomalyco/opencode/issues/7083)