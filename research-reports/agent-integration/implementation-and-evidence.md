# Omarchy 与 Agent 调研报告

聚焦系统与 Agent 结合的具体优化，展开崩溃处理、接入开发量、多 Agent 衔接与本地模型闭环

配套资料：[Agent 闭环证据索引](../../agent-integration-studies/client-workflow-validation/acceptance-results.md)与[客户端命令与工具实验索引](../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/catalog-notes.md)。

## 总结：Omarchy 的项目特点与优化点

Omarchy 是基于 Arch Linux 构建的个人电脑系统；Arch Linux 是持续更新软件包的 Linux 发行版，其 Linux 内核负责进程、内存和设备管理。本文的 Agent 指能够调用模型、读取资料并使用工具完成任务的智能助手。Pi 是可扩展的终端 Agent；OpenCode 是可连接多种模型服务的编程 Agent；Qwen Code 是阿里巴巴的终端编程 Agent；Cline 是可读写文件和执行命令的编程 Agent；Aider 是在终端中与模型协作修改代码的客户端。

**Omarchy 的 Agent 层系统优化集中在五条主线：让系统知识随版本更新，把崩溃事件整理为诊断任务，为不同客户端转换任务与模型连接，保存登录续接状态并重建启动参数，以及处理发行版更新中的具体依赖。** 下文逐项说明改了哪一步、如何使用和已有验证结果；第3节比较不同 Agent 的接入步骤与开发量，第6节汇总真实模型和工具闭环。

