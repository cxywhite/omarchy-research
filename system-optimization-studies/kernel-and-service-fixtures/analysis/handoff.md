# Overnight execution handoff

用户授权：定位失败根因、尝试安全修复并复测；围绕系统增加有依据的实验并逐一执行，争取至北京时间 2026-12-07 07:00。此期限后不启动新实验，完成正在执行的短任务、保存结果并暂停自动化。

自动化 ID：a36c9c7e-94dc-4faa-9217-20c8e8a7fafb，当前聊天 heartbeat，每 30 分钟。

## 安全与状态

- 先读 AGENTS.md。禁止删除、改内核/启动项/磁盘结构、关机重启、改 Windows 全局设置、驱动或 Hyper-V。不可恢复保存态 Omarchy VM。不要修改或停止其他会话进程。
- 已启动隔离 Arch-Comparison-20261204，SSH 127.0.0.1:22404，lab，实际内核 7.3.6-arch1-2，6 vCPU，客体约 5.8 GiB 内存。根分区剩余 470 MiB，只向客体 stdin 传脚本，尽量不写盘。
- 现有 lab-ssh.py 使用专用实验密钥，避免读取/输出密钥。每次 label 必须唯一，结果写入原 cross-system-lab evidence；再复制新增记录到本批持久 evidence 并校验哈希。
- 所有 SSH 和 VirtualBox 命令使用已有工具审批流程，不绕过拒绝。单轮超时之前夹具应自行正常结束；意外失败先只读核对实际状态。
- 已有 Windows Zig 0.13 便携编译器及缓存位于本批 sources/evidence。不安装或写 Windows 系统目录。
- 当前完成资料：deliverables/2026-12-06/system-experiment-results/README.md；validation/delivery-validation-01.json 已核验 137 个链接及来源哈希。后续新增不要覆盖原始输出或校验快照。

## 新增实验安排

1. NT01：计时异常归因。原始默认 timerslack_ns=50000，空载六 CPU sleep P95 均>50 ms。检验 sleep/select/原生绝对定时三路径；仅设置新测试进程的计时容差 1 ns 对照；记录 schedstat、进程 CPU 时间、单调与原始时钟。设置不能解决则保留失败，不改系统时钟或 Windows。
2. NT02：CPU 参数拆分补充。先验收工作量、CPU记账与有效亲和，再用持续竞争或固定工作量对照 CPUWeight × Nice，避开异常周期唤醒。固定任务结果、同步起点和前后台工作量；不得称为短请求延迟优化。
3. NT03：memory.high 与工作集边界。使用 16/32/48/64 MiB 真正逐页写入工作集，固定硬上限 256 MiB，先短试跑再冻结矩阵；观察实际高阈值事件、PSI、交换与校验。该阈值是研究诊断参数，Omarchy借鉴是服务分组与预算位置。
4. NT04：Omarchy迁移重试可靠性。补可恢复依赖、第二次再次失败、延期后仍延期、旧完成记录错配等有意义用例；原脚本+独立新文件，不能执行真实系统迁移。
5. NT05：存储数据路径。可用真实 Zstd 库在用户态比较中间缓冲复制与目标分片输出，固定数据、校验、输入分块和复制计数；只有准确移植原函数并有必要依赖时开展，标明用户态数据路径，不写为内核收益。
6. NT06：Xe与调度条件完整性。继续提取活动对象保护上层 keep_active 条件、保护解除、预算结束等原源码分支，用组合输入区分回收失败后放行与普通活跃保护。0151—0153 依赖复杂，只有可保持原函数语义时编译，避免手写模拟替代原代码。
7. NT07：systemd持续压力与候选选择。已有 28 状态输出，补短脉冲反复跨阈值、恰好阈值清零、多组上下文隔离、真实候选组可观察信息。禁止真实终止/OOM。

每项先在分析中写具体假设、冻结输入、对照因素、正常退出与资源预算。复用已完成证据，减少无意义重复。失败保存诊断；更新此文件实际状态与下一项。最终生成夜间结果、逐项数据及仍需环境的清单。

## 已完成夜间批次 01（约 00:00—00:20）

