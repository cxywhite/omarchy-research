# Omarchy 已支持与未支持 Agent 的接入开发量对比

## 结论

启用 Omarchy 已支持的 Agent，可以直接复用现成的启动、安装和桌面适配。接入未登记的 Agent，额外开发量取决于需要接入哪些系统功能。

本轮以 OpenCode 和 Aider 为对照。OpenCode 在所核对版本中已有适配；Aider 未登记在统一启动和安装入口中。隔离实验中，OpenCode 复用原有代码通过启动及恢复参数路由验证；Aider 在启动器副本中新增 4 行分派代码后，通过启动及提示词参数路由验证。

| 接入目标 | 已支持的 OpenCode | 未登记的 Aider | 本轮依据 |
|---|---|---|---|
| 复用通用终端入口 | 直接使用现有入口 | 通用 TUI 启动器可以转发 Aider 命令 | 原版通用启动器的转发断言通过 |
| 使用统一 Agent 启动器 | 无需新增分派代码 | 最小原型修改 1 个文件，新增 4 行、删除 0 行 | 启动检查、命令和提示词转发断言通过 |
| 使用指定会话恢复入口 | 已有 `--session` 参数映射 | 本轮最小原型仍返回不支持恢复 | 两条路由的退出码和输出均符合预期 |
| 复用配套系统功能 | 安装映射、默认选项、桌面模板、共享指令和状态集成已有对应实现 | 需要按同一组功能逐项扩展适配 | 固定提交版本的源码核对 |

安装客户端、配置模型和账号属于两组共有的使用准备工作。比较 Omarchy 的增量开发成本时，应单独统计新增的系统适配代码及其验证工作。

## 实验方法与结果

实验日期为 2026 年 12 月 2 日。源码基线为 Omarchy 提交 `58a8c6aec092c4dd92fce019d941d0dc63794209`。实验在 Windows 宿主的 Git Bash 中运行源码隔离副本，以只打印参数的终端替身验证命令路由，并模拟 CLI 已安装。

11 项断言全部通过。其中包含对未登记 Agent、未登记安装映射和不支持恢复请求的预期拒绝。

| 验证项 | 命令输入 | 关键输出或返回值 |
|---|---|---|
| OpenCode 启动检查 | `bash stock/omarchy-agent --check --agent opencode` | 退出码 0 |
| 原版 Aider 启动检查 | `bash stock/omarchy-agent --check --agent aider` | `Unsupported default agent: aider`；退出码 1 |
| OpenCode 提示词转发 | `bash stock/omarchy-agent --agent opencode --app-id=org.omarchy.opencode --prompt "test prompt alpha"` | 转发为 `opencode --auto --prompt "test prompt alpha"`，保留 app-id |
| OpenCode 会话恢复路由 | `bash stock/omarchy-agent --agent opencode --session fixture-session` | 转发 `--session fixture-session` |
| Aider 原型启动检查 | `bash prototype/omarchy-agent --check --agent aider` | 退出码 0 |
| Aider 原型启动 | `bash prototype/omarchy-agent --agent aider --app-id=org.omarchy.aider` | 转发 `aider`，保留 app-id |
| Aider 原型提示词转发 | `bash prototype/omarchy-agent --agent aider --prompt "test prompt alpha"` | 转发 `aider --message "test prompt alpha"` |
| Aider 原型恢复请求 | `bash prototype/omarchy-agent --check --agent aider --session fixture-session` | 返回不支持恢复；退出码 2 |
| OpenCode 安装映射 | `bash stock/omarchy-install-ai-cli --package opencode` | `opencode`；退出码 0 |
| Aider 安装映射 | `bash stock/omarchy-install-ai-cli --package aider` | 返回用法提示；退出码 1 |
| Aider 通用终端路由 | `bash stock/omarchy-launch-tui --app-id=org.omarchy.aider aider` | 向终端替身传递工作目录、app-id 和 Aider 命令 |

最小原型在 `omarchy-agent` 的分派分支中加入以下 4 行：

```bash
aider)
  command=(aider)
  [[ -n ${prompt:-} ]] && command+=(--message "$prompt")
  ;;
```

这项改动的验收对象是启动分派和参数传递。会话恢复的拒绝结果表明，新增启动分支后，其他能力仍由各自的适配逻辑控制。

## 源码体现的增量适配工作

OpenCode 的支持由多个已有模块共同组成。若以这些功能为接入验收目标，未登记 Agent 的开发工作可按下表拆分。

| 功能 | OpenCode 已有实现 | 未登记 Agent 的增量适配点 |
|---|---|---|
| 启动及提示词 | `omarchy-agent` 组装启动参数 | 增加分派；匹配客户端的交互模式和提示词参数 |
| 默认 Agent 选择 | `omarchy-default-agent` 登记名称、别名并连接后续流程 | 增加名称识别和默认选项 |
| 安装入口 | `omarchy-install-ai-cli` 将 OpenCode 映射到包名 | 确定包或安装方式，接入安装检查及后续集成流程 |
| 桌面入口 | 专用 `.desktop` 模板、图标及 app-id；共用 launcher 安装模板 | 增加入口模板与图标，并保持窗口身份一致 |
| 共享指令 | `omarchy-agent-instructions` 已登记 OpenCode 指令文件位置 | 按目标客户端的规则加载机制适配共享指令 |
| 状态与恢复集成 | `omarchy-agent-integrate-herdr` 已有 OpenCode 映射；启动器有恢复参数转换 | 对接目标客户端可用的事件及恢复机制 |
| 用量面板 | Agents 插件已有 OpenCode 项目及相关数据处理 | 按目标客户端及供应商的数据来源适配展示和统计 |

因此，可复用的部分包括终端包装、窗口身份传递、桌面模板安装和已有系统集成流程。额外开发主要发生在 Agent 特有的参数、指令加载、事件、会话和用量数据接口上。最小启动原型的代码量可直接计数；完整功能的工作量应以实际完成的适配模块及验证记录累计。

## 证据与参考

- [完整命令输入与结果输出](supported-vs-unlisted/command-output.txt)
- [结构化实验结果](supported-vs-unlisted/results.json)
- [最小启动分派补丁](supported-vs-unlisted/minimal-aider-dispatch.patch)
- [实验脚本](supported-vs-unlisted/run-checks.sh)
- [Omarchy 统一 Agent 启动器（固定提交）](../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent)
- [默认 Agent 选择（固定提交）](../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-default-agent)
- [CLI 安装映射（固定提交）](../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-install-ai-cli)
- [通用 TUI 启动器（固定提交）](../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-launch-tui)
- [OpenCode 桌面入口（固定提交）](https://github.com/basecamp/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/default/applications/omarchy-agent-opencode.desktop)
- [桌面模板安装逻辑（固定提交）](../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-launcher)
- [共享指令适配（固定提交）](../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-instructions)
- [Herdr 集成映射（固定提交）](../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-integrate-herdr)
- [Agents 插件说明（固定提交）](../../../../../source-code/omarchy/58a8c6aec092/shell/plugins/agents/README.md)
- [Agents 插件配置（固定提交）](../../../../../source-code/omarchy/58a8c6aec092/shell/plugins/agents/manifest.json)
- [Aider 命令行参数说明](https://aider.chat/docs/config/options.html)