- **系统操作 skills 与安装版本对应。** skill 是供 Agent 按任务读取的操作说明包，可包含步骤、规则和辅助文件。相关升级迁移为已有用户补齐新增、改名的 skill 入口；开发者切换源码时更新项目链接，同时保留用户同名内容。见第1节。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)、[SRC22](../../source-snapshots/agent-source-index.md#src22)]

- **崩溃事件筛选与诊断任务交接。** 按程序去重、在内存不足（OOM）事件后抑制短时间内的普通崩溃通知；点击后把事实与诊断说明交给 Agent。见第2节。 [[SRC18](../../source-snapshots/agent-source-index.md#src18)、[SRC26](../../source-snapshots/agent-source-index.md#src26)]

- **三类 Agent 接入路径与开发量。** 固定入口覆盖 Codex、DSH 和 Pi 本地模型路径；正式 overlay 生成器覆盖 Pi、OpenCode、Qwen Code；Cline、Aider 使用独立研究适配。最终闭环已经验证真实模型、文件工具和客户端原生会话恢复，产品状态与研究代码分别记录。见第3节和第6节。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC02](../../source-snapshots/agent-source-index.md#src02)]

- **多 Agent 工作区与登录续接。Herdr 是独立的终端会话与 Agent 控制工具：把多个客户端放在终端窗格中，提供启动、发任务、等待状态和读取输出的命令。** Omarchy 调用这些能力组织工作区，并为登录续接增加前置检查、状态保存、参数重建与失败保护。见第4节。 [[SRC08](../../source-snapshots/agent-source-index.md#src08)、[SRC31](../../source-snapshots/agent-source-index.md#src31)、[SRC32](../../source-snapshots/agent-source-index.md#src32)]

- **更新依赖与失败处理。** 包更新成功后再迁移配置；依赖未到位则保留待办，启动链检查按平台执行。见第5节。 [[SRC13](../../source-snapshots/agent-source-index.md#src13)、[SRC14](../../source-snapshots/agent-source-index.md#src14)、[SRC30](../../source-snapshots/agent-source-index.md#src30)]

**优化集中在系统衔接。** Omarchy 把客户端已有的 skills、会话、工具和终端控制能力接入本机工作流程。具体新增工作包括 skills 链接维护、崩溃通知筛选、客户端参数与临时模型配置转换、待续接状态管理，以及软件包与配置迁移的顺序安排。

## 1 系统操作 skills 的分发与版本对应

### 1.1 系统操作skill：入口说明与主题文档

**系统操作 skill 由入口和主题文档组成。** 一个 skill 目录包含入口文件 SKILL.md，也可以附带主题文档。例如 omarchy/SKILL.md 定义适用场景与总体规则，并指引 Agent 读取 system.md 等文件。Omarchy 编写这些内容，再把整个 skill 目录链接到客户端读取的位置。这些文件采用 Markdown，即用纯文本标记标题、列表和链接的文档格式；8份文件的用途见附录E。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)]

Hyprland 是 Linux 窗口合成器，负责把应用窗口显示到屏幕并安排布局。下图的 hyprland.md 是相关操作说明。 [[SRC15](../../source-snapshots/agent-source-index.md#src15)]

```text
default/agents/skills/  
  omarchy/                  <- 一个 skill 目录  
    SKILL.md                <- 入口、适用场景与操作规则  
    system.md               <- 系统配置与维护的主题说明  
    hyprland.md、apps.md 等  <- 其他主题说明
```

图1　skill 是完整的知识目录；“主题指南”是其中的说明文档。

除面向用户定制的 omarchy skill，系统还提供源码贡献、崩溃诊断，以及应用、游戏、插件和主题创建等独立 skills。具体内容说明可以改哪些配置、使用什么命令、如何核验；客户端负责发现和读取。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)、[SRC18](../../source-snapshots/agent-source-index.md#src18)]

### 1.2 具体优化：让系统知识跟随初始化、升级和源码切换

**改进对象。 **迁移注释明确记录了两个旧问题：新 skill 没有补到已有用户的客户端目录；开发源码切换后，Agent 仍读取安装版说明。Omarchy 围绕这两处增加链接维护，并把同一套逻辑用于用户初始化。 [[SRC22](../../source-snapshots/agent-source-index.md#src22)：migrations/1794988405.sh，第3–6行；bin/omarchy-provision-user，第84–86行]

**分发基础：多个客户端共用一份目录。** 脚本复用文件系统的符号链接，即让一个路径指向另一处已有内容，把各客户端的技能入口指向同一份 Omarchy 源码。它处理通用目录，以及 Claude Code、Codex、Pi、Antigravity、Hermes 的技能目录，还会遍历已有 Hermes 配置目录。Claude Code 是 Anthropic 的编程 Agent；Pi 是可扩展的终端编程 Agent；Antigravity 是 Google 的编程客户端，在本版中使用 ~/.gemini/config/skills；Hermes 是 Nous Research 的 Agent，支持技能与个人配置。脚本逐个枚举当前源码的 skill 目录，因此新增 skill 可以复用同一套分发逻辑。链接的是整个文件夹，入口说明和主题文档一起提供给客户端。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)：bin/omarchy-agent-skills-link，第16–25、38–49行；[SRC38](../../source-snapshots/agent-source-index.md#src38)]

```text
目录关系（源码示意）
当前源码/default/agents/skills/omarchy/
  |  包含 SKILL.md、system.md、hyprland.md 等
  |
  +-- ~/.agents/skills/omarchy       -> 同一目录
  +-- ~/.claude/skills/omarchy       -> 同一目录
  +-- ~/.codex/skills/omarchy        -> 同一目录
  +-- Pi、Antigravity、Hermes 的入口 -> 同一目录
```

**初始化：根据当前源码位置建立入口。 **创建用户环境时，初始化脚本调用当前源码中的链接脚本。来源选择先取显式传入的目录，否则取 OMARCHY_PATH（当前 Omarchy 源码路径）；因此，安装版和开发版都能使用同一套初始化流程。源码特意将此步骤放在初始化脚本中，避免在 /etc/skel（新用户默认文件模板目录）中写死安装版链接。 [[SRC22](../../source-snapshots/agent-source-index.md#src22)：bin/omarchy-provision-user，第84–86行；[SRC05](../../source-snapshots/agent-source-index.md#src05)：bin/omarchy-agent-skills-link，第16–17行]

```sh
# 来源选择的关键源码
root=${1:-$OMARCHY_PATH}  
skills="$root/default/agents/skills"
```

**升级优化：给已有用户补齐新入口。** 旧做法只在首次登录时建立链接，后来随系统新增的 web-game skill 没有进入已有用户的客户端目录。改进后，系统先更新软件包，再由对应迁移调用统一链接脚本，把当前源码中的 skills 补到各客户端目录。 [[SRC22](../../source-snapshots/agent-source-index.md#src22)：migrations/1794988405.sh，第3–6行；bin/omarchy-update，第110–119行]

**改名也随升级处理。 **源码中的实际案例是 web-game 改名为 omarchy-make-game，omarchy-app 改名为 omarchy-make-app，同时新增主题制作、插件制作和源码贡献 skills。对应迁移重建入口：当前源码中已不存在的旧名称退出客户端目录，新名称和新增目录获得入口。后续崩溃诊断 skill 改名也使用同一逻辑。 [[SRC36](../../source-snapshots/agent-source-index.md#src36)：migrations/1795093910.sh，第1–6行；migrations/1795181196.sh，第1–5行；[SRC05](../../source-snapshots/agent-source-index.md#src05)：bin/omarchy-agent-skills-link，第30–49行]

```text
已有用户升级（按源码案例简化）  
升级前：客户端目录仍使用 web-game 旧名称  
   |  
   v  
新软件包：omarchy-make-game + 新增制作类 skills  
   | 对应迁移调用链接脚本  
   v  
升级后：入口换为新名称，并补齐新增 skill  
   | 客户端按自身加载方式读取  
   v  
Agent 获得当前版本的系统操作说明
```

**对应迁移完成后记录状态。 **迁移执行器只运行没有完成标记的迁移，成功后写入标记。这使已有用户在收到上述迁移时补齐入口，后续更新按完成记录跳过已执行的迁移。 [[SRC36](../../source-snapshots/agent-source-index.md#src36)：bin/omarchy-migrate，第92–109行]

**开发切换优化：让操作说明跟随正在测试的源码。** 旧问题是系统已切换到开发源码，Agent 却仍读取安装版的说明。目标源码提供链接脚本时，切换流程就调用该脚本，并把目标目录显式传入；选择目标源码自带的脚本，也让链接规则与该源码版本保持一致。 [[SRC22](../../source-snapshots/agent-source-index.md#src22)：migrations/1794988405.sh，第3–6行；bin/omarchy-dev-link，第117–123行]

**切回安装版时也调整知识来源。 **开发切回流程把目标设为 /usr/share/omarchy，再用与切回命令同目录的链接脚本更新 skills。这样，从安装版到开发版，再回到安装版，客户端入口都能跟随目标源码；脚本选择还避免了继续依赖旧会话中的源码路径。 [[SRC36](../../source-snapshots/agent-source-index.md#src36)：bin/omarchy-dev-unlink，第51、60–63行]

```text
开发切换前后（以 Codex 的 omarchy 入口为例）
~/.codex/skills/omarchy
  |
  +-- 使用安装版 -> /usr/share/omarchy/.../omarchy
  +-- 切到开发版 -> <目标源码>/.../omarchy
  +-- 切回安装版 -> /usr/share/omarchy/.../omarchy
其中 ... 为 default/agents/skills
```

**保留用户定制：同名内容由用户优先。 **脚本根据链接目标判断哪些入口由 Omarchy 维护：目标形如 */default/agents/skills/* 的符号链接参与切换和旧入口处理；用户自己的实体目录或其他来源链接则跳过。例如，用户自行建立 ~/.codex/skills/omarchy/ 目录时，它会被保留；该位置若是指向安装版 skill 的项目链接，开发切换时就改指开发版。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)：bin/omarchy-agent-skills-link，第30–43行]

**优化价值。 **普通用户通过对应升级迁移获得新增和改名的系统知识入口；开发者在切换源码时同步切换操作说明；两类流程都使用统一的目录维护规则，并保留用户自建的同名内容。这些改进把知识目录的维护接入了系统生命周期。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)：bin/omarchy-agent-skills-link，第16–49行；[SRC22](../../source-snapshots/agent-source-index.md#src22)：migrations/1794988405.sh，第3–6行；bin/omarchy-provision-user，第84–86行；bin/omarchy-dev-link，第117–123行；[SRC36](../../source-snapshots/agent-source-index.md#src36)：bin/omarchy-dev-unlink，第51、60–63行]

### 1.3 相近能力对照：加载与分发的区别

**Agno 是开发 Agent、团队和工作流的平台，AgentOS 是其中负责运行和发布服务的组件。** 官方将 AgentOS 描述为“FastAPI for agents”：FastAPI 是构建 Python 网络接口的框架，AgentOS 在它之上提供 Agent 调用、会话和记忆管理等接口。它运行在现有操作系统之上；本报告将它作为应用服务层的对照项目，Omarchy 则是 Linux 发行版。项目链接：[Agno 源码仓库](https://github.com/agno-agi/agno)、[AgentOS 官方介绍](https://docs.agno.com/agent-os/introduction)、[本次固定版本的 AgentOS 实现](../../source-snapshots/agno/9195f9e2a293/libs/agno/agno/os/app.py)。 [[SRC20](../../source-snapshots/agent-source-index.md#src20)、[SRC23](../../source-snapshots/agent-source-index.md#src23)]

 Pi 是终端编程 Agent 客户端，可连接模型、读写文件和执行命令，并通过 skills 与扩展添加能力。 [[SRC21](../../source-snapshots/agent-source-index.md#src21)、[SRC24](../../source-snapshots/agent-source-index.md#src24)]

Agno 与 Pi 已有 skills 加载或更新能力。Omarchy 的改动在发行版维护流程：初始化时按当前源码位置建入口，相关升级迁移补齐新增或改名的 skills，开发源码切换时同步调整说明的来源，并保留用户自己的同名内容。第1.2节按这几个环节展开。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)、[SRC22](../../source-snapshots/agent-source-index.md#src22)、[SRC23](../../source-snapshots/agent-source-index.md#src23)、[SRC24](../../source-snapshots/agent-source-index.md#src24)]

| **对照项目** | **已确认的相近能力** |
| --- | --- |
| Agno AgentOS | LocalSkills 读取 SKILL.md；Skills.reload() 重新扫描目录，纳入新增 skill。 [[SRC23](../../source-snapshots/agent-source-index.md#src23)] |
| Pi 客户端 | 资源包可包含 skills；支持更新包、固定版本和重新加载。 [[SRC24](../../source-snapshots/agent-source-index.md#src24)] |

### 1.4 Omarchy 分发机制与下游读取样例

**源码与链接核对。** 链接脚本从指定源码树取 skill 目录，并保留用户自己的同名内容；结构检查核对了源码树选择规则。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)、[SRC22](../../source-snapshots/agent-source-index.md#src22)；[技能来源与客户端链接目录（N096）](../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#N096)]

**完整生命周期实验。** 隔离环境依次执行初始安装、升级到新增 `beta` skill 的版本、切换开发源码和切回安装版。通用目录、Claude Code、Codex、Pi、Antigravity 以及两类 Hermes 目录共7个入口都指向当前来源；新增 `beta` 不需要修改分发脚本。Codex 下用户自建的同名实体目录和 Claude Code 下外部 skill 链接在四个阶段均保留。 [skill-lifecycle-02](../../agent-integration-studies/client-workflow-validation/results/skill-lifecycle-02.json)

**分发内容可被客户端使用。** 对同一份配置任务，DSH 未读取指南时无法回答六项系统配置问题；读取 Omarchy skill 和主题文档后，六项回答与文档一致。这个样例验证分发内容可用，Omarchy 的系统增量仍是初始化、升级迁移和源码切换时的入口维护。 [[系统指南读取样例（G015–G016）](../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#G015)]

## 2 崩溃事件筛选与诊断任务交接

### 2.1 一次应用崩溃，系统替用户准备了什么

**Omarchy 把“发现崩溃—整理事实—选择调查方法”连接成一个入口。** systemd 是 Linux 的系统和服务管理组件，负责启动和管理服务；其中的 systemd-coredump 收集崩溃信息。观察脚本筛选事件并发通知；用户点击后，任务包含进程、信号、时间和诊断 skill 路径。分析原因仍由客户端和模型完成。 [[SRC18](../../source-snapshots/agent-source-index.md#src18)、[SRC26](../../source-snapshots/agent-source-index.md#src26)、[SRC16](../../source-snapshots/agent-source-index.md#src16)]

```text
合成示例：文件管理器 file-viewer 崩溃
进程编号 PID=4242；信号 SIGSEGV 表示非法内存访问
    |
    v
systemd 日志 -> omarchy-crash-watch 筛选 -> 显示“诊断”通知
    | 用户点击
    v
omarchy-agent-crash 4242 file-viewer /usr/bin/file-viewer SIGSEGV
    | 生成“崩溃事实 + 诊断 skill 路径”
    v
omarchy-agent --pick --prompt "$prompt"
    +--> Codex：作为任务参数传入
    +--> DSH：打开 Web（网页）界面，任务放剪贴板，用户粘贴
```

图2　示意流程：Omarchy 组织事件和任务；两种客户端接收任务的路径不同。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC18](../../source-snapshots/agent-source-index.md#src18)]

**崩溃信息如何交给 Agent。** 入口先检查 PID，将未提供的程序名、路径和信号标为 unknown，再查询崩溃时间并生成诊断任务，交给统一启动器。通知点击时，PID、程序名、路径和信号分别作为独立参数传入，避免把程序名当成命令执行。 [[SRC18](../../source-snapshots/agent-source-index.md#src18)：omarchy-agent-crash，第14–31、33–49、52行；[SRC26](../../source-snapshots/agent-source-index.md#src26)]

```text
# omarchy-agent-crash：关键语句，省略任务正文
skill="$OMARCHY_PATH/default/agents/skills/omarchy-diagnose-crash/SKILL.md"
exec omarchy-agent --pick --prompt "$prompt"
```

**未选默认 Agent 时。** 观察脚本不发送普通崩溃的诊断通知；若用户手动运行诊断入口，统一启动器会打开客户端选择面板并保留任务到剪贴板。OOM 通知不要求先选择 Agent。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC26](../../source-snapshots/agent-source-index.md#src26)]

### 2.2 同程序连续崩溃：只在通知成功后开始去重

**去重对象是程序名，不是 PID。** 默认窗口为60秒，可用环境变量调整。脚本优先取可执行文件的文件名，避免进程短名称被截断；同程序即使换了 PID，也共用去重窗口。 [[SRC26](../../source-snapshots/agent-source-index.md#src26)]

```text
示意：通知都成功，且未处于 OOM 抑制窗口
10:00:00  file-viewer，PID 4242 -> 发送通知，开始计时
10:00:10  file-viewer，PID 4250 -> 同程序，跳过重复通知
10:00:12  text-editor，PID 4300 -> 不同程序，单独通知
10:01:01  file-viewer，PID 4400 -> 已过窗口，可再次通知
```

```text
# 去重与通知发送；两句中间省略注释
(((now - ${last_notified[$name]:-0}) < dedupe_seconds)) && continue
announce_crash "$name" "$pid" "$exe" "$signal" && last_notified[$name]=$now
```

**失败保护。** 只有发送通知成功，才更新 last_notified。若通知服务暂不可用，第一条发送失败不会让后续同程序崩溃被误当作“已经提醒”。这项改进减少重复打扰，也避免漏掉唯一有效的提醒机会。 [[SRC26](../../source-snapshots/agent-source-index.md#src26)：omarchy-crash-watch，第213–218行]

### 2.3 OOM 后抑制通知：跳过短时间内的密集提示

**这里处理内核或 systemd-oomd 因内存不足、持续内存压力触发的终止事件。** systemd-oomd 是监测内存压力并主动结束进程组的服务。脚本先记录 OOM 事件时间，再按去重规则尝试发出通知；默认15秒内的普通崩溃通知直接跳过。筛选条件是事件时间，所以窗口内其他程序的崩溃也受抑制。 [[SRC26](../../source-snapshots/agent-source-index.md#src26)：omarchy-crash-watch，第156–184行]

```text
合成时间线，事件均属于当前用户
t=1000  浏览器被 OOM 终止 -> 记录时间，再尝试发 OOM 通知
t=1005  无关编辑器崩溃  -> 也在窗口内，普通崩溃通知被抑制
t=1010  浏览器子进程崩溃 -> 在窗口内，抑制通知
t=1016  普通应用崩溃    -> 已过窗口，继续走正常通知流程
```

```text
# OOM 时间窗检查与崩溃过滤
recent_oom() {
  local t=$1
  (( last_oom_at && t >= last_oom_at - 1 &&
     t - last_oom_at <= oom_grace_seconds ))
}
recent_oom "$crash_at" && continue
```

**日志仍可查询。** 通知被抑制期间，诊断仍可使用 systemd 保存的崩溃记录。代码中的“减1秒”为整秒时间比较留出容差。 [[SRC26](../../source-snapshots/agent-source-index.md#src26)：omarchy-crash-watch，第80–83、183–184行]

### 2.4 诊断 skill：先读事实，再给推断和建议

**skill 规定调查顺序。** 先用 coredumpctl（systemd 的崩溃记录查询工具）运行 info <pid>，查看启动命令与重复崩溃情况；再排查 OOM，对照同一时间的日志、文件变化和包更新，结合线程栈（崩溃时的函数调用链）判断原因。 [[SRC18](../../source-snapshots/agent-source-index.md#src18)]

```text
输入：PID 4242 + 崩溃时间 + skill 路径
    |
    v
读 coredumpctl 信息 -> 查 OOM 与同时间日志 -> 对照线程/模块
    |
    v
报告分开写：已证实的事实 / 可能原因 / 建议如何进一步核验
    |
    v
默认停在诊断报告；不自行修复或重配系统
```

- **示意报告——事实。** “崩溃线程停在缩略图模块，启动命令打开的是图片目录。”

- **示意报告——原因分析。** “图片解码是下一步重点检查的环节。”

- **示意报告——建议。** “在另建的测试目录中分别打开不同类型的图片，记录触发异常的类型。”

上述示例对应 skill 的报告结构：列出日志与栈中的事实，再说明原因分析和后续核验方法。默认输出诊断报告；修改系统或静音通知由用户另行提出。 [[SRC18](../../source-snapshots/agent-source-index.md#src18)：omarchy-diagnose-crash/SKILL.md，第78–91行]

### 2.5 检查环节

**事件检查。** 给原观察脚本输入合成事件、由记录器代替通知服务：同名不同 PID 去重，不同程序分别通知；发送失败不开始去重；OOM 窗口内抑制、窗口外恢复；无关程序同样受窗口影响。 [[崩溃通知规则：去重、重试与 OOM 抑制（CW001–CW008，8项）](../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#CW001)]

**任务交接检查。** 向诊断入口传入合成崩溃信息，终端记录器收到 Codex 原版入口及 Cline、Aider 适配副本转交的任务，其中保留了 PID 和 skill 路径；DSH 的剪贴板记录器收到完整任务。具体输入、方法和结果见逐项记录。 [[客户端启动与诊断交接（ON023–ON028）](../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#ON023)]

## 3 已登记与未登记 Agent 的接入流程和开发量

### 3.1 先区分产品入口、正式连接组件和研究代码

“已登记”表示固定 Omarchy 源码已有名称或启动分支；“正式 overlay”表示 Omarchy 模型引擎已经能够生成客户端连接配置；“研究适配”表示本研究在独立副本中增加的代码。三类不能混写。

| 类别 | 客户端 | 固定源码或正式组件 | 最终闭环 |
| --- | --- | --- | --- |
| 固定入口 | Codex | `omarchy-agent` 有任务、指定会话和最近会话分支 | 真实 Codex 0.174.0 完成新会话、`--session` 和 `--continue` |
| 固定入口 | DSH | `omarchy-agent` 写剪贴板并启动 `dsh web`；没有统一恢复分支 | 真实 Chromium 完成工作区选择、粘贴、提交、本地模型请求和会话落盘 |
| 固定入口＋正式连接 | Pi | 本地模型模式由固定启动器消费 Pi overlay | 真实模型、`read` 工具、最终标记和两进程会话恢复均成功 |
| 正式连接 | OpenCode | 模型引擎有正式 OpenCode overlay 生成器 | 直接运行 OpenCode，普通回答与 `read` 工具成功 |
| 正式连接 | Qwen Code | 模型引擎有正式 Qwen overlay 生成器 | Qwen Code 0.29.5 的 `read_file` 与最终答案成功 |
| 研究适配 | Cline | 固定源码未登记；研究副本增加15行 | 真实模型、MCP 读写工具、文件核验和原生会话恢复成功 |
| 研究适配 | Aider | 固定源码未登记；研究副本增加19行 | 真实模型、精确文件修改、历史文件和第二进程恢复成功 |

### 3.2 Codex：固定入口完成新会话和两种恢复

Omarchy 已有 Codex 安装映射、名称分支和恢复参数转换。任务作为独立参数传入；`--session <ID>` 转为 `resume <ID>`，`--continue` 转为 `resume --last`。会话编号和历史文件由 Codex 管理。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC02](../../source-snapshots/agent-source-index.md#src02)]

```text
新任务：omarchy-agent --agent codex --prompt P
                  → codex --approve-for-me -- P

指定恢复：omarchy-agent --agent codex --session ID --prompt P2
                  → codex --approve-for-me resume ID -- P2

最近恢复：omarchy-agent --agent codex --continue --prompt P3
                  → codex --approve-for-me resume --last -- P3
```

闭环使用真实 Codex 0.174.0 和本地模型。新任务创建会话；第二个进程通过指定编号返回首轮标记；随后 `--continue` 进入最近会话并再次恢复新标记。四次调用返回码均为0，同一会话记录保存在隔离 `CODEX_HOME`。为了自动验收，实验层只把交互式命令转换为 `codex exec` 形式，并把超出4K测试模型容量的内置上下文压缩；Omarchy 固定源码分支和原始参数单独记录且哈希未改变。

### 3.3 DSH：固定入口交给网页，网页完成工作区和提交

Omarchy 的 DSH 分支保留当前工作目录，设置 `DSH_PERMISSION_MODE=danger-full-access`，把任务写入系统剪贴板，再启动 `dsh web`。DSH Web 首次使用带 token 的地址建立浏览器会话；随后由页面选择工作区并提交消息。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC02](../../source-snapshots/agent-source-index.md#src02)]

```text
omarchy-agent --agent dsh --prompt P
    ├─ P 写入剪贴板
    └─ 在当前目录启动 dsh web
              ↓
       Chromium 打开认证页面
              ↓
       选择隔离工作区 → 粘贴P → 点击发送
              ↓
       本地模型请求成功 → 会话文件生成
```

最终闭环中，剪贴板与输入框任务逐字一致，工作目录和隔离 HOME 正确，真实 Chromium 页面完成提交，本地模型请求成功并生成一份 DSH 会话记录。固定 Omarchy 入口仍没有把 `--session` 或 `--continue` 转成 DSH 恢复命令；本轮结果记录的是新任务交接和会话落盘。

### 3.4 Pi、OpenCode、Qwen Code：同一受管模型转换成三种客户端配置

overlay 是只对本次客户端启动生效的配置层。Omarchy 模型引擎按客户端生成临时 overlay，内容包含接口地址、模型名、认证文件和上下文能力。Pi 的本地模型路径由固定 `omarchy-agent` 消费；OpenCode 与 Qwen Code 本轮直接读取正式生成器输出。

```text
受管模型状态
   ├─ Pi overlay ------> 固定 omarchy-agent ------> Pi
   ├─ OpenCode overlay --------------------------> OpenCode
   └─ Qwen overlay ------------------------------> Qwen Code
```

Pi 真实调用 `read` 读取夹具，最终回答包含标记；第二个 Pi 进程复用同一会话文件并返回首轮标记。OpenCode 完成普通回答和 `read` 工具。Qwen Code 0.29.5 只启用 `read_file`，工具结果与最终答案都精确匹配夹具。三款客户端的会话与工具格式来自各自项目，Omarchy 在这里负责临时连接字段转换。

### 3.5 Cline：15行研究适配接通读写工具和原生恢复

MCP 是 Agent 连接外部工具和数据源的协议，本轮用它提供隔离的读取与写入工具。固定 Omarchy 源码没有登记 Cline；研究副本增加15行名称、启动参数和恢复转换，客户端版本为3.0.76。

```text
研究入口任务
   → Cline + 本地模型
   → read MCP 读取夹具
   → write MCP 写入摘要文件
   → 独立程序核对文件内容

首轮 hooks 记录 numeric taskId
   → 第二个 Cline 交互进程用 --id 恢复
   → 模型请求包含首轮历史
   → 返回首轮标记
```

Cline 3.0.76 的 `--id` 会固定进入交互界面，因此恢复实验通过真实 TUI 提交第二轮问题。读写工具各完成一次，摘要文件与预期 JSON 完全一致，固定 Omarchy 源码副本哈希保持不变。

### 3.6 Aider：19行研究适配接通文件修改和历史恢复

固定 Omarchy 源码没有登记 Aider。研究副本增加19行名称、模型参数、任务和恢复映射，并使用隔离的 Aider 0.86.2 运行环境。

```text
研究入口：“给 fixture.txt 末尾增加一个换行”
   → Aider + 本地模型
   → 文件 24字节变为25字节
   → 最终 SHA256 与预期完全一致
   → 生成 .aider.chat.history.md

第二个 Aider 进程读取同一历史
   → 请求包含首轮标记
   → 回答返回首轮标记
```

这项结果同时验收了任务转换、真实模型、文件修改、独立结果核验和客户端原生历史恢复。固定 Omarchy 源码副本没有修改。

### 3.7 接入工作量应该分层统计

| 工作层 | 已登记客户端 | 未登记客户端研究适配 |
| --- | --- | --- |
| Omarchy 名称与启动入口 | 复用现有分支 | Cline 15行；Aider 19行研究代码 |
| 模型连接 | 复用客户端账号或 Omarchy 正式 overlay | 需要准备客户端 provider、认证和模型能力字段 |
| 工具验收 | 使用客户端原生工具 | 逐客户端选择可独立核对的读、写或编辑任务 |
| 会话恢复 | Omarchy 转换已有原生参数，或记录无统一分支 | 先定位客户端真实会话编号和恢复语法，再增加转换 |
| 运行环境 | 使用系统已有包与目录 | 可能需要独立二进制、Python版本或隔离 HOME |

新增一个客户端的主要工作不在名称分支本身，而在模型字段、工具协议、会话编号和运行时差异。最终验收必须记录它经过的是固定产品入口、正式连接组件还是研究副本。

## 4 多 Agent 控制与系统登录衔接

### 4.1 Herdr 上游提供的多 Agent 控制接口

**Herdr 提供启动、发任务、等待和读结果的接口。** 脚本或主 Agent 可用 start 启动客户端，用 prompt 发送任务，用 wait 等待状态变化，再用 read 读取终端输出。Omarchy 的用量面板负责展示状态。 [[SRC12](../../source-snapshots/agent-source-index.md#src12)、[SRC31](../../source-snapshots/agent-source-index.md#src31)]

```text
源码示例的调用关系
脚本/主 Agent
   -> Herdr：在已有终端窗格启动 Codex reviewer
   -> Herdr：发送审阅任务并等待状态变化
   -> Herdr：读取 reviewer 的终端输出
   -> 调用方：整理审阅结果，安排后续修改
```

```text
# 已有空闲窗格 ID 保存在 review_pane；据 Herdr 示例简化
herdr agent start reviewer --kind codex --pane "$review_pane"
herdr agent prompt reviewer "Review the current diff" --wait --timeout 120000
herdr agent read reviewer --source recent-unwrapped --lines 120
```

这段流程来自 Herdr 源码，用于说明 Omarchy 后续复用的控制接口。 [[SRC31](../../source-snapshots/agent-source-index.md#src31)]

### 4.2 Omarchy 简化客户端配置与工作区启动

- **安装后接好客户端。** omarchy-agent-integrate-herdr 预建已登记客户端的配置目录，再调用 herdr integration install；集成失败只警告，不阻止客户端启动。Codex 在名单中，DSH、Cline、Aider 不在该脚本名单中。 [[SRC32](../../source-snapshots/agent-source-index.md#src32)]

- **简化常用工作区启动。** hdl 组织编辑器与一个或两个 Agent；hsl 在多个窗格运行同一命令。Omarchy 编写这些组合流程，底层终端和 Agent 控制仍调用 Herdr。 [[SRC32](../../source-snapshots/agent-source-index.md#src32)]

- **两层登记各有用途。** Herdr 对照源码包含 Cline 的控制支持；Omarchy 固定版本的统一入口则需要增加 Cline 的名称和启动分支，才能把它接入自己的任务流程。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC31](../../source-snapshots/agent-source-index.md#src31)、[SRC32](../../source-snapshots/agent-source-index.md#src32)]

Omarchy 的具体改进是准备客户端配置目录、转换 Herdr 目标名称并调用集成安装器，再把常用编辑器与 Agent 窗格组合成工作区。钩子和客户端配置由 Herdr 写入，多客户端启动、发任务和读取输出继续使用 Herdr 的控制接口。最终隔离钩子检查执行了 Herdr Codex 钩子的原始请求构造段：有效 `SessionStart` 只发送一条 `pane.report_agent_session`，其中同时包含窗格编号和 Codex 会话编号；错误事件和继承会话不一致事件均不发送。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC31](../../source-snapshots/agent-source-index.md#src31)、[SRC32](../../source-snapshots/agent-source-index.md#src32)；[herdr-session-hook-closure-01](../../agent-integration-studies/client-workflow-validation/results/herdr-session-hook-integration-check-01.json)]

### 4.3 更具体的系统增量：保存待办并在下次登录重建入口

**让系统在下次登录时重新调用保存的任务入口。** `omarchy-agent-resume` 保存一项待续接任务，包含客户端、对话、工作目录、任务文字和账号目录；用户服务在图形会话环境就绪后执行一次。 [[SRC08](../../source-snapshots/agent-source-index.md#src08)]

```text
设置续接
  → 先启用用户服务
  → 启用成功后发布新待办
  → 启用失败时保留原待办

下次登录
  → 锁内取出并消费旧待办
  → 释放锁
  → 检查工作目录并重建启动参数
  → 调用 omarchy-agent
```

**保护发生在两个具体位置。** 第一，用户服务启用成功后才发布新待办，启用失败时原待办保持不变。第二，旧待办在锁内取出后才释放锁；此后并发设置的新待办不会被旧启动流程清除。 [[SRC08](../../source-snapshots/agent-source-index.md#src08)]

**待办的消费点在启动之前。** 状态机检查确认，旧待办在工作目录检查和 `omarchy-agent` 启动前已经被消费。目录不存在或客户端启动失败时，固定源码没有把该待办重新写回。因此，状态机的保护范围是“启用阶段保留原待办”和“并发设置的新待办不被旧流程清除”；目录检查或客户端启动失败后不会自动重新入队。

```text
# 按保存状态组装启动参数，节选
local agent_args=(--agent "$agent" --app-id="$app_id")
# 随后按保存状态追加 session、account-home 和 prompt
exec omarchy-agent "${agent_args[@]}"
```

隔离状态机检查还重建了 Codex 参数：客户端、应用编号、会话、账号目录和任务字段均进入统一启动器。Pi 的两进程真实恢复实验验证了客户端收到同一会话文件后能够继续首轮上下文。 [[login-resume-state-machine-closure-01](../../agent-integration-studies/client-workflow-validation/results/login-resume-state-machine-integration-check-01.json)；[pi-session-resume-02](../../agent-integration-studies/client-workflow-validation/results/pi-session-resume-02.json)]

## 5 更新依赖与失败处理

### 5.1 优化的是发行版维护顺序与失败处理

**包更新完成后，再迁移发行版配置。** omarchy-update 先调用 omarchy-update-system-pkgs，成功后才运行 omarchy-migrate。迁移成功写完成标记；返回75表示依赖尚未到位，保留待执行状态并暂停后续迁移。这项优化用于发行版更新维护。 [[SRC13](../../source-snapshots/agent-source-index.md#src13)、[SRC14](../../source-snapshots/agent-source-index.md#src14)]

### 5.2 具体代码示例：Pi 从 mise 安装改为软件包安装

mise 是开发工具与版本管理器，用于安装工具并选择其版本；本例把 Pi 从这种安装方式迁移到系统软件包管理。 [[SRC33](../../source-snapshots/agent-source-index.md#src33)、[SRC30](../../source-snapshots/agent-source-index.md#src30)]

```text
迁移前检查旧安装声明
  if omarchy-mise-default-tools list | grep -qx pi; then
    # 旧配置仍会让 mise 安装 Pi，暂缓本次迁移
    exit 75
  fi
  omarchy-pkg-add pi-coding-agent

对应流程
  旧声明仍在 -> 返回75 -> 不写完成标记，等待配置包更新
  旧声明已去掉 -> 安装 Pi 软件包 -> 迁移成功后写完成标记
```

图3　实际迁移先确认旧声明已移除，避免新旧安装方式相互冲突；图中注释为说明性改写。

**依赖满足后才确认迁移完成。** 迁移先检查旧 Pi 安装声明，确认旧声明已移除后，再安装 pi-coding-agent。只有迁移成功，才写入完成标记。依赖未到位时，当前更新可以继续其他流程，但这项及后续迁移留待下次执行。 [[SRC30](../../source-snapshots/agent-source-index.md#src30)：migrations/1795318856.sh，第5–10行；omarchy-migrate，第95–109行]

### 5.3 启动链检查按平台决定是否执行

**适用范围。** omarchy-update-boot 调用平台的 update-verify 入口。本次源码中，Apple Silicon（采用苹果自研芯片的电脑平台）登记了对应启动包；x86（常见 Intel、AMD 个人电脑使用的处理器架构）等未登记平台直接跳过。平台启动包未安装时提示未验证；已调用的验证入口失败，才让整个更新报告失败并不进入重启提示。 [[SRC30](../../source-snapshots/agent-source-index.md#src30)]

Btrfs 是 Linux 文件系统，支持写时复制和快照，用于保存文件及其某个时刻的状态。Snapper 是快照管理工具，用于创建、比较快照和恢复文件的先前版本。 [[SRC17](../../source-snapshots/agent-source-index.md#src17)、[SRC35](../../source-snapshots/agent-source-index.md#src35)]

**环境记录与源码依据。** 运行记录确认受测环境使用 Btrfs、Snapper 与引导快照同步服务；源码核对确认包更新、配置迁移和完成标记的处理顺序。 [[系统配置与资源检查（O018–O020）](../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#O018)；[SRC13](../../source-snapshots/agent-source-index.md#src13)、[SRC14](../../source-snapshots/agent-source-index.md#src14)]

**具体价值。** Omarchy 将包更新、配置迁移和平台启动检查组织成一条维护流程。Pi 迁移先检查旧安装声明，依赖满足后再安装新包并记录完成，减少新旧安装方式同时生效造成的冲突。 [[SRC30](../../source-snapshots/agent-source-index.md#src30)]

## 6 本地模型与多客户端闭环实验

### 6.1 共同验收合同

共同验收合同同时核对入口或 overlay、真实模型请求、客户端工具、任务结果和会话记录中的适用项。

```text
Omarchy入口或正式overlay
          ↓
真实Agent客户端
          ↓
真实本地模型请求
          ↓
读 / 写 / 编辑工具执行
          ↓
独立核对文件或最终答案
          ↓
第二进程恢复客户端原生会话（适用时）
```

### 6.2 固定产品入口

| 客户端 | 入口与模型 | 任务结果 | 会话结果 |
| --- | --- | --- | --- |
| Codex 0.174.0 | 固定 `omarchy-agent` 转换新任务、指定恢复和最近恢复；真实本地模型 | 四次模型请求均成功，任务与两轮历史标记按预期返回 | 新会话、`--session`、`--continue` 使用同一线程记录 |
| DSH Web | 固定 `omarchy-agent` 启动真实 `dsh web`；Chromium 完成页面操作 | 剪贴板任务逐字提交，本地模型请求成功，页面完成任务 | 隔离目录生成 DSH 会话文件；统一恢复参数没有对应分支 |

Codex 自动验收使用实验层转换器把交互式入口改成 `codex exec`，并压缩超出4K模型窗口的内置上下文；Omarchy 原始参数单独记录。DSH 实验由浏览器自动化执行用户在页面中的工作区选择、粘贴和发送动作；固定入口本身只负责权限、目录、剪贴板和 Web 启动。

### 6.3 正式临时连接层

| 客户端 | 正式 Omarchy 组件 | 真实工具任务 | 会话 |
| --- | --- | --- | --- |
| Pi | 固定启动器消费正式 Pi overlay | `read` 读取夹具，最终回答包含标记 | 两个进程复用同一会话文件并返回首轮标记 |
| OpenCode | 正式 OpenCode overlay 生成器 | 普通回答成功；`read` 工具读取夹具并返回标记 | 本轮记录工具任务会话；未经过统一启动器 |
| Qwen Code 0.29.5 | 正式 Qwen overlay 生成器 | `read_file` 读取夹具，最终答案与标记完全一致 | 本轮生成客户端会话编号；未经过统一启动器 |

### 6.4 未登记客户端研究适配

| 客户端 | 研究代码 | 工具与结果 | 恢复 |
| --- | ---: | --- | --- |
| Cline 3.0.76 | 15行 | MCP 读取和写入；输出文件精确匹配 | 第二个 TUI 进程用 numeric taskId 返回首轮标记 |
| Aider 0.86.2 | 19行 | 文件从24字节精确改为25字节，哈希匹配 | 第二个进程加载 `.aider.chat.history.md` 返回首轮标记 |

Cline 和 Aider 的工具与会话能力来自客户端自身。研究适配负责把 Omarchy 统一任务、模型连接和恢复意图转换为客户端能接收的形式。

### 6.5 本轮说明了什么

1. **固定入口可以稳定转换任务和恢复意图。** Codex 完成两种恢复；DSH 完成 Web 新任务交接。
2. **正式 overlay 已经能把同一受管模型交给三种客户端。** Pi、OpenCode、Qwen Code 都完成真实文件读取工具任务。
3. **未登记客户端的名称分支很短，完整接入工作仍包括运行时、模型字段、工具验收和会话语法。** Cline、Aider 的15行和19行统计研究适配代码；其余准备工作按运行环境和验收步骤另行记录。
4. **会话不由 Omarchy 统一保存。** Omarchy 转换恢复参数或生成本次连接配置，Codex、Pi、Cline、Aider 分别读取自己的会话记录。

逐项成功证据见[Agent 闭环证据索引](../../agent-integration-studies/client-workflow-validation/acceptance-results.md)。

## 附录A 规则、记忆和工具分别由谁管理

Omarchy 准备客户端环境、系统知识与任务；客户端执行模型调用、工具选择和对话管理。下表按具体对象说明各自的工作。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC04](../../source-snapshots/agent-source-index.md#src04)、[SRC05](../../source-snapshots/agent-source-index.md#src05)]

| **信息或接口** | **谁负责** | **Omarchy 的具体工作** |
| --- | --- | --- |
| 长期规则 | 用户编写，客户端读取 | 维护共享 AGENTS.md（供 Agent 读取的长期操作规则文件），并连接不同读取位置。 [[SRC04](../../source-snapshots/agent-source-index.md#src04)] |
| 系统知识 | Omarchy 内容，客户端加载 | 分发系统 skills，与安装/源码版本对应。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)、[SRC22](../../source-snapshots/agent-source-index.md#src22)] |
| 当前任务 | 客户端执行 | 传工作目录、任务文字、诊断事实和 skill 路径。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC18](../../source-snapshots/agent-source-index.md#src18)] |
| 对话与记忆 | 各客户端自己的格式和机制 | 向所选客户端传入会话恢复参数，由该客户端读取自己的对话记录。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)] |
| 登录后继续工作 | Omarchy 脚本与 systemd 服务 | 保存一次待续接状态，再调用客户端恢复。 [[SRC08](../../source-snapshots/agent-source-index.md#src08)] |
| 工具调用 | 客户端工具接口、CLI 或 MCP 服务 | 向客户端交接任务、工作目录和系统说明；工具选择与执行仍由客户端和对应工具服务完成。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC06](../../source-snapshots/agent-source-index.md#src06)] |

**操作说明与执行权限。** skill 规定先诊断、经用户要求再修改的工作方式；客户端权限设置和操作系统控制实际访问范围，启动脚本按各客户端的参数约定配置运行方式。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC05](../../source-snapshots/agent-source-index.md#src05)；[系统指南与会话检查（G组）](../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#G001)]

## 附录B 技术归属对照与建设参考

### B.1 与 Pi、AIOS 和 Agno 对照：各自负责什么

AIOS 是运行在现有操作系统之上的 Agent 运行与资源管理框架，统一处理模型、工具、记忆和存储请求。Agent 通过它的接口提交请求，由框架安排执行。 [[SRC19](../../source-snapshots/agent-source-index.md#src19)]

比较采用本地固定源码，关注各项目实际处理的对象和调用接口；多 Agent 控制的 Herdr 对照见正文第4节。版本与来源见附录D。

| **对照对象与层级** | **主要能力与接入条件** | **与 Omarchy 的对照** |
| --- | --- | --- |
| **Pi 上游**<br>客户端基础 | **工具能力**：技能加载与工具扩展。<br>**会话能力**：会话管理与对话压缩。 | 系统知识分发：为客户端提供 Omarchy 操作 skills，并接入系统维护流程。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)、[SRC21](../../source-snapshots/agent-source-index.md#src21)] |
| **AIOS**<br>请求调度 | **职责**：调度模型、记忆、存储和工具请求。<br>**条件**：Agent 通过 AIOS 接口提交请求。 | **配置与启动**：适配客户端参数，准备本机环境并启动客户端。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC19](../../source-snapshots/agent-source-index.md#src19)] |
| **Agno AgentOS**<br>应用运行与管理 | **职责**：为已注册 Agent 提供运行、会话与记忆管理接口。<br>**条件**：会话持久化需配置数据库；外部 Agent 需通过适配器接入。 | **本机任务交接**：将任务文本、启动参数和配置传给本机客户端。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC20](../../source-snapshots/agent-source-index.md#src20)] |

### B.2 与 Hyprland 对照：布局算法与使用流程分别归属

Hyprland 负责窗口合成和布局，Omarchy 在其上增加默认配置、工作区状态和操作流程。例如 Dwindle 是反复分割已有区域来放置新窗口的平铺布局，其窗口分割与尺寸计算由 Hyprland 实现；Omarchy 选择这一布局，再组织用户如何切换和管理窗口。 [[SRC15](../../source-snapshots/agent-source-index.md#src15)]

| **对照点** | **Hyprland 提供** | **Omarchy 补充** |
| --- | --- | --- |
| 平铺布局 | 分割窗口并重新计算位置和大小 | 默认布局、间距与边框参数 |
| 工作区浮动模式 | 单窗口浮动、标签和事件接口 | 为被模式改变的窗口加标签，退出时只还原这些窗口 |
| 多显示器工作区 | 显示器与工作区能力 | 为每块屏幕分配工作区，并在重连时识别屏幕与原有状态 |
| Agent 与系统任务 | 提供窗口和进程启动所需的桌面基础 | 安装、启动适配、skills、诊断、账号和模型入口 |

工作区浮动模式给出了具体区别：Omarchy 给受该模式影响的窗口加标签，退出模式时只还原这些窗口。标签跟着窗口移动，配置重载后也能继续识别。这里增加的是状态管理，窗口布局算法仍来自 Hyprland。 [[SRC15](../../source-snapshots/agent-source-index.md#src15)]

### B.3 底层资源与存储能力的归属

CPU 配额与写时复制分别来自 Linux 资源控制和 Btrfs。历史配置与 CPU 样本可从下方逐项记录打开；正文第5节另说明 Omarchy 为更新依赖和状态写出的具体规则。 [[SRC16](../../source-snapshots/agent-source-index.md#src16)、[SRC17](../../source-snapshots/agent-source-index.md#src17)；[系统配置与资源检查（O001–O017）](../../agent-integration-studies/command-and-tool-contracts/experiment-catalog/experiment-index.html#O001)]

### B.4 可参考的系统建设做法

可参考的重点是：让系统知识随版本维护；将故障事实、调查方法和客户端入口连起来；为登录续接补齐前置检查与失败保护；按客户端分别验收接入能力。多 Agent 控制复用现成组件时，明确由谁拆任务、谁判断完成、谁验收结果。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)、[SRC08](../../source-snapshots/agent-source-index.md#src08)、[SRC18](../../source-snapshots/agent-source-index.md#src18)、[SRC31](../../source-snapshots/agent-source-index.md#src31)]

## 附录C 各客户端的安装、规则与恢复支持

下表列出编程 Agent 客户端及其启动器 ID；安装包名和大写环境变量是具体配置标识。“源码含统一恢复参数转换”记录固定 Omarchy 启动器是否有对应分支；“Herdr 接入登记”记录安装脚本是否为该客户端调用 Herdr 集成配置。“无分支”表示相应 Omarchy 脚本没有实现。两列分别在 C.1、C.2 节用源码和流程展开。OpenCode 是可连接多种模型服务的终端编程 Agent；OpenClaw 通过本地网关运行，Omarchy 可打开其网页或终端界面。表中的 opencode、openclaw 分别对应这两个产品。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC02](../../source-snapshots/agent-source-index.md#src02)、[SRC04](../../source-snapshots/agent-source-index.md#src04)、[SRC07](../../source-snapshots/agent-source-index.md#src07)、[SRC38](../../source-snapshots/agent-source-index.md#src38)]

| **客户端 ID** | **安装包或方式** | **规则文件位置** | **源码含统一恢复参数转换** | **Herdr 接入登记** |
| --- | --- | --- | --- | --- |
| opencode | opencode | 配置目录/opencode/AGENTS.md | 有分支 | 登记 |
| agy（Antigravity） | antigravity-cli | ~/.gemini/config/AGENTS.md | 有分支 | 登记 |
| copilot（GitHub 的编程助手） | github-copilot-cli | COPILOT_HOME/copilot-instructions.md | 无分支 | 登记 |
| crush（终端编程助手） | crush-bin | ~/.config/AGENTS.md（共用） | 无分支 | 无分支 |
| claude | claude-code | ~/.claude/CLAUDE.md | 有分支 | 登记 |
| grok（xAI 的 Grok Build 编程助手） | grok-cli | ~/.grok/AGENTS.md | 无分支 | 登记 |
| openclaw | 专用安装器 | 人格文件，不建立本项链接 | 无分支 | 无分支 |
| codex | openai-codex | ~/.codex/AGENTS.md | 有分支 | 登记 |
| cursor-agent（Cursor 的命令行编程助手） | cursor-cli | 云端用户规则，不建立本项链接 | 无分支 | 登记 |
| hermes | 专用安装器 | 人格文件，不建立本项链接 | 无分支 | 无分支 |
| muse（Meta 的编程助手） | muse-code | 复用 Claude 规则位置 | 无分支 | 无分支 |
| omp（Oh My Pi 编程客户端） | oh-my-pi | 原生读取 ~/.agents/AGENTS.md | 无分支 | 登记 |
| ori（OpenRouter 的模型与客户端连接工具） | openrouter-ori | 无此全局规则文件映射 | 无分支 | 无分支 |
| pi | 基础包 | PI_CODING_AGENT_DIR/AGENTS.md | 有分支 | 登记 |
| kimi（Kimi Code 编程助手） | kimi-code | 原生读取 ~/.agents/AGENTS.md | 无分支 | 登记 |
| qwen（阿里巴巴的编程助手） | qwen-code | QWEN_HOME/AGENTS.md | 无分支 | 登记 |
| dsh | deepseek-dsh | 原生读取 ~/.agents/AGENTS.md | 无分支 | 无分支 |
| mcode（MiniMax 的编程助手） | minimax-code | MINIMAX_DATA_DIR/AGENTS.md | 无分支 | 无分支 |
| freebuff（Codebuff 的免费编程助手） | freebuff | ~/.AGENTS.md | 无分支 | 无分支 |
| kilo（基于 OpenCode 的编程助手） | kilocode-cli | 配置目录/kilo/AGENTS.md | 有分支 | 登记 |
| devin（Cognition 的命令行编程助手） | devin-cli | 复用 Claude 规则位置 | 无分支 | 登记 |
| amp（Amp 命令行编程助手） | amp-cli | ~/.config/AGENTS.md（共用） | 无分支 | 无分支 |

表中的配置目录默认为 ~/.config。COPILOT_HOME、PI_CODING_AGENT_DIR、QWEN_HOME、MINIMAX_DATA_DIR 分别默认为 ~/.copilot、~/.pi/agent、~/.qwen、~/.minimax；用户设置环境变量时，以对应脚本处理结果为准。

Pi 随基础环境提供，OpenClaw 和 Hermes 使用专用安装器，其余表列客户端通过包名映射安装。local 模式借助 Pi 运行本地模型，供应商入口借助 OpenCode；系统 skills 则通过目录链接提供给客户端。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)、[SRC02](../../source-snapshots/agent-source-index.md#src02)、[SRC05](../../source-snapshots/agent-source-index.md#src05)]

### C.1 统一恢复适配：把同一操作转成客户端自己的命令

**统一恢复参数解决的是“向客户端请求继续哪一段已有对话”。** 用户给 Omarchy 传入 `--session <会话编号>`，表示请求所选客户端恢复指定会话；传入 `--continue`，表示请求所选客户端继续最近会话。启动器先读取这两个参数，再根据客户端名称组装命令；两种参数同时传入时，会提示二选一并退出。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)：bin/omarchy-agent，第50–57、81–84行]

**以 Codex 为例。** 假设已有会话编号保存在 `session_id` 中，下面展示源码中的参数转换。会话编号由 Codex 提供，Omarchy 把它传回 Codex。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)：bin/omarchy-agent，第218–227行]

```text
指定会话：
omarchy-agent --agent codex --session "$session_id"
  -> codex --approve-for-me resume "$session_id"

最近会话：
omarchy-agent --agent codex --continue
  -> codex --approve-for-me resume --last
```

同一个“恢复会话”操作，在不同客户端中有不同写法。下表只列恢复部分的参数；完整启动命令还包含对应客户端的运行选项。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)：bin/omarchy-agent，第163–182、195–204、218–227、260–269、301–312行]

| 客户端 | Omarchy 收到 --session <会话编号> 后 | Omarchy 收到 --continue 后 |
| --- | --- | --- |
| Codex | resume <会话编号> | resume --last |
| Claude Code | --resume <会话编号> | --continue |
| Antigravity（agy） | --conversation <会话编号> | --continue |
| OpenCode、Pi、Kilo | --session <会话编号> | --continue |

**表中“—”表示统一启动器没有恢复适配。** 例如输入 `omarchy-agent --agent dsh --continue`，脚本虽然识别 DSH，但该分支没有设置 `resume_supported=true`；随后统一检查返回错误，退出码为2。第3.3节的闭环验证了 DSH 新任务交接和会话文件落盘，没有把 Omarchy 统一恢复参数接入 DSH。因此，这一列只回答“能否通过 Omarchy 的这两个统一参数恢复会话”。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)：bin/omarchy-agent，第284–290、334–337行]

**Omarchy 的增量是统一参数转换与入口检查。** 会话内容仍由各客户端读取和继续。用户可以沿用同一组 Omarchy 参数，系统登录续接流程也可以调用这一入口；将 Codex 会话交给 Claude 继续属于另一种能力，本表记录的是各客户端恢复自己的会话。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)；[SRC08](../../source-snapshots/agent-source-index.md#src08)]

### C.2 Herdr 接入配置：安装客户端时接好会话事件

**这一列回答“Omarchy 安装客户端时，是否调用 Herdr 为它配置集成”。** 包安装成功并确认客户端可用后，安装脚本调用 `omarchy-agent-integrate-herdr`。后者按客户端选择配置目录和 Herdr 目标名称，再调用 Herdr 的集成安装器。表中“登记”表示脚本有对应分支；“—”表示该脚本跳过这个客户端。 [[SRC02](../../source-snapshots/agent-source-index.md#src02)：bin/omarchy-install-ai-cli，第79–89行；[SRC07](../../source-snapshots/agent-source-index.md#src07)：bin/omarchy-agent-integrate-herdr，第14–34行]

**以安装 Codex 为例，Omarchy 负责先补齐配置目录。** 新装客户端往往要首次运行才会创建配置目录，而 Herdr 安装器要求目录已经存在。Omarchy 因此提前创建该目录，让首次启动前就能配置集成；用户设置 CODEX_HOME 时使用该位置，否则使用 ~/.codex。 [[SRC07](../../source-snapshots/agent-source-index.md#src07)：bin/omarchy-agent-integrate-herdr，第7–10、18、32–34行]

```text
安装 Codex 软件包并确认可用
  -> Omarchy 选择 Codex 配置目录
  -> Omarchy 创建目录（目录已有时沿用）
  -> herdr integration install codex
       -> Herdr 写入会话钩子脚本
       -> Herdr 在 hooks.json 登记 SessionStart 事件
       -> Herdr 在 config.toml 启用 hooks
```

**Herdr 负责具体的客户端配置。** 对照源码中，Codex 集成在配置目录写入 `herdr-agent-state.sh`，将会话启动事件 `SessionStart` 连接到该脚本，并在 `config.toml` 的 `[features]` 中设置 `hooks = true`。钩子是客户端在指定事件发生时自动调用的程序；这里用它获知新启动或恢复的会话。 [[SRC31](../../source-snapshots/agent-source-index.md#src31)：src/integration/targets.rs，第160–222行；src/integration/config_edit.rs，第801–857行]

**Herdr 源码中的运行链：在窗格中打开 Codex 会话。** Codex 触发 SessionStart 后，钩子读取会话编号，并通过本机通信连接把编号和窗格编号一起交给 Herdr。这样，Herdr 能把“这个终端窗格”与“这段 Codex 会话”关联起来。源码发送的请求名为 `pane.report_agent_session`，包含 `pane_id` 和 `agent_session_id`。 [[SRC31](../../source-snapshots/agent-source-index.md#src31)：src/integration/assets/codex/herdr-agent-state.sh，第19–21、59–91、96–101行]

```text
Codex 会话启动
  -> SessionStart 调用钩子
  -> 读取会话编号 + 当前 Herdr 窗格编号
  -> 发送 pane.report_agent_session
  -> Herdr 接收窗格与会话的对应关系
```

**名称转换和失败处理也由 Omarchy 补齐。** 例如 Omarchy 中的 `agy` 交给 Herdr 时改为 `antigravity-cli`，`cursor-agent` 改为 `cursor`。配置目录创建或集成安装失败时，Omarchy 输出警告并结束该配置步骤，客户端仍可继续启动。预建目录、转换名称和安排安装顺序是 Omarchy 的适配工作；钩子内容、客户端配置写入和会话事件接收由 Herdr 实现。 [[SRC07](../../source-snapshots/agent-source-index.md#src07)：bin/omarchy-agent-integrate-herdr，第23–24、32–38行；[SRC31](../../source-snapshots/agent-source-index.md#src31)]

**两列可以分别接通。** Copilot 在本版中配置了 Herdr 集成，但没有 Omarchy 统一恢复参数的转换；DSH 可以从 Omarchy 启动，却没有这两项适配。新增客户端时，应分别实现需要的恢复参数转换和 Herdr 集成配置。 [[SRC01](../../source-snapshots/agent-source-index.md#src01)；[SRC07](../../source-snapshots/agent-source-index.md#src07)]

## 附录D 源码与证据索引

SRC 编号对应固定源码；G、Z、S等组对应既有实验；ON、CW、LR 共40项隔离检查。正式 CSV（以逗号分隔字段的表格文件）保存原始结果和后续关联，脚本检查与真实客户端实验分别说明方法。

Omarchy 研究源码固定为58a8c6aec092；Herdr 的控制接口依据独立检出的 e8d7d9705a7a 源码核对。

| **对象** | **固定版本／提交** | **对照用途** |
| --- | --- | --- |
| Omarchy | 固定提交；58a8c6aec092 | 本报告主体 |
| Hyprland | v0.56.2；efb509937800 | 布局算法归属 |
| Pi 上游 | 固定提交；4fcd17e92ada | 客户端基础与扩展增量 |
| AIOS | v0.3.0；63120812f13a | 请求调度与向量记忆 |
| Agno AgentOS | v3.1.12；9195f9e2a293 | 服务接口、外部适配与数据库状态 |
| Herdr | 固定提交；e8d7d9705a7a | Agent 控制接口与 Omarchy 系统封装的归属 |

**[SRC01](../../source-snapshots/agent-source-index.md#src01)　客户端分派与默认选择。** bin/omarchy-agent，L1–469；bin/omarchy-default-agent，L1–179。

**[SRC02](../../source-snapshots/agent-source-index.md#src02)　安装映射与基础包。** bin/omarchy-install-ai-cli，L1–89；install/omarchy-base.packages，L122–122。

**[SRC04](../../source-snapshots/agent-source-index.md#src04)　共享全局指令。** bin/omarchy-agent-instructions，L1–124。

**[SRC05](../../source-snapshots/agent-source-index.md#src05)　skills 目录链接与系统操作说明。** bin/omarchy-agent-skills-link，L1–50；default/agents/skills/omarchy/SKILL.md，L1–332。

**[SRC06](../../source-snapshots/agent-source-index.md#src06)　命令元数据、发现与路由。** bin/omarchy，L270–365；bin/omarchy，L970–1020。

**[SRC07](../../source-snapshots/agent-source-index.md#src07)　Herdr 集成登记。** bin/omarchy-agent-integrate-herdr，L1–38。

**[SRC08](../../source-snapshots/agent-source-index.md#src08)　登录后一次性续接与失败保护。** bin/omarchy-agent-resume，L73–107；L193–249；L314–363。

**[SRC12](../../source-snapshots/agent-source-index.md#src12)　Agent 面板的状态和用量契约。** shell/plugins/agents/README.md，L1–170。

**[SRC13](../../source-snapshots/agent-source-index.md#src13)　更新顺序及结果处理。** bin/omarchy-update，L1–168。

**[SRC14](../../source-snapshots/agent-source-index.md#src14)　迁移执行与完成状态。** bin/omarchy-migrate，L1–119。

 项目说明：Hyprland README。**[SRC15](../../source-snapshots/agent-source-index.md#src15)　Hyprland 布局基础与 Omarchy 状态增量。** src/layout/algorithm/tiled/dwindle/DwindleAlgorithm.cpp，L26–115；default/hypr/looknfeel.lua，L22–46；default/hypr/workspace-modes.lua，L1–60；default/hypr/monitor-workspaces.lua，L1–100。

 项目说明：systemd 系统与服务管理；systemd-coredump 崩溃记录。**[SRC16](../../source-snapshots/agent-source-index.md#src16)　systemd 原生资源控制。** systemd.resource-control：CPUQuota（CPU 时间配额）、MemoryMax（内存硬上限）、TasksMax（含线程的任务数上限）。

**[SRC17](../../source-snapshots/agent-source-index.md#src17)　Btrfs 写时复制机制。** Btrfs Introduction：copy-on-write 与 snapshots。

**[SRC18](../../source-snapshots/agent-source-index.md#src18)　崩溃任务事实与诊断 skill 交接。** bin/omarchy-agent-crash，L1–52；default/agents/skills/omarchy-diagnose-crash/SKILL.md，L1–129。

 项目说明：AIOS 定位与架构。**[SRC19](../../source-snapshots/agent-source-index.md#src19)　AIOS 请求调度与记忆管理。** aios/scheduler/fifo_scheduler.py，L33–102；aios/scheduler/fifo_scheduler.py，L206–346；aios/memory/base.py，L17–126；aios/memory/base.py，L289–328。

 项目说明：Agno 与 AgentOS 定位。**[SRC20](../../source-snapshots/agent-source-index.md#src20)　Agno AgentOS 服务与外部客户端接入。** libs/agno/agno/os/app.py，L1194–1213、1319–1380、1880–1904；libs/agno/agno/agents/base.py，L211–260；libs/agno/agno/os/routers/memory/memory.py，L90–147；libs/agno/agno/os/routers/memory/memory.py，L262–327。

 项目说明：Pi 客户端定位；文件与命令工具。**[SRC21](../../source-snapshots/agent-source-index.md#src21)　Pi 上游的 skills、扩展与上下文压缩。** packages/coding-agent/src/core/skills.ts，L420–499；packages/coding-agent/src/core/agent-session.ts，L2986–3065；packages/coding-agent/src/core/extensions/types.ts，L1725–1739；packages/coding-agent/src/core/tools/truncate.ts，L82–126。

**[SRC22](../../source-snapshots/agent-source-index.md#src22)　Omarchy skills 的升级补齐与开发切换。** migrations/1794988405.sh，L1–6；bin/omarchy-dev-link，L117–123；bin/omarchy-provision-user，L84–86；bin/omarchy-update，L110–119。

**[SRC23](../../source-snapshots/agent-source-index.md#src23)　Agno 本地 skills 加载、重载及 AgentOS 接入。** libs/agno/agno/skills/loaders/local.py，L12–63；libs/agno/agno/skills/agent_skills.py，L29–61；cookbook/05_agent_os/23_skills/basic.py，L33–56。

**[SRC24](../../source-snapshots/agent-source-index.md#src24)　Pi 资源包更新、版本固定与 skills 重载。** packages/coding-agent/docs/packages.md，L1–76；packages/coding-agent/src/core/package-manager.ts，L1193–1243；packages/coding-agent/src/core/resource-loader.ts，L888–909。

**[SRC26](../../source-snapshots/agent-source-index.md#src26)　崩溃通知、去重、OOM 时间窗与事件过滤。** bin/omarchy-crash-watch，L24–29；L80–104；L152–218。

**[SRC30](../../source-snapshots/agent-source-index.md#src30)　Pi 安装迁移、完成标记与平台启动检查。 migrations/1795318856.sh，L1–10；bin/omarchy-migrate，L95–109；bin/omarchy-update，L110–119；bin/omarchy-update，L144–166；bin/omarchy-update-boot，L19–37；bin/omarchy-lifecycle-dispatch，L106–126。**

**[SRC31](../../source-snapshots/agent-source-index.md#src31)　Herdr 的 Agent 控制接口与 Codex 集成。** src/cli/agent.rs，L52–64；agent-automation.mdx，L6–109；src/integration/targets.rs，L160–222；src/integration/config_edit.rs，L801–857；src/integration/assets/codex/herdr-agent-state.sh，L19–101。 项目说明：Herdr README。

**[SRC32](../../source-snapshots/agent-source-index.md#src32)　Omarchy 对 Herdr 的配置与批量启动封装。** bin/omarchy-agent-integrate-herdr，L14–34；default/bash/fns/herdr，L45–79；L139–188。

**[SRC33](../../source-snapshots/agent-source-index.md#src33)　mise 工具与版本管理。** 官方项目说明。

**[SRC34](../../source-snapshots/agent-source-index.md#src34)　MCP 工具与数据接口。** 官方协议简介。

**[SRC35](../../source-snapshots/agent-source-index.md#src35)　Snapper 快照管理。** 官方 README。

**[SRC36](../../source-snapshots/agent-source-index.md#src36)　skills 改名迁移、迁移完成记录与开发切回。 **migrations/1795093910.sh，L1–6；migrations/1795181196.sh，L1–5；bin/omarchy-migrate，L92–109；bin/omarchy-dev-unlink，L51–63。

**[SRC37](../../source-snapshots/agent-source-index.md#src37)　omarchy skill 的七份主题文档。 **default/agents/skills/omarchy/system.md，L1–91；default/agents/skills/omarchy/hyprland.md，L1–130；default/agents/skills/omarchy/apps.md，L1–61；default/agents/skills/omarchy/shell.md，L1–81；default/agents/skills/omarchy/theming.md，L1–82；default/agents/skills/omarchy/hooks.md，L1–30；default/agents/skills/omarchy/capture.md，L1–60。

**[SRC38](../../source-snapshots/agent-source-index.md#src38)　客户端名称、用途与技能目录。** manual/17-ai.md，L3–30；L86–90；L130–130。

## 附录E 系统操作 skill 的8份 Markdown 文档

以下文件位于 default/agents/skills/omarchy/，共同组成面向已安装系统用户定制的 omarchy skill。SKILL.md 是总入口，其余七份是按任务读取的主题说明；创建新应用、游戏、插件、主题和贡献源码另有独立 skill。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)：default/agents/skills/omarchy/SKILL.md，第1–35行]

### E.1 SKILL.md：总入口、适用场景与操作规则

告诉 Agent 什么时候使用这份 skill、应先读哪份主题说明，以及系统默认文件和用户配置分别在哪里。它还给出命令选择、权限处理、修改后核验和自然语言任务示例。例如，用户要求调整配置时，应修改用户配置目录；需要理解默认行为时，可以读取安装目录中的源码和模板。 [[SRC05](../../source-snapshots/agent-source-index.md#src05)：default/agents/skills/omarchy/SKILL.md，第1–332行]

### E.2 system.md：系统配置、维护与 Agent 设置

汇总环境变量、语言、电源、网络、音频、安全、更新和快照的操作入口，并说明默认 Agent、个人规则、账号、本地模型与下次登录续接如何设置。例如，仅影响终端的变量放在 ~/.bashrc；整个桌面需要的变量放在 ~/.config/uwsm/env.d/，下次登录时生效。Agent 设置部分把个人规则文件和一次性续接参数写清楚，便于按用户任务选择对应入口。 [[SRC37](../../source-snapshots/agent-source-index.md#src37)：system.md，第1–91行]

### E.3 hyprland.md：快捷键、显示器与输入设备

说明快捷键、显示器、窗口外观、键鼠与触控板分别修改哪个用户配置文件，以及改动后如何验证。例如，替换已有快捷键时先查原绑定，再用 o.rebind(...)；修改 Lua（这里用于编写配置的脚本语言）配置后，通过 Hyprland 控制命令 hyprctl 的 reload 和 configerrors 检查结果。 [[SRC37](../../source-snapshots/agent-source-index.md#src37)：hyprland.md，第1–130行]

### E.4 apps.md：默认应用、启动入口与软件安装

说明如何选择默认浏览器、终端、编辑器和 Agent，如何设置文件关联，以及如何添加 Web 应用、终端程序入口和软件包。例如，切换默认浏览器使用 omarchy default browser；指定 PDF（可移植文档格式）的打开程序则通过文件关联工具 xdg-mime 设置。 [[SRC37](../../source-snapshots/agent-source-index.md#src37)：apps.md，第1–61行]

### E.5 shell.md：状态栏、Dock（应用快捷启动栏）、通知与锁屏

这里的 shell 指 Omarchy 桌面外壳，包括状态栏、Dock、通知、小组件和空闲锁屏；文档说明它们的配置位置、热加载和用户插件定制方式。例如，“空闲十分钟后锁屏”对应在 shell.json 中把 idle.lock 设为600；修改内置小组件时，先复制到用户插件目录再定制。 [[SRC37](../../source-snapshots/agent-source-index.md#src37)：shell.md，第1–81行]

### E.6 theming.md：主题、壁纸、字体与图标

说明主题切换、壁纸和字体图标设置，以及如何保留个人主题修改。小范围调整采用用户目录下的同名覆盖，完整独立版本采用新名字；例如，只改配色时复制 colors.toml 到同名用户主题目录，修改后重新应用主题。 [[SRC37](../../source-snapshots/agent-source-index.md#src37)：theming.md，第1–82行]

### E.7 hooks.md：把脚本接到系统事件

说明低电量、字体变化、桌面启动、更新和主题切换等事件如何触发用户脚本，每个事件目录可放多个独立脚本，并列出执行时机与传入参数。例如，theme-set 在切换主题后运行，并把主题名作为第一个参数交给脚本；这让自动化动作能跟随用户刚完成的系统操作。 [[SRC37](../../source-snapshots/agent-source-index.md#src37)：hooks.md，第1–30行]

### E.8 capture.md：截图、录屏、文字提取与分享

提供截图、录屏、屏幕文字识别、二维码读取、文件分享和媒体转码的操作说明，同时交代文件保存位置与录屏诊断日志。例如，omarchy capture text 让用户选择屏幕区域，再把识别出的文字放入剪贴板；录屏失败时，可按文档收集诊断日志。 [[SRC37](../../source-snapshots/agent-source-index.md#src37)：capture.md，第1–60行]
