# 实验材料取舍与来源映射

内部编辑记录，2026-12-04。本轮复核已有原始输出，未执行新负载；原报告、其他 AI 的整合方案和全部原始证据保留。正文候选见 [精选内容](selected-findings.md)。

## 取舍依据

按“记录是否完整、结果是否直接回答问题、是否能归因到所述对象”筛选；结果对 Omarchy 有利与否不影响取舍。机制与正确性采用读回、哈希、退出码和分支结果。性能优势需要区分版本、执行顺序、采样方式、宿主状态与具体改动。

| 材料 | 处理 | 原因 |
| --- | --- | --- |
| E10—E14 的策略、更新、启动参数、容量和迁移结果 | 正文重点 | 有原始输入、分支、实际值及复测记录，能说明具体产品行为 |
| E08 / M09 快照，E02 reflink | 正文支持 | 真实数据操作与哈希检查；用来说明 Btrfs 基础及恢复范围 |
| M05 压缩区段，E09 边界读取 | 正文支持 | 回到编码区段与内容校验；不从 st_blocks 推算压缩物理占用 |
| E01 / E05、M04 / M07 | 精简保留功能结果 | 保留软阈值事件、线程数、实际换出量、配额读回与校验；性能排名另存 |
| M08 实际 Agno 工作流 | Agent 主线重点 | 16 次调用含 4 次预热、12 次正式；保存对应结果和数据库核验 |
| E06 / E07 原始函数 | Agent 主线简述 | 有执行记录，说明作用域和接口；准确标注函数测试 |
| E04 OOM 事件 | 保留真实问题和复测 | 原日志记录三个其他终端受影响，不能改写成全程无影响 |
| 跨系统 CPU、内存、线程、磁盘速度排名 | 移出精选正文，保留复核表 | 硬件相同但内核和系统策略不同，宿主条件随时段变化；无法由排名分离出某项 Omarchy 改动 |
| 跨系统短任务 P99 | 移出精选正文，保留逐轮值 | 各轮唤醒数有 72—400 的变化，并有约 15 秒停止条件，尾部统计取样量不同 |
| BORE “稳定提升 29.2%”式开头和总结 | 移出精选正文，保留探索结果 | A→B 与 C→D 的幅度约为 30.1%、12.5%；顺序固定关/开/关/开，关闭状态四轮触发观察上限，开启状态均为 400 次 |
| 快照速度优势 | 移出精选正文 | 25 次正确性检查保留；耗时跨度大，速度排序不作为核心特点 |
| Agno 常驻时的系统跑分 | 移出精选正文 | 基准直接运行，服务常驻；这不是 Agent 调度同一任务产生的性能收益 |
| Agno 精确开销数字 | 留在复核材料 | 每类只有 3 次正式调用，顺序固定直接→HTTP；功能与持久记录更直接 |
| 早期 CPU 零记账、异常权重和失败配额样本 | 故障分析保留，性能排序不采用 | 单核计时诊断与异常原始样本仍保存；不与后续修复样本拼成性能收益 |
| GPU / 解压 / CPU 补丁源码分析 | 原报告源码章节保留 | 本轮做实验筛选，不把虚拟显卡或函数输入写成物理 GPU 跑分；源码阶段与运行版本分列 |
| SC00—SC06、EX01 新场景设计 | 保留其他 AI 的原方案 | 该入口当前说明完成方案整合，不能增加到已完成实验计数 |

BORE 合并值本身可以重算得到。本次调整的是“把一个顺序批次的合并比例当稳定性能结论”的写法，而不是删除不利或波动样本。原始 20 轮全部保留。

## 来源索引

| 本文编号 | 原始材料 / 复现入口 |
| --- | --- |
| E08—E13 | [补充用例输出](../../evidence/guest-supplement-tests-v1-relay-v2-output.txt)、[源码选择校验](../../validation/supplement-source-selection-v1.json) |
| E14 | [迁移复测](../../evidence/guest-migration-recovery-v2-relay-v2-output.txt)、[首轮与修复](../supplement-troubleshooting.md)、[原始对象校验](../../validation/migration-source-selection-v2.json) |
| E01、E02、E05 | [资源测试原始输出](../../evidence/guest-resource-tests-v2-output.txt) |
| E03、E06、E07 | [原始函数测试输出](../../evidence/guest-function-tests-v2-output.txt) |
| E04 | [事件日志](../../evidence/guest-diagnostics-output.txt)、[补充修复记录](../supplement-troubleshooting.md) |
| M04—M09 | [实验原始证据索引](../../../cross-system-lab-2026-12-04/analysis/matched-evidence-map.md)；本次逐文件哈希见下方校验 |
| M08 | [实际调用](../../../cross-system-lab-2026-12-04/evidence/arch-agno-tasks-01.json)、[数据库核验](../../../cross-system-lab-2026-12-04/evidence/arch-agno-completion-audit.json) |
| 原有内容稿 | [v3 原稿](../../drafts/system-report-content-v3.md) |
| 其他 AI 的整合工作 | [整合方案](../../../community-reproduction/integrated-experiment-plan.md)、[已有证据复核](../../../../../../evidence/referenced/deliverables/2026-12-04/community-reproduction/evidence-review.md) |

## 保留与临时复核区

- [性能复核表](tmp/performance-review-extract.md)仅为可重建摘录，来源是保留的结果汇总和原始记录。原始材料不移动到 tmp。
- [本次校验](../../validation/evidence-selection-v1.json)记录输入哈希、重算结果、输出校验和原件保留检查。
- [筛选脚本](../../scripts/review-experiment-evidence.py)只读原件并独占创建新成果；已有目标存在时停止，不覆盖其他 AI 的版本。
- 原稿中重复的 5.6 编号已列入后续合并调整项。本轮保留原稿，精选材料独立编号。

本次把精选内容作为两条报告主线的合并素材，不增加第三份正式调研报告。正文候选不含本地路径、内部文件名或凭据；来源与具体取舍集中在本文件。
