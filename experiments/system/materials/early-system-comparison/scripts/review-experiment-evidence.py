"""Review retained evidence; exclusively create a separate, reproducible selection."""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import re
import statistics

ROOT = Path(__file__).resolve().parents[4]
REPORT = ROOT / 'deliverables/2026-12-04/system-comparison'
LAB = ROOT / 'experiments/cross-system-lab-2026-12-04'
OUT = REPORT / 'analysis/evidence-selection'
VALIDATION = REPORT / 'validation/evidence-selection-v1.json'
assert ROOT == Path(r'<workspace>')
assert not OUT.exists() and not VALIDATION.exists(), 'Preserve any existing selection'
inputs = {}


def read(path):
    path = path.resolve()
    assert path.is_relative_to(ROOT.resolve())
    data = path.read_bytes()
    inputs[path] = hashlib.sha256(data).hexdigest()
    return data.decode('utf-8-sig')


def json_file(path):
    return json.loads(read(path))


def rows_file(path):
    return [json.loads(line) for line in read(path).splitlines() if line.startswith('{')]


def raw_record(name):
    outer = json_file(LAB / 'evidence' / (name + '.json'))
    assert outer['exit_code'] == 0, name
    return outer, json.loads(outer['stdout'])


def benchmark(name):
    outer, wrapper = raw_record(name)
    assert wrapper['exit_code'] == 0
    assert wrapper['original_cpu_masks'] == wrapper['restored_cpu_masks']
    for expected in ['cpus=6', 'memory=6144', 'cpuexecutioncap=100']:
        assert expected in outer['hardware'].splitlines(), (name, expected)
    assert len(outer['running_vms']) == 1
    b = wrapper['benchmark']
    assert b['before']['python'] == '3.11.18'
    samples = [s for s in b['samples'] if not s['warmup']]
    assert [s['index'] for s in samples] == [1, 2, 3, 4, 5]
    return b, samples


supp = rows_file(REPORT / 'evidence/guest-supplement-tests-v1-relay-v2-output.txt')
migration = rows_file(REPORT / 'evidence/guest-migration-recovery-v2-relay-v2-output.txt')
functions = rows_file(REPORT / 'evidence/guest-function-tests-v2-output.txt')
resource = rows_file(REPORT / 'evidence/guest-resource-tests-v2-output.txt')
assert sum(x.get('passed') is True for x in supp) == 21
assert sum(x.get('passed') is True for x in migration) == 5
assert sum(x.get('passed') is True for x in functions) == 14
assert not any(x.get('passed') is False for x in supp + migration + functions)
update = {x['case']: x for x in supp if x.get('test') == 'omarchy-update-fault-injection'}
assert len(update) == 6
assert update['success']['events'].index('snapshot') < update['success']['events'].index('system-packages')
assert update['snapshot-fails']['result_rc'] == 0 and update['snapshot-fails']['reboot_prompt_reached']
assert update['package-fails']['result_rc'] == 42 and not update['package-fails']['reboot_prompt_reached']
assert update['boot-fails']['result_rc'] == 1 and not update['boot-fails']['reboot_prompt_reached']
roots = [x for x in supp if x.get('test') == 'omarchy-snapshot-cmdline']
assert len(roots) == 4 and [x['actual']['rc'] for x in roots] == [0, 0, 1, 1]
policy = {x['case']: x['actual'] for x in supp if x.get('test') == 'actual-process-policy'}
assert policy['baseline']['oom_score_adj'] == 200
assert policy['omarchy-model-policy']['nice'] == 10
assert policy['omarchy-model-policy']['oom_score_adj'] == 500
assert policy['omarchy-model-policy']['cgroup']['cpu.weight'] == '20'
assert policy['omarchy-model-policy']['ionice']['stdout'] == 'best-effort: prio 7'
snapshot_fixture = next(x for x in supp if x.get('test') == 'btrfs-real-snapshot')
assert len(snapshot_fixture['checks']) == 8 and all(snapshot_fixture['checks'].values())
assert snapshot_fixture['readonly_errno'] == 30
ranges = next(x for x in supp if x.get('test') == 'btrfs-compressed-range-reads')['rows']
assert sum(x['range_checks_passed'] for x in ranges) == 76
assert all(x['hash_matches'] for x in ranges)
retained = next(x for x in migration if x.get('case') == 'retained-personal-state')
fresh = next(x for x in migration if x.get('case') == 'independent-fresh-state')
assert retained['marker_present'] and not retained['setting_present']
assert fresh['marker_present'] and fresh['setting_present']
for x in migration:
    if x.get('test') == 'migration-failure-queue':
        assert x['completed_markers'] == 0 and not x['later_migration_ran']

