from pathlib import Path
from hashlib import sha256
import json, difflib, re, sys

sys.stdout.reconfigure(encoding='utf-8')
root = Path(r'/workspace\deliverables\2026-12-03')
stage = root / 'tmp/system-agent-workflows'
baseline = json.loads((stage / 'baseline.json').read_text(encoding='utf-8'))
for name, expected in baseline.items():
    assert sha256((root / name).read_bytes()).hexdigest() == expected, f'Current file drift: {name}'
    assert sha256((stage / 'before' / name).read_bytes()).hexdigest() == expected, f'Backup mismatch: {name}'
tests = json.loads((stage / 'tests/run-02/results.json').read_text(encoding='utf-8'))
assert tests['passed'] == tests['total'] == 40 and tests['source_unchanged']
old_bytes = (root / 'README.md').read_bytes()
old = old_bytes.decode('utf-8')
new = old
replacements = [
('当前版本先总结五项项目实现与具体优化，再逐项展开：系统操作 skills 的分发与版本对应、崩溃诊断准备自动化、账号管理与同客户端状态复用、Pi 网页内容预处理，以及更新依赖与失败处理。编号只对应章节，不表示优先级；有相近实现的能力不称为独有技术。通用组件集成压缩为背景；功能与示例、源码核对、实验内容与结果分别说明。桌面部分仅保留与 Hyprland 的源码对照。',
 '当前版本先总结 Omarchy 的具体系统工作与优化，再按主题展开：系统 skills 随版本维护、崩溃事件筛选与诊断任务交接、四款 Agent 的接入流程和开发量、多 Agent 控制与系统登录续接，以及更新依赖与失败处理。编号对应章节，不表示优先级。按源码区分上游能力、集成配置和 Omarchy 的具体改动；相近能力不写成独有技术。功能与示例、源码说明、实际测试分别呈现，桌面部分只保留与 Hyprland 的对照。'),
('| [01-omarchy-system-agent-research-reviewed.docx](01-omarchy-system-agent-research-reviewed.docx) | 首页五点总结，正文第1—5节按相同顺序展开；接入基础与技术对照列入附录 | 16 页 |',
 '| [01-omarchy-system-agent-research-reviewed.docx](01-omarchy-system-agent-research-reviewed.docx) | 总结后分点展开；正文详述崩溃处理、Codex/DSH/Cline/Aider 接入与多 Agent 系统衔接 | 15 页 |'),
('| [02-omarchy-system-agent-experiments-reviewed.docx](02-omarchy-system-agent-experiments-reviewed.docx) | 按问题查做法、结果和意义；区分脚本替身检查、真实客户端实验及新增入口分支补测；含 3 幅 ASCII 图 | 12 页 |',
 '| [02-omarchy-system-agent-experiments-reviewed.docx](02-omarchy-system-agent-experiments-reviewed.docx) | 分列本轮隔离检查、DSH 真实任务与 Cline/Aider 真实接入；历史资源实验和失败记录放附录 | 9 页 |'),
('此前另补4项崩溃入口分支检查，',
 '本轮新增40项隔离检查：四款客户端的启动与崩溃任务交接、通知去重与 OOM 时间窗、登录续接参数路由。40项均符合预期，包括应被拒绝的请求；未调用真实模型、制造真实崩溃或更改服务。DSH 真实任务和 Cline/Aider 真实客户端加固定响应接口的既有实验另外列出。新增结果单独留档，正式 CSV 仍为599条。\n\n本轮将 Codex、DSH、Cline、Aider 的接入步骤与开发量放入调研正文；展开崩溃去重、OOM 抑制和诊断 skill 的示例、代码及边界；以 Herdr 源码区分已有多 Agent 控制接口与 Omarchy 的配置、封装和登录续接。账号状态复用、Pi 网页预处理不再列为主要特点，Agno 的隔离测试不再占用正文。表格和正文省去重复实验日期，保留封面修订信息、源码版本与原始证据。备份、补测、来源映射和逐页检查见[系统与 Agent 流程修订记录](tmp/system-agent-workflows/README.md)。\n\n## 历次修订记录（供追溯）\n\n此前另补4项崩溃入口分支检查，'),
('调研报告现采用“首页总结 → 五项特点逐项展开 → 补充附录”的总分结构。',
 '此前调研报告调整为“首页总结 → 五项特点逐项展开 → 补充附录”的总分结构。'),
('本轮补充 skills 源码对照，', '此前补充 skills 源码对照，'),
('针对第2—5项进一步复核：', '上一阶段针对当时第2—5项进一步复核：'),
('Omarchy研究提交固定为2026年11月30日的`58a8c6aec092c4dd92fce019d941d0dc63794209`；此前已将AIOS、Agno、Hyprland和Pi源码拉取到本地。本轮再核对Cerebrum、Codex和OpenCode的固定源码快照，不将对照快照当作Omarchy的依赖锁定版本。',
 'Omarchy研究提交固定为`58a8c6aec092c4dd92fce019d941d0dc63794209`；此前已将AIOS、Agno、Hyprland和Pi源码拉取到本地，并核对Cerebrum、Codex和OpenCode的固定源码快照。本轮另拉取Herdr源码用于比较控制接口；对照快照不代表Omarchy的依赖锁定版本。'),
]
for a, b in replacements:
    assert new.count(a) == 1, a
    new = new.replace(a, b, 1)
