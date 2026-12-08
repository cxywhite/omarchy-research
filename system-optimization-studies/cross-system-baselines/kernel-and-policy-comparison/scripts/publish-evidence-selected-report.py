"""Create a reader-facing report revision; keep editorial decisions separate."""
from pathlib import Path
import hashlib
import json
import re

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'drafts/system-report-content-v3.md'
TARGET = BASE / 'drafts/system-report-content-v4.md'
CHECK = BASE / 'validation/content-v4-selected-evidence.json'
assert not TARGET.exists() and not CHECK.exists(), 'Preserve existing versions'
before = SOURCE.read_bytes()
text = before.decode('utf-8-sig')
selection_path = BASE / 'validation/evidence-selection-v1.json'
selection_bytes = selection_path.read_bytes()
selection = json.loads(selection_bytes)
assert selection['validation'] == 'passed'
root = BASE.parents[2]
for record in selection['inputs']:
    assert hashlib.sha256((root / record['path']).read_bytes()).hexdigest() == record['sha256'], record['path']
changes = []


def span(start, end, new, label):
    global text
    assert text.count(start) == 1, start
    pos = text.index(start)
    finish = text.index(end, pos + len(start))
    text = text[:pos] + new.rstrip() + '\n\n' + text[finish:]
    changes.append(label)


def exact(old, new, label):
    global text
    assert text.count(old) == 1, old
    text = text.replace(old, new, 1)
    changes.append(label)


exact(
    'Omarchy 围绕个人电脑的响应性、内存压力和系统恢复，对 Linux 运行路径与默认策略做定向修改。**本轮最明确的性能结果来自 BORE 开关对照：在相同 Omarchy 内核、相同 CPU 竞争负载下，开启后，每轮短任务唤醒延迟 P99 的中位数从 355.10 ms 降至 251.27 ms，下降 29.2%。** 单任务计算吞吐接近；内存复制、进程创建和文件 I/O 的结果各有差别，后文逐项说明。〔M01—M07〕',
    'Omarchy 围绕个人电脑的响应性、内存压力和系统恢复，对 Linux 运行路径与默认策略做定向修改。**源码中的重点是 CPU 权重与唤醒修正、Intel Xe 活跃数据保护、内存申请分类和 Btrfs 直接解压。实际实验则把三个行为讲清楚：更新流程按失败环节决定是否继续；恢复旧系统后，迁移记录影响配置是否重建；模型管理按容量选择配置，并把资源优先级落实到测试进程。**〔E10—E14〕',
    'Replace performance headline with concrete source and functional findings')
exact(
    '源码研究重点保留 CPU 权重更新、Intel Xe 活跃数据保护、内存申请分类与 Btrfs 直接解压。桌面资源分组、模型准入和快照启动，则把底层机制变成具体规则。Agno AgentOS 的真实部署进一步展示了应用层增量：统一执行入口、工作流状态和运行记录。〔M08〕',
    '跨系统功能测试中，25 个正式快照样本均保留旧内容与只读属性；两系统的压缩数据区段、CPU 配额和换出后内容也得到核验。实际部署的 Agno AgentOS 完成 16 次工作流调用，并保存 16 条会话和 16 条运行记录，展示统一入口、状态和持久记录的应用层增量。〔M04、M05、M07—M09〕',
    'Summarize verified observations')