def counters(text):
    return {k: int(v) for k, v in (line.split() for line in text.splitlines())}

memory = {x['parameters']['MemoryHigh']: x['runs'] for x in resource if x.get('test') == 'memory-high'}
high_events = [counters(r['soft_limit_observation']['memory.events.local'])['high'] for r in memory['48M']]
assert high_events == [240, 241, 241]
assert all(counters(r['data']['after']['memory.events.local'])['high'] == 0 for r in memory['infinity'])
assert all(counters(r['data']['after']['memory.events.local'])['oom_kill'] == 0 for rows in memory.values() for r in rows)
threads = {x['parameters']['TasksMax']: x['runs'][0]['data'] for x in resource if x.get('test') == 'threads-and-tasksmax'}
assert threads[6]['process_threads'] == 6 and threads[6]['created_threads'] == 5
assert threads[16]['process_threads'] == 9 and not threads[16]['errors']
reflink = next(x for x in resource if x.get('test') == 'btrfs-reflink')['runs'][0]
assert reflink['source_unchanged'] and reflink['ordinary_copy_unchanged'] and reflink['clone_changed']

full = ['omarchy-native-full-a', 'omarchy-native-full-b', 'arch-native-full-a', 'arch-native-full-b', 'arch-agno-native-full']
snapshot_counts = {}
for name in full:
    b, samples = benchmark(name)
    assert all(s['snapshot']['retained_original'] and s['snapshot']['snapshot_readonly'] == 'ro=true' for s in samples)
    snapshot_counts[name] = len(samples)
assert sum(snapshot_counts.values()) == 25

extents = []
for system in ['omarchy', 'arch']:
    _, audit = raw_record(system + '-compressed-extents-audit')
    assert len(audit['files']) == 12
    for f in audit['files']:
        assert f['logical_bytes'] == 4194304 and len(f['extent_items']) == 32
        sizes = []
        for item in f['extent_items']:
            assert 'extent compression 3 (zstd)' in item
            match = re.search(r'extent data disk byte \d+ nr (\d+)', item)
            assert match
            sizes.append(int(match.group(1)))
        assert sizes == [8192] * 32
        extents.append({'system': system, 'sample': f['sample'], 'level': f['level'], 'logical_bytes': f['logical_bytes'], 'encoded_extent_bytes': sum(sizes)})
assert len(extents) == 24
assert sum(x['sample'] != 'sample-00' for x in extents) == 20

_, app = raw_record('arch-agno-tasks-01')
assert len(app['records']) == 16
assert sum(not r['warmup'] for r in app['records']) == 12
assert Counter(r['kind'] for r in app['records']) == {'cpu': 4, 'memory': 4, 'file': 4, 'inspect': 4}
for row in app['records']:
    assert row['served']['status'] == 'COMPLETED'
    served = json.loads(row['served']['content'])
    for key in ['digest', 'checksum', 'verified', 'iterations', 'mib', 'touched_pages', 'bytes']:
        if key in row['direct']:
            assert row['direct'][key] == served[key]
    if row['kind'] == 'inspect':
        for x in [row['direct'], served]:
            assert x['affinity'] == [0] and x['controls']['memory.max'] == '536870912'
            assert x['controls']['pids.max'] == '128'
_, database = raw_record('arch-agno-completion-audit')
db = next(d for d in database['databases'] if d['session'] == '01')
assert db['integrity'] == 'ok'
assert db['tables']['agno_sessions']['rows'] == db['tables']['agno_runs']['rows'] == 16

