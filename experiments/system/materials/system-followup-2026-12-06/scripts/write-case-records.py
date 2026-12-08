"""Render case-specific observations from saved evidence; no experiment reruns."""
import json
from pathlib import Path

TASK=Path(__file__).resolve().parents[1]
OUT=TASK/'analysis/case-records.md'
assert not OUT.exists()
def load(name):return json.loads((TASK/name).read_text(encoding='utf-8'))
summary=load('analysis/run-summary-01.json')
lines=['# 逐项实验记录','',
       '每节分开记录具体输入、观察和含义。源码函数测试、真实客体运行与历史数据复用分别标明。','',
       '## 1 迁移重试：原脚本运行','',
       '| 用例 | 输入 | 实际结果 | 含义 |','| --- | --- | --- | --- |']
meaning={
 'MR01':('全部成功后重跑','完成标记使第二次调用跳过成功项'),
 'MR02':('B 写入前返回 42，依赖补齐后重跑','A 不重复，失败项 B 和后续 C 得到执行'),
 'MR03':('B 追加配置后返回 42','B 的重复副作用留在配置中'),
 'MR04':('B 检查配置再补齐，首次仍返回 42','相同重试轨迹只留一份配置'),
 'MR05':('B 返回 75 延期，随后依赖满足','延期暂不记录 B，也不执行 C'),
 'MR06':('完成标记存在，但三个配置均缺失','完成标记不会主动检查配置是否还存在'),
 'MR07':('配置缺失且无完成标记','重新执行后配置与标记一同建立')}
for case in load('evidence/migration-run-01/results.json')['cases']:
    a,b=case['rounds'];description,implication=meaning[case['id']]
    observed=f"退出 {a['exit_code']}→{b['exit_code']}；轨迹 {'→'.join(b.get('executions',[])) or '无'}；B 配置 {len(b.get('config',{}).get('config-b','').splitlines())} 行"
    lines.append(f"| [{case['id']}](../evidence/migration-run-01/results.json) | {description} | {observed} | {implication} |")
lines += ['', '## 2 快照：原始 C++ 数量选择与原迁移前缀','',
          'SN 输入已统一为时间与编号递增，使用同一个原函数编译产物复核。','',
          '| 用例 | 输入 | 拟清理 ID | 具体含义 |','| --- | --- | --- | --- |']
sn={
 'SN01':('15 个快照，用户 25/10 限额','数量未触及限额'),
 'SN02':('相同快照，Omarchy 5/5、年龄 0','最新恢复点 15 及重要项 2、7 保留'),
 'SN03':('相同旧快照，只恢复两小时年龄','旧记录已超过两小时，年龄恢复不改变本例名单'),
 'SN04':('相同快照，只恢复 25/10 限额','数量保护恢复，全部保留'),
 'SN05':('追加三组事务快照，用户策略','升级前恢复点 15 保留'),
 'SN06':('追加三组事务快照，Omarchy 策略','恢复点 15 被后续快照挤入候选；16/17 配对完整保留'),
 'SN07':('追加事务快照，只恢复两小时年龄','恢复点 15 已超过年龄期限，仍入选'),
 'SN08':('追加事务快照，只恢复数量限额','恢复点 15 保留'),
 'SN09-age-boundary':('30 恰好两小时、31 少一秒，限额为 0','年龄相等时允许入选，少一秒受保护'),
 'SN10-active-default':('30 为默认、31 为活动，限额及最小年龄为 0','默认和活动状态覆盖数量选择'),
 'SN11-pair-split':('40/41 成对，但数量选择只选中 40','单端候选被配对过滤移除'),
 'SN12-pair-together':('40/41 同时超过限额及年龄','两端可同时进入候选'),
 'SN13-other-algorithm':('timeline 和无清理类别记录','数量选择不处理其他类别'),
 'SN14-fresh-zero-age':('新恢复点后又有六个快照，年龄 0','刚创建的恢复点也受数量限额影响'),
 'SN15-fresh-two-hour-age':('同一新清单，年龄改为两小时','保护期使新恢复点及其他新记录保留')}
snapshot=load('evidence/snapshot-input-review-01/results.json')
for case in snapshot['number_cases']:
    description,implication=sn[case['id']]
    lines.append(f"| [{case['id']}](../evidence/snapshot-input-review-01/results.json) | {description} | {case['actual'] or '无'} | {implication} |")
