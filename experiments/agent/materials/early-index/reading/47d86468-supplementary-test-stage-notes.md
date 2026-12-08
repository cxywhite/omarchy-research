历史实验材料阅读副本：[原文件](../../legacy/agent-integration-supplement-20261202-01/results/supplementary-test-stage-notes.md)。本副本只调整链接，原始记录和测试结果保持。

# Agent 接入补测阶段记录

日期：2026 年 12 月 2 日；时间为北京时间。

本轮已完成菜单模型、公共工具服务与参数适配原型的宿主机组件检查。虚拟机联调在客户端启动前遇到原实验目录消失，已暂停写入并关闭实验通信通道。

## 已完成的组件检查

| 检查 | 实际执行 | 结果 |
| --- | --- | --- |
| 原生菜单模型扩展 | 在 Windows Node.js 中执行从当前虚拟机读取且未修改的 MenuModel.js，合并 Cline、Aider、mini 三条扩展 | 条目数 426 → 429；名称搜索、别名路由、选中标记与启动动作检查通过；原条目保留，重复合并不产生重复项 |
| 公共工具服务 | 使用本地协议验证程序，通过标准输入输出与测试 MCP 服务交互 | 初始化成功，发现 3 个工具并完成 3 次调用；拒绝额外路径参数，输入文件哈希保持一致 |
| 配置化参数适配原型 | 对 Cline、Aider、mini、Goose 分别输入空任务、中文、特殊字符和多行提示词 | 16 项参数构造检查通过；新增 Goose 使用一份描述文件，公共核心文件 SHA-256 未变 |

菜单检查验证的是原版菜单模型的解析和合并行为。工具检查使用本地协议验证程序；参数原型只构造 argv。三组结果均按宿主机组件检查记录。

- [菜单模型完整结果](<../../../../../../experiments/agent-integration-supplement-20261202-01/host-component-results/menu-extension.json>)
- [公共工具服务完整结果](<../../../../../../experiments/agent-integration-supplement-20261202-01/host-component-results/mcp-fixture.json>)
- [参数原型 16 项输入与输出](<../../../../../../experiments/agent-integration-supplement-20261202-01/adapter-component-results/results.json>)
- [宿主机组件测试完整输入输出](46340614-host-component-test-input-and-output.md)

## 读取到的接入位置

当前系统分别提供默认 Agent 选择脚本、启动脚本、菜单扩展文件和 Skill 目录链接。原生菜单读取用户扩展文件 `.config/omarchy/extensions/omarchy-menu.jsonc`。菜单模型检查已验证通过该扩展格式增加三款候选的条目。

系统的 `omarchy-agent-crash` 收集进程信息、组织诊断提示词，并将诊断 Skill 的路径一并交给默认 Agent。相应源码快照已保留供后续联调使用。

- [菜单模型源码快照](../../legacy/agent-integration-supplement-20261202-01/source-snapshots/MenuModel.js)
- [菜单定义源码快照](<../../../../../../experiments/agent-integration-supplement-20261202-01/source-snapshots/omarchy-menu.jsonc>)
- [诊断入口源码快照](<../../../../../../experiments/agent-integration-supplement-20261202-01/source-snapshots/omarchy-agent-crash>)
- [Skill 链接配置源码快照](<../../../../../../experiments/agent-integration-supplement-20261202-01/source-snapshots/omarchy-provision-user>)

这些源码作为读取证据保存，未执行用户初始化或系统迁移脚本。

## 虚拟机执行中断记录

| 时间 | 观察 |
| --- | --- |
| 21:50:54 | 初次只读检查确认 Omarchy 4.5.0-3；上一轮目录及 Cline 二进制存在 |
| 21:55:42 | 尝试执行 Cline 帮助命令时，启动返回 FileNotFoundError；客户端未启动 |
| 21:57:48 | 只读复核确认指定 Cline 文件已不存在；系统动态加载器及新测试工作目录存在 |
| 21:59:15 | 确认上一轮整个 `/tmp/omarchy-agent-onboarding-from-zero-20261202-01` 目录已不存在；查询的 systemd-tmpfiles-clean 日志中没有记录 |

目录变化的原因尚待确认。发现变化后暂停虚拟机写入，后续虚拟机操作仅用于读取源码、核对状态和导出本轮已有证据。

- [初次环境记录](../../legacy/agent-integration-supplement-20261202-01/c01-inventory.json)
- [启动异常记录](../../legacy/agent-integration-supplement-20261202-01/c03-capabilities.json)
- [文件状态检查](../../legacy/agent-integration-supplement-20261202-01/c04-execution-diagnosis.json)
- [目录及清理日志检查](../../legacy/agent-integration-supplement-20261202-01/c05-readonly-drift-check.json)

## 下一阶段联调清单

1. 在新目录重新部署客户端，验证安装检测、安装入口及菜单启动链。
2. 实测原生支持与新增 Agent 的规则、Skills 发现和上下文加载。
3. 将已通过组件检查的公共工具服务接入真实 Agent。
4. 用合成错误日志验证诊断入口的任务转交。
5. 注入鉴权、限流、超时和异常响应，核对错误提示与进程退出。
6. 将配置化参数原型用于真实客户端，并记录适配文件与代码增量。

虚拟机联调等待确认是否有其他任务正在改动相同实验目录。

## 保留与核验

Omarchy 仍为 4.5.0-3。已检查的 8 项系统脚本及默认配置哈希保持不变。本轮虚拟机导出的 12 个文件已读回核验；宿主机上一轮的 146 个证据文件重新通过大小和 SHA-256 核验。实验通信通道已正常退出，退出码为 0。

- [最终系统状态](<../../../../../../experiments/agent-integration-supplement-20261202-01/guest-evidence/final-state.json>)
- [本轮导出文件清单](<../../../../../../experiments/agent-integration-supplement-20261202-01/guest-evidence/export-manifest.json>)
- [通信事件记录](<../../../../../../experiments/agent-integration-supplement-20261202-01/channel-events-01.jsonl>)
