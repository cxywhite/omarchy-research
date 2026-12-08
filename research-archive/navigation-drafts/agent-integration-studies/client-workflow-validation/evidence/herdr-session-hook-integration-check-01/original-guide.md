# Herdr 会话钩子闭环检查

## 目的

确认 Omarchy 负责的客户端名称与配置目录映射，及 Herdr Codex 钩子收到 `SessionStart` 后实际构造的会话关联请求。

## 方法

1. 从 `omarchy-agent-integrate-herdr` 提取客户端到 Herdr 目标的映射。
2. 核对 Herdr Codex 集成写入钩子、登记 `SessionStart` 并启用 `hooks = true` 的源码。
3. 直接执行钩子中的原始 Python 请求构造段，用内存套接字记录请求。
4. 分别输入有效事件、错误事件和继承会话不一致事件。

## 结果

- Codex 映射到 `codex`，配置目录采用 `CODEX_HOME` 或 `~/.codex`。
- `agy` 转为 `antigravity-cli`，`cursor-agent` 转为 `cursor`。
- 有效事件发送 `pane.report_agent_session`，请求同时包含 `pane_id=pane-closure-01` 与 `agent_session_id=codex-session-closure-01`。
- 错误事件和继承会话不一致时没有发送请求。

结构化结果：[herdr-session-hook-closure-01.json](../../../../../../agent-integration-studies/client-workflow-validation/results/herdr-session-hook-integration-check-01.json)。
