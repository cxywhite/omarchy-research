# 查看结果与复跑

本目录记录 Omarchy 4.5.0-3 中 OpenCode 与 Goose 的终端接入实验。

- [接入流程对照](接入流程对照.md)：实际流程、ASCII 图、适配代码和改动量。
- [完整命令与输出](complete-commands-and-output.md)：按执行顺序保留命令输出、错误、修正及复测记录。
- [验证摘要](验证摘要.json)：版本、补丁统计、系统文件完整性及复跑结果。
- [虚拟机证据清单](../guest-evidence/evidence-manifest.json)：逐文件字节数和 SHA-256。
- [完整证据归档](../../../../../reproduction-guides/evidence-package-indexes/controlled-run-01-expanded-evidence.md)：49 个已校验文件，包括原始终端日志、实际脚本及补丁。
- [任务回包的并排截图](../../../illustrations/case-09.png)。

在虚拟机终端执行下面这一行，即可复跑两个真实 CLI 客户端的本地接口验证：

```bash
/usr/bin/python3 -B /tmp/omarchy-agent-integration-20261202-01/replay-cli-tests.py
```

该脚本已实际复跑，OpenCode 和 Goose 均为 PASS。每次运行创建新的测试目录，输出完整命令、标准输出、标准错误、退出码和请求记录，并保存各自的 `result.json`。接口使用本地固定回包，凭据为测试字符串。

虚拟机测试目录：`/tmp/omarchy-agent-integration-20261202-01`。

其中 `adapted-bin` 保存 Goose 适配副本，`originals` 保存原脚本快照，`portable` 保存两种已验证的真实客户端。原系统脚本和用户默认 Agent 配置保持不变。

直接 CLI 结果位于 `opencode-protocol/result.json` 与 `goose-protocol/result.json`；独立复跑结果的具体位置见 `replay-validation.json`。交互界面的完整原始输出保存在各组 `launches` 目录内的 `terminal.log`，控制字符与重绘记录均保留。

执行记录中的准备阶段异常及修正过程保留在完整记录中。最终结果以已完成的桌面回包、独立复跑与完整性核对为依据。
