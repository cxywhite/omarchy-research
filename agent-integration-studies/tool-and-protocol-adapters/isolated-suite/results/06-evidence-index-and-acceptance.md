# 证据索引、参考来源与最终验收

## 1. 最终验收

最终验收为 18/18 项。这些项目按各自验收条件确认，首轮失败没有被覆盖为成功。

| 验收项目 | 结果 |
| --- | --- |
| 三款 Agent 的实际三工具调用 | 通过 |
| 三款 Agent 的共享 Skill 正文加载 | 通过 |
| 共享规则加载及 Goose 修复 | 通过 |
| 空配置安装、检测、重复调用与菜单检查 | 通过 |
| Cline 多行提示词 | 通过 |
| OpenCode 标准输入原文传递 | 通过 |
| Goose 原文区段及运行上下文核对 | 通过 |
| 原生崩溃入口向两款 Agent 转交 | 通过 |
| 3×4 故障矩阵的恢复 | 通过 |
| Goose 四组业务请求故障复测 | 通过 |
| Cline 5 秒截止时长与恢复 | 通过 |
| scope 截止时长、真实工具子进程与恢复 | 通过 |
| Agent 与工具资源边界继承 | 通过 |
| Cline 前台与已有 Hub 进程边界 | 通过 |
| Btrfs 克隆及源文件内容保持 | 通过 |
| CPU、内存与任务数控制值读回 | 通过 |
| CPU 节流与独立计时校准 | 通过 |
| 更新主流程的源码顺序核对 | 通过 |

证据：[汇总 JSON](../guest-evidence/evidence/test-summary.json)、[最终完整性](../guest-evidence/evidence/final-integrity.json)、[逐文件导出核验](../export-verification.json)。

## 2. 文件与系统状态

706 份证据文件已导出到宿主机，逐一验证字节数和 SHA-256，总原始大小 39,670,240 字节。VM 证据压缩包为 3,658,918 字节，SHA-256：

```text
cb7c5b785945a9a285e43e86207daf33c03addb5139fcc064518b155f737a1dd
```

七份原生入口脚本和实际用户的默认 Agent 配置，实验前后哈希均相同。三个本地测试模型服务和本轮 Cline Hub 均已正常退出；本轮目录关联的剩余进程数为 0。通信通道已收到 guest_finished 并关闭，宿主进程退出码 0。

修改和新增仅涉及本轮实验目录、独立测试 HOME，以及本次创建的 transient scope。原有报告、失败记录、发布包、系统脚本和用户配置均保留。未执行系统升级、重启、引导修改、快照恢复、快照清理、卸载或文件删除操作。原有系统目录中的快照和更新脚本作为只读取证材料保存。

## 3. 证据目录

| 位置 | 内容 |
| --- | --- |
| [guest-evidence/evidence](../../../../repository-validation/reference-indexes/evidence-e0dffcfe.md) | 每条命令与每项结果 JSON、服务请求日志、最终核验 |
| [guest-evidence/cases](../guest-evidence/cases) | 隔离配置、实际请求、工具输出、描述文件与安装回执 |
| [guest-evidence/originals](../guest-evidence/originals) | 实验前原生 Omarchy 入口脚本 |
| [guest-evidence/os-sources](../guest-evidence/os-sources) | 内核相关配置、更新和快照链路源码 |
| [导出清单](../guest-evidence/export-manifest.json) | 706 份文件的路径、字节数和摘要 |
| [符号链接记录](../guest-evidence/export-symlinks.json) | VM 中测试链接的路径和目标 |
| [完整命令输出](05_完整命令输入与结果输出.md) | 命令、stdout、stderr、退出码、工作目录和耗时 |
| [完整阶段会话](07_终端阶段完整会话.md) | 每一阶段的输出，链接对应执行源码 |

完整证据包收录本轮报告、原始证据、阶段源码和阶段输出。索引中的前轮材料继续保留在原工作区，其位置通过相对链接给出。

## 4. 按阶段查找

| 阶段 | 内容 |
| --- | --- |
| d01–d03 | 系统清单、包部署、真实 CLI 基线 |
| d04–d08 | MCP 首轮、Cline 完成协议定位与修复、共享 Skill 加载 |
| d09 | 从空配置安装 Cline |
| d10–d12 | 系统层清单、内核与规则矩阵、CPU 与 CoW 实验 |
| d13–d15 | 真实参数与诊断转交、故障矩阵、描述修复和受控会话 |
| d16–d18 | 系统配置核对、请求阶段与参数诊断、独立时钟校准 |
| d19–d20 | 业务请求故障、标准输入修复、截止时长与监控修复 |
| d21 | Cline 前台 scope 与已有 Hub 边界 |
| d22 | 18 项验收、进程收尾、原始文件校验和证据导出 |

## 5. 查看完整命令与结果

可直接打开 `05_完整命令输入与结果输出.md`。也可使用本目录的只读查看脚本，按证据文件名查看单项：

```text
python 查看完整输出.py --list
python 查看完整输出.py managed-goose-mcp.json
python 查看完整输出.py goose-scope-deadline-fixed-recovered.json
```

这些命令只读取已保存的记录。各 dxx 脚本是本轮执行源码，使用专门的隔离路径和独占创建机制；历史队列不重放。

## 6. 参考来源与证据口径

本机行为以固定版本的已安装源码、运行参数和实验请求为依据。以下链接用于解释相关机制：

- [Linux 内核：cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)
- [systemd：资源控制参数](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)
- [systemd：scope 生命周期与截止时长](https://www.freedesktop.org/software/systemd/man/latest/systemd.scope.html)
- [Btrfs：Reflink](https://btrfs.readthedocs.io/en/latest/Reflink.html)
- [BORE 调度器项目](https://github.com/firelzrd/bore-scheduler)
- [OpenCode：Agent Skills](https://opencode.ai/docs/skills/)
- [Cline：Skills](https://docs.cline.bot/customization/skills)
- [Goose：项目提示与上下文](https://goose-docs.ai/docs/guides/context-engineering/using-goosehints/)

以上八项官方文档或项目链接已于 2026 年 12 月 2 日核对，均可打开相应内容。在线文档用于说明机制，本机版本行为由所链接的原始实验记录支撑。

此前接入材料：[已登记 OpenCode 与新增 Goose 对照](../../../client-adapters/registered-client-workflows/controlled-run-01/results/integration-workflow-comparison.md)、[Cline/Aider/mini-SWE-agent 从零接入](../../../agent-onboarding-from-zero-20261202-01/交付结果/三款新增Agent接入实验.md)。

## 7. 保留的测量与调查事项

CPU 多轮采样存在离散，较早异常窗口的具体原因仍未确定；全部原始值、独立时钟校准与节流统计已保存。上一阶段旧 `/tmp` 目录消失的原因也没有被归因为某个清理机制。本轮采用新的隔离目录并完整校验证据，没有改动系统来尝试掩盖这两项观察。详见[踩坑记录](03_踩坑与根因修复.md)。

启动分区配置的普通用户读取受到权限限制。本轮快照部分采用已安装源码、Snapper 可读配置和同步服务状态作为证据，系统恢复与引导切换没有执行。
