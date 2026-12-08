# OpenCode 2.4.5 `run` 无事件超时：离线根因分析

## 结论

两次超时都发生在 OpenCode 创建会话之前。主要原因是实验通过持续打开的 TCP 中继向客体 shell 发送命令，OpenCode 继承到“非终端、长期不结束”的标准输入。`opencode run` 在这种环境中等待标准输入结束，因而没有提交消息。复测应只增加 `</dev/null`，让命令立即收到 EOF。

```text
TCP 中继持续保持连接
        |
        v
客体 shell 的 stdin：非 TTY、无 EOF
        |
        v
opencode run 等待输入结束
        |
        +--> 没有 session_v2 记录
        +--> 没有 JSON 事件
        +--> llama.cpp 没有模型请求
```

## 证据链

1. `opencode --standalone run` 运行 180.370 秒后由 timeout 结束，JSON 事件数为 0、会话 ID 为空、stderr 为 0。
2. OpenCode 2.4.5 日志只记录客户端启动和私有 `serve --stdio --port 0` 子进程启动，随后直到 SIGTERM 都没有会话事件。
3. 隔离数据库已经完成迁移，但 `session_v2` 数量为 0。
4. 直接从 Omarchy 客体调用同一个 llama.cpp API 成功，耗时 6.196 秒，返回 `OMARCHY_DIRECT_API_OK`。模型服务和 NAT 访问路径可用。
5. 第二次改为显式 OpenCode HTTP 服务后，服务 2.157 秒进入监听；客户端仍运行 90.153 秒无事件，新增会话数仍为 0。该结果排除了私有 stdio 服务启动方式是唯一原因。
6. 两次 OpenCode 运行期间，llama.cpp 日志都没有新增任务。客户端尚未走到 provider 请求阶段。
7. 中继 shell 最后报告 `script file read error: Resource temporarily unavailable`，随后 TCP 中继关闭。这与非阻塞、长期保持的标准输入状态一致。
8. 用户长期 OpenCode 配置摘要在两次运行前后均为 `56a0bdf07cd49c62ac2c8762add502a9739022550c97455a47c4c2cb033cd076`。

## 单变量复测

恢复唯一控制通道后，使用新隔离目录和新结果文件，只在原命令末尾增加标准输入重定向：

```bash
timeout --signal=TERM 90 env \
  XDG_CONFIG_HOME="$iso/config" \
  XDG_DATA_HOME="$iso/data" \
  XDG_STATE_HOME="$iso/state" \
  XDG_CACHE_HOME="$iso/cache" \
  OPENCODE_CONFIG="$exp/opencode-overlay-v2.json" \
  OPENCODE_CONFIG_DIR="$iso/config/opencode" \
  OPENCODE_DISABLE_MODELS_FETCH=1 \
  opencode --standalone run \
    --model omarchy-local/qwen2.5-0.5b-instruct-q4-k-m \
    --format json --archived --auto \
    'Reply with exactly this text and nothing else: OMARCHY_LOCAL_MODEL_OK' \
    </dev/null >"$out" 2>"$err"
```

验收内容：退出码、总耗时、JSON 事件类型、会话 ID、助手文本、`session_v2` 新增记录、llama.cpp 新增任务，以及长期配置运行前后摘要。服务和客户端均设置时限，结束时只使用 SIGTERM。

如果该单变量复测仍未创建会话，再测试显式服务路径；客户端同时设置 `OPENCODE_PASSWORD`，服务端设置 `OPENCODE_SERVER_PASSWORD`，两者读取同一实验密钥文件，并继续使用 `</dev/null`。这一步用于区分远程服务认证问题。

## 证据位置

- `runs/omarchy-agent-integration-2026-12-07-01/control-channel/guest-output.log`
- `runs/omarchy-agent-integration-2026-12-07-01/control-channel/commands.txt`
- `runs/omarchy-agent-integration-2026-12-07-01/control-channel/relay-events.log`
- `runs/omarchy-agent-integration-2026-12-07-01/opencode-simple-run-01.jsonl`
- `runs/omarchy-agent-integration-2026-12-07-01/opencode-simple-run-01.stderr`
- `runs/omarchy-agent-integration-2026-12-07-01/opencode-explicit-server-run-01-status.txt`
- `runs/omarchy-agent-integration-2026-12-07-01/opencode-explicit-server-run-01-server.stderr`
- `runs/omarchy-agent-integration-2026-12-07-01/llama-server.stderr.log`