# Codex 经 Omarchy 统一入口的会话恢复闭环

## 目的

使用固定 Omarchy 源码、真实 Codex CLI 0.174.0 和真实本地模型，验证三条入口：新建会话、`--session <ID>` 指定会话恢复、`--continue` 最近会话恢复。

## 实际流程

```text
Omarchy omarchy-agent 固定源码
        |
        +-- 新任务 --------> codex --approve-for-me -- <prompt>
        |
        +-- 指定会话 ------> codex --approve-for-me resume <ID> -- <prompt>
        |
        +-- 最近会话 ------> codex --approve-for-me resume --last -- <prompt>
                                   |
                                   v
                         实验层非交互转换器
                                   |
                                   v
                         Codex exec / exec resume
                                   |
                                   v
                       本地 Responses API + 真实模型
```

Omarchy 的原始参数由实验转换器原样记录；转换器只把交互式 Codex 命令改成可自动验收的 `codex exec` 形式。Omarchy 源码分支本身没有改写。

## 结果

- 新任务创建会话 `01a25474-1ae3-7ea0-abc0-a6b2fc54197e`，返回首个随机 canary。
- 新进程通过 Omarchy `--session <ID>` 恢复同一会话，并从历史中返回首个 canary。
- 新进程通过 Omarchy `--continue` 进入最近会话，写入第二个随机 canary；再次 `--continue` 后从历史中返回该 canary。
- 四次 Codex 调用返回码均为 0，四次真实 Responses API 请求均为 HTTP 200。
- 四次输出中的 thread ID 相同；Codex 会话 JSONL 保存在本轮隔离 `CODEX_HOME`。
- 启动记录确认 Omarchy 把 `--session` 转为 `resume <ID>`，把 `--continue` 转为 `resume --last`。

## 本地模型兼容适配

现有 Qwen2.5 0.5B 服务的上下文窗口为 4,096 token。Codex 0.174.0 原始首轮请求为 6,726 token，无法直接进入该模型。实验代理删除 Codex 内置工具定义和 developer/system 项，只保留 user/assistant 会话项，并加一条短说明。适配后四轮模型输入分别为 537、1,249、2,026、2,848 token，均在窗口内。

这项适配属于本轮实验层，用于验证 Omarchy 路由和 Codex 会话恢复。报告可写成“Omarchy 的 Codex 新建、指定恢复和最近恢复入口已通过真实客户端与模型闭环”；不能把适配器写成 Omarchy 现有功能。

## 失败、根因与复测

1. `codex-standalone-download-04`：官方发布包连接在 72,757,568 字节提前结束。`codex-standalone-download-05` 从该精确偏移使用 HTTP Range 续传，最终获得 187,892,105 字节并验证 Codex 0.174.0。
2. `codex-omarchy-closure-07`：Windows 源码副本使用 CRLF，Linux shebang 解析失败。后续保留原始哈希，只把执行副本转换为 LF。
3. `codex-omarchy-closure-08`：确认 `exec resume` 不接收 `--approve-for-me`，同时本地模型上下文不足。
4. `codex-omarchy-closure-09`：恢复命令语法修正；关闭 shell 工具后请求仍为 6,726 token。
5. `codex-omarchy-closure-10`：移除工具定义后仍保留大段 developer 项，首轮为 5,539 token。
6. `codex-omarchy-closure-11`：只保留 user/assistant 会话项，四轮全部通过。

## 证据

- `result.json`：四轮调用、线程 ID、模型请求、启动参数和逐项检查。
- `launcher-calls.jsonl`：Omarchy 交给 Codex 的原始 argv。
- `codex-config.toml`：本轮隔离 provider 配置。