for case in snapshot['timeline_cases']:
    description={'TL01-original-yes':'配置仍为 yes','TL02-template-no':'模板配置为 no','TL03-no-timeline':'no，但清单没有时间线记录','TL04-missing-config':'配置文件缺失'}[case['id']]
    implication='选出时间线记录，普通数量快照不在其中' if case['selected'] else '本条件未输出时间线候选'
    lines.append(f"| [{case['id']}](../evidence/snapshot-input-review-01/results.json) | {description} | {case['selected'] or '无'} | {implication} |")
lines += ['', '## 3 逐页内存压力：实际 Arch 客体','',
          '每轮分配 64 MiB，对全部 16384 页写入一个字节并读回，校验和均为 2013440。硬上限 256 MiB。','',
          '| 轮次 | 软阈值 | high 事件 | PSI 停顿 | 耗时 | OOM |','| --- | --- | ---: | ---: | ---: | ---: |']
for r in summary['page_memory_rows']:
    lines.append(f"| [{r['round']}](../evidence/guest-records-01/{r['label']}.json) | {r['high_mib']} MiB | {r['high_events']} | {r['psi_full_seconds']:.6f} 秒 | {r['seconds']:.6f} 秒 | {r['oom']} |")
lines += ['', '48 MiB 的三轮都命中回收与节流路径；256 MiB 的三轮均未命中。初始首尾校验试跑另存 guest-records-01/followup-memory-*，不与本组逐页数据混池。','',
          '## 4 调用者与服务端：实际本机 RPC','',
          '| 轮次 / 条件 | 调用者软阈值 | 服务软阈值 | 服务 high 事件 | 服务 PSI | 观察 |','| --- | ---: | ---: | ---: | ---: | --- |']
for r in summary['rpc_rows']:
    observation='压力落在执行服务；调用者事件不变' if r['server_high_events'] else '只限制调用者没有触发服务端压力'
    lines.append(f"| [{r['round']}](../evidence/guest-records-01/{r['label']}.json) | {r['client_high_mib']} MiB | {r['server_high_mib']} MiB | {r['server_high_events']} | {r['server_psi_seconds']:.6f} 秒 | {observation} |")
lines += ['', '上述 RPC 用例校验每块首尾，总值为 1856；执行服务每次自行退出。进程树三轮均得到“普通子进程与父进程同组、独立 scope 与调用者不同组”，原始 PID 和路径见下列记录。','']
for i in (1,2,3):lines.append(f'- [进程树第 {i} 轮](../evidence/guest-records-01/followup-tree-20261206-0{i}.json)')
lines += ['', '## 5 内存申请分类与交接：独立 C 函数夹具','',
          '| 输入 / 场景 | 实际输出 | 说明 |','| --- | --- | --- |',
          '| 完整透明大页标志，阶数 1 或 9 | 8207 前为否，8207 后为是 | 新增标志组合识别生效 |',
          '| 阶数 0，或含必须成功标志 | 分类为否 | 不进入可回退处理 |',
          '| 大阶数可回退请求后追加小阶数常规请求 | 最大阶数 9、提示常规 | 常规要求保留到消费 |',
          '| 原子更新期间另一请求已变成阶数 11、常规 | 冲突后读取新状态，最终仍为 11、常规 | 没有用旧值覆盖新请求 |',
          '| 冲突后还需添加常规提示 | 两次 CAS 尝试，得到阶数 7、常规 | 重算后提交合并状态 |',
          '| 取走提示与旧阶数清零之间到达阶数 5 请求 | 旧实现待处理阶数 0，新实现 5 | 复现分字段交接丢失阶数的交错 |',
          '| 固定种子 20261206，10000 批，每批 1–8 请求 | 每批最大阶数和合并提示与独立集合模型一致 | 检查串行合并及消费清零 |',
          '| 2048 标志组合 × 三种阶数 | 6144 个结果与预期一致，其中新增识别改变两个输入 | 全部单个输入输出保存在 JSONL |','',
          '证据：[编译与摘要](../evidence/compiled-fixtures-01/results.json)、[逐输入分类结果](../evidence/compiled-fixtures-01/mm-stdout.jsonl)。负向自检实际退出 73。','',
          '## 6 Btrfs、交换、Xe 和调度：原函数边界','',
          '| 用例 | 实际观察 | 对应条件 |','| --- | --- | --- |']