span('### 1.1 比较对象与证据口径', '## 2 CPU：', '''### 1.1 比较对象与实验条件

内核源码主对照采用同一 Linux 7.3.6 基础：Arch 包为 7.3.6.arch1-2，Omarchy 包为 1:7.3.6-10。Agent OS 选择 AIOS 与 Agno AgentOS，观察请求调度、模型访问、记忆、存储和并发实现。源码固定到提交，版本索引列在末尾。〔4〕〔1〕〔5〕〔6〕

实际运行对象为 Omarchy、Arch Linux，以及同一 Arch 上部署的 Agno AgentOS 3.1.12。运行内核分别为 7.2.15-1-omarchy 和 7.2.11-arch1-1。

| 跨系统操作测试的共同条件 | 实际设置 |
| --- | --- |
| 宿主与占用 | 同一 Windows 宿主，每次只运行一台实验虚拟机 |
| 虚拟硬件 | 6 vCPU、6144 MiB RAM、CPU 执行上限 100%，相同 AHCI 控制器与 VBoxSVGA 图形设备 |
| 系统基准运行时 | CPython 3.11.18，1,886 个文件逐字节校验一致 |
| 输入与执行 | 相同脚本、种子和数据量；1 次预热后进行 5 个正式轮次 |
| 文件策略夹具 | 同一镜像的独立 Btrfs 副本，相同初始空间与挂载参数 |

原始函数实验保留具体输入与返回；更新实验通过替身控制外部动作；快照、文件、进程参数与 Agno 工作流分别使用实际执行结果。各节按这些方法解释观察到的行为。

```text
Agent 层       请求排队、模型选择、上下文、任务并发
                   | 通过普通进程执行
系统策略层     cgroup 分组、优先级、内存保护、启动恢复
                   | 交给内核实施
内核层         CPU 时间、物理页、GPU 缓冲区、块 I/O
```

图 1　按控制对象对照 Omarchy 系统策略与 Agent OS 的请求管理。''', 'Condense methods around adopted experiments')
span('### 2.4 同条件实测 M01—M03：', '## 3 GPU：', '', 'Keep CPU source findings; separate exploratory speed results')
span('### 4.4 同条件实测 M01 / M04：', '## 5 文件系统与 I/O：', '''### 4.4 实验 M04：实际换出 128 MiB 后，读回内容一致

**为什么做：** 确认被测数据确实进入交换路径，并检查读回后的内容。

**方法与结果：** 两系统使用相同的 128 MiB 私有映射，主动请求换出，等待 2 秒后逐页读回。各 5 个正式轮次，共 10 次操作，每次均读回实际换出量 131,072 KiB，内容校验全部通过。

**说明什么：** 这组结果把“请求换出”“实际换出量”和“内容读回”连在一起。Omarchy 使用 zram，Arch 使用磁盘交换文件，两条实际路径均完成了相同数据的换出与读回。''', 'Keep swap quantity and correctness')
span('### 5.6 同条件实测 M05 / M06 / M09：', '## 6 资源调度：', '''### 5.7 实验 M05 / M09：核对压缩区段与快照内容

**为什么做：** 用实际编码区段核对压缩占用，再用相同内容检查三种运行状态下的快照基础。

**压缩结果：** 使用固定 4 MiB 合成文本，交替写入 zstd:1 与 zstd:3 文件。两系统、两等级共 20 个正式文件，另有 4 个预热文件。24 个文件均为 32 个 Zstandard 编码数据区段，每段 8 KiB，共 256 KiB。对这组合成数据，数据区段占用较逻辑内容减少 93.75%；统计不含文件系统元数据。两个等级得到相同占用。

```text
4 MiB 逻辑内容 = 32 × 128 KiB
编码数据区段  = 32 ×   8 KiB = 256 KiB
数据区段减少  = 1 − 256 / 4096 = 93.75%
```

**快照结果：** Omarchy、Arch、Arch 加 Agno 常驻三种状态都先保存 4 MiB 数据、创建只读快照，再追加原数据。25 个正式样本全部保留了快照中的原始哈希，且快照均为只读。

**说明什么：** 这些结果确认两系统使用的 Btrfs 压缩与快照基础。Omarchy 在其上组织的启动镜像绑定和恢复入口，见第 5.3 节的源码链路。''', 'Keep encoded extents and snapshot correctness; fix duplicate heading')
span('### 6.4 同条件实测 M07：', '## 7 进程与线程：', '''### 6.4 实验 M07：两系统的 CPU 配额均按设置生效

**为什么做：** 检查相同资源接口在两系统上是否落到实际任务。

**方法与结果：** 同一 512 MiB SHA256 工作量分别运行在 100% 和 50% CPU 配额下。两系统每档各 5 轮，共 20 次。实际 cpu.max 分别为 `100000 100000` 与 `50000 100000`，均记录到节流，计算摘要一致。节流计数来自包含启动阶段的整个测试单元。

**说明什么：** Linux/systemd 在两系统中执行同一配额接口。Omarchy 的具体策略体现在前述分组、默认权重、内存预留和模型准入。''', 'Keep quota readback and digest consistency')
span('### 7.5 同条件实测 M01 / M08：', '## 8 对个人 Agent OS 的参考建议', '''### 7.5 实验 M08：真实服务增加工作流与持久记录

**为什么做：** 使用相同任务函数，对照直接调用与实际 AgentOS 工作流，观察应用服务增加的执行过程。

**方法：** 在 Arch 上实际运行 Agno AgentOS 3.1.12，使用 SQLite 保存记录。两条执行路径均固定 CPU 0、512 MiB 内存上限和 128 个任务上限，使用同一 Python 3.14.9 和同一任务函数。

| 实际任务 | 对照检查 |
| --- | --- |
| 250,000 次 SHA256 链式计算 | 迭代次数与摘要一致 |
| 16 MiB 内存写入与校验 | 触碰页数与校验值一致 |
| 1 MiB 文件写入、同步与校验 | 数据量、内容摘要和校验结果一致 |
| 读取进程资源状态 | 两条路径的 CPU 亲和、内存上限和任务数上限一致 |

每类任务执行 1 次预热和 3 次正式调用，共 16 次工作流及对应直接调用。工作流全部为 COMPLETED；SQLite 保存 16 条会话和 16 条运行记录，完整性检查为 ok。

```text
直接调用：请求 ──────────────→ 同一任务函数 → 结果

Agno 调用：请求 → 本机 HTTP → 工作流 → 同一任务函数
                                           |
                              结果 + 运行状态 + SQLite 记录
```

**说明什么：** 实际服务增加统一入口、工作流状态与持久记录，进程的 CPU、内存和任务数边界由系统资源组实施。''', 'Retain actual AgentOS behavior without latency rankings')
span('## 8 对个人 Agent OS 的参考建议', '## 版本与实验索引', '''## 8 对个人 Agent OS 的参考建议

**第一，可以参考将桌面、图形应用和模型任务组织为清楚的资源规则。** 模型策略的四项参数已在测试进程中读回。实际 OOM 事件也说明，启动入口、父组压力统计和处置范围应放在同一张资源关系图中理解。

**第二，可以参考按容量与用户请求选择模型配置。** 同一配方在 32 GiB 与 64 GiB 条件下选择不同上下文档位；自动选择、明确指定与容量不足具有各自分支。对普通用户，可以把这些判断呈现为简短的选择理由。

**第三，可以参考把恢复点、启动选择与迁移状态连成完整流程。** 更新实验展示不同失败的继续与停止位置；真实快照及迁移实验展示系统内容与完成记录的相互影响。可以考虑迁移幂等性、目标配置核对与恢复后的状态协调。

源码比较进一步展示了 Omarchy 在 CPU 调度、Xe 回收、内存分类与解压路径上的定向修改。与 AgentOS 对照时，系统主线讲清运行路径和资源规则，Agent 主线讲清任务入口、执行状态和持久记录。每个特点都对应具体代码或实际行为。''', 'Use supported findings in recommendations')
span('### 本轮跨系统实测索引', '## 参考来源', '''### 跨系统功能实测索引

| 编号 | 为什么做 | 实际结果 |
| --- | --- | --- |
| M04 | 核对实际换出与读回 | 两系统各 5 轮，每轮实际换出 128 MiB，内容校验通过 |
| M05 | 核对真实压缩占用 | 20 个正式文件及 4 个预热文件，每个 4 MiB 文件均为 256 KiB 编码数据区段 |
| M07 | 核对 CPU 配额落地 | 两系统两档配额共 20 次，配额值与目标一致，计算摘要一致 |
| M08 | 观察真实 AgentOS 执行过程 | 16 次工作流含 4 次预热、12 次正式调用；对应结果一致，16 条会话和 16 条运行记录 |
| M09 | 检查共同的快照基础 | 25 个正式样本均保留旧内容哈希与只读属性 |

各项按实际测试单位计数：用例、正式轮次、文件、工作流调用和区间读取分别列示。''', 'Limit results index to adopted findings')