- NT01：overnight-timer-matrix-01，三等待 API × 两计时容差 × 两次，每段30次。默认50us和1ns均长延迟，P95 122—373ms，整段runqueue wait4—12ms。已排除简单计时容差修复，未定位最终组件。
- 补 overnight-interrupt-probe-01：clockevent=lapic；忙/闲各2段，LOC/软中断计数保存。不要从 softirq HRTIMER=0 推断定时器未工作（可在硬中断处理）。
- NT02持续竞争 pilot：四轮5秒，权重100/0与20/10；CPU记账与schedstat接近，但基线首任务延后277—575ms。不进入正式结论，先处理同步窗口。
- overnight-event-wakeup-01：跨CPU管道P95 1.09/1.89ms；同CPU一轮167.65ms另一轮0.24ms。
- 事件服务改编另有预登记 overnight-event-protocol.md。4轮×80请求，每次1000摘要链；全320结果一致，前20预热。发生器稳定，但竞争条件服务排队P95 248—549ms，未显示稳定策略收益；不继续盲目重复。
- NT04：overnight-migration-edges-01原迁移器五场景通过：连续失败、连续延期、完成后插入旧编号、子迁移FD3关闭、通知失败。全部日志和配置完整保存。
- 归档与统计：analysis/overnight-batch-01.json；原记录副本 evidence/overnight-batch-01；夜间入口 deliverables/2026-12-07/system-overnight-results/README.md。
- 自动化已调整为每个整点及半点触发，07:00那次执行收尾并暂停。不要新建重复自动化。

## 下一批建议

先读取 NT01/02 结果，不重复以上原样矩阵。继续 NT03 工作集边界试验、NT06 Xe活跃保护解除原分支，以及 NT07 多上下文压力状态机。NT05需要先核实已有 Zstd 工具/库；Windows D:/python为3.12，无zstandard，无compression模块，不能直接使用标准库Zstd。客体Python3.14可只读检查compression.zstd或libzstd后决定，禁止装全局依赖。

CPU可研究稳定窗口的同步改进：共同预热后取中间时间段，保留每进程实际边界与误差；仍须先验收再冻结正式轮次。不得把定时器改为忙循环后称作同一周期实验。当前宿主资源采样可用约6.9GiB，后续每批重读。

## 已完成夜间批次 02（00:29—00:43）

- NT03已完成全部24轮预登记矩阵：16/32/48/64MiB工作集 × high48/96MiB ×3轮，硬上限256MiB，每轮核对宿主>4GiB、客体>3GiB。数据逐页校验一致、OOM0。
- 48MiB工作集+48阈值三轮high39/47/43，PSI中位1.860秒；64MiB+48阈值high139/134/109，PSI中位4.280秒。其余六组均high0/PSI0。初始运行时约5.5MiB，预算需要包含它。
- 预登记 analysis/overnight-memory-boundary-protocol.md；脚本overnight-memory-boundary.py、run-memory-boundary-round.py。不要重跑输出目录已占用的轮次。原记录已复制evidence/overnight-batch-02；统计analysis/overnight-batch-02.json与overnight-memory-rounds.md。
- NT06原外层xe_shrinker_walk前后控制函数已跑：8226全保护状态由3次后端调用变为1次；非全保护、预算和错误边界保留。另8218节点/失败4组合，8228计数7转换。最终evidence/overnight-xe-control-02/results.json为25条输出。首版01含重复XW0/XW1，保留备份，02将XW1改为禁止等待/写回的独立边界。没有GPU运行。
- NT07新增原oomd_pressure_above双上下文14时点，验证脉冲低谷清零、不同组计时独立。evidence/overnight-pressure-contexts-01/results.json。
- 客体预检与收尾保存在原lab evidence: overnight-batch02-preflight、overnight-batch02-closure。收尾无测试进程/遗留scope，available5557MiB，swap0。
- 已确认客体 /usr/lib/libzstd.so.1.6.0、/usr/include/zstd.h、zstd_errors.h存在。下一批NT05可读取本地头文件后用ctypes调用实际libzstd，避免安装。用真实压缩输入/流式解码+复制计数；明确用户态模拟Btrfs输出组织，不冒充内核路径。
- 交付新增deliverables/2026-12-07/system-overnight-results/batch-02.md。仍需推进NT05与CPU同步窗口修正；不要重复已完成计时容差、管道原样试跑。

