"""Create a content-only revision and evidence catalog; preserve all earlier reports."""
from pathlib import Path
import hashlib, json, re
ROOT=Path(__file__).resolve().parents[1]
old=ROOT/'drafts/system-report.md'
original=old.read_text(encoding='utf-8')
text=original
def replace(before,after):
    global text
    if text.count(before)!=1:raise ValueError('Expected one exact edit target: '+before[:80])
    text=text.replace(before,after,1)

replace('### 2.1 相同内核选项不应重复算作新增优化','### 2.1 BORE 按连续运行行为调整有效权重')
replace('/* 入队路径中的原码节选 */','/* 入队路径中的关键调用，省略外围分支 */')
replace('图 2　配套修正关注权重更新的时机和对象。图示是源码流程，不是吞吐量曲线。','图 2　源码流程展示权重更新的时机和对象。')
replace('结果说明这些修改可逐块定位到基线，而不只是软件包描述中的“优化”字样。','结果把各项修改定位到具体基线代码与调用点。')
replace('## 3 GPU：重点是 Xe 缓冲区回收，而非通用模型调度','## 3 GPU：按申请类型与活跃状态调整 Xe 回收')
replace('这个算例解释的是阈值变化，不是显存吞吐测试。','这个源码算例展示了保护阈值变化后的分支选择。')
replace('这些值通过既有 Linux/systemd 机制生效。[[session]][[model-policy]]','这些值通过既有 Linux/systemd 机制生效。`MemoryLow` 为已经使用的内存提供尽力保护，不会预先划走对应容量。[[session]][[model-policy]]')
replace('桌面资源分组、模型准入和快照启动，则把底层机制变成具体的使用规则。','桌面资源分组、模型准入和快照启动，则把底层机制变成具体的使用规则。补充实测进一步验证了快照旧状态、进程策略、更新失败分支，以及系统恢复后迁移记录的处理。')

replace('AIOS 的 LSFS 则在文件操作之上维护版本信息、文件锁和向量索引，代码使用普通文件读写、Redis 与检索组件。它改变的是 Agent 如何组织和查询文件信息；Btrfs 改变的是底层数据块如何保存与共享。[[aios-storage]]', '''**原始函数实验 E12：** 对快照启动参数生成函数执行四组输入。两组有效输入都只替换根子卷选择，并保留压缩、SSD 等其他参数；同时含有子卷 ID 的输入，以及缺少子卷选择的输入，都返回错误。这个检查把“能生成一个菜单项”推进到“菜单项指向确定的根状态”。[[boot-rewrite]]

AIOS 的 LSFS 则在文件操作之上维护版本信息、文件锁和向量索引，代码使用普通文件读写、Redis 与检索组件。它改变的是 Agent 如何组织和查询文件信息；Btrfs 改变的是底层数据块如何保存与共享。[[aios-storage]]

### 5.4 实验 E08 / E14：系统快照与个人状态有各自的恢复范围

**为什么做：** 把“恢复旧系统”拆成两个可观察的问题：旧内容是否保留，以及哪些状态会一起回退。

**真实快照实验 E08：** 在新建的 Btrfs 子卷中保存一版测试配置，创建只读快照，再修改原子卷的配置并新增内容。快照仍保留旧配置，快照之后新增的内容没有进入其中；写入只读快照返回错误码 30。从快照新建的可写副本可独立写入，原子卷与只读快照均保持原有内容。八项检查全部通过。

夹具还包含一个嵌套子卷。父快照只留下对应的空目录，里面的数据没有被递归复制。运行环境的系统根与个人目录也分别位于不同子卷；这种布局把系统回退与个人数据保留分开。

**迁移联动实验 E14：** 迁移是升级时执行的配置变更脚本。Omarchy 用完成标记记录哪些脚本已经执行。本次运行固定提交的原始迁移脚本，先创建系统配置与完成标记，再从迁移前的真实快照生成两个可写副本：

| 旧系统副本使用的状态记录 | 原始脚本的实际结果 | 测试配置 |
| --- | --- | --- |
| 保留先前的完成标记 | 查询认为没有未完成迁移，运行时跳过该项 | 仍然缺失 |
| 使用独立的初始状态记录 | 识别到该迁移并执行 | 重新创建成功 |

```text
迁移前快照：没有新配置
       |
执行迁移：系统配置已创建 + 个人状态中记为已完成
       |
取回旧系统内容，沿用个人状态
       |
旧系统缺少配置，但完成标记仍在 -> 原始脚本跳过该迁移
```

图 9　真实 Btrfs 夹具与原始迁移脚本共同复现的状态分离。

另外两项队列用例中，迁移返回 75 时被记为延期，整体返回 0；返回普通错误 42 时整体也返回 42。两种情形都没有写入完成标记，也没有执行后续迁移。

**说明什么：** 快照能保留系统旧状态，恢复流程还需要协调系统内容与迁移记录。可以考虑让迁移检查目标状态、让变更可重复执行，或为恢复过程增加状态核对。上述行为也与所查版本的官方恢复说明一致。[[migration]][[restore-scope]]

### 5.5 实验 E11：更新链对不同失败采用不同处理

**为什么做：** 确认“更新前快照”和“更新后启动核验”怎样影响执行顺序。

**方法：** 执行原始更新脚本的主控制流程，以记录调用和返回指定状态的替身代替软件包更新、重启等外部动作。六个用例均通过。

| 注入情形 | 实际执行结果 |
| --- | --- |
| 全部成功 | 先调用快照，再更新软件包；启动核验后进入重启提示步骤 |
| 快照返回普通失败 | 发出快照告警，继续更新 |
| 快照返回 127，表示未安装 Snapper | 继续更新，不发出上述普通失败告警 |
| 软件包更新失败 | 停止后续迁移与启动核验 |
| 启动核验失败 | 返回失败，不进入重启提示步骤 |
| 可选工具更新失败 | 发出告警，仍完成后续启动核验 |

**说明什么：** 准确的表述是“更新前尝试创建快照”。启动核验则是进入重启提示的前置条件。这些分支反映了 Omarchy 对更新连续性和启动检查的具体取舍。[[update-flow]]

### 5.6 实验 E09：压缩文件的非对齐读取保持内容一致

**为什么做：** 检查压缩读取跨页、跨压缩区段和文件末尾时的内容正确性，给解压路径的源码分析补充运行证据。

**方法与结果：** 使用相同的 8 MiB 数据，分别创建 Zstandard 压缩和不压缩的文件。区段信息确认前者带有压缩编码标记，后者没有。每种模式执行 38 次边界与随机区间读取，共 76 次；返回内容全部与原始输入一致，完整文件的哈希也一致。

**说明什么：** 当前 Omarchy 环境的压缩路径通过了这组读取正确性检查。第 5.1 节对直接解压优化的判断来自同版本补丁对照，两种证据分别支撑运行行为与代码变化。''')

