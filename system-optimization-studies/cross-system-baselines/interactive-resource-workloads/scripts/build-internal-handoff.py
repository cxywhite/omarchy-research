"""Create a complete internal evidence map and public entry without overwriting main reports."""
import json,os,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT.parents[1]/'deliverables/2026-12-04/community-system-results'
assert (OUT/'content-manifest.json').is_file()
INTERNAL=OUT/'internal'; assert not INTERNAL.exists()
audit=json.loads((ROOT/'validation/supporting-evidence-final-01.json').read_text(encoding='utf-8')); assert audit['passed']
def read(p):return (ROOT/p).read_text(encoding='utf-8')
def link(label,path):return '['+label+']('+os.path.relpath(path,INTERNAL).replace('\\','/')+')'
sources=[
('完整性能正确性与硬件核验','validation/matrix-evidence-audit-final-01.json'),
('进程树及模型参数核验','validation/supporting-evidence-final-01.json'),
('共同参数清单','analysis/comparison-parameter-contract-01.json'),
('CPU、展开、事件、进程线程逐轮 JSON','analysis/paired-community-final-01/rounds.json'),
('模型逐轮 JSON','analysis/paired-model-final-01/rounds.json'),
('模型首次失败与复测索引','analysis/paired-model-final-01/failed-rounds.json'),
('持续计算逐轮 JSON','analysis/paired-throughput-final-01/rounds.json'),
('空闲观测逐轮与进程数据','analysis/paired-idle-final-01/rounds.json'),
('CPU 双窗口配对效果','analysis/paired-effects-final-01/cpu.json'),
('持续计算配对效果','analysis/paired-effects-final-01/shares.json'),
('模型线程与策略配对效果','analysis/paired-effects-final-01/models.json'),
('Omarchy 实际入口树','evidence/cs-tree-omarchy4g-01.json'),
('Arch 实际入口树','evidence/cs-tree-arch4g-01.json'),
('源码与已安装版本对应','analysis/source-and-runtime-attribution.md'),
('公开来源核对','sources/community-source-review-02.json'),
('模型资产哈希与测量语义','sources/pinned-llama-measurement-semantics.json'),
('模型合成 token 输入复核','sources/model-benchmark-input-review.json'),
('计时路径定位','analysis/timer-diagnostic-and-inference-protocol.md'),
('模型启动门槛根因','analysis/model-admission-root-cause.md'),
('启动门槛修订及已有样本验收','validation/model-admission-revision-01.json'),
('宿主低内存中断与修复','analysis/host-pressure-interruption-02.json'),
('保存状态恢复停顿与重启复测','analysis/recovery-freeze-and-retest.md'),
('保存状态生命周期纠正','analysis/saved-state-lifecycle-audit.md'),
('两次精确授权的执行状态','validation/recovery-authorizations-used-01.json'),
('完整保护副本清单','backups/pressure-omarchy-preserved-01/manifest.json'),
('最终虚拟机与完整保护副本核验','validation/final-preservation-state-01.json'),
('实验结束时保存状态操作','evidence/cs-omarchy-final-save-01.jsonl'),
('Omarchy 最终内核事件检查','evidence/cs-omarchy4g-kernel-events-final-01.json'),
('最终报告取舍设计','analysis/final-evidence-selection-design.md'),
]
assert all((ROOT/p).is_file() for _,p in sources)
index='# 内部证据索引\n\n本目录保存复核、取舍与交接信息，不用于展示。四份报告正文位于上一级 reports。\n\n'
index+='\n'.join('- '+link(label,ROOT/path) for label,path in sources)+'\n'
index+='\n## 原始输入输出\n\n'
index+=link('完整原始证据目录',ROOT/'evidence')+'保存逐轮参数、stdout/stderr、有效资源策略、退出码和宿主时序。所有标签保留；首次失败有独立记录。\n'
completion='''# 实验完成与取舍

## 完成数量

共 224 个正式性能轮次、82 个计划预热，另有 6 轮空闲观测、21 次路径观察和两份独立服务身份记录。试跑和诊断不计入这些正式轮次。

| 实验 | 为什么做 | 实际执行与结果 | 解释与展示选择 |
| --- | --- | --- | --- |
| CS01 周期 CPU / 检索 | 检验持续、突发竞争及权重/Nice 的前台影响 | 两系统、13 条件、每条件 5 轮，共 130 轮；两窗口反向安排，正确性通过，记录完成率和逐轮延迟 | Arch 阻塞唤醒异常及跨窗波动保留，不制作内核速度排名；完整数字列于下方 |
| CS01 进程 / 线程创建 | 检查固定数量的创建与等待成本 | 两系统各 5 轮，每轮分别顺序创建 128 个进程和 128 个线程，均成功 | 原生 C/pthread 避开 Python GIL；耗时受当前系统组合及计时影响，内部留存 |
| CS01 持续 CPU 份额控制 | 单独验证后台降权的资源分配效果 | 两系统、两档权重、各 3 轮，共 12 轮；每轮前台份额上升、后台工作减少 | 纳入四份材料，解释通用 cgroup 机制与 Omarchy 参数选择 |
| CS02 进程归组 | 确认 Agent 限制能否覆盖实际工具执行者 | Shell / 独立组 / 既有服务两边各三次；Omarchy TUI 三次 | 纳入；直接子进程继承执行组，请求服务仍在服务组 |
| CS03 数据展开 | 检查诊断导出阶段的内存与并发成本 | 两系统、两位置、两并发、各三轮，共 24 轮；输出与持久副本哈希正确 | 纳入；16 MiB 缩小模型，峰值包含夹具，file 包含 shmem |
| CS04 轮询 / 事件 | 验证公开性能记录中的通知机制价值 | 两系统、两机制、各三轮，共 12 轮；每轮 50 事件全部按序处理 | 纳入为合成机制实验，来源与本地测量分开 |
| CS04 空闲观察 | 识别当前会话常驻开销 | 每边稳定等待后观察三轮，记录进程与宿主 VM 开销 | CLI 与完整桌面不同，内部描述，不制作桌面资源效率排名 |
| CS05 CPU 小模型 | 检验线程预算及优先级对真实推理的影响 | 两系统、3 个线程数、2 种策略、各三轮，共 36 轮 | 纳入；固定二进制、模型和测量参数，pp512/tg64 分别说明 |
| CS06 图形验收 | 确认双方是否具有同一图形测量通路 | Omarchy 有 Hyprland/Mesa，离屏探针为 llvmpipe；Arch 缺少 EGL/Mesa 和桌面 | 条件验收未满足，不执行帧率排名，不以 3D 勾选推断物理 GPU 路径 |

## 计数与解释

“正确性通过”指工作负载和结果校验完成，漏期仍按实测值保留。公开结果明细收录持续计算 12 轮、模型 36 轮、展开 24 轮和事件机制 12 轮，共 84 个正式轮次，另有入口观察。其余 140 个性能轮次及 6 次空闲观察完整保存在内部索引，不混入公开优劣结论。

Omarchy 第一窗口的两轮检索改善不能替代本批完整五轮及窗口分层。实际桌面与 Arch CLI 的常驻负载不同，CPU 内核也不同。策略结论采用同系统内参数对照；资源组权重在两边都生效。

## 原始失败与修复

- Arch 正式模型轮曾因宿主低内存通知被停止，模型未启动。用户关闭非必要应用后，新标签复测完成，原失败保留。
- Omarchy 模型首次试跑在 2 GiB 启动断言处失败。桌面驻留量使 MemAvailable 约 1.97 GiB，无 PSI 增长或交换；按实测峰值核算后使用 1.75 GiB 启动门槛，新试跑及正式矩阵完成。两边测量代码和资源上限相同。
- 保存状态恢复后 Omarchy 客体停顿；用户授权一次 reset，期间 VirtualBox 宿主进程访问异常而 aborted。完整保护副本与日志保留，从原磁盘启动后重验并重新预热。第二窗口保留冷启动背景。
- Arch 计时异常定位到阻塞唤醒路径，未分离宿主中断投递与客体处理的具体责任。没有修改 Hyper-V、时钟源、内核或安全配置。

## 完整周期任务与检索结果

'''+read('analysis/final-result-tables-01/cpu.md')+'\n## 进程与线程创建\n\n'+read('analysis/final-result-tables-01/lifecycle.md')
integration='''# 两份主报告的合并建议

现有两份主报告由其他 AI 编辑，本次没有覆盖它们。新增四份补充材料全部源于完成后的重复数据。

1. Agent 主线：把应用入口和资源归组实测加入“工具执行边界”；使用三棵示意关系解释直接子进程、图形应用 scope 和独立服务请求。
2. 系统主线：摘要优先采用持续计算 CPU 份额结果；将旧两轮 P95 改善百分比替换为本批完整复核后的表述。
3. 模型资源节：引入有效 CPU 预算、真实小模型的线程矩阵和优先级对照。CPUWeight 表示同层相对权重，不是固定 CPU 百分比。
4. 诊断内存节：补入 Arch 同条件结果，说明 file 包含 shmem、磁盘输出仍有页缓存，保留合成 16 MiB 与三轮重复条件。
5. 内核源码章节：源码版本与实测内核版本分别保留；CONFIG_HZ=1000 与 NO_HZ 的含义分开，不写每个空闲 CPU 固定每秒收到 1000 次节拍。
6. 图形与空闲：不增加本批 GPU 性能排名或 CLI/桌面效率排名。

建议直接复用研究发现中的关键段落与图示；实验报告用于方法附件；结果明细用于数字核对；踩坑记录保留根因和复测。无须将本内部文件并入正文。
'''
readme='''# Omarchy 社区系统实验补充材料

本目录包含四份中文内容稿，目录和文件采用英文命名。原有两份主调研报告保持原样，页面排版尚未处理。

- [调研发现](reports/research-findings.md)：源码动机、代表性实测与可参考的做法。
- [实验报告](reports/experimental-report.md)：每项的目的、方法、结果与结论。
- [结果明细](reports/result-details.md)：重复轮次、中位数、范围与逐轮数字。
- [踩坑记录](reports/troubleshooting.md)：资源边界、内存记账、夹具故障与修复。

本批完成 224 个正式性能轮次、6 轮空闲观测及 21 次启动/服务路径观察。公开材料采用可解释的重复结果；完整样本、故障证据和取舍依据保留在 [内部证据索引](internal/evidence-index.md) 与 [实验完成记录](internal/completion-and-selection.md)。

与现有两份主报告的衔接位置见 [合并建议](internal/report-integration.md)。

实验已结束，五台虚拟机均已保存。原三台虚拟机的最终元数据与恢复操作前一致；约 11.66 GiB 完整保护副本已通过逐文件 SHA-256 复核。恢复与重启的两次具体授权均已使用，后续启动需按当前工作区规则处理。
'''
INTERNAL.mkdir()
for p,text in [(INTERNAL/'evidence-index.md',index),(INTERNAL/'completion-and-selection.md',completion),(INTERNAL/'report-integration.md',integration),(OUT/'README.md',readme)]:
    with p.open('x',encoding='utf-8') as f:f.write(text)
    assert p.read_text(encoding='utf-8')==text
print(json.dumps({'created':['README.md','internal/evidence-index.md','internal/completion-and-selection.md','internal/report-integration.md'],'formal_rounds':audit['formal_performance_rounds']}))