## 已完成夜间批次 03（01:00—01:22）

- NT05已完成真实libzstd1.6.0压缩/流式解码，40次正向+8次损坏输入检查。128KiB重复数据压缩42字节、半随机混合65825字节。五布局×两输入块大小×两路径×两数据。直接路径显式目标复制0，原组织复制请求字节；前缀与空段仍临时解码。混合完整输出48次库调用两边一致；末字节48→49、非对齐19→21。全部输出/保护字节/独立输入摘要核验通过。
- 原始记录overnight-zstd-interface-01、overnight-zstd-paths-01；存档evidence/overnight-batch-03含两原输入bin和zst帧。用户态组织转写，不是Btrfs内核路径，不生成性能提升百分比。
- CPU修复第一次：共同预热后由低优先级任务自记录2/10秒仍失败，边界最晚980.7ms，实际窗口8.85秒。保留overnight-cpu-window-probe-01。
- 已确定并修复持续竞争计量的根因：低优先级被测进程需要获得CPU才能记快照。改独立CPU0观察者读取CPU2三个测试PID schedstat与组cpu.stat。试跑2轮通过，再预登记4条件×3交错窗口，共12正式轮，所有quality=true。
- 正式结果前台份额中位：100/0=49.997%，20/0=82.124%，100/10=50.593%，20/10=83.373%。同Arch内核配置移植，前台1进程后台同组2进程。CPU组份额主要随CPUWeight变，不把Nice在该组树下作用推广到所有布局。
- 正式最大边界误差1.986ms、最大读取4.211ms，组/任务CPU记账相对差最大0.127%。只算CPU时间份额；全程总计算块不能当8秒窗口吞吐。旧定时器/短请求等待异常仍未解决。
- 脚本overnight-cpu-observer.py（2条件试跑）、overnight-cpu-observer-formal.py（单条件）、run-cpu-observer-window.py（冻结3窗口）；不要重跑已占用输出。协议overnight-cpu-formal-protocol.md。
- 统计analysis/overnight-batch-03.json，逐轮overnight-cpu-formal-rounds.md，交付batch-03.md。全部17个原guest记录已复制evidence/overnight-batch-03并核验哈希。收尾原记录overnight-batch03-closure：测试进程退出，available5552MiB、swap0。

## 后续优先事项（03批之后）

1. CPU参数结果可用新问题扩展组结构：同一个组内Nice0/10对照、不同组且混合优先级对照，验证本批“组间权重与组内优先级”区别。复用独立观察者，不重跑原矩阵。先冻结假设、组树、校验和样本数。
2. NT05可做内容损坏不改变帧头但触发校验的完整帧检测；现有Zstd压缩帧默认可能未开启帧checksum，不可擅自宣称能检测所有损坏。主要目标已完成，优先实际系统新问题而非无限解码组合。
3. 更新恢复可补状态标记原子性（只观察原源码/隔离写入）、失败时后续动作分界；已有七组+五组迁移避免重复。
4. 0151—0153调度原函数仍未编译，已有基线和derived fair.c，若复杂依赖无法准确适配则保持代码证据；不捏造性能。
5. 本轮阻塞唤醒故障未定位最终虚拟化组件，不改Windows/Hyper-V或客体时钟。可以继续有依据的低风险诊断，但不盲目复跑已失败同API试验。

## 已完成夜间批次 04（01:32—01:45）