bore = []
for name in ['omarchy-bore-off-a', 'omarchy-bore-on-b', 'omarchy-bore-off-c', 'omarchy-bore-on-d']:
    b, samples = benchmark(name)
    state = 'off' if '-off-' in name else 'on'
    assert b['before']['settings']['kernel/sched_bore'] == ('0' if state == 'off' else '1')
    bore.append({'block': name, 'state': state, 'median_ms': statistics.median(s['scheduler']['p99_ms'] for s in samples), 'p99_ms': [s['scheduler']['p99_ms'] for s in samples], 'wakeups': [s['scheduler']['samples'] for s in samples]})
paired_reduction = [(1-bore[i+1]['median_ms']/bore[i]['median_ms'])*100 for i in [0, 2]]
assert [round(x, 1) for x in paired_reduction] == [30.1, 12.5]
assert sum(n < 400 for b in bore if b['state'] == 'off' for n in b['wakeups']) == 4
quota_rows = []
pageout_rows = []
for system in ['omarchy', 'arch']:
    _, samples = benchmark(system + '-policy-final-quota')
    for s in samples:
        for q in s['quota']:
            assert q['cpu_max'].strip() == ('50000 100000' if q['quota_percent'] == 50 else '100000 100000')
            assert counters(q['cpu_stat'])['nr_throttled'] > 0
            quota_rows.append({'system': system, 'sample': s['index'], 'quota': q['quota_percent'], 'digest': q['digest']})
    _, samples = benchmark(system + '-policy-final-pageout')
    for s in samples:
        p = s['pageout']
        assert p['pageout_kib'] == 131072 and p['verified']
        pageout_rows.append({'system': system, 'sample': s['index'], 'pageout_kib': p['pageout_kib']})
assert len(quota_rows) == 20 and len({q['digest'] for q in quota_rows}) == 1
assert len(pageout_rows) == 10

summary = json_file(LAB / 'analysis/matched-results-v1.json')
draft = read(REPORT / 'drafts/system-report-content-v3.md')
read(ROOT / 'deliverables/2026-12-04/community-reproduction/integrated-experiment-plan.md')
read(ROOT / 'deliverables/2026-12-04/community-reproduction/evidence-review.md')
read(REPORT / 'analysis/supplement-troubleshooting.md')
read(REPORT / 'validation/supplement-source-selection-v1.json')
read(REPORT / 'validation/migration-source-selection-v2.json')
read(LAB / 'analysis/matched-troubleshooting.md')
read(LAB / 'analysis/matched-evidence-map.md')
diagnostic = read(REPORT / 'evidence/guest-diagnostics-output.txt')
assert diagnostic.count('for killing due to memory pressure') == 3
assert all(v in diagnostic for v in ['76.14%', '76.55%', '78.66%', '50.00%', '20s'])

