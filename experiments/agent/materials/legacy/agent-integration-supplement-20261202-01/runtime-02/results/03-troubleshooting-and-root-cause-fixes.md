# 踩坑、根因与复测记录

首轮记录与修复记录使用不同文件保存。以下按问题说明实际现象、定位依据、修改范围和复测结果。

## 1. Cline 工具成功后仍循环请求

**现象：** 三个 MCP 工具均完成，摘要文件已生成，但客户端持续请求，最终达到 40 秒任务超时。首轮记录包含 266 次请求。

**根因：** 本轮采用 Cline 后台执行模式。请求里的系统说明和工具 schema 要求以 `submit_and_exit` 完成会话；合成接口仅返回结束文本，没有发送完成调用。

**修改与复测：** 在测试接口第二版中，核对三个工具结果和摘要文件后调用 `submit_and_exit`。最终 4 次请求、退出码 0。Agent 二进制和 Omarchy 原始脚本未改动。

证据：[首轮](../guest-evidence/evidence/mcp-cline-result.json)、[schema 与请求诊断](../d06-diagnose-cline-completion.json)、[复测](../guest-evidence/evidence/mcp-fixed-cline-result.json)。

## 2. Goose 未继承项目外的共享规则链接

**现象：** Skill 正文已加载，但链接到项目外的 `AGENTS.md` 标记没有进入请求。

**定位：** 六组对照分别测试普通文件、项目内部链接、项目外部链接，以及 chat/auto 模式。普通文件和内部链接均进入上下文，外部链接均未进入；操作系统可以读取所有目标文件。差异定位到规则加载的目录边界。

**修改与复测：** 保留原链接，在启动适配中将共享规则文本显式传给 `--system`。复测请求包含共享规则标记。

证据：[对照矩阵](../d11-os-source-rule-matrix.json)、[修复后](../guest-evidence/evidence/goose-shared-rule-fixed-result.json)。

## 3. argv 正确构造仍可能被 CLI 误读

**现象：** 含前导 `--` 的多行提示词使 OpenCode 退出 1、Goose 退出 2；服务端均未收到请求。

**根因：** 两款客户端把前导连字符文本当成选项。仅测试公共执行器输出的 argv 数组不能覆盖 CLI 自己的解析。

**修改：** OpenCode 在位置参数前加入 `--`；Goose 改为绑定形式 `--text=值`。两者开始发出真实请求。

**进一步发现：** OpenCode 对位置文本添加外层引号并转义其中引号，用户文本仍发生变化。增加标准输入桥接后，请求中的文本与输入逐字一致。Goose 的请求在原文后追加 `<turn-context>`；核对原文区段后确认没有丢失字符。

证据：[首轮](../guest-evidence/evidence/adapter-real-results.json)、[请求正文诊断](../d17-prompt-fault-diagnosis.json)、[OpenCode 最终复测](../guest-evidence/evidence/opencode-stdin-result.json)、[Goose 最终核对](../guest-evidence/evidence/goose-prompt-normalized-result.json)。

## 4. 首个模型请求可能只是生成标题

**现象：** Goose 的首个请求受到 12 秒延迟时，任务仍在约 1.8 秒结束；将其解释为“业务请求处理了 12 秒延迟”会出错。

**根因：** 完整请求体显示首个调用用于生成会话标题，之后还有包含工具定义的业务调用。首轮按请求序号注入故障命中了辅助流程。

**修改与复测：** 第三版测试接口按已核对的请求阶段注入故障。业务请求面对 12 秒延迟时，实际运行 13.62 秒后完成；单次 429 和无效 JSON 的业务请求均出现失败后重试成功的序列。四组恢复全部完成。

证据：[阶段定位](../d17-prompt-fault-diagnosis.json)、[业务故障复测](../guest-evidence/evidence/goose-task-fault-results.json)。

## 5. cgroup 监控脚本导致 MCP 初始化失败