- NT08 CPU分组结构矩阵已完成9轮：S0三任务同组Nice0；S10同组前台0/后台10、10；MIX前台独立组和后台组各权重100、后台组内Nice0/10。仍用独立观察者8秒窗口，三轮正反交错。
- 前台份额中位S0=32.895%、S10=82.306%、MIX=49.850%；MIX后台Nice0=44.956%、Nice10=5.194%（各列独立中位）。这解释前批组间Nice不显著改变份额，而同组Nice产生差异。全部9轮验收通过，最大边界1.889ms、读耗时1.407ms，记账差极小。
- 协议overnight-cpu-topology-protocol.md；脚本overnight-cpu-topology.py生成于build-cpu-topology-probe.py，保留已验收WORKER/snapshot；run-cpu-topology-window.py已跑窗口1/2/3。不要重复本矩阵。
- SX07新增0151原rescale_entity/reweight_eevdf/protect_slice/cancel_protect_slice编译对照。原权重1024->512、进度900且旧终点900：旧版进度800旧终点900意外再保护，新版终点同步800。保留有效保护、提高/不变权重、非当前/离队、donor取消等共17条输出。只是函数状态测试，entity_lag供给未裁剪小值、队列计数替身。
- 结果evidence/overnight-reweight-state-01/results.json，CPU原记录副本evidence/overnight-batch-04，统计analysis/overnight-batch-04.json及overnight-topology-rounds.md。交付batch-04.md。
- 收尾overnight-batch04-closure：无测试进程/遗留scope，available5557MiB、swap0。父app.slice cpu.max读回max100000，未改配额。

## 下一批可选（04批后）

- 0152原reweight_curr_eevdf与__calc_prop_weight体很短，可在0151小结构上增加parent/cfs_rq/load/on_rq/sched_delayed，准确验证空current、未入队、delayed保护分支及共同组权重沿父实体相乘过程。原函数在derived fair.c约5102，不能把此辅助函数当成整个0152入队路径实测。
- 0153 reweight_task_fair原函数可提取，但reweight_entity依赖复杂，若适配不要省略核心状态；上层重新计算当前任务的条件可单列分支测试。
- CPU分组与权重已取得足够新数据，应减少继续扩展CPU矩阵；后续优先恢复完整性、真实服务资源归属或源码尚未验证的边界。原短周期计时问题仍未最终解决，需要明确保留。

## 已完成夜间批次 05（02:01—02:18）

- NT09标记交接五组完成，最终evidence/overnight-marker-handoff-02/results.json。配置B成功后touch标记返回73，C中止；再次执行B，追加版留两行，幂等版一行。返回0但不生成配置仍会记完成；空或含任意文本的标记都会跳过。
- 首版01故障注入未命中：Git Bash启动把/usr/bin放在PATH首位，touch替身被系统命令覆盖。断言失败后只读检查现场，原A/B/C配置和标记保留。修复：独立Bash内显式设置PATH并核对command -v touch，再source固定原迁移器。02成功，原函数体未改；不能把01当有效注入。初始记录的包装stdout未保存，但文件现场和脚本已保留，错误见终端；02逐次写first/pending/results。
- 0152原__calc_prop_weight/reweight_curr_eevdf联合前批0151函数已编译。最终overnight-hierarchy-weight-02共七辅助函数输入+八0153条件表达式组合。L=1<<20，层级结果L/4=262144、L/8=131072，最小2；空current/未入队/delayed不重算。Windows unsigned long32故替换为uint64_t模拟Linux64。首版最小值测试携带非零lag引出无关虚拟时间回绕，保留01，02改为zero-lag只验下限。
- timer只读新增：HIGH_RES_TIMERS=y、HZ1000、SCHED_HRTICK=y，timer_list hres_active1、resolution1ns。12次采样均捕捉cpu2 hrtimer_wakeup但当时未到期，20次50ms相对sleep实际约51—206ms。采样自身耗时59—220ms，没定位责任组件。原记录overnight-batch05-timer-config、overnight-timer-deadline-01。
- analysis/overnight-batch-05.json已归档来源哈希、五组结果、15函数输出和12快照统计；交付batch-05.md。收尾overnight-batch05-closure：测试进程退出，available5554MiB、swap0。

## 第五批之后

已完成多数可行函数与配置对照，不应为跑到7点无目的扩样。下一步优先审计报告归因与证据可重复性，补原先真正未覆盖的系统路径。尤其注意所有函数适配层范围、原系统源码与合成数据区别、早期假阳性是否被排除。虚拟机计时最终根因仍未解决，当前不改系统参数；可核对已有其他正常Linux实验环境身份及安全可用性，但不恢复保存态或新装内核。