findings = '''# Omarchy 实验结果：用于报告的精选内容

2026 年 12 月 4 日

**已有实验可以把 Omarchy 的特点讲成三个具体动作：更新前尝试保留恢复点，按不同失败决定是否继续；恢复旧系统后依据迁移记录安排配置；把模型容量与资源优先级变成明确规则。** Btrfs、cgroup 和线程上限的结果用于解释这些规则依靠的系统基础。实际 Agno 服务则展示工作流入口、执行状态和持久记录带来的应用层增量。

## 1. 更新流程为不同失败设置不同处理方式

**为什么做：** 把“更新前备份”展开为可观察的执行顺序，确认快照失败、软件包失败和启动核验失败各会影响哪一步。

**方法：** 执行固定提交中更新脚本的原始主流程。快照、包管理、授权和重启等外部动作使用记录调用的替身，分别设置返回值。六种输入均通过断言。〔E11〕

| 输入 | 实际执行结果 |
| --- | --- |
| 全部成功 | 先快照，再更新软件包；启动核验后到达重启提示步骤 |
| 快照返回 1 | 输出快照告警，继续软件包更新 |
| 快照返回 127 | 继续后续流程，无普通快照失败告警 |
| 软件包返回 42 | 主流程返回 42，停止在软件包步骤 |
| 启动核验返回 1 | 主流程返回 1，跳过重启提示步骤 |
| 可选工具返回 1 | 告警后继续启动核验与重启提示步骤 |

```text
尝试创建快照 → 软件包更新 → 迁移与后续处理 → 启动核验 → 重启提示
      |              |                            |
  普通失败告警    失败在此停止                 失败在此停止
     后继续
```

**结论：** Omarchy 的特点体现在维护流程的顺序和分支。汇报时使用“更新前尝试创建快照”，并重点说明软件包与启动核验的停止条件。

与此配套的根子卷选择函数也有明确输入规则：两组有效输入只替换目标子卷并保留其他选项；带冲突子卷 ID、缺少子卷选择的两组输入被拒绝。四项原始函数测试通过。〔E12〕

## 2. 恢复系统内容时，迁移完成记录会影响后续配置

**为什么做：** 用户选择旧状态后，系统配置与迁移记录可能处在不同时间点，需要观察原始迁移逻辑怎样处理。

**方法：** 使用真实 Btrfs 快照生成两个独立可写副本，并运行固定提交的迁移脚本。测试迁移只在夹具中新建一项配置。一个副本保留原完成记录，另一个使用独立初始记录。〔E14〕

| 实际条件 | 实际结果 |
| --- | --- |
| 首次执行迁移 | 配置和完成记录均生成 |
| 旧系统副本 + 保留完成记录 | 迁移被跳过，旧副本中该配置仍缺失 |
| 旧系统副本 + 独立初始记录 | 迁移重新执行，配置生成 |
| 当前迁移返回 75 | 后续迁移未执行，完成标记数为 0；主脚本返回 0 |
| 当前迁移返回 42 | 后续迁移未执行，完成标记数为 0；主脚本返回 42 |

```text
同一旧快照
   +-- 副本 A + 原完成记录   → 跳过迁移 → 配置保持缺失
   +-- 副本 B + 初始记录     → 执行迁移 → 配置重新生成
```

五项复测均通过。首轮因 Windows 检出文件的 CRLF 换行被 Bash 拒绝；保留首轮材料后，改用同一提交的 LF 原始对象完成复测。

**结论：** 恢复体验由系统内容和迁移记录共同决定。个人 Agent OS 可以参考将恢复点、配置目标状态和迁移记录联动核对的做法。

## 3. 模型管理增加容量判断与明确的进程策略

### 3.1 同一策略参数能够落到实际进程

**为什么做：** 检查模型策略是否可以通过系统接口作用到进程。

**方法和结果：** 从固定源码读取模型策略，在独立实验分支创建两个轻量进程，分别应用基线和模型参数，再读回实际值。〔E10〕

| 读回项 | 基线 | 模型策略 |
| --- | ---: | ---: |
| Nice | 0 | 10 |
| CPU 权重 | 100 | 20 |
| OOM 调整值 | 200 | 500 |
| I/O 类别与优先级 | 未指定类别 | best-effort，7 |

**结论：** Omarchy 为模型任务选择了具体资源优先级。参数生效的对象、资源组层级和启动入口可以直接核对。

### 3.2 自动选择与用户明确指定采用不同决策

**为什么做：** 解释模型管理相对直接启动程序增加了什么判断。

**方法和结果：** 给固定源码的原始选择函数传入合成容量与配方。32 GiB RAM、16 GiB GPU、两个上下文档位条件下，自动选择返回 32,768；明确要求 65,536 时返回容量不足；指定配方中不存在的 8,192 档时返回档位错误；GPU 仅 8 GiB 时返回容量不足。另三项原始容量函数用例检查了设备分支。〔E13〕

补充边界测试中，32 GiB RAM、模型需求 24 GiB、桌面预留 8 GiB 时准入通过；模型需求增加到 24.01 GiB 时被拒绝。〔E03〕

**结论：** 管理器把容量、桌面预留和用户请求组织成选择规则。对个人用户，可以参考自动选择合适档位，并直接解释明确请求为何失败。

## 4. 系统基础用正确性和生效值说明

以下结果按测试对象保留。它们帮助解释恢复、资源限制和文件策略的实际行为。

| 为什么做 | 条件与实际结果 | 可以说明的机制 |
| --- | --- | --- |
| 核对旧状态是否保留 | Omarchy、Arch、Arch 加 Agno 常驻三种状态，共 25 个正式快照样本，旧内容哈希及只读属性全部符合预期 | 三种状态使用的 Btrfs 快照基础一致〔M09〕 |
| 查看快照的内容范围 | 八项真实操作检查通过：旧内容保留、只读写入错误码 30、恢复副本独立；嵌套子卷内容没有递归进入父快照 | 快照覆盖范围与子卷布局相关〔E08〕 |
| 核对共享块后的修改 | 8 MiB reflink 克隆与原件共享区段；修改克隆 16 字节后，原件哈希保持不变 | 写时复制可以兼顾共享与独立修改〔E02〕 |
| 核对压缩后的占用 | 两系统、两个压缩等级共 20 个正式文件，另有 4 个预热文件；每个 4 MiB 文件均为 32 个 8 KiB 编码数据区段 | 本组合成数据的数据区段占用为 256 KiB，较逻辑内容减少 93.75%，统计不含元数据〔M05〕 |
| 核对边界读取 | 同一份 8 MiB 数据的压缩与非压缩夹具各做 38 次区间读取；76 次读取及完整哈希全部一致 | 被测内核上的内容读取正确〔E09〕 |
| 区分内存软阈值与终止 | 96 MiB 写入、256 MiB 硬上限；48 MiB 软阈值下，三轮观察点 high 事件为 240、241、241；解除软阈值后完成，组内 oom_kill 为 0 | 软阈值触发回收和节流；对照组 high 为 0〔E01〕 |
| 核对任务数上限 | TasksMax=6 时为主线程加 5 个子线程；上限 16 时可创建 8 个子线程，共 9 个任务 | 任务数限制覆盖线程〔E05〕 |
| 核对 CPU 配额接口 | 两系统、50% 与 100% 两档、各 5 轮，共 20 次；cpu.max 与目标一致，均有节流记录，计算摘要一致 | 相同配额接口在两系统中生效〔M07〕 |
| 核对真实换出及内容 | 两系统各 5 轮，每轮实际换出 128 MiB，读回内容均校验通过 | 保留实际换出量与内容正确性〔M04〕 |

```text
4 MiB 逻辑内容 = 32 × 128 KiB
编码数据区段  = 32 ×   8 KiB = 256 KiB
数据区段减少  = 1 − 256 / 4096 = 93.75%
```

早期内存实验还记录过一个实际问题：应用父组压力超过当时生效的 50% 阈值、持续超过 20 秒，日志记录三个其他终端作用域被选中处置。后续将夹具放到独立实验子树完成复测。**这条经验说明启动入口和父组范围会影响压力处置对象，适合与模型资源规则一起讨论。**〔E04〕

## 5. 实际 AgentOS 服务增加工作流与持久记录

**为什么做：** 用相同任务对照直接函数与真实 Agno AgentOS 服务，观察应用服务增加的执行过程。

**方法：** 实际部署 Agno AgentOS 3.1.12，使用相同函数执行哈希计算、16 MiB 内存访问、1 MiB 文件写入校验、资源状态读取。每类 1 次预热、3 次正式调用，共 16 次工作流及对应直接调用。〔M08〕

**结果：** 16 次工作流全部为 COMPLETED；计算摘要、内容校验等对应结果一致。SQLite 中有 16 条会话和 16 条运行记录，完整性检查为 ok。资源读取显示两条路径均固定 CPU 0、内存上限 512 MiB、任务数上限 128。

```text
同一个任务函数
   +-- 直接调用 ─────────────→ 结果
   +-- HTTP → Agno 工作流 ──→ 结果 + 运行状态 + 持久记录
```

**结论：** 这组实测展示统一入口、状态和持久记录。与 Omarchy 对照时，一条主线讲应用服务如何组织任务，另一条主线讲系统如何执行资源和恢复策略。

原始函数测试可作为简短补充：Agno 单事件循环上限 2 时峰值为 2，两个循环各设 2 时总峰值为 4；AIOS 两个处理器使线程数 1→3→1；其轮转函数传入 25 ms 时间片后，合成同步执行器在约 120 ms 返回。分别用于说明并发作用域、线程模型和执行器接口。〔E06、E07〕

## 汇报时的主线

“我先验证 Omarchy 具体改了哪些行为。更新时，不同失败会停在不同步骤；恢复旧系统时，迁移记录会影响配置是否重建；模型管理会检查容量，并设置实际进程优先级。再用 Arch 的相同基础操作说明 Btrfs 和资源限制的共同能力。最后用真实 Agno 工作流说明 Agent 服务增加的入口、执行状态和持久记录。”

本文的系统基准来自相同 6 vCPU、6144 MiB、100% CPU 执行上限的实验副本；运行内核为 Omarchy 7.2.15-1-omarchy 与 Arch 7.2.11-arch1-1。固定函数、故障注入与真实文件操作在各节分别交代方法。数字按用例、正式轮次、工作流调用和区间读取分别计数。
'''

