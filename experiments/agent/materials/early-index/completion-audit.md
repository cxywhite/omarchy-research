# Agent 实验记录复核

## 本次完成的工作

核对正式结果明细、原始客户端输出和复测记录，补齐首轮与后续结果的关联。重新计算两项合成数据的预设答案，与保存的 Codex 真实模型输出逐字段比较，两项均一致。本次工作是历史证据复核，没有新增模型调用。

## 看起来未完成的记录，实际分成两类

结果表中15条“未完成”保留的是当时结果。其中7条已有成功复测：6条 Codex 任务记录和1条解锁前的桌面尝试；另外8条属于同一组 Codex MCP 文件工具链路的不同排查阶段。早期失败保留，成功复测通过“后续关联”列跳转。

| 原记录 | 原始问题 | 已有处理与结果 |
| --- | --- | --- |
| R051、R067 | 模型连接记录为 RemoteDisconnected，任务到达130秒期限 | 复测使用45秒流式空闲等待，两项任务约10秒完成；R081、R082全部字段匹配预设答案 |
| R084、R085、R090 | 2秒流式空闲等待配置下连接中断 | 调整等待设置后，R096、R097、R102通过 |
| R099 | 复核请求出现 RemoteDisconnected，达到整项90秒期限 | 单独有界复测R107通过8项预设检查 |
| Z007 | Cline默认模型接口在隔离网络中超时 | 配置本地兼容接口，Z011收到完整任务、固定回复并退出0 |
| Z008 | Aider缺认证值，输出AuthenticationError却退出0 | 补齐测试配置；Z013核对实际请求、回复与退出状态通过 |
| Z010 | mini-SWE-agent非交互配置向导提前结束 | 补齐配置；Z015提交完成 |
| S020 | Cline已经写出摘要，固定响应服务未发结束调用 | 补发submit_and_exit；S021三工具完成、4次请求后退出0 |
| S022、S024 | 客户端再次解析特殊提示词参数 | OpenCode改走标准输入后S028原文匹配；Goose在S027确认原文保留并追加运行上下文 |

## Codex 文件工具链路的具体卡点

```text
首轮：模型请求 read_fixture
  -> 客户端拒绝：MCP tool call requires approval, but approval policy is never
  -> 工具服务没有收到 tools/call

调整工具审批设置后的记录
  -> 客户端报 Transport closed
  -> 后续请求报 429 Too Many Requests

离线排查
  -> 服务收到 initialize / notifications/initialized / tools/list
  -> 四种生命周期设置都没有收到 tools/call

独立协议驱动
  -> 同一服务完成读取与保存
  -> result.json 生成（R162）
```

下一步应在独立实验目录记录客户端与工具服务的双向消息和退出状态，定位工具发现后、正式调用前的连接关闭；修复后再接真实模型，检查读取、计算、保存与独立验收。原始记录为R152–R153、R156–R161，不能用R162替换这些客户端结果。

## 待继续的实际调用工作

1. Codex：补完上述文件工具调用链，保留普通输入与合成干扰输入两种案例。
2. Cline、Aider：现有证据已完成真实客户端与固定响应接口联通；下一阶段用已授权模型接口执行合成文件任务，核对工具调用和最终输出。
3. DSH：已有真实headless任务、系统skill读取与会话恢复记录；统一Web入口的任务粘贴与提交单独验证。

用户已要求当前先处理报告，虚拟机由其他会话使用。本轮停止虚拟机键盘操作，模型补测在可以独占实验终端后继续。没有更改系统服务、权限、快照或客户端个人配置。

## 核验文件

- `../validation/historical-answer-checks.json`：合成数据重算与历史答案比较。
- `../validation/follow-up-changes.json`：结果表关联修改，原状态、数值及其他列不变。
- `../validation/incomplete-record-audit.json`：15条历史“未完成”的后续归类。
- 历史原始输出：`experiments/comparison-run-20261130-01/v7-results.jsonl`。
- Windows复核任务：`review-comparison-01/`、`review-comparison-02/`、`review-recovery-03/`内的summary和result记录。