可以追加跨进程CPU配额父子层级的真实只读/局部测试（已有组权重不是硬预算），或对Omarchy实际模型服务的cgroup设置做完整参数归属核验。必须先读相关源码明确关联，避免泛化成Omarchy独有。若剩余项目全受硬件/安全边界限制，应完成总报告并按用户要求暂停自动化，不删除。

## 已完成夜间批次 06（02:31—02:44）

- 定位完整固定仓库bin/omarchy-update-lock（commit58a8c6a，git status目标干净），此前只是分析子集缺失。真实Arch客体跑原锁脚本，XDG_RUNTIME_DIR全新700目录，flock/readlink/stat均真实。LK01—07：无FD held失败、竞争者拒绝且不擦PID、继承FD held成功/关闭FD失败、释放后残留文件可重获、安全目录与普通文件检查、缺参数返回2。
- 客体新增/var/tmp/omarchy-night-lock-20261207-01，原件保留；原脚本每次更新诊断PID前已复制旧内容，未删除任何文件、未更改既有权限。工作holder最多8秒且实际正常释放退出。只用合成工作进程，没有真实更新。执行源码CRLF->LF。
- 原记录overnight-update-lock-01、export-01，evidence/overnight-batch-06/guest-files有6个指定文件副本及哈希，与原JSON一致。build-update-lock-test.py生成的脚本仅用于这个唯一目录，不能原样重跑。
- NT11原空间检查8例：10GiB前1字节阻止，等于/以上放行；空/非法字段和df失败无数字均放行，force1跳过df；df失败但输出数字1仍判不足。精确df替身PATH已核验。真实磁盘不变。
- 高内存脚本含rm/mv/chmod，因此只提取到第一次mkdir之前的读取/判断/算术，未执行后半。8例：56GiB门槛，减11GiB，MiB向下取整，64->53、128->117；非法/缺值不输出。来源指app-graphical组，模型组是同级，不是桌面实验。
- evidence/overnight-system-guards-01/results.json，analysis/overnight-batch-06.json。交付batch-06.md，已更新完整状态表。收尾overnight-batch06-closure：测试进程退出，available5554MiB/swap0/rootfree470MiB。

## 下一步建议（06批后）

优先全量审计：报告关键结论与原始结果/固定源码逐项匹配，原函数适配与真实性能分清。形成一份可读的夜间总结果、每项完成层次、对灵玑OS的具体借鉴与仍需环境的清单。不要把已有40次解压称作Btrfs内核实测，也不要把调度条件表达式称作完整内核路径。

计时根因仍未定，已排除计时容差/单一API/高精度未启用；持续竞争观测问题已修复。若要继续，应提出能区分责任层的新观测，不重复相同短睡眠矩阵。真实kernel A/B、Xe硬件、启动恢复仍受环境与AGENTS约束。若无有价值且可安全执行的新项，可提前完成汇总并暂停本自动化（用户允许），不删除文件或自动化。

## 已完成夜间批次 07（02:59—03:14）

- 前六批独立审计脚本audit-overnight-evidence.py已运行，validation/overnight-cross-audit-01.json：61客体记录哈希副本核验，原始PID记账重算12+9轮CPU、公式重算24轮内存、原输入哈希重算40解压、8负向；Snapper原过滤/数量类与systemd原压力函数逐字核对，91条报告本地链接有效。明确排除旧假阳性、错误/重复输入及不合格CPU窗口。不要覆盖原审计快照。
- NT12新增6轮无合成竞争者CPU利用，读回全部可读祖先cpu.max=max、节流增量0。普通100/0单CPU利用中位97.098%，模型20/10为97.960%，全部27轮CPU（12+9+6）各自方法分组保存。含义：低权重是竞争份额，不是固定20%硬上限，空闲仍可利用。最大边界0.057ms，读取0.509ms。
- 脚本overnight-idle-capacity.py由build-idle-capacity-probe.py复用原worker/snapshot生成，run-idle-capacity-pair.py已跑1/2/3。协议overnight-idle-capacity-protocol.md。归档evidence/overnight-batch-07，统计analysis/overnight-batch-07.json及overnight-idle-capacity-rounds.md。
- 收尾overnight-batch07-closure无测试进程/遗留scope，available5560MiB、swap0。原记录仍保留lab evidence。
- 交付新增batch-07.md以及research-summary.md，后者汇总5类系统借鉴与证据。README首项指向汇总。两份原主报告没有改排版或覆盖用户修改。

