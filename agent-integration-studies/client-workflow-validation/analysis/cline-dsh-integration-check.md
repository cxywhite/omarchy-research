# Cline 与 DSH 接入闭环结果

## Cline：真实文件任务与原生会话恢复已经闭环

Cline 3.0.76 是 Omarchy 当前没有声明支持的客户端。本轮在固定 Omarchy 源码副本上增加约 15 行研究适配，只负责把统一入口转换为 Cline 参数，没有修改 Cline 本体或长期配置。

首轮使用真实本地模型完成两类操作：

1. 调用 read MCP 读取合成日志，最终回答包含文件标记。
2. 调用 write MCP 写入摘要文件，独立检查确认 JSON 内容精确等于预期值。

原生恢复使用 Cline hooks 保存的 numeric taskId。两个独立的 TUI 提交试验都形成真实模型请求，请求同时包含首轮 canary 和新问题，随后在 TUI 中返回准确 canary：

```text
首轮 Cline
  → hooks.jsonl 保存 numeric taskId
  → 会话状态保存在隔离 data-dir

第二个 Cline 进程
  → cline --id <numeric taskId>
  → 输入“首轮 canary 是什么？”
  → Kitty Enter 或 CR 提交
  → 模型请求带回首轮历史
  → TUI 返回首轮 canary
```

Cline 3.0.76 的 JSON 输出模式不能与 `--id` 恢复组合。源码在识别 `--id` 后强制进入交互模式并清空 prompt，随后 JSON 校验直接拒绝运行。因此本轮原生恢复通过 TUI 完成。

报告可用结论：

> 未声明支持的 Cline 经过约 15 行研究适配后，完成真实本地模型、读工具、写工具、独立文件核验和客户端原生历史恢复。恢复必须使用 hooks 记录的 numeric taskId；Cline 3.0.76 的 JSON 模式不能执行 `--id` 恢复任务。

主要证据：

- [读写闭环](../evidence/cline-research-integration-check-05/result.json)
- [Kitty Enter 恢复原始结果](../evidence/cline-session-resume-09/result.json)
- [Kitty Enter 独立输出复核](../results/cline-session-resume-09-validation-01.json)
- [CR 独立恢复](../evidence/cline-session-resume-13/result.json)
- [JSON 恢复源码分析](../validation/cline-3.0.76-resume-source-analysis.md)

## DSH：Omarchy Web 入口交接与认证流程已经闭环

DSH（DeepSeek Harness）是带 Web 界面的 Agent 客户端。Omarchy 的固定入口执行以下交接：

```text
omarchy-agent --agent dsh --prompt <任务>
  → 设置 DSH_PERMISSION_MODE=danger-full-access
  → 把任务写入系统剪贴板
  → 在当前工作目录启动 dsh web
  → DSH 输出带 token 的随机端口 URL
  → 浏览器用 token 换取 HttpOnly Cookie
  → 303 跳转到不带 token 的页面
  → DeepSeek Harness 前端挂载
```

真实 Chromium 已完成这条认证链，并显示 DeepSeek Harness 前端和工作区选择界面。裸访问根路径得到 404 或 401 的早期结果来自错误验收方式：token 只在首次根路径认证时使用，后续页面和 `/api` 请求依赖 Cookie。

网页任务没有形成模型回答。当前前端先要求选择工作区，自动化输入曾落入“Edit path”字段，没有进入消息输入框；独立 headless 配置试验已经向本地 OpenAI 兼容模型发出真实请求，但 DSH 默认系统提示与工具描述共约 5807 token，超过本轮模型的 4096 token 上下文。

报告可用结论：

> Omarchy 对 DSH 的增量是统一 Web 入口交接：设置权限、保留工作目录、复制任务到剪贴板并启动带认证的 Web 会话。真实浏览器已验证 token 换 Cookie 和前端挂载。Omarchy 入口没有代替 DSH 完成工作区选择、消息提交和模型配置；本轮网页任务停在 DSH 工作区选择流程，本地 4K 上下文模型则在真实请求阶段触发容量错误。

主要证据：

- [固定入口与剪贴板交接](../evidence/dsh-omarchy-handoff-08/result.json)
- [token 与 Cookie 协议源码核对](../evidence/dsh-web-protocol-09/result.json)
- [真实 Chromium 前端挂载](../evidence/dsh-omarchy-handoff-17/ui-diagnostic.json)
- [工作区选择与输入位置核验](../evidence/dsh-omarchy-web-integration-check-19/result.json)
- [本地模型真实请求与上下文容量错误](../evidence/dsh-local-model-patch-15/result.json)
