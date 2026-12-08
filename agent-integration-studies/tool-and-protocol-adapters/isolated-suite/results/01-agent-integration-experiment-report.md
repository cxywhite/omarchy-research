# Omarchy Agent 接入实验报告

## 1. 研究问题与方法

本轮围绕会议提出的“接入多个智能体并评估额外开发工作”展开，比较原生登记入口与新增 Agent 的安装、启动、上下文、工具、诊断和生命周期契约。

环境为 Omarchy 4.5.0-3。客户端为 OpenCode 1.19.6、Goose 1.59.0、Cline 3.0.76。每个测试使用独立 HOME、XDG 目录、工作目录和模型配置。真实客户端连接本地可控模型接口；该接口返回固定文本、固定工具调用或指定故障，便于逐次核对输入、输出和状态转移。

验收同时检查 CLI 退出码、客户端完成事件、服务端请求、MCP 执行日志及生成文件。

## 2. 原生入口与新增 Agent 的安装链路

原版 `omarchy-default-agent cline` 返回退出码 1；增加名称与启动映射后，空配置安装链路完成。新增分支写在隔离副本中。

```text
已登记 Agent                         新增 Cline
准备客户端与模型配置                 校验并部署客户端发布包
        |                                    |
复用原生名称与启动分支                增加名称、安装器和启动参数映射
        |                                    |
原生终端入口                         --check 检测 -> --now 安装
        |                                    |
真实客户端                           默认值登记 -> 统一启动入口
                                             |
                                     真实客户端请求与结果
```

本轮安装器先校验已有发布包 SHA-256，再在新的测试目录中解包 Cline，配置本地模型接口并生成安装回执。执行过程如下：

| 环节 | 操作与结果 |
| --- | --- |
| 空环境 | Omarchy 默认 Agent 文件和 Cline 配置目录均不存在 |
| 初始检测 | 自定义安装器 `--check` 返回 1 |
| 原版入口 | 原生默认选择脚本拒绝 `cline`，退出 1 |
| 安装与启动 | 适配副本执行 `--install cline`，实际安装、配置并完成真实请求，退出 0 |
| 安装复查 | `--check` 返回 0，默认 Agent 读回为 `cline` |
| 重复调用 | `--now` 返回已安装，二进制、包装器、安装回执和默认值的哈希及修改时间不变 |
| 菜单状态 | 新增菜单项的 checked 表达式实际执行返回 0 |

本轮复用了当前脚本已有的 `agent_installer` 契约：检测采用 `--check`，安装采用 `--now`。菜单组件前轮使用原版 `MenuModel.js` 验证了新增条目、别名路由、搜索与选中显示，条目数由 426 变为 429，重复合并没有产生重复项。

证据：[安装闭环](../guest-evidence/evidence/install-cline-result.json)、[完整安装命令](../guest-evidence/evidence/install-cline-native-chain.json)、[入口补丁](../guest-evidence/cases/install-cline-from-empty/omarchy-agent.patch)、[菜单组件记录](../../host-component-results/menu-extension.json)。

## 3. 共享规则与 Skill 正文加载

三款客户端均可读取项目 `AGENTS.md`，也都从隔离 HOME 下的 `.agents/skills` 发现并加载测试 Skill。Skill 正文中的标记没有出现在用户提示词中；加载后，该标记实际进入后续模型请求。

| 客户端 | 实际加载工具 | Skill 正文进入请求 | 项目规则文件 | 指向项目外的规则链接 |
| --- | --- | --- | --- | --- |
| OpenCode | `skill` | 是 | 已读取 | 已读取 |
| Goose | `load_skill` | 是 | 已读取 | 首轮忽略；显式 `--system` 后读取 |
| Cline | `skills` | 是 | 已读取 | 已读取 |

Goose 对照包含普通文件、指向项目内部的链接、指向项目外部的链接，以及 chat/auto 两种模式，共六组。普通文件和项目内部链接在两种模式下均进入请求；项目外链接在两种模式下均未进入请求。共享文件和链接可以由操作系统正常读取。适配器改为读取共享文件并传给 `--system`，复测请求中出现完整标记，原链接保留。

Omarchy 当前 provisioning 源码将系统 Skill 链接到多个客户端约定目录。本次只在隔离目录复现所需链接，并验证真实客户端的发现与加载行为。

证据：[OpenCode 加载](../guest-evidence/evidence/skill-load-opencode-result.json)、[Goose 加载](../guest-evidence/evidence/skill-load-goose-result.json)、[Cline 加载](../guest-evidence/evidence/skill-load-cline-result.json)、[规则矩阵阶段](../d11-os-source-rule-matrix.json)、[共享规则修复](../guest-evidence/evidence/goose-shared-rule-fixed-result.json)。

## 4. 同一套 MCP 工具接入三个真实客户端

三个客户端共用同一份 59 行 MCP 服务源码。服务仅操作当前测试夹具中的日志、配置和摘要文件。

```text
                       同一份 stdio MCP 服务
                     /          |           \
             OpenCode 配置   Goose 扩展参数   Cline MCP 登记
                     \          |           /
          read_test_log -> check_test_config -> write_test_summary
                                    |
                          tool-calls.jsonl + summary.json
```