## 07批后

现有数据已形成可读汇总。夜间仍有效截止07:00；不要为了时长重复完成矩阵。后续可以对总结做跨版本/来源归因复核，或只在有明确新诊断依据时继续定位短周期唤醒；当前没有通过安全规则内的手段修复其最终根因。原内核性能/Xe/启动恢复都仍受环境限制。若最终确定所有可行工作已完成，可保留最终状态与确认退出后暂停自动化；不得删除自动化或资料。

## 已完成夜间批次 08（03:32—03:42）

- NT13新增Omarchy更新入口守卫14输入：原omarchy-update-pacman-guard执行，仅供OMARCHY_PACMAN_CMDLINE，没运行pacman。短合并/分离/长选项sync+sysupgrade拒绝；普通安装等放行；内部或显式标记精确值1放行。下载式升级作为函数输入仍拒绝，报告明确并不等于实际钩子触发。
- 源default/libalpm/hooks/00-omarchy-update-guard.hook有Upgrade/PreTransaction/AbortOnFail。不要把它写成安全权限边界或阻止所有手动包命令。
- 原omarchy-update-pacman包装器在Arch客体执行，sudo由新创建可执行记录器截获，启动前command-v核验。三组argv确认系统级systemd-run --scope --quiet --collect、OMARCHY_UPDATE_PACMAN=1、LC_ALL和空格参数边界。没有真实sudo/pacman分派。
- 客体新增/var/tmp/omarchy-night-wrapper-20261207-01，原件保留。脚本新文件创建时mode700，不改既有权限。
- 单独真实Python无副作用探针user/system scope各3次，总6次。user在/user.slice/...app.slice，system在/system.slice。系统scope使用获批sudo -n systemd-run，仅读自身cgroup立即退出、64MiB/16任务上限。未重启/reexec任何管理器，不能声称已验证升级存活。
- 统计analysis/overnight-batch-08.json，原guest副本evidence/overnight-batch-08。守卫原结果evidence/overnight-pacman-guard-01，协议overnight-transaction-protocol.md。batch-08.md与research-summary.md已加入维护进程隔离发现。
- 收尾overnight-batch08-closure：所有测试进程退出，用户及系统管理器均无遗留测试scope；available5556MiB/swap0。

## 08批后建议

当前核心系统方向证据已较完整。优先补最后证据清单和归因审阅，考虑任务条件已无法安全推进的项目如何明确列出。后续可在4点左右汇总所有完成/未完成、已修复/仍有异常，不需要继续找低价值组合刷测试数量。最终是否暂停遵循用户当前截止与完成条件；不得将未解决计时异常写成已修复。

## 已完成夜间批次 09（03:59—04:10）

- 补G3原先真实缺口：root-only配置读取回退5例。新建/var/tmp/omarchy-night-snapshot-access-20261207-01，4个root所有0600合成配置+1个用户可读配置，既有配置和权限完全没改。
- 原1784809452.sh执行到删除循环之前，sudo包装器只允许精确grep新配置（真实sudo -n /usr/bin/grep）和snapper固定CSV替身。no不可读→root读取后选22/23；yes→空；模拟sudo读取失败→空且不查snapper；可读no→直接grep；不同空格→原精确文本不匹配。均exit0，正常结束。
- 19份原配置/源码前缀/记录器/日志经限定只读sudo导出并核验哈希，全部保留宿主evidence/overnight-batch-09/guest-files，客体原件也保留。统计analysis/overnight-batch-09.json。新root权限是创建时指定，没有chmod/chown既有文件。
- 协议overnight-snapshot-access-protocol.md；脚本由build-snapshot-access-test.py生成，唯一目录不能直接重跑。原record overnight-snapshot-access-01与export-01，收尾overnight-batch09-closure：无测试进程、available5550MiB、swap0。
- 已更新执行状态G3；交付新增batch-09.md、evidence-map.md（15个研究问题与证据类型对应及归因规则），README链接。原源包装和计时异常仍只按证据表达。

