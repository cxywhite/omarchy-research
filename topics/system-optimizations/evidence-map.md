# 阅读结论时如何找到对应证据

本表按研究问题归类，避免把真实系统运行、原函数测试和模拟输入合成一个通过率。

| 研究问题 | 运行对象 | 代表证据 | 可直接得到的结论 |
| --- | --- | --- | --- |
| 模型资源策略如何分配CPU | Arch现有内核，同级真实进程组 | [第三批12轮](../../experiments/system/stage-records/batch-03.md) | 组权重调整后，持续竞争的CPU份额变化 |
| Nice和分组有什么关系 | 同组/分组的实际任务 | [第四批九轮](../../experiments/system/stage-records/batch-04.md) | 组际分配与组内优先级应分层解释 |
| 低权重是否浪费空闲算力 | 无合成竞争者的实际任务 | [第七批六轮](../../experiments/system/stage-records/batch-07.md) | 低权重任务仍可使用大部分空闲单CPU时间 |
| 内存预算计入什么 | 真实cgroup、固定工作集 | [第二批24轮](../../experiments/system/stage-records/batch-02.md) | 工作集与运行时占用共同触发软阈值 |
| 请求服务时谁受预算限制 | 实际本机RPC及子进程 | [补充实验第1节](../../experiments/system/supplemental/results-and-analysis.md) | 独立服务使用自己的预算，子进程继承所属组 |
| 更新锁是否互斥 | 原Omarchy脚本+真实flock | [第六批](../../experiments/system/stage-records/batch-06.md) | 竞争者拒绝，描述符继承有效，释放后可重获 |
| 标记失败如何重试 | 原迁移器+合成配置与写入故障 | [第五批](../../experiments/system/stage-records/batch-05.md) | 配置完成但记录未完成会重跑；需幂等配置逻辑 |
| 升级参数是否进入统一入口 | 原守卫+合成参数 | [第八批](../../experiments/system/stage-records/batch-08.md) | 参数分类与显式放行标记的实际处理 |
| 事务由哪个管理器负责 | 原包装argv记录+独立真实探针 | [第八批](../../experiments/system/stage-records/batch-08.md) | 选择系统scope后进程进入system.slice |
| 恢复点是否保留 | 原Snapper C++函数+合成元数据 | [补充实验第3节](../../experiments/system/supplemental/results-and-analysis.md) | 给定数量、年龄、配对、重要性条件的候选名单 |
| 配置不可读怎么办 | 原选择前缀+真实root grep | [第九批](../../experiments/system/stage-records/batch-09.md) | 读取回退条件、失败出口与选择结果 |
| 请求字段是否一致交接 | 原合并函数+原子适配层 | [补充实验第4节](../../experiments/system/supplemental/results-and-analysis.md) | 受控交错与合并模型下的正确字段状态 |
| GPU回收何时停止重复扫描 | 原控制函数+回收结果替身 | [第二批](../../experiments/system/stage-records/batch-02.md) | 全保护条件下减少扫描调用，其他退出条件保留 |
| 权重变化是否破坏保护状态 | 原函数+合成调度实体 | [第四、五批](../../experiments/system/stage-records/batch-04.md) | 虚拟时间及保护终点更新的具体边界 |
| 解压直接输出省去什么 | 真实libzstd+用户态输出组织 | [第三批](../../experiments/system/stage-records/batch-03.md) | 校验一致的目标输出及显式复制量变化 |

## 归因用语

- 组权重、Nice、进程组、flock和Snapper来自已有机制；Omarchy的增量是参数选择、管理入口和流程连接。
- 内存交接、Xe回收和Btrfs直接输出等以固定Omarchy包仓库实际采用的补丁为对象。实验展示代码差异；没有据此认定全球独有或全部由Omarchy原创。
- Arch配置移植测试与已有Omarchy运行样本分别保存。源码基线、运行内核与用户态库版本各自记录，不能合称一个系统版本。
- 用户态函数、分支和元数据测试用于正确性与流程说明；内核吞吐、尾延迟、锁竞争仍需要对应运行路径和匹配内核。

## 尚需环境的工作

短周期计时的最终责任组件、匹配内核的补丁性能、真实Xe设备回收、启动恢复及管理器重新执行后的升级事务存活，仍按[完整状态表](../../evidence/referenced/deliverables/2026-12-06/system-experiment-results/execution-status.md)记录。已修复的是持续CPU竞争的观测偏差，不是虚拟机全部计时问题。

## 已排除的无效记录

被关闭的断言首轮、未命中的命令替身、重复或时间不一致输入、低优先级任务自记录窗口，以及未通过验收的周期延迟样本，都保留原始材料并从相应最终结论中排除。具体见[独立审计](../../experiments/system/materials/system-followup-2026-12-06/validation/overnight-cross-audit-01.json)与各批修复说明。
