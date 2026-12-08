# 更新可靠性：Omarchy在Arch已有包管理之上增加了什么

**Omarchy的主要增量是把“升级软件包”和“让现有机器采用新的Omarchy配置”组织成一条维护流程，并为配置迁移增加顺序、完成记录和重试规则。** pacman已有包数据库锁、包事务和前后钩子；Omarchy使用这些机制，并补充自己的流程入口和规则。

“pacman”是Arch的软件包管理器，负责安装、更新和移除软件包。“迁移”在这里指把旧安装的配置或运行状态调整到新版Omarchy需要的状态；它不是搬迁虚拟机或磁盘。

## 1 先看两者各自负责什么

| 问题 | Arch/pacman已有能力 | Omarchy增加的具体工作 |
| --- | --- | --- |
| 软件包升级 | 比较包版本、处理依赖、下载与安装；运行包安装脚本及事务钩子 | 统一入口安排快照、密钥环、包升级、Omarchy配置迁移及后续检查 |
| 避免并发冲突 | pacman锁住软件包数据库，保护包事务 | 用flock再包住同一用户的整段Omarchy维护流程 |
| 配置随版本变化 | 软件包可携带配置、安装脚本和钩子 | Omarchy自有迁移目录、用户完成标记、待执行查询和失败续跑 |
| 更新必须从哪个入口开始 | pacman提供升级前钩子接口 | Omarchy守卫识别直接系统升级，默认要求走omarchy update |
| 包事务进程归谁管理 | systemd提供系统级与用户级进程管理 | Omarchy包装器选择系统级scope承载包事务 |

