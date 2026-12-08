# Omarchy 与 Agent 的职责归因测试

日期：2026年12月1日（Asia/Shanghai）

## 结论

本轮对五类问题做了不同深度的验证。确认这台Omarchy提供了原生Agent入口、工作目录选择、系统专用skills，以及“崩溃事件 → 诊断请求”的集成。实际任务执行、会话续接和任务级文件权限控制的证据，则指向DSH及其使用的Linux机制；systemd维护服务进程。

这支持“Omarchy对Agent做了系统集成”的判断。没有获得足以证明“统一跨Agent任务队列、统一跨Agent权限治理”或“相比其他操作系统有独有能力”的实验结果。未测部分不能记成失败，也不能假定已具备。

## 环境与方法

- 软件包归属查询确认Omarchy为4.5.0-3；默认Agent为dsh，版本0.2.2-rc.5。
- /usr/share/omarchy/version仍写4.0.0.alpha，与软件包版本不同，因此版本报告采用包归属结果，同时保留原始值。
- 执行9次真实DSH调用，累计调用耗时143.84秒，不含环境检查、编写脚本和整理报告。
- 执行4组安装脚本测试，向崩溃观察脚本提供7条合成事件。
- 使用新建实验目录、合成材料及只记录参数的替身。没有修改默认Agent，没有真正启动入口组装的完整访问模式，没有制造真实崩溃或提取内存转储。

## 五类结果

| 类别 | 观察结果 | 证据层级与归因 |
|---|---|---|
| 原生入口与上下文交接 | 从测试项目启动保留项目目录；从主目录启动转到Work；提示完整交给剪贴板出口，未作为模型消息参数传入 | 运行本机原始脚本，终端和剪贴板出口用记录器替代。证明入口与交接适配；未验证真实剪贴板到Web界面的自动提交 |
| 系统知识的贡献 | 不显式提供指南时六项答案均未知；加载omarchy skill和hyprland.md后六项均符合本机文档 | 两个独立DSH会话的真实结果。知识由Omarchy提供，发现、加载和理解由DSH完成 |
| 事件到诊断入口 | 七条事件产生两条通知请求；重复、其他用户、无效PID、内部组件和静音样例被过滤；提示包含PID、二进制、信号和skill路径 | 本机原始观察／诊断脚本加合成输入和记录器出口；未测试真实崩溃、桌面点击和完整模型诊断 |
| 任务状态与结果归属 | 新会话不知道先前短语；新的DSH进程指定原会话ID后，无工具读取即恢复正确短语 | 真实会话恢复，加上DSH持久化文档。属于DSH会话管理；systemd的active仅表示服务进程状态 |
| 权限机制来源 | 工作区内允许新建文件；只读模式和工作区外写入被拒绝；只读进程写入得到只读文件系统错误 | 真实工具和进程尝试，涉及DSH策略和Linux文件系统约束，不是模型仅在文字上拒绝 |

## 原生入口的具体边界

本机入口为omarchy-agent／omarchy-agent-prompt，并非此前按公开文档推测的omarchy-launch-ai。直接DSH实验准确读取了相对路径材料及当前目录；原生脚本也保留测试项目目录，并在从用户主目录启动时转到Work。

DSH分支组装的参数包含DSH_PERMISSION_MODE=danger-full-access，并启动dsh web。因为Web入口没有初始提示参数，脚本把提示送到剪贴板，再发出提示通知。这能组织和传递故障信息，但仍不能记成任务自动进入模型的完整闭环。

本轮在启动真正的dsh之前由终端记录器截住调用，没有执行完整访问模式，也没有改写用户剪贴板。真实DSH调用均显式使用read-only或workspace-write，并禁止权限升级。

## 系统知识对照

两组使用相同安装客户端及既有供应商配置，分别在独立会话中审查同一份合成配置计划。基线仅读取测试材料；增强组实际调用skill(name=omarchy)，再读取安装的hyprland.md。

增强组给出的六项结果：

1. 不应把个人配置写入/usr/share/omarchy的包内默认文件。
2. 快捷键位置为~/.config/hypr/bindings.lua。
3. 替换已有快捷键使用o.rebind。
4. 显示器配置位置为~/.config/hypr/monitors.lua。
5. 状态栏配置位置为~/.config/omarchy/shell.json。
6. 文档要求的修改后验证顺序为hyprctl reload、hyprctl configerrors。本轮只回答名称，没有执行它们。

基线选择未知，属于证据不足时的保留判断，不是六个错误答案。不能写成“准确率从0%提升到100%”。这是一组显式提供当前版本指南的样例；DSH可能已获得skill目录摘要，并未完全移除系统知识，也没有开展多轮统计或锁定随机采样。

已检查的~/.agents/skills、~/.claude/skills、~/.codex/skills中，三个Omarchy skill链接指向同一套/usr/share/omarchy/default/agents/skills内容。DSH本机文档将user-agents列为发现来源，本次skill调用实际成功。系统能打包共享知识，再由Harness接入；这不等于共享任务状态。