kernel=load('evidence/kernel-boundaries-01/results.json')
mapping={
 'BT01-prefix':'目标页之前的前缀','BT02-full-page':'对齐到完整目标页','BT03-last-byte':'页内最后一个字节',
 'BT04-subpage':'页内偏移 512、长度 1024','BT05-gap':'目标段间空隙','BT06-underflow-prefix':'起始地址下溢后的前缀','BT07-underflow-page':'起始地址下溢后的页定位',
 'XE01-auto-boundary':'自动 1/5，200/1000 页恰好在边界','XE02-auto-too-large':'自动 1/5，201/1000 页超过边界',
 'XE03-old-eighth':'原 1/8 门槛，同一个 200 页对象','XE04-no-size-limit':'除数为 0，关闭大小门槛',
 'XE05-window-exact':'时间差恰好为 1000 ms','XE06-window-inside':'时间差比窗口少 1 ns','XE07-never-submitted':'提交时间为 0',
 'XE08-fault-mode':'故障模式地址空间','XE09-disabled':'活跃窗口设为 0',
 'SC00':'休眠不足基准时间片的四分之一','SC01':'恰好达到四分之一','SC02':'不是唤醒路径','SC03':'对象仍为当前任务','SC04':'执行开始时间为 0'}
for r in kernel['cases']:
    key=r['case']
    if key.startswith('BT'):
        observed=f"{'跳过' if r['page_offset']==-1 else '可写'} {r['writable_or_skip_bytes']} 字节，页内偏移 {r['page_offset']}"
        condition=mapping[key]
    elif key.startswith('SW'):
        condition=f"同步={r['synchronous']}、写={r['write']}、合并页={r['ksm']}、已入队={r['on_lru']}"
        observed=f"刷新调用 {r['drain_calls']} 次"
    elif key.startswith('XE'):
        observed='保留活跃对象' if r['protected'] else '不触发该活跃保护'
        condition=mapping[key]
    else:
        observed=f"正向额度 {r['positive_lag']} ns"
        condition=mapping[key]
    lines.append(f"| [{key}](../evidence/kernel-boundaries-01/results.json) | {observed} | {condition} |")
lines += ['', '## 7 systemd-oomd 决策片段','',
          '| 用例 | 输入与实际结果 |','| --- | --- |']
for r in load('evidence/compiled-fixtures-01/results.json')['oomd_cases']:
    if r['case'].startswith('swap-trigger'):
        observation=f"内存 {r['ram_used']/100:.2f}%、交换 {r['swap_used']/100:.2f}%，进入交换处置={r['trigger']}"
    elif r['case']=='swap-candidate':
        observation='总交换 10000、门槛 500；恰好 500 排除，普通 800 候选先于 avoid 900 候选'
    elif r['case']=='pressure-ranking':
        observation='选择回收增量 50 的 highest-pgscan，而非交换使用最高的组'
    else:
        observation=f"压力超过阈值 {r['above_seconds']} 秒，距回收 {r['reclaim_ago_seconds']} 秒；进入候选搜索={r['candidate_search']}"
    lines.append(f"| [{r['case']}](../evidence/compiled-fixtures-01/results.json) | {observation} |")
lines += ['', '压力持续时长和回收时间使用源码分支的合成输入；不把这些行记作完整 systemd 守护进程或真实终止测试。','',
          '## 8 计时验收与复用数据','',
          '| CPU | 阻塞唤醒 P95 | 最大延迟 |','| --- | ---: | ---: |']
for r in summary['timer_per_cpu']['rows']:
    lines.append(f"| {r['cpu']} | {r['p95_ms']:.3f} ms | {r['max_ms']:.3f} ms |")
lines += ['', '每个 CPU 40 次绝对计划时间、50 ms 间隔；原始逐次结果随汇总保存。额外 vCPU 活跃两个试次的 P95 分别为 2862.968、2871.070 ms。未开展新周期正式矩阵。',
          '', '既有持续计算 12 轮已重新计算中位数，结果及原路径哈希见 [汇总 reused_cpu](run-summary-01.json)。',
          '', '## 9 记录层次','',
          '原脚本、原函数、源码分支重放、真实 Linux 进程组和历史性能复用分别记录。全部设计的执行范围与仍需环境的项目见 [完整状态](../../../deliverables/2026-12-06/system-experiment-results/execution-status.md)。']
with OUT.open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
assert OUT.read_text(encoding='utf-8')=='\n'.join(lines)+'\n'
print(str(OUT))