“事务”是包管理器按准备、提交等阶段执行的一次包操作。“钩子”是在特定操作前后运行的脚本入口。Arch已经提供这些能力，不能把“有锁”“有钩子”本身算作Omarchy的新技术。这里的pacman基线固定为官方v7.0.0，用于核对已有机制；没有把它称为当前最新版本。来源：[pacman系统升级手册源码](../../experiments/system/materials/update-attribution-2026-12-07/sources/pacman-v7.0.0.8.asciidoc#L446)、[包事务源码](../../experiments/system/materials/update-attribution-2026-12-07/sources/pacman-trans-download-01.txt#L45)。

## 2 增量一：把包升级与Omarchy配置迁移按依赖关系串起来

普通Arch通过pacman升级包，包自身可以带脚本和钩子。Omarchy在外层安排自己的维护步骤，确保依赖新版软件包的迁移在包升级成功后运行。

```text
Omarchy统一更新入口
        │
        ├─ 获得同一用户的更新流程锁
        ├─ 检查空间、尝试创建快照
        ├─ 更新开发源码/密钥环
        ↓
调用pacman升级系统包
        │
        ├─ 失败 → 停止当前更新，不进入后续迁移
        │
        └─ 成功 → 运行尚未完成的Omarchy迁移
                         ↓
                 后续维护、平台完成检查
```

上图省略部分辅助步骤。实际源码中，快照创建失败会提示后继续；迁移返回75表示暂时缺少依赖，保留本项和后续项，并允许更新主流程继续。这些分支让不同失败有不同处理。来源：[更新主流程](../../source-code/omarchy/58a8c6aec092/bin/omarchy-update#L94)、[迁移延期分支](../../source-code/omarchy/58a8c6aec092/bin/omarchy-migrate#L97)。

**一个真实迁移例子。** 新版Omarchy增加会话内存保护配置后，脚本先检查相关配置文件是否由包安装到位；缺少文件就返回75。文件到位后，再读取systemd正在使用的MemoryLow值，必要时让管理器重新读取配置，并检查内存压力服务是否需要按新参数重启。MemoryLow是Linux资源组的回收保护额度；这个迁移把包内文件变化连接到已运行系统的状态。

```text
新版包安装了配置文件
       ↓
Omarchy迁移检查：所需文件都在吗？
       ├─ 缺少 → 本次延期，保留记录
       └─ 已有 → 检查运行中的值
                       ├─ 已是新值 → 不重复刷新
                       └─ 仍是旧值 → 按需重新读取配置
```

这里的具体检查与衔接由Omarchy脚本编写；读取和重载服务配置的能力由systemd提供。这一源码例子没有在本轮对真实系统执行。来源：[内存保护迁移](../../source-code/omarchy/58a8c6aec092/migrations/1795790700.sh#L6)。

## 3 增量二：为整段维护流程增加一层锁

“互斥”就是同一时刻只允许一个执行者进入受保护流程。pacman通过自己的数据库锁保护包操作；Omarchy的flock锁覆盖包操作前后的维护步骤。flock是现成的Linux文件锁工具，Omarchy新增的是保护范围、入口检查和诊断处理。

```text
同一用户的Omarchy流程锁：┌─────────────────────────────────────┐
                        │ 快照 → 包升级 → 配置迁移 → 后续检查  │
                        │        ┌──────┐                     │
pacman数据库锁：         │        │包事务│                     │
                        │        └──────┘                     │
                        └─────────────────────────────────────┘
```

Omarchy锁文件放在用户运行目录，默认随用户身份隔离；pacman数据库锁继续保护系统软件包数据库。Omarchy的锁状态由打开的文件描述符维持。文件描述符是进程持有一个已打开文件的编号，子进程可继承它；锁文件里记录的进程编号仅用于提示当前是谁持锁。

源码中，竞争者先尝试获得锁，失败就退出；只有获得锁后才写入持有者编号。因此另一个更新入口不会先清空正在运行者的诊断信息。来源：[Omarchy流程锁](../../source-code/omarchy/58a8c6aec092/bin/omarchy-update-lock#L9)、[锁获取与诊断](../../source-code/omarchy/58a8c6aec092/bin/omarchy-update-lock#L55)、[pacman数据库锁实现](../../experiments/system/materials/update-attribution-2026-12-07/sources/pacman-handle-v7.0.0.c#L118)。

**已有实验测到了什么。** 在隔离目录运行Omarchy锁逻辑，使用真实flock，只保护一个无副作用的测试进程。第二个执行者被拒绝，目标命令没有执行，第一执行者编号保持不变；第一进程正常退出后，锁文件仍在，新进程成功获得锁。继承描述符时能确认持锁，关闭继承描述符后不能确认持锁。

这验证的是Omarchy如何使用现有锁机制组织更新入口，包括竞争、继承和锁文件残留的处理。来源：[七条实际记录](../../experiments/system/materials/system-followup-2026-12-06/evidence/overnight-batch-06/guest-files/results.json)。

## 4 增量三：配置迁移按顺序执行，并记住哪些已完成

Omarchy为每个迁移脚本配一个完成标记文件，默认保存在当前用户的状态目录。执行时按迁移文件名顺序遍历：有标记就跳过，没有标记才运行；返回成功后创建标记。下面是原逻辑的简化示意：

```text
没有完成标记？
    ↓ 是
执行迁移脚本
    ├─ 返回0：创建完成标记，执行下一项
    ├─ 返回75：保留本项和后续队列，暂缓迁移
    └─ 其他非0：退出并报告该错误
```

来源：[迁移目录与状态目录](../../source-code/omarchy/58a8c6aec092/bin/omarchy-migrate#L31)、[执行与完成标记](../../source-code/omarchy/58a8c6aec092/bin/omarchy-migrate#L89)。

**已有实验。** 用原迁移器运行合成的A、B、C三个脚本；外部通知使用测试替身。B连续失败两次，第三次依赖满足：

```text
第一次：A成功并记完成 → B失败 → C未执行
第二次：A跳过         → B失败 → C未执行
第三次：A跳过         → B成功并记完成 → C执行
实际轨迹：A、B、B、B、C
```

另外，B返回75时，前两次程序返回值都为0，但B、C仍在待执行列表中；依赖满足后才继续。这说明实验需要同时检查返回值、待执行名单与实际配置。来源：[连续失败与延期原始记录](../../experiments/system/materials/system-followup-2026-12-06/evidence/overnight-migration-edges-01/results.json)。

## 5 实验发现：配置成功与“记完成”是两步

“幂等”指同一个配置动作执行多次，结果仍与执行一次相同。迁移可能在配置已写好、完成标记尚未写好时中断，因此脚本需要正确处理重跑。

```text
B写好配置 → B返回成功 → 写B完成标记失败
                              ↓
                      下次B仍被重新执行
                        ┌─────┴─────┐
                   直接追加一行   先检查是否已有
                   最终两行       最终仍一行
```

**已有实验。** 用测试命令让B的标记写入失败并返回73。第一次A有标记、B配置已存在、C未执行；第二次A跳过，B重跑，再执行C。追加式B留下两行，先检查再补齐的B只留一行。另一个用例中，B返回0却没有生成配置，迁移器仍记为完成。

这组结果解释了完成记录的作用与实现方式：Omarchy迁移器检查脚本返回值和标记存在性，具体配置是否正确由每个迁移脚本负责。对灵玑 OS的借鉴是把“动作完成”“标记写入”“重跑结果”分别纳入验收，尤其让迁移先检查现有状态。来源：[标记交接五组实测](../../experiments/system/materials/system-followup-2026-12-06/evidence/overnight-marker-handoff-02/results.json)。

## 6 入口守卫与包事务归属：利用既有接口补上系统维护规则

**入口守卫。** pacman已经有升级前钩子。Omarchy配置自己的钩子，识别直接系统升级时提示使用统一入口；统一入口设置内部标记后可放行。14组参数实验覆盖合并参数、分开参数、单包安装和内部标记等分支。这验证Omarchy的判断规则，测试没有真正升级软件包。

来源：[Omarchy升级前钩子](../../source-code/omarchy/58a8c6aec092/default/libalpm/hooks/00-omarchy-update-guard.hook#L1)、[守卫脚本](../../source-code/omarchy/58a8c6aec092/bin/omarchy-update-pacman-guard#L8)、[14组输入输出](../../experiments/system/materials/system-followup-2026-12-06/evidence/overnight-pacman-guard-01/results.json)、[pacman原生钩子调用](../../experiments/system/materials/update-attribution-2026-12-07/sources/pacman-trans-download-01.txt#L201)。

**事务归属。** scope是systemd跟踪一组运行进程的管理单元。Omarchy用系统级scope启动包事务，使其由系统管理器管理。三组包装器参数记录确认这一选择；六次无副作用探针确认用户级scope在用户组树内，而系统级scope在system.slice内。

```text
用户管理器下的任务                 Omarchy包装器选择的位置
user.slice                        system.slice
  user@...service                   run-....scope
    app.slice                         pacman包事务
```

实验核验了参数与实际进程归属，没有执行管理器重启或真实包升级。来源：[包装器](../../source-code/omarchy/58a8c6aec092/bin/omarchy-update-pacman#L14)、[包装参数与六次组路径核验](../../experiments/system/stage-records/batch-08.md)。

## 7 哪些结论放进Omarchy特点，哪些放实验说明

1. **Omarchy系统维护增量：** 包升级、配置迁移和后续步骤的顺序组织；按用户记录迁移完成状态；统一流程锁与入口守卫；为包事务选择系统级管理归属。
2. **已有机制：** pacman依赖解析、数据库锁、事务钩子；Linux的flock；systemd的scope；Snapper快照能力。Omarchy的价值体现在这些机制的具体接入与规则。
3. **本实验的验证：** 原脚本的失败、延期、重跑、标记写入故障、入口分类，以及真实锁与进程组归属。没有用这些结果给出更新成功率、故障恢复时间或性能提升数字。

源码还有平台完成检查：omarchy-update-boot调用已登记的平台update-verify操作；没有登记操作时可直接结束，平台包缺失时提示。源码中的这个步骤应写成“平台检查派发与结果处理”，不能写成所有机器每次都实际验证了启动恢复。来源：[平台检查派发](../../source-code/omarchy/58a8c6aec092/bin/omarchy-update-boot#L19)。

本补充只读取源码和既有实验，没有再次运行升级、迁移、快照清理、系统服务重启或虚拟机负载。全部新材料保存在[来源与校验目录](../../evidence/directory-indexes/validation-faba161f.md)。