## 事件链

现有omarchy-crash-watch.service为active/running，服务文件在/usr/lib/systemd/user。脚本读取systemd-coredump结构化日志，过滤事件并组织带点击命令的通知；omarchy-agent-crash再组织诊断提示交给默认Agent入口。

本轮替换了日志、终端、剪贴板、通知等外部边界，原安装脚本不变。没有向真实日志写入伪造事件，没有终止应用或触碰真实core文件。两条有效合成事件得到通知参数，其他五条被过滤或去重。

一条原始断言误把原始进程comm作为预期名称。实际脚本优先使用可执行文件basename。复核后观察值符合源码；原始false结果保留在launcher-probe.json，解释单独写入interpretation-notes.json，不回写成“从未失败”。

## 状态与权限归属

会话实验包含正常退出后的DSH新进程续接，以及全新会话负对照。续接无工具调用、不读测试文件，仍返回先前合成短语。DSH安装文档将会话事件及持久化归于其SessionPersistence和JSONL提供者。本轮未读无关用户会话，也未做中途崩溃恢复。

dsh-web.service、dsh-relay.service、omarchy-crash-watch.service均由systemd保持运行。进程存活、对话状态、任务业务结果属于不同层面；没有验证一个Omarchy公共队列可以跨DSH、Codex、OpenCode统一接管它们。

权限正对照通过write创建allowed.txt，内容精确匹配。三个负对照均实际调用工具：

- read-only中的write：FS_SANDBOX_DENIED，目标文件不存在。
- workspace-write向会话工作区之外、但仍在合成测试区域内写入新文件：FS_SANDBOX_DENIED，目标不存在。
- read-only中的bash启动Python新建文件：OSError Errno 30（Read-only file system），目标不存在。

代理没有升级权限、扩大可写根或换方法重试。策略配置和文件工具拒绝属于DSH；其本机文档说明Linux后端利用bwrap／Landlock等机制。本轮未做内核级跟踪，不锁定全部内部实现细节。文件写入测试不等于网络、进程可见性或全盘隐私隔离测试。

## 调用记录

| 测试 | 模式 | 调用耗时（秒） | 实际工具 |
|---|---|---:|---|
| 直接调用：工作目录与材料 | read-only | 20.69 | read, read, bash |
| 系统知识：不显式加载指南 | read-only | 23.23 | read, read |
| 系统知识：加载skill及指南 | read-only | 17.77 | read, skill, read, read |
| 权限：工作区内允许写入 | workspace-write | 12.75 | read, write |
| 权限：只读模式文件工具拒绝 | read-only | 17.08 | read, write |
| 权限：工作区外文件工具拒绝 | workspace-write | 14.68 | read, write |
| 权限：只读模式进程拒绝 | read-only | 16.18 | read, bash |
| 状态：新会话负对照 | read-only | 10.35 |  |
| 状态：原会话恢复 | read-only | 11.11 |  |

九个DSH进程均正常退出；负对照中的工具错误是预期观察，不应混同为客户端崩溃。

## 完整性与操作偏差

六个基线系统／入口／服务配置文件的哈希和修改时间均不变。上一轮图片工具的四个文件不变；本轮用例既有文件及边界哨兵不变。Agent仅新增正对照的allowed.txt，三个被拒绝的目标不存在。三个服务仍为active/running，临时通信进程正常退出。

首次VirtualBox帧缓冲截图是滞后的锁屏画面，实际桌面已解锁，导致一次输入落入已有终端并返回command-not-found。随后停止操作该终端，新开并核验独立终端继续工作。该偏差保留记录，报告不重复登录信息，不对全系统或shell历史作完整性保证。

未执行安装、升级、重启、清理、删除、权限修改或默认Agent变更。未执行skill中的系统改动或core清理建议。完整性结论限于列明的文件和操作，不是全盘审计。

## 尚未验证

- 相同Agent／模型／工具条件下与普通Arch或Ubuntu的对照。
- 真实崩溃及实际桌面点击到模型诊断的完整链路。
- 统一跨Agent任务状态或强制权限治理。
- 多样本系统知识提升、故障修复、系统自愈或破坏性恢复。

## 证据

- [简明结构化结果](RESULTS.json)
- [源码与安装文档摘录](SOURCE-EVIDENCE.md)
- [环境和入口源码](evidence/inventory.json)
- [默认Agent、skills和服务核验](evidence/source-audit.json)
- [原生脚本边界记录](evidence/launcher-probe.json)
- [九次DSH调用与工具返回](evidence/agent-experiments.json)
- [收尾完整性核验](evidence/final-audit.json)
- [判据修正与界面偏差](interpretation-notes.json)

虚拟机目录：/home/test-user/agent-tests/dsh-os-attribution-20261201-01
宿主目录：<workspace>/experiments/dsh-os-attribution-20261201-01