replace('### 6.2 实验 E03：模型容量判断决定选哪档配置','''**实际进程实验 E10：** 从固定源码读取模型策略参数，在独立实验资源组中分别启动基线进程和使用这些参数的进程，再读取进程与内核资源组接口。

| 读回项目 | 基线测试进程 | 使用模型策略的测试进程 |
| --- | --- | --- |
| Nice 值 | 0 | 10 |
| CPU 权重 | 100 | 20 |
| I/O 类别与优先级 | 未显式指定类别 | best-effort，7 |
| OOM 调整值 | 200 | 500 |

这些结果验证了策略参数能落到真实进程。实验采用独立分组并保持负载很小，说明的是配置生效；参数背后的层级关系仍按图 7 理解。[[model-policy]]

### 6.2 实验 E03：模型容量判断决定选哪档配置''')

replace('### 6.3 踩坑 E04：子组压力会影响父级 OOM 决策','''**边界补测 E13：** 同样给出 32 GiB RAM 和两档模型，自动选择得到 32,768 上下文；显式要求 65,536 时，函数返回容量不足，保留了用户指定的要求。显式指定配方没有的 8,192 档时，函数报告该档不存在；GPU 容量只有 8 GiB 时，两档均被拒绝。[[local-model]]

GPU 地址空间的容量计算也有设备分支。把初始可寻址 GPU 内存固定为 4 GiB，原始函数返回如下结果：

| 系统 RAM | AMD 统一内存分支 | Intel 分支 | 本例 NVIDIA 独立显存分支 |
| --- | --- | --- | --- |
| 16 GiB | 8 GiB | 8 GiB | 4 GiB |
| 32 GiB | 24 GiB | 24 GiB | 4 GiB |
| 64 GiB | 56 GiB | 48 GiB | 4 GiB |

这七个补充用例显示，模型配置选择会同时考虑桌面余量、设备内存规则和用户是否指定档位。表中是容量函数的返回值。[[gpu-capacity]]

### 6.3 踩坑 E04：子组压力会影响父级 OOM 决策''')