assert new.split('## 相关系统源码对照',1)[1] == old.split('## 相关系统源码对照',1)[1]

notes = '''# System and Agent Workflows Revision

本目录记录两份正式报告的系统与 Agent 流程修订。当前交付：调研报告15页，实验报告9页；原始结果 CSV 的599条记录保持不变。

## 正文调整

1. 开头总结 Omarchy 的具体系统工作和优化，再逐项展开；不按优先级排序，不把相近能力称为独有技术。
2. skills 对照压缩为两列，区分普通用户更新与开发者源码切换。Agno 加载/重载测试保留历史记录，不再放入本版正文。
3. 用流程、时间线和代码说明崩溃通知、按程序名去重、通知失败重试、OOM 时间窗和诊断 skill。OOM 过滤只比较时间，不判断两个进程是否有因果关系；skill 中的诊断约束属于行为说明，不是强制权限机制。
4. 将 Codex、DSH、Cline、Aider 的逐步接入和开发量放入正文。两款未登记客户端每款5行最小补丁，只覆盖名称和启动分支，不能等同于完整接入工作量。
5. 按本地 Herdr 源码区分已有 start/prompt/wait/read 控制接口与 Omarchy 的配置、批量启动封装和登录后一次续接。没有把一次待办写成多任务队列。
6. 账号状态复用和 Pi 网页处理不再作为主要特点。规则、记忆、工具和上游能力分别标明归属，普通桌面实验不进入正文。
7. 功能说明、示意例子、源码结论、实际实验分别说明。正文和表格不再反复标实验日期；日期和版本保留在封面与原始证据中。

## 本轮隔离检查与既有真实证据

- [有效结果](tests/run-02/results.json)：ON001–ON028、CW001–CW008、LR001–LR004，共40项，全部符合预期。
- ON：使用原启动器和两款最小适配副本，检查四种客户端、任务参数、剪贴板、恢复拒绝、包映射和崩溃任务交接。
- CW：使用原观察脚本和合成结构化日志，检查去重、发送失败、OOM 窗口、默认 Agent 条件，以及其他用户/无效 PID 过滤；不把未测的静音行为写成实测。
- LR：只运行原 cmd_run() 路由函数；状态消费、终端和通知由夹具代替，没有安装或启用服务。
- 所有本轮边界均为记录器或合成夹具；没有真实模型、账号、core、崩溃、登录或更新操作。检查通过包含预期拒绝，不等于所有能力成功可用。
- [首轮记录](tests/run-01/)因 Windows/POSIX 路径转换导致环境失败，整轮不作为有效结果；保留原记录，修正后另建 run-02，不覆盖首次失败。
- DSH 真实任务、Cline/Aider 真实客户端加本地固定响应接口的既有实验单独引用。本轮记录不替代真实客户端和模型验收，也没有测量诊断准确率、人工对话轮数或故障解决率。

## 来源、候选稿和检查

- [源码与测试映射](evidence/source-and-test-manifest.json)：Omarchy 固定提交和文件哈希、Herdr 对照快照，以及既有记录位置。
- [内容及结构检查](validation/content-and-integrity.json)：原生表格、完整客户端矩阵、七个 CPU 样本、内部链接和节设置检查。
- [日期简化记录](validation/date-simplification.json)：精确记录日期标签和正文的改动。
- [最终排版差异](validation/layout-v3.json)：最终调研稿与 final-v2 字节相同；实验稿只调整最后版本表和六条来源的间距，正文与链接不变。
- [最终候选](drafts/final-v3/)：正式发布采用此目录的两份 DOCX；可读正文导出仍在 [final-v2](drafts/final-v2/)，两版文字完全相同。
- [调研预览](figures/research-final/)与[实验预览](figures/experiments-release/)：只读 Word 渲染，不保存文档；渲染前后校验哈希。
- [逐页检查](validation/visual-review.json)：调研15页、实验9页。实验前8页与已检查版本图像逐字节相同，最后页重新检查，来源不再单独溢出一页。
- [发布清单](validation/publication.json)：正式文件发布前后哈希及备份核验。

## 保留与安全边界

[修改前副本](before/)完整保留两份 DOCX、交付 README 和 CSV。[基线](baseline.json)用于发布前防止覆盖用户后续修改；正式发布只更新两份 DOCX 和交付 README。

没有删除、移动或重命名既有材料，没有修改 Omarchy 原源码、用户账号、服务、权限、系统配置或虚拟机。未执行真实崩溃、系统更新、上游安装脚本或破坏性测试。来源快照只用于对照，不代表 Omarchy 实际安装的依赖版本。
'''
visual = {
    'research': {'sha256': '7e65d0bc3dca8c52d2fa0b5fb31ef97963113cc6da4507a58c3bed7dab1eb386', 'pages': 15, 'reviewed_pages': list(range(1,16)), 'render': 'figures/research-final', 'result': 'All pages inspected; tables, diagrams, links and page boundaries readable.'},
    'experiments': {'sha256': '3576da91ac19a104e511fa04f078ca8295380c8745c86fc942d219e772623aa6', 'pages': 9, 'reviewed_pages': list(range(1,10)), 'render': 'figures/experiments-release', 'unchanged_image_pages': list(range(1,9)), 'result': 'Pages 1-8 match inspected images exactly; final page rechecked after source-index spacing repair.'},
    'checks': ['No clipping or overlap observed.', 'Continuation tables repeat headers.', 'ASCII diagrams and numbered steps are legible.', 'Repeated experiment dates removed; source identifiers and revision information retained.'],
}
diff = ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile='before/README.md', tofile='README.md'))
items = {
    stage / 'drafts/final-v3/README.md': new.encode('utf-8'),
    stage / 'README.md': notes.encode('utf-8'),
    stage / 'validation/visual-review.json': json.dumps(visual, ensure_ascii=False, indent=2).encode('utf-8'),
    stage / 'validation/readme-release.diff': diff.encode('utf-8'),
}
assert all(not p.exists() for p in items)
for p, data in items.items():
    with p.open('xb') as f:
        f.write(data)
    assert p.read_bytes() == data
for target in re.findall(r'\]\(([^)]+)\)', new):
    if not target.startswith(('http:', 'https:', '#')):
        assert (root / target).exists(), target
print(json.dumps({'baseline_and_backups_match': True, 'prepared_files': [str(p.relative_to(root)) for p in items], 'readme_sha256': sha256(new.encode('utf-8')).hexdigest(), 'checks_passed': tests['passed']}, ensure_ascii=False))