decisions = '''# 实验材料取舍与来源映射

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
| M04—M09 | [实验原始证据索引](../../../../../experiments/cross-system-lab-2026-12-04/analysis/matched-evidence-map.md)；本次逐文件哈希见下方校验 |
| M08 | [实际调用](../../../../../experiments/cross-system-lab-2026-12-04/evidence/arch-agno-tasks-01.json)、[数据库核验](../../../../../experiments/cross-system-lab-2026-12-04/evidence/arch-agno-completion-audit.json) |
| 原有内容稿 | [v3 原稿](../../drafts/system-report-content-v3.md) |
| 其他 AI 的整合工作 | [整合方案](../../../community-reproduction/integrated-experiment-plan.md)、[已有证据复核](../../../community-reproduction/evidence-review.md) |

## 保留与临时复核区

- [性能复核表](tmp/performance-review-extract.md)仅为可重建摘录，来源是保留的结果汇总和原始记录。原始材料不移动到 tmp。
- [本次校验](../../validation/evidence-selection-v1.json)记录输入哈希、重算结果、输出校验和原件保留检查。
- [筛选脚本](../../scripts/review-experiment-evidence.py)只读原件并独占创建新成果；已有目标存在时停止，不覆盖其他 AI 的版本。
- 原稿中重复的 5.6 编号已列入后续合并调整项。本轮保留原稿，精选材料独立编号。

本次把精选内容作为两条报告主线的合并素材，不增加第三份正式调研报告。正文候选不含本地路径、内部文件名或凭据；来源与具体取舍集中在本文件。
'''

