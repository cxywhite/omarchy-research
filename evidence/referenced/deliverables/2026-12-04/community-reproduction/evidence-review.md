# 方案依据：已有实验和源码复核

本文件记录本轮只读核对得到的事实。下列运行结果来自已存在的实验日志；本轮没有再次施加这些负载。

## 1. CPU 计时问题发生在特定虚拟 CPU

原诊断在每个虚拟 CPU 上运行约半秒的计算循环，结果如下。小数仅用于定位计时问题。

| 虚拟 CPU | 墙钟时间（秒） | CPU 时间增量（秒） | 计算循环次数 | 观察 |
| --- | ---: | ---: | ---: | --- |
| 0 | 0.5001 | 0 | 2,528,000 | 计算发生，CPU 时间没有增长 |
| 1 | 0.5037 | 0.4801 | 2,254,000 | CPU 时间增长 |
| 2 | 0.5000 | 0.4782 | 2,581,000 | CPU 时间增长 |
| 3 | 0.5000 | 0 | 2,602,000 | 计算发生，CPU 时间没有增长 |
| 4 | 0.5002 | 0.4678 | 2,528,000 | CPU 时间增长 |
| 5 | 0.5001 | 0.5001 | 3,216,000 | CPU 时间增长 |

同一日志中，CPU 0、3 的 schedstat 执行时间字段也没有增长。方案因此增加逐 CPU 的计时验收，而不是继续使用旧配额实验的零时间数据。这里识别的是观测异常；后续诊断应先对照当前客体是否仍出现同样现象。

来源：[CPU 原始诊断](../../../../../experiments/system/materials/early-system-comparison/evidence/guest-cpu-diagnostics-output.txt)。

## 2. 本地已有一次跨终端的 OOM 影响记录

已有日志记录：测试任务位于应用组下，父应用组压力分别达到约 76.14%、76.55%、78.66%，越过当时的 50% 阈值并持续超过 20 秒。服务选择了三个其他终端 scope 进行处置。

后续复测把夹具放到独立实验子树。收尾检查显示该实验子树 MemoryCurrent=0、TasksCurrent=0，既有说明记录后续批次没有新增 OOM 处置。

这份材料已能说明为什么需要关注“启动入口决定的分组”。新方案使用已有事件和新的轻量进程树进行对照，避免为了得到同类证据再次让其他工作进程被终止。

来源：[触发与候选日志](../../../../../experiments/system/materials/early-system-comparison/evidence/guest-diagnostics-output.txt)、[收尾检查](../../../../../experiments/system/materials/early-system-comparison/evidence/guest-final-check-output.txt)、[问题与处理记录](../../../../../experiments/system/materials/early-system-comparison/analysis/supplement-troubleshooting.md)。

## 3. 运行事件与研究源码的阈值不是同一组

| 对象 | 压力阈值 | 持续条件 |
| --- | --- | --- |
| 上述实际事件日志 | 50% | 超过 20 秒 |
| 当前固定源码配置 | 60% | 10 秒 |

每轮实验需要保存实际生效配置，同时标明源码提交。将日志中的触发条件直接写成当前源码默认值，会混合两套环境。

来源：[日志](../../../../../experiments/system/materials/early-system-comparison/evidence/guest-diagnostics-output.txt)、[固定源码中的 oomd 配置](../../../../../source-code/omarchy/58a8c6aec092/etc/systemd/oomd.conf.d/10-omarchy.conf)。

## 4. 模型资源策略已经验证生效，新增实验应测收益

固定源码为模型设置 CPUWeight=20、Nice=10、best-effort 7 的 I/O 优先级，以及 OOMScoreAdjust=500。已有 E10 将这些参数落到独立测试进程并读回。

新方案的 C04/I02 在这一基础上增加“前台等待时间”和“后台完成量”。这能将策略介绍转成可以评价的系统优化，而不再重复参数存在性检查。

