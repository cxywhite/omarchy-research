# 两份主报告的内容合并说明

本文件按当前两份主报告的真实章节定位新增证据。此轮只准备可合并内容，主Markdown与Word保持原样；合并前应核对用户后来亲自修改的版本。

## 系统报告

| 原章节 | 应补的具体内容 | 证据入口 |
| --- | --- | --- |
| 1 核心总结 | 资源策略、更新状态、条件化回收和数据复制四条主线；各自标明参数策略或代码改动 | [汇总](research-summary.md) |
| 2.2 权重变化时当前任务更新 | 0152辅助函数沿父组重算；L/4、L/8实例，跳过未入队及延迟实体 | [第五批](case-set-05.md) |
| 2.3 时间片保护 | 旧进度900/终点900，降权后进度800使旧终点意外再保护；新函数同步终点800 | [第四批](case-set-04.md) |
| 3.2–3.3 活跃GPU数据与重复扫描 | 原函数边界、回收失败解除保护、全保护状态扫描三次变一次、批量计数 | [第二批](case-set-02.md) |
| 4.1 原申请语义 | 原子交接保留阶数5的受控交错；分类输入与合并模型结果 | [补充实验](../../system-optimization-studies/kernel-and-service-fixtures/research-summary/results-and-analysis.md) |
| 4.2 交换页入队 | 四条件16组合的实际分支输出；保留对应内核性能环境缺口 | [证据类型表](../../system-optimization-studies/evidence-catalog.md) |
| 5.1 Btrfs解压输出 | 真实Zstd用户态组织：完整128KiB与末字节请求的复制量差异，非对齐调用次数 | [第三批](case-set-03.md) |
| 5.4 迁移记录与恢复 | 配置和记录错配、标记写失败后重跑、原Snapper保留名单、不可读配置root回退 | [第五批](case-set-05.md)、[第九批](case-set-09.md) |
| 5.5 更新失败链 | 更新互斥、空间查询失败策略、包事务管理归属，与既有E11失败阶段配合说明 | [第六批](case-set-06.md)、[第八批](case-set-08.md) |
| 6.1 资源规则 | 四条件参数拆分、实际组树对照、无竞争资源利用；高内存保护的56GiB门槛 | [第三批](case-set-03.md)、[第四批](case-set-04.md)、[第七批](case-set-07.md) |
| 6.3 OOM策略 | 两阈值状态机、双组计时独立；回收近期活动作为额外条件 | [第二批](case-set-02.md) |
| 6.5 真正执行者预算 | RPC调用者/服务端交换预算，服务子工具继承；24轮预算包含运行时占用 | [补充实验](../../system-optimization-studies/kernel-and-service-fixtures/research-summary/results-and-analysis.md)、[第二批](case-set-02.md) |
| 7 灵玑 OS建议 | 每条建议紧跟对应测得行为；保留机制归属，不把通用机制写成独有发明 | [研究汇总](research-summary.md) |

## Agent报告

| 原章节 | 合适的补充范围 | 证据入口 |
| --- | --- | --- |
| 4 多Agent控制与系统登录衔接 | 需要系统资源管理的执行者可独立成组；保持Herdr控制功能归属，不扩写为已存在的多Agent调度内核 | [预算归属实验](../../system-optimization-studies/kernel-and-service-fixtures/research-summary/results-and-analysis.md) |
| 5 更新依赖与失败处理 | 连续延期的待办状态、标记写失败重试、事务入口与系统scope | [第一批](case-set-01.md)、[第五批](case-set-05.md)、[第八批](case-set-08.md) |
| 附录B.3 底层资源与存储能力归属 | 一句话引用系统报告的分组与回收结论，避免复制整套性能表 | [证据归因表](../../system-optimization-studies/evidence-catalog.md) |

Agent报告的skills分发、客户端接入工作量、诊断交接和会话恢复没有在这轮重测，不因系统实验完成而改变其原结果。

## 合并时应保留的条件

1. CPU参数对照在现有Arch内核执行，已有Omarchy份额样本单列，不能混成跨系统性能排名。
2. 48/96MiB是预算诊断输入，不是Omarchy模型服务默认阈值。
3. GPU、内存交接和调度函数的适配层单列；真实Zstd库测试也仍是用户态输出组织。
4. 启动恢复与管理器重启存活未执行，普通进程组路径核验不能替代它们。
5. 报告中“1000Hz配置”表示内核配置选项；在启用tickless时，不将它解释为每个CPU每秒必然收到1000次实际定时中断。
6. 暂不改页面排版；先确认内容与来源，再集中生成两份最终Word。

当前主报告文件指纹见[审计记录primary_reports_at_audit](../../system-optimization-studies/kernel-and-service-fixtures/validation/cross-audit-02.json)。