## 09批后

核心实验与阅读入口齐备，下一轮以最终跨批审计/数值/链接和候选报告合并说明为主。保留用户两份主报告，不自动排版。可以对最终未完成项明确列出环境缺口，避免再安排没有新研究问题的微型矩阵。短周期唤醒和匹配内核等缺口仍如实保留。

## 已完成夜间批次 10（04:32—04:45）

- NT01提出新假设：用户态快速时钟与内核读数偏差导致绝对期限不一致。已核对x86_64头文件syscall228，6CPU×2时钟×100夹测共1200样本，所有内核值位于前后快速读数之间，最长读取区间581us。再交错各10次用快速/内核来源生成50ms绝对期限，两边仍有长等待（最大97.63/79.09ms）。不称作根因修复，不变时钟源。
- 原guest overnight-clock-interface-01、overnight-clock-consistency-01，归档evidence/overnight-batch-10与analysis/overnight-batch-10.json；协议overnight-clock-consistency-protocol.md。
- 扩展独立审计脚本由build-expanded-audit.py生成audit-overnight-evidence-v2.py，结果validation/overnight-cross-audit-02.json。核验73个guest记录副本、27轮CPU/24内存/40+8解码、守卫14/argv3/scope6/access5、25份命名导出文件；原Snapper/systemd函数提取保持逐字一致。148条当时报告链接存在，脚本语法通过。
- 审计新增两份原主报告MD/DOCX共4个文件当前哈希，未改写它们；之后读回4项哈希仍一致。
- 交付新增batch-10.md、report-integration-map.md，后者依据当前真实报告标题/章节定位候选合并内容（系统报告2/3/4/5/6节，Agent报告5及附录B等）。不生成第三份正式主报告、不改排版、不覆盖用户修改。
- 主报告当前文件实际名称01-omarchy-agent-research.md/docx、02-omarchy-system-research.md/docx。旧对话名01-omarchy-system-agent-research-reviewed已不是当前入口，不因旧名缺失而重建。

## 10批后待做

可在下一轮进行最终保存状态/源文件指纹/链接全量校验，整理完成与环境阻塞项目。已测方向勿再重复微型矩阵。真实kernel A/B、Xe、启动恢复/管理器重启必须保留外部环境条件。短周期计时最终组件未确定，已排除多条低风险假设。自动化仍按用户截止07:00有效；若提前收尾需要明确报告已完成可行工作及未完成原因，不能写成所有设计性能实验完成。

## 已完成夜间批次 11（05:00—05:15）

- 只读sudo核验普通用户此前无法读的调度参数：base_slice_ns2100000=2.1ms，WAKEUP_PREEMPTION/HRTICK启用、tsc；没有百毫秒基准时间片。原记录overnight-sched-settings-readonly-02。第一次复杂PowerShell引号解析失败未执行，改固定白名单Python读取。
- NT06补恢复闭环：8220从page_alloc.c提取完整水位恢复if块，前后对照；7输入×2版本14输出。单节点恢复、失败1且功能开时旧保留1/新清零；达到旧门槛16也有相同差异；开关关闭/未恢复/无标记/零失败保持边界；多节点hopeless旧行为保留。
- 原版01把hopeless作为独立布尔输入，与failure1不一致。审阅vmscan和internal.h后保留01与driver副本，02改提取原kswapd_test_hopeless（>=16）与clear函数，使用真实MAX_RECLAIM_RETRIES16、原子/trace适配。所有case重新通过，正式引用02。没有真实内核回收或静态键变更。
- evidence/overnight-recovery-state-02/results.json，analysis/overnight-batch-11.json。原配置读数副本evidence/overnight-batch-11。新协议overnight-recovery-state-protocol.md。
- 交付batch-11.md及root-cause-ledger.md（已解决夹具、源码复现行为、未解计时分别列），更新汇总与Xe状态。全部代码来源哈希保持一致。两份原主报告继续保留，不改排版。

## 11批后

将当前十一个批次和未完成条件收束为最终执行摘要，最后检查来源/主报告指纹/客体存留文件清单。可把root-cause-ledger作为用户最关心问题的入口。最终周期计时仍未修复，不能宣称全测完；不要为截止时间刷重复矩阵。自动化07:00应暂停（保留记录），若所有可行工作提前结束也可暂停并明确交付剩余限制。