来源：[E10](../../../../../experiments/system/materials/early-system-comparison/analysis/supplementary-experiments.md)、[模型资源组](../../../../../source-code/omarchy/58a8c6aec092/etc/systemd/user/app-models.slice)、[模型进程参数](../../../../../source-code/omarchy/58a8c6aec092/etc/systemd/user/omarchy-agent-local-model-.service.d/10-omarchy.conf)。

## 5. 快照策略的替换入口已经找到

本地固定提交 `58a8c6aec092c4dd92fce019d941d0dc63794209` 中，升级函数调用快照配置脚本。脚本随后把模板安装到 Snapper 的 root 配置，而模板使用数量限额 5、important 限额 5、最小年龄 0，并关闭时间线创建。

因此可以设计两个紧密相连的离线实验：先记录自定义字段被怎样改变，再把新旧策略交给同版本 Snapper 的原始选择逻辑，比较恢复点候选名单。全程保留输入和输出，实际清理动作由记录器替代。

这也为社区升级反馈提供了明确的源码检查入口。历史事故单独固定其版本；本轮当前源码观察单独记录。

来源：[升级函数，689–699 行](../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-upgrade-to-quattro#L689-L699)、[快照配置脚本](../../../../../source-code/omarchy/58a8c6aec092/install/config/snapper.sh)、[模板](../../../../../source-code/omarchy/58a8c6aec092/default/snapper/root)。

## 6. 已有结果怎样复用

| 已有实验 | 已经提供的证据 | 新方案补充的内容 |
| --- | --- | --- |
| E01 / E04 | MemoryHigh 压力行为、误入应用组的影响与独立子树复测 | 入口与进程树、真实事件影响范围 |
| E08 | 真实 Btrfs 只读快照、旧内容、独立恢复副本及嵌套子卷行为 | 保留策略改变后哪些恢复点可选 |
| E09 | 压缩与不压缩夹具的 76 次读取正确性 | 有条件的性能 A/B；当前先保留正确性证据 |
| E10 | 模型资源参数落到真实进程与资源组 | 响应收益、吞吐代价、单项参数贡献 |
| E11 | 六种更新流程故障注入 | 快照自定义策略被替换的专门用例 |
| E14 | 恢复系统内容与保留迁移标记之间的关系 | 与恢复点保留名单形成完整状态图 |

来源：[补充实验记录](../../../../../experiments/system/materials/early-system-comparison/analysis/supplementary-experiments.md)、[既有下一阶段计划](../../../../../experiments/system/materials/early-system-comparison/analysis/next-experiment-priorities.md)。

## 7. 社区材料的使用方式

下列链接来自用户提供的社区材料，作为研究问题入口保存。本轮在线工具未返回可用正文，方案中的数值判断采用本地原始记录与固定源码；社区帖子中的功耗、帧率和受影响数量没有作为本机实测结果使用。

| 材料 | 对应研究问题 |
| --- | --- |
| [GNUGENT 内核体验](https://www.gnugent.com/omarchy-has-its-own-kernels-now-and-one-of-them-is-special) | 后台持续、突发负载下，前台响应如何变化 |
| [Reddit 空闲功耗评论](https://www.reddit.com/r/omarchy/comments/1whpwin/comment/pa4zna8/) | 空闲活动与实际功耗分别怎样测量 |
| [GitHub 进程组问题 #9799](https://github.com/omacom/omarchy/issues/9799) | 终端启动的不同工作如何被分组，处置会波及谁 |
| [快照使用体验](https://blog.eyebrowkang.com/tech/omarchy-first-taste/) | 用户为什么需要可用的恢复点 |
| [GitHub 快照策略问题 #12551](https://github.com/omacom/omarchy/issues/12551) | 升级改变策略后哪些历史恢复点受影响 |
| [Reddit 优化证据讨论](https://www.reddit.com/r/omarchy/comments/1whpwin/comment/pa4iqvx/) | 上游能力、项目参数选择和新增补丁分别如何归因 |

所有本地来源的路径、SHA256 和对应用途保存在 [来源映射](tmp/source-and-evidence-map.json)。