exact('超过软阈值会触发回收压力，不等于马上终止任务。', '超过软阈值会触发回收和节流；本组解除软阈值后任务完成。', 'Use direct explanation of observed memory behavior')
exact('图 8　按固定源码简化的资源组关系。CPU 权重在层次结构中参与竞争，500 与 20 不能直接相除当作桌面与模型的 CPU 比例。', '图 8　按固定源码简化的资源组关系。CPU 权重在各层的同级资源组之间参与分配，整个层级共同影响最终份额。', 'Explain resource hierarchy directly')
exact('软件包编入某个调度器，与设备实际使用它，是两个步骤。对比时应同时检查内核配置、设备规则和运行状态。', '从内核模块到设备采用，依次经过可用调度器、设备规则与运行时选择。', 'Keep factual I/O selection mechanism')

assert SOURCE.read_bytes() == before, 'Source changed; inspect before publishing'
assert selection_path.read_bytes() == selection_bytes
assert '29.2%' not in text and '355.10' not in text and '251.27' not in text
assert 'M01' not in text and 'M02' not in text and 'M03' not in text and 'M06' not in text
assert all(word not in text for word in ['取舍记录', '移出正文', '待测试', '性能复核表', 'tmp/'])
assert not re.search(r'(?<![A-Za-z])[A-Za-z]:[\\/]|/var/tmp/|/home/|host-user|arch-lab-ed25519', text)
headings = re.findall(r'^###\s+(\d+\.\d+)\s', text, flags=re.M)
assert len(headings) == len(set(headings)), 'Duplicate numbered subsections'
assert text.count('```') % 2 == 0
assert text.split('## 参考来源', 1)[1] == before.decode('utf-8-sig').split('## 参考来源', 1)[1]
encoded = text.encode('utf-8')
with TARGET.open('xb') as f:
    f.write(encoded)
assert TARGET.read_bytes() == encoded
record = {
    'validation': 'passed', 'date': '2026-12-04',
    'source': SOURCE.name, 'source_sha256': hashlib.sha256(before).hexdigest(),
    'target': TARGET.name, 'target_sha256': hashlib.sha256(encoded).hexdigest(),
    'source_unchanged': SOURCE.read_bytes() == before,
    'evidence_validation_sha256': hashlib.sha256(selection_bytes).hexdigest(),
    'changes': changes, 'editorial_decisions_in_report': False,
    'private_paths_in_report': False, 'duplicate_numbered_subsections': False,
    'references_preserved': True, 'original_bytes': len(before), 'new_bytes': len(encoded),
    'word_documents_modified': 0, 'vm_operations': 0,
}
with CHECK.open('x', encoding='utf-8') as f:
    json.dump(record, f, ensure_ascii=True, indent=2)
assert json.loads(CHECK.read_text(encoding='utf-8')) == record
print(json.dumps(record, ensure_ascii=True))