## 交付准备核验（05:31—05:38）

- 本轮没有扩大负载或重复实验。补只读导出事务包装夹具3个指定文件，原guest记录overnight-wrapper-evidence-export-01；归档evidence/wrapper-archive-01，原件保留。锁6+配置读取19+包装3，共28份明确客体文件有宿主副本。
- verify-release-ready.py已运行，validation/release-ready-01.json核验107项既有指纹、199个当时报告链接、77个Python脚本语法、主报告4文件保持审计哈希。生成validation/retained-evidence-manifest-01.json，854项有用文件、约19.4MB，编译缓存/便携工具/虚拟机备份排除在清单范围但原地保留。不覆盖快照，不原样重跑该脚本。
- 新交付execution-overview.md汇总已完成类型、已解决夹具问题、仍未解决的周期唤醒与匹配内核/Xe/恢复环境缺口，README已链接。此文件在保留清单快照之后新增，后续文档校验单列。
- 不声称全部设计性能实验完成。已有11批实际执行和研究结论均收敛，剩余关键项目受运行环境或安全规则限制。用户截止北京时间07:00仍有效；后续只在有明确新证据或缺失项时新增实验，其他时间做最后资料/状态收尾，不无目的重跑。
- 截止时需只读确认测试进程退出、保留新夹具目录和VM运行状态（不关机），将自动化a36c9c7e-94dc-4faa-9217-20c8e8a7fafb设PAUSED并核验。最终通知简明提供研究汇总、执行总览和未完成条件；不要删除自动化或任何资料。

## 收尾条件整理（06:00—06:08）

- 本轮没有重跑已完成实验或启动新压力负载。依据原SX01/SX05/SX06/SX07设计，新增remaining-runtime-contract.md，将匹配内核、路径命中、计时验收、Xe硬件、启动恢复/管理器重执行等条件整理成可交接清单；不是新增环境授权或修改Windows方案。
- 原负载保持：Btrfs256MiB两类数据、交换128MiB起点、CPU原统一协议；用户态128KiB Zstd帧与持续CPU份额结果不得冒充这些运行实验。
- 最终7点收尾前只需确认必要状态和资料链接，没有新问题就不要制造新轮次。原两份主报告仍保持，新增资料为实验补充与合并准备。自动化到07:00暂停，保留调度定义和结果。

## 截止前完整性核验（06:30—06:33）

- 未启动新实验或压力负载。check-predeadline-integrity.py只读比对原854项保留清单：852项哈希原样，2项是已登记的README/交接文档追加，无文件缺失；当前214个报告本地链接均有效。
- 两份主报告MD/DOCX四文件继续与审计时哈希一致；原始结果没有被新稿覆盖。核验记录validation/predeadline-integrity-0630.json保留明确范围与时间。
- 此次仅新增核验脚本/记录并追加本段。07:00接续按原计划只读检查客体进程和资源，生成截止状态记录，再暂停自动化并验证；不要删除或停止虚拟机，不重复跑已完成实验。

## 截止收尾（07:00后，只读核验与记录）

- 已按用户截止停止新实验。自动化a36c9c7e-94dc-4faa-9217-20c8e8a7fafb经工具更新为PAUSED，并从本地automation.toml读回确认。没有删除自动化；未更改原prompt与计划。
- overnight-deadline-0700-closure于07:02读取：无Python/压力工作进程、无用户/系统测试scope，客体available5555MiB、swap0、rootfree470MiB；内核7.3.6-arch1-2、时钟tsc、timerslack50000ns。查询本身的SSH会话不是遗留测试scope。
- 交付入口新增deadline-summary.md，README和执行总览更新为已截止。主报告MD/DOCX四文件仍保留原件；不以此夜间阶段收尾代表所有设计内核性能实验完成。
- 最终核验文件validation/deadline-closure-0700.json保存截止原记录副本、主报告哈希、保留清单缺失/变更核验、当前报告链接及自动化状态。后续只有用户重新授权才继续本自动化，不再为旧截止启动实验。