replace('维护流程则可以参考快照、匹配启动镜像与旧状态试运行的组合。优先借鉴的是具体机制、边界和恢复路径。','维护流程则可以参考快照、匹配启动镜像与旧状态试运行的组合，同时核对系统内容与迁移完成记录。恢复夹具显示，这两个状态分别保存时会影响恢复后的迁移执行。')
replace('| E07 | 检查请求时间片的执行边界 | 25 毫秒字段被传递；同步夹具执行器约 120 毫秒后返回 |','''| E07 | 检查请求时间片的执行边界 | 25 毫秒字段被传递；同步夹具执行器约 120 毫秒后返回 |
| E08 | 观察真实快照的旧状态和范围 | 旧内容保留、只读写入失败、可写副本独立、嵌套子卷不递归复制 |
| E09 | 检查压缩路径的边界读取 | 两种模式共 76 次区间读取全部一致 |
| E10 | 检查模型策略是否落到进程 | Nice 10、CPU 权重 20、I/O 优先级 7、OOM 调整值 500 均读回 |
| E11 | 确认更新失败后的执行顺序 | 快照失败告警后继续；启动核验失败阻止进入重启提示 |
| E12 | 检查快照根选择是否明确 | 两组有效输入保留其他参数；两组歧义或缺失输入被拒绝 |
| E13 | 检查显式档位与不同 GPU 容量规则 | 自动选择、显式要求、容量不足和设备分支共七项通过 |
| E14 | 检查恢复后的迁移记录与队列 | 保留完成标记时跳过；独立初始记录时执行；延期和失败均阻止后项执行 |''')
replace('原始输入输出、首轮异常和复测记录分别留存在配套研究材料中。','本轮另外完成 26 个补充用例，覆盖真实文件系统操作、实际进程参数、原始脚本故障注入和容量函数。原始输入输出、首轮异常和复测记录分别留存在配套研究材料中。')

replace('图 9　真实 Btrfs 夹具与原始迁移脚本共同复现的状态分离。','图 7　真实 Btrfs 夹具与原始迁移脚本共同复现的状态分离。')
replace('图 7　按固定源码简化的资源组关系。','图 8　按固定源码简化的资源组关系。')
replace('参数背后的层级关系仍按图 7 理解。','参数背后的层级关系仍按图 8 理解。')
replace('图 8　原始函数测试得到的并发边界。','图 9　原始函数测试得到的并发边界。')

catalog=json.loads((ROOT/'drafts/candidate-v1/reference-catalog.json').read_text(encoding='utf-8'))
om='https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/'
catalog.update({
 'update-flow':{'description':'Omarchy 更新主流程与错误分支','urls':[om+'bin/omarchy-update']},
 'boot-rewrite':{'description':'Omarchy 快照根参数替换与拒绝条件','urls':[om+'bin/omarchy-boot-sync#L169-L189']},
 'migration':{'description':'Omarchy 迁移状态标记、延期与错误处理','urls':[om+'bin/omarchy-migrate']},
 'gpu-capacity':{'description':'Omarchy 不同 GPU 分支的容量上限计算','urls':[catalog['local-model']['urls'][0].split('#')[0]+'#L457-L467']},
})
order=[]
def ref(m):
    key=m.group(1)
    if key not in catalog:raise KeyError(key)
    if key not in order:order.append(key)
    return '〔'+str(order.index(key)+1)+'〕'
text=re.sub(r'\[\[([^\]]+)\]\]',ref,text)
text+='\n## 参考来源\n\n'
for i,key in enumerate(order,1):
    r=catalog[key]
    text+=f'{i}. {r["description"]}：'+ '；'.join(f'[来源 {j}]({u})' for j,u in enumerate(r['urls'],1))+'。\n'

private=[r'(?<![A-Za-z])[A-Za-z]:[\\/]',r'(?i)host-user',r'(?i)/var/tmp',r'(?i)/home/\w+',r'\[\[',r'�']
assert not [p for p in private if re.search(p,text)]
out=ROOT/'drafts/system-report-content-v2.md'
with out.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
assert out.read_text(encoding='utf-8')==text
assert old.read_text(encoding='utf-8')==original
with (ROOT/'analysis/content-v2-reference-catalog.json').open('x',encoding='utf-8') as f:json.dump(catalog,f,ensure_ascii=False,indent=2)
record={'original_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'content_revision_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),
        'new_experiment_cases':26,'new_experiment_sections':['E08','E09','E10','E11','E12','E13','E14'],
        'references':len(order),'private_path_checks_passed':True,'docx_generation':'paused at user request','original_preserved':True}
with (ROOT/'validation/content-v2.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
print(json.dumps(record))