**现象：** scope 超时测试中 MCP 进程记录为空，Goose 输出扩展初始化失败，随后继续运行。

**根因：** 监控脚本直接读取 `cpu.max`。没有启用 CPU controller 的该 scope 中不存在此文件，产生 `FileNotFoundError`，工具服务在初始化之前退出。

**修改与复测：** 新建第二版监控脚本，逐项检测控制器文件是否存在，缺失项记录为 null。复测记录到了实际 MCP PID、三个工具 schema 和同一 scope 路径；期限到达后无残留 PID，恢复后重新执行三工具链。验收要求非空工具进程记录，避免 `all([])` 造成误判。

证据：[首轮命令输出](../guest-evidence/evidence/goose-scope-deadline.json)、[第二版监控](../guest-evidence/mcp-process-tracer-v2.py)、[复测](../guest-evidence/evidence/goose-scope-deadline-fixed-result.json)。

## 6. 前台命令退出后仍有后台 Hub

**现象：** Cline CLI 任务完成且前台 PID 消失，实验 Hub 继续存在。

**定位：** 在新建 scope 中再次运行 CLI，前后 Hub PID 相同，Hub 的 cgroup 与前台 scope 不同，确认是可复用后台运行时的生命周期边界。

**处理：** 将 Hub 作为独立对象记入进程清单。所有测试完成后核对其 PID、启动时间、命令行及实验工作目录，再发送正常终止信号。最终仅属于本轮的后台服务和 Hub 均退出。

证据：[进程边界对照](../guest-evidence/evidence/cline-scope-hub-result.json)、[收尾核验](../guest-evidence/evidence/final-integrity.json)。

## 7. 静态顺序检查误把异常处理函数当成正常流程

**现象：** 简单字符串位置比较给出“防休眠未覆盖软件包更新”的错误结果。

**根因：** 源码前部的 cleanup 函数先定义了 stop 调用；该定义位置并不是正常更新路径中的执行位置。

**修改与复测：** 顺序检查限定到主更新路径，在软件包更新调用之后寻找正常 stop。得到 start、软件包更新、正常 stop 的正确顺序。原始脚本保持不变。

证据：[首轮检查](../guest-evidence/evidence/update-chain-source-check.json)、[修正检查](../guest-evidence/evidence/update-chain-source-check-corrected.json)。

## 8. CPU 采样存在离散，增加独立计时

50% CPUQuota 的样本比值分别为 59.43%、48.98%、77.59% 和独立校准的 49.90%。各轮均读回相同的 `50000 100000` 设置，并记录节流统计。复测同时记录 monotonic、raw、boottime、realtime 和进程 CPU 时间，最后用宿主机提交与收取结果的时间作独立对照。

独立校准为 10.000 秒计算区间、4.990 秒进程 CPU 时间、100 个节流周期。较早异常窗口的波动根因尚未确定，全部样本保留；没有据此修改内核、时钟源或调度设置，也没有把异常归因于 BORE 或某个虚拟化组件。

证据：[初测](../guest-evidence/evidence/cpu-quota-results.json)、[多时钟](../guest-evidence/evidence/cpu-clock-results.json)、[独立校准](../guest-evidence/evidence/clock-calibration-result.json)、[宿主机时间](../host-clock-comparison.json)。

## 9. 上一阶段临时目录消失的记录

上一阶段曾发现旧 `/tmp` 实验根目录整体消失，检查未确定其原因。用户确认没有其他任务正在清理或修改后，本轮使用新的 `/var/tmp` 隔离根目录，从宿主机已校验发布包恢复实验材料。旧阶段记录、失败输出和宿主机文件均保留。

本轮导出 706 份证据文件，并逐一核对大小和 SHA-256。新的隔离目录是保全实验数据的处理方式；旧目录消失原因仍作为独立记录保留。

证据：[此前阶段记录](../../交付结果/补测阶段记录.md)、[本轮导出核验](../export-verification.json)。