readme = '''# Evidence selection — 2026-12-04

为两份报告筛选可直接采用的实验结果。先读 [精选内容](selected-findings.md)，再按 [取舍与来源映射](selection-decisions.md)合并到系统主线或 Agent 主线。

- 精选内容：更新与恢复、模型策略，以及经过原始数据核验的系统基础和实际工作流结果。
- [性能复核表](tmp/performance-review-extract.md)：从保留原件生成的临时摘录，便于后续审阅。
- [校验记录](../../validation/evidence-selection-v1.json)：原件哈希与数字复核。
- [实验接入速查](../../../../../experiments/cross-system-lab-2026-12-04/analysis/ai-lab-access-quickstart.md)：供继续实验的 AI 使用。

原报告及其他 AI 的实验方案保持原样。此次只整理已有数据，没有运行虚拟机或新增实验。
'''

review = ['# 性能数据复核摘录', '', '此文件可由保留的原始结果和筛选脚本重建。仅作内部复核，具体取舍见 [取舍记录](../selection-decisions.md)。', '', '## BORE 逐批次', '', '| 批次 | 正式轮次 P99 中位数（ms） | 各轮唤醒数 |', '| --- | ---: | --- |']
for b in bore:
    review.append('| ' + b['block'] + ' | ' + f"{b['median_ms']:.2f}" + ' | ' + ', '.join(map(str, b['wakeups'])) + ' |')
review.extend(['', f'两次相邻关→开对照分别下降 {paired_reduction[0]:.1f}%、{paired_reduction[1]:.1f}%。保留全部轮次；没有把不同轮次的唤醒合成独立重复样本。', '', '## 原综合性能表的中位数', '', '| 指标（沿用原始字段单位） | Omarchy | Arch | Arch + Agno 常驻 |', '| --- | ---: | ---: | ---: |'])
for metric in summary['full']['omarchy']['combined']:
    values = [summary['full'][c]['combined'][metric]['median'] for c in ['omarchy', 'arch', 'arch-agno']]
    review.append('| ' + metric + ' | ' + ' | '.join(f'{v:.4f}' for v in values) + ' |')