| 客户端 | 接入方式 | 模型看到的工具名前缀 | 最终调用 | 完成结果 |
| --- | --- | --- | --- | --- |
| OpenCode | `mcp.fixture` 本地命令配置 | `fixture_` | 三个工具按顺序执行 | 退出 0，摘要存在 |
| Goose | `--with-extension` 指定 stdio 命令 | `fixture__` | 三个工具按顺序执行 | 退出 0，摘要存在 |
| Cline | `mcp add --yes --json --transport stdio` | `fixture__` | 三个工具及原生完成工具 | 退出 0，摘要存在 |

Cline 首轮已生成摘要，但仅返回结束文本时，后台模式继续请求并最终超时。请求中的系统说明明确要求调用 `submit_and_exit`。修复测试接口后，三个 MCP 工具加一次完成调用共 4 次请求，客户端正常结束；首轮 266 次请求的记录保留。

证据：[OpenCode/Goose 结果](../guest-evidence/evidence/mcp-first-results.json)、[Cline 首轮](../guest-evidence/evidence/mcp-cline-result.json)、[Cline 复测](../guest-evidence/evidence/mcp-fixed-cline-result.json)、[共享 MCP 源码](../guest-evidence/fixture-tools.py)。

## 5. 原生崩溃诊断入口向新增 Agent 转交任务

使用原版 `omarchy-agent-crash` 和合成的 coredump 查询输出，分别向真实 Cline、Goose 客户端转交诊断提示词。两款均收到 PID、进程名、可执行文件、信号、时间和 `diagnose-crash/SKILL.md` 路径六项信息。非法 PID 在原生脚本中被拒绝，退出码为 1。

```text
合成 coredump 信息
      -> 原生 omarchy-agent-crash
      -> 完整诊断提示词
      -> 隔离启动适配器
      -> Cline / Goose 的真实模型请求
```

该实验验证系统事件信息与 Skill 路径的转交接口，诊断输入为测试夹具。

证据：[Cline 转交](../guest-evidence/evidence/crash-handoff-cline-result.json)、[Goose 转交](../guest-evidence/evidence/crash-handoff-goose-result.json)、[原生脚本](../guest-evidence/originals/omarchy-agent-crash)。

## 6. 鉴权、限流、响应异常与截止时长

三款客户端完成 401、单次 429、单次无效 JSON、12 秒响应延迟四类测试。故障后将同一配置的接口恢复为正常响应，12 组恢复均完成。Goose 的请求包含会话标题生成和业务任务两个阶段；后续复测将故障限定在业务请求。

| 客户端 | 401 | 单次 429 | 单次无效 JSON | 12 秒响应延迟 | 正常响应恢复 |
| --- | --- | --- | --- | --- | --- |
| OpenCode | 退出 1，明确报错 | 429→200；任务完成 | 无效 JSON→200；任务完成 | 请求超时，退出 1 | 4/4 完成 |
| Goose | 退出 1，明确报错 | 429→200；任务完成 | 无效 JSON→200；任务完成 | 等待后完成，13.62 s | 4/4 完成 |
| Cline | 退出 1，明确报错 | 429→200；任务完成 | 无效 JSON→200；任务完成 | 等待后完成，19.56 s | 4/4 完成 |

截止时长另行实测：Cline 设置 5 秒任务超时，面对 20 秒延迟返回 `aborted`、退出码 1；恢复接口后完成任务。Goose 放入 `RuntimeMaxSec=5s` 的 scope，面对同类延迟由 systemd 结束会话，scope 结果为 `timeout`。复测确认真实 MCP 子进程也退出，恢复后重新执行了完整三工具链。

证据：[首轮矩阵](../guest-evidence/evidence/fault-matrix-results.json)、[Goose 业务请求复测](../guest-evidence/evidence/goose-task-fault-results.json)、[Cline 截止时长](../guest-evidence/evidence/cline-deadline-result.json)、[scope 截止时长复测](../guest-evidence/evidence/goose-scope-deadline-fixed-result.json)。

## 7. 配置化适配与真实参数传递

23 行公共执行器从 JSON 描述文件构造 argv 并启动真实 CLI。测试提示词同时包含前导 `--`、多行文本、中文、单双引号、反斜线和字面量 `$(...)`。

| 客户端 | 首轮问题 | 最终处理 | 请求核对 |
| --- | --- | --- | --- |
| Cline | 独立 `--` 后可直接传递 | 保持现有模板 | 用户文本逐字一致 |
| Goose | 前导 `--` 被解释为选项 | 绑定为 `--text=值` | 用户文本一致，后接客户端运行上下文 |
| OpenCode | 参数解析失败；加入 `--` 后仍对引号重新转义 | 增加 10 行标准输入桥接 | 用户文本逐字一致 |

公共执行器 SHA-256 在这些描述文件和桥接改动前后保持一致。真实 CLI 测试揭示了仅验证 argv 数组无法发现的客户端内部文本处理差异。

证据：[首轮参数结果](../guest-evidence/evidence/adapter-real-results.json)、[OpenCode 标准输入复测](../guest-evidence/evidence/opencode-stdin-result.json)、[Goose 请求正文核对](../guest-evidence/evidence/goose-prompt-normalized-result.json)、[公共执行器](../guest-evidence/runtime-adapter.py)。