review.extend(['', '## 实际工作流的原耗时摘要', '', '| 任务 | 直接（ms） | HTTP（ms） | 每类正式次数 |', '| --- | ---: | ---: | ---: |'])
for kind in ['cpu', 'memory', 'file', 'inspect']:
    item = summary['agentos'][kind]
    review.append(f"| {kind} | {item['direct_ms']['median']:.3f} | {item['http_ms']['median']:.3f} | {item['direct_ms']['n']} |")
review.append('\n原结果与原始样本的持久入口见 [证据索引](../../../../../../experiments/cross-system-lab-2026-12-04/analysis/matched-evidence-map.md)。\n')

outputs = {
    OUT / 'README.md': readme,
    OUT / 'selected-findings.md': findings,
    OUT / 'selection-decisions.md': decisions,
    OUT / 'tmp/performance-review-extract.md': '\n'.join(review),
}
assert not re.search(r'(?<![A-Za-z])[A-Za-z]:[\\/]|/var/|/home/|host-user|arch-lab-ed25519|BEGIN .*PRIVATE KEY', findings)
assert '.md' not in findings and '.json' not in findings and '.docx' not in findings
assert findings.count('```') % 2 == 0
for path, text in outputs.items():
    assert not path.exists() and path.resolve().is_relative_to(ROOT.resolve())
    for link in re.findall(r'\]\(([^)]+)\)', text):
        resolved = (path.parent / link).resolve()
        assert resolved in outputs or resolved == VALIDATION or resolved.is_file(), (path, link)
for path, before in inputs.items():
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before, 'Concurrent input change: ' + str(path)

OUT.mkdir()
(OUT / 'tmp').mkdir()
hashes = {}
for path, text in outputs.items():
    encoded = text.encode('utf-8')
    with path.open('xb') as f:
        f.write(encoded)
    assert path.read_bytes() == encoded
    hashes[str(path.relative_to(ROOT))] = hashlib.sha256(encoded).hexdigest()
unchanged = all(hashlib.sha256(p.read_bytes()).hexdigest() == h for p, h in inputs.items())
assert unchanged, 'An input changed during publication; inspect before proceeding'
record = {
    'date': '2026-12-04', 'validation': 'passed',
    'inputs': [{'path': str(p.relative_to(ROOT)), 'sha256': h} for p, h in inputs.items()],
    'checks': {'supplement_cases': 21, 'migration_retests': 5, 'function_cases': 14,
               'snapshot_formal_samples': sum(snapshot_counts.values()), 'compression_files_total': len(extents),
               'compression_files_formal': 20, 'encoded_bytes_per_4mib_file': 262144,
               'boundary_reads_passed': 76, 'workflow_calls_total': 16, 'workflow_calls_formal': 12,
               'database_sessions': 16, 'database_runs': 16, 'database_integrity': 'ok',
               'quota_checks': 20, 'pageout_checks': 10, 'memory_high_events': high_events,
               'bore_adjacent_percentages': paired_reduction},
    'bore_blocks': bore, 'compressed_extents': extents, 'output_sha256': hashes,
    'all_read_inputs_unchanged': unchanged, 'existing_reports_modified': False,
    'new_vm_operations': 0, 'files_deleted_moved_or_renamed': 0,
    'temporary_extract_reconstructable': True, 'formal_content_privacy_check': 'passed',
}
with VALIDATION.open('x', encoding='utf-8') as f:
    json.dump(record, f, ensure_ascii=True, indent=2)
assert json.loads(VALIDATION.read_text(encoding='utf-8')) == record
print(json.dumps({'created': [str(p.relative_to(ROOT)) for p in outputs] + [str(VALIDATION.relative_to(ROOT))], 'validation': 'passed', 'inputs_verified_unchanged': len(inputs), 'checks': record['checks']}, ensure_ascii=True))
