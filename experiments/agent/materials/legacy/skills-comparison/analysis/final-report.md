# Omarchy 系统与 Agent 调研报告

项目特点与具体优化总结，以及逐项源码、示例与验证说明

修订日期：2026年12月3日

## 总结：Omarchy 的项目特点与优化点

**本文归纳五项项目实现与优化：系统操作 skills 的分发与版本对应、崩溃任务交接、账号状态共享、Pi 网页输入整理，以及系统更新规则。** 以下编号仅对应正文第1—5节，不表示优先级。 [SRC05、SRC09、SRC10、SRC13、SRC14、SRC18]

项目特点按“相对所对照基础组件具体改了什么”说明。对已有类似机制的项目，进一步比较触发方式、适用对象和实现范围；客户端接入及完整技术对照放在附录。

**系统操作 skills 的分发与版本对应（维护优化）。** 升级迁移为已有安装补齐 skills；开发源码切换时调整技能目录链接，并保留用户同名内容。

**崩溃信息转为诊断任务（项目新增）。** 进程事实与调查指南一起交给 Agent，减少人工整理背景和查找诊断方法。

**同客户端账号间共享状态（功能优化）。** Claude、Codex、Grok 按各自清单共用配置和会话文件，减少重复准备。

**Pi 网页输入先整理正文（功能优化）。** 保留代码、链接和表格，过滤脚本与样式，让输入更便于阅读。

**更新按顺序执行并检查完成条件（维护优化）。** 先更新依赖包，再迁移配置；记录迁移状态，最后检查启动文件。

## 1 系统操作 skills 的分发与版本对应

### 1.1 这些内容就是 skill：入口说明与主题文档

**这里的“指南”是 skill 中的操作说明。** 一个 skill 目录包含入口文件 `SKILL.md`，也可以附带主题文档。例如 `omarchy/SKILL.md` 定义适用场景与总体规则，并指引 Agent 读取 `system.md` 等文件。Omarchy 编写这些内容，再把整个 skill 目录链接到客户端读取的位置。 [SRC05]

```text
default/agents/skills/
  omarchy/                  <- 一个 skill 目录
    SKILL.md                <- 入口、适用场景与操作规则
    system.md               <- 系统配置与维护的主题说明
    hyprland.md、apps.md 等  <- 其他主题说明
```

图1　skill 是完整的知识目录；“主题指南”是其中的说明文档。

这些系统操作 skills 覆盖系统配置、源码贡献、崩溃诊断，以及应用、游戏、插件和主题创建。具体内容说明可以改哪些配置、使用什么命令、如何核验；客户端负责发现和读取。 [SRC05]

### 1.2 两个使用场景：用户升级与开发源码切换

**普通用户：更新后补齐系统新增的 skills。** 迁移脚本记录了旧问题：只在首次登录时建链接，后来随系统新增的 skill 没有进入已有安装。系统更新执行对应迁移时，补齐目录链接，让客户端在扫描技能目录时能找到新增内容。这一处修复的是已有安装缺少入口的问题，skill 的发现和加载仍由客户端负责。 [SRC22]

**开发者：让 skills 对应当前测试的源码。** 执行 `omarchy dev link` 时，如果目标源码树提供链接脚本，就把项目维护的链接指向该源码树；用户自己的同名目录或其他来源链接保留。触发点是配置、迁移或源码切换流程。 [SRC22]

```text
普通用户更新系统 -> 对应迁移调用链接脚本
开发者切换源码   -> dev link 调用目标源码树的链接脚本
                          |
                          v
把项目 skill 目录链接到客户端技能目录
保留用户自己的同名内容
```

### 1.3 其他项目有相近能力，差别在分发对象和触发方式

**加载或更新 skill 已有其他实现。** Agno AgentOS 使用本地加载器和重载方法，Pi 提供资源包更新。Omarchy 这一项的具体做法，是将系统操作 skills 同时分发到多个客户端目录，并接入系统维护与开发切换流程。 [SRC23、SRC24]

| 对照项目 | 已确认的相近能力 | 与 Omarchy 的关系 |
| --- | --- | --- |
| Agno AgentOS | LocalSkills 读取 SKILL.md；Skills.reload() 重新扫描目录，纳入新增 skill。 [SRC23] | 服务 Agno 应用内的 Agent。Omarchy 则把 skill 目录分发给多个外部客户端。 |
| Pi 客户端 | 支持 npm、Git 和本地资源包；包可包含 skills，能更新、固定版本和重新加载。 [SRC24] | 管理 Pi 的资源。Omarchy 另把技能目录与系统升级、开发源码切换相连接。 |
| AIOS 与 Cerebrum | 按作者、名称和版本下载、缓存及加载 Agent 程序包。 [SRC25] | 这是 Agent 程序分发。本次核对的内核与 SDK 加载代码中，未找到对应的 SKILL.md 分发流程。 |

**归属判断。** 这项属于系统操作 skills 的分发与版本一致性维护。相近的加载、重载和包版本机制已存在；Omarchy 的可辨识部分，是面向多个本机客户端的目录规则与操作系统维护流程的结合。比较范围为表列固定源码版本。 [SRC22、SRC23、SRC24、SRC25]

### 1.4 验证依据：源码核对、客户端实验与重载检查

**Omarchy 源码核对。** 链接脚本从指定源码树取 skill 目录，按规则保留用户同名内容；既有结构检查核对了源码树选择规则。下列客户端实验另检查 skill 内容是否进入请求。 [SRC05；N096]

**既有客户端实验。** OpenCode、Goose、Cline 调用各自的 skill 工具后，说明文件中的预设标记出现在后续模型请求中。Goose、Cline 使用研究中补充的入口；结果验证了这些接入方式。 [S005–S009]

**本轮隔离函数检查。** 在合成目录中运行 Agno 原始加载和重载方法（关闭格式校验）：新增 beta 后，已加载列表仍只有 alpha；调用 `reload()` 后出现 alpha、beta。改用另一份目录并重载，列表也随之更新。检查范围为目录发现与内存列表更新。 [SRC23；SK001–SK004]

## 2 崩溃信息转为诊断任务

### 2.1 对照基础、项目改动与作用

**已有基础：systemd 记录崩溃，客户端接收任务。Omarchy 的新增：把崩溃事实与诊断方法组织成一次任务。** 程序崩溃后，脚本整理进程编号、程序名、信号和时间，附上诊断指南路径。有默认 Agent 就直接交接；没有则打开选择面板，并把任务放入剪贴板。换客户端时可以复用同一份调查方法。 [SRC18]

### 2.2 具体示例：同一次崩溃交给不同 Agent

```text
程序崩溃 / 手动指定进程编号（PID）
   |
   v
检查编号，整理程序名、错误信号等信息
缺少的信息标为 unknown
   |
   v
生成“请分析这次崩溃”的任务 + 诊断指南路径
   |
   +-- 已设默认 Agent -> 交给这个客户端
   |
   `-- 尚未设置 -> 打开选择面板，任务放入剪贴板
                         |
                         v
                 选好客户端，再粘贴任务
```

图2　崩溃事实与指南一起交到客户端；客户端随后读取指南、调用工具并分析原因。

### 2.3 实验内容与结果

**实验内容与结果。** 合成崩溃字段被交给研究补充的 Cline、Goose 入口；分支检查另确认了默认 Agent 已设置和未设置时的两条路径。结果验证信息交接。 [S029–S030；C001–C004]

## 3 同客户端账号间共享状态

### 3.1 对照基础、优化内容与作用

**已有基础：客户端保存自己的登录、会话和配置。Omarchy 的优化：分开管理凭据，按清单共享可复用状态。** Claude、Codex、Grok 分别维护账号配置；同一客户端新增账号时，指定的会话、设置和 skills 通过链接共用。这样，切换账号时可继续使用同一份指定配置和历史文件。共享范围由各客户端的清单明确列出。 [SRC09]

### 3.2 具体示例：切换账号，共用指定文件

```text
示意：同一个 Codex 客户端的两个账号

  账号 A --+
           +--> 同一份会话、规则和配置文件
  账号 B --+

  账号 A 的登录凭据  |  账号 B 的登录凭据
        分别管理，按所选账号使用
```

图3　同一客户端的账号分别保存凭据，共享清单内的会话、规则和配置。

### 3.3 源码范围与记忆分工

**源码范围与记忆分工。** 共享目录保存的是各客户端自己的会话和状态，Claude、Codex、Grok 的清单分别生效。跨客户端的对话转换不在这项共享逻辑中。Pi 页脚的上下文用量显示和 Pi 自身的对话压缩，属于另一组客户端能力。 [SRC09、SRC10、SRC21]

## 4 Pi 网页输入先整理正文

### 4.1 对照基础、优化内容与作用

**已有基础：Pi 提供扩展接口和输出截断。Omarchy 的优化：在网页进入上下文之前整理内容。** 网页扩展把 HTML 转为 Markdown，保留正文、代码、链接和表格，筛除脚本、样式等无关内容；输出过长时调用 Pi 自带的截断能力。源码说明借鉴了 OpenCode、Omp 的网页读取方式，因此这项属于面向 Pi 的工具优化。 [SRC10、SRC21]

**相邻工具优化。** 网页与搜索扩展还区分文本和图片，按配置选择搜索服务，并处理响应格式与错误信息。 [SRC10]

### 4.2 具体示例：正文、代码和表格保留下来

```text
示例（合成页面）
  输入：正文 + 代码 + 表格 + 脚本 + 样式
              | 网页整理
              v
  输出：可阅读的正文、代码、链接和表格
```

### 4.3 源码对照与实验结果

**与 Pi 上游对照，优化位置在输入工具和显示层。** Pi 提供技能加载器、工具扩展接口、输出截断和对话压缩；Omarchy 利用这些接口增加网页整理、搜索选择、系统操作 skills 与用量显示。 [SRC10、SRC21]

```text
Pi 提供的基础能力           Omarchy 增加的内容
技能加载器        <-------- 与源码对应的系统操作 skills
工具扩展接口      <-------- 网页读取和搜索工具
输出长度限制      <-------- 整理后的网页与搜索结果
上下文用量接口    --------> 页脚中的用量显示
对话压缩          --------> 继续由 Pi 实现
```

图4　Pi 提供客户端基础能力，Omarchy 通过扩展接口加入具体工具和配置。

**实验内容与结果。** 对合成页面运行 Omarchy 的转换函数，输出保留正文、代码、链接和表格，测试中的脚本、样式、导航与页脚标记被筛除。搜索响应和参数检查另列于实验报告。 [V001–V017]

**搜索与参数检查。** 离线测试使用模拟搜索响应，核对响应解析、错误信息中的敏感值替换，以及搜索参数边界；对应检查符合预期。 [V001–V017]

**优化对象。** 网页整理改变的是模型收到的内容形式。具体样例的输入与输出大小、保留内容和过滤结果，放在实验报告第3节单独说明。

## 5 更新按顺序执行并检查完成条件

### 5.1 对照基础、优化内容与作用

**已有基础：包管理器更新软件包，Snapper 和服务管理器提供配套能力。Omarchy 的优化：明确维护顺序与完成条件。** 先更新依赖包，再执行配置迁移；迁移完成后写入标记，后续据此判断待执行项。快照失败会提示后继续，依赖未就绪的迁移暂缓；最终启动文件检查失败时，整个更新报告失败。 [SRC13、SRC14]

### 5.2 具体示例：从包更新到启动文件检查

```text
软件包更新成功
   |
   v
运行待完成的配置迁移
   +-- 成功 -> 写完成标记
   +-- 依赖未就绪 -> 暂缓，保留待执行状态
   |
   v
完成后续服务与工具步骤 -> 检查启动文件
                          +-- 通过 -> 报告完成
                          `-- 失败 -> 报告失败
```

图5　依赖顺序、迁移状态与启动文件检查共同决定更新流程；快照在包更新前尝试创建。

### 5.3 源码核对与环境记录

**验证依据。** 按更新脚本的实际调用顺序核对上述步骤；历史运行记录另确认了 Btrfs 根分区、Snapper 设置和引导快照同步服务。这两类证据分别说明代码流程和受测环境状态。详细核对见实验报告第6.4节。 [O018–O020；SRC13、SRC14]

## 附录A Agent 适配基础：任务、规则、记忆和工具

### A.1 统一入口处理调用差异，客户端执行任务

`omarchy-agent` 把同一个启动要求转换为各客户端的参数，传入工作目录和任务文字。它为正文所述的系统诊断、skills 使用和状态衔接提供入口。调用模型、选择工具和管理对话由客户端完成。 [SRC01、SRC03]

```text
用户任务 / 系统事件
        |
        v
Omarchy：选客户端、目录与账号，准备任务和 skill 说明
        |
        v
客户端：调用模型 -> 选择工具 -> 操作系统 -> 返回结果
```

图6　Omarchy 准备环境并交接任务；Agent 决定如何调用模型和工具。

### A.2 同一句任务，采用不同传递方式

**功能。** Amp 能从标准输入接收任务，Omarchy 因而从这个入口传入文字；DSH 和 Freebuff 的对应分支则先启动客户端，把任务放到剪贴板，并提示用户粘贴。优化的是各客户端的调用步骤。 [SRC01]

```text
示例任务：读取 demo.log 并给出摘要
  Amp 分支          -> 标准输入 -> 客户端接收任务
  DSH / Freebuff    -> 剪贴板   -> 用户粘贴任务
```

**实验内容与结果。** 用只记录参数和剪贴板内容的测试程序代替真实客户端，发送含中文、引号和换行的测试任务；记录确认各分支按对应方式传递。检查对象是任务交接，详见实验报告第2节。 [N组]

### A.3 共享规则：维护一份内容，连接不同读取位置

共享规则保存在 ~/.agents/AGENTS.md。Omarchy 按脚本登记的路径建立连接，例如 Claude Code 使用 ~/.claude/CLAUDE.md。已有不同内容会先保留备份；各客户端的处理方式见附录D。 [SRC04]

共享规则并不是所有客户端都用同一种方式读取。部分客户端自行读取共享文件；Cursor 使用云端用户规则；OpenClaw 和 Hermes 的相关文件主要用于人格设定。因此，启动成功之后，还要检查规则内容是否真的进入客户端的请求。 [SRC04]

**实验内容与结果：Goose 规则读取。** 普通规则文件和项目内链接能被自动读取，项目外链接没有被读取。改为通过系统提示参数明确传入后，规则进入请求。这个例子说明，共享正文之后仍要分别适配读取方式。 [S011–S017]

### A.4 上下文、记忆和恢复：分别由谁维护

| 信息类型 | 谁维护 | Omarchy 做了什么 | 具体例子与范围 |
| --- | --- | --- | --- |
| 个人长期规则 | 用户编写，客户端读取 | 连接共享 AGENTS.md | 同一份人工维护知识供不同客户端读取 [SRC04] |
| 系统知识 | Omarchy 系统操作 skills | 分发 skill 目录；项目链接指向所选源码树 | 例如修改系统配置前读取对应指南，按指南核验修改。 [SRC05] |
| 当前任务上下文 | 客户端对话 | 提供目录、任务文本、诊断信息和指南路径 | 已有默认 Agent 时转交；未设置时打开面板并保留任务到剪贴板 [SRC18] |
| 对话历史与客户端记忆 | 各客户端自己的文件和格式 | 为 Claude、Codex、Grok 配置同客户端账号间的设置或历史共享 | 例如共享 Codex 历史；不表示能把 Claude 对话转换给 Codex [SRC09] |
| 登录后继续工作 | 客户端恢复功能、systemd 用户服务 | 保存客户端、对话和目录等信息，在下次登录后使用一次 | 能否继续原对话，取决于该客户端是否已有恢复适配 [SRC08] |

### A.5 工具调用：系统命令、客户端扩展和 MCP

客户端扩展这条路径在正文第4节展开：Pi 提供接口，Omarchy 编写网页与搜索工具。下面补充说明通用的系统命令和 MCP 调用。

系统命令（CLI）。Agent 用自己的命令执行工具调用 `omarchy <group> <action>`，Omarchy 再找到相应脚本执行操作。帮助信息和命令清单告诉 Agent“可以做什么”，具体脚本负责“怎样做”。 [SRC06]

**MCP 工具。** MCP 是客户端连接外部工具的通用协议。例如把“读日志、查配置、写摘要”做成一套工具服务，多个客户端可以分别配置连接，复用相同工具。

**实验内容与结果。** OpenCode、Goose、Cline 共用上述测试工具。Cline 首轮已写出摘要却未结束；测试服务补发结束调用后才正常退出。由此把“工具产物”和“任务结束”分开验收。 [S018–S021]

### A.6 自动批准、访问权限和资源限制分别验收

部分启动分支会使用自动批准操作的参数，以减少交互确认；具体含义由各客户端决定。系统 skill 中的操作规则只是指导文本，实际能访问什么，仍取决于客户端权限设置和操作系统。 [SRC01、SRC05]

**实验内容与结果：进程是否一起受限。** 研究额外把 Goose 和工具进程放入同一个 systemd 资源组，两者一起受限；Cline 已运行的后台 Hub 留在原组。这是对 Linux 资源控制的接入检查，具体方法和结果见实验报告第6节。 [SRC16；O015–O016]

## 附录B OpenCode 与 Aider：接入工作量对比

### B.1 同一段任务文字，原版 Omarchy 如何处理两者

**OpenCode 已有启动适配；Aider 需要补写。** OpenCode 还已有安装、规则、桌面入口和恢复对话配置。下面用同一段任务展示两个入口的差别；“选择 Aider”本身不会增加启动代码。 [SRC01、SRC02、SRC04、SRC07]

```text
P="读取 demo.log 并给出摘要"

OpenCode：原版已有启动代码                Aider：原版尚无启动代码
omarchy-agent --agent opencode \          omarchy-agent --agent aider \
  --prompt "$P"                             --prompt "$P"
            |                                         |
            v                                         v
opencode --auto --prompt "$P"             Unsupported default agent: aider
记录到启动命令和任务文字                  停止，未启动客户端
```

图7　隔离命令检查：模拟两者已安装，测试程序记录到 OpenCode 启动命令；Aider 在原版入口处停止。 [R001–R002]

### B.2 给 Aider 补什么：转换统一任务参数

**适配示例（研究补充）。** Aider 使用 `--message` 接收任务。在 Omarchy 实验副本中增加启动规则：识别 `--agent aider`，把统一的 `--prompt` 转成 Aider 的任务参数；打开终端仍复用原程序。 [A001–A011]

```text
输入仍然是：
omarchy-agent --agent aider --prompt "$P"
                     |
                     v
新增启动规则：识别 aider，把任务交给 --message
                     |
                     v
生成：aider --message="$P"
                     |
                     v
测试程序记录到同一段任务文字
```

图8　增加代码后，同一段任务文字能交给 Aider；本图为实验副本的命令记录。 [R005]

**隔离检查结果。** 已安装 Aider 时，原版提示“不支持”，补充启动代码后能转交任务；未安装时，两种版本都先提示“未安装”。最小补丁没有增加自动安装和继续对话的适配。 [R002–R008]

**真实客户端实验。** 准备独立 Python、依赖、模型和认证后，从 Omarchy 入口发出 Aider 请求，本地测试接口返回 `OMARCHY_PROTOCOL_OK`。首次缺少认证时，屏幕显示认证失败，退出码却为0；复测同时检查请求、回复和退出状态。详细过程见实验报告第4节。 [Z组]

### B.3 工作量差在哪：共同准备、额外代码、实际验收

两者都要安装客户端、配置模型和账号。Aider 额外需要让 Omarchy“认识它、知道怎么启动它”，并准备适合它的运行环境。下表按实际做过的工作对照；具体代码量保留在实验报告中。

| 要完成的事 | OpenCode：现成支持 | Aider：本次接入做法 |
| --- | --- | --- |
| 1. 安装和账号准备 | 安装客户端，配置模型和账号。 [W组] | 准备独立 Python、依赖、模型和账号。 [Z组] |
| 1. 从 Omarchy 启动 | 复用已有名称和启动代码。 [A组；W组] | 加入 aider 名称及启动代码，把 --prompt 转成 --message。 [A组；Z组] |
| 1. 安装与继续对话 | 已有安装包配置和恢复对话的参数。 [A组] | 最小补丁未增加这两项；安装包查询和恢复请求仍被拒绝。 [A组；R006–R008] |
| 1. 用真实客户端验收 | 窗口任务先进入输入框；按回车后返回测试标记。 [W006] | 环境与认证配好后，当前终端中的任务取得测试接口的固定回复。 [Z013] |

## 附录C 技术归属对照与建设参考

### C.1 与 Pi、AIOS 和 Agno 对照：各自负责什么

本轮把 Pi、AIOS、Agno AgentOS 和 Hyprland 的源码拉到本地，按固定版本逐个检查调用入口。比较时关注“谁实现了这项能力、Omarchy 又加了哪一步”，版本与源码位置列在附录中。

| 对照对象与层级 | 主要能力与接入条件 | 与 Omarchy 的对照 |
| --- | --- | --- |
| **Pi 上游**
客户端基础 | 1. **工具能力**：技能加载与工具扩展。<br>2. **会话能力**：会话管理与对话压缩。 | **补充工具与配置**：在 Pi 基础上加入系统操作 skills、网页正文整理和搜索配置。 [SRC10、SRC21] |
| **AIOS**
请求调度 | 1. **职责**：调度模型、记忆、存储和工具请求。<br>2. **条件**：Agent 通过 AIOS 接口提交请求。 | **配置与启动**：适配客户端参数，准备本机环境并启动客户端。 [SRC01、SRC19] |
| **Agno AgentOS**
应用运行与管理 | 1. **职责**：为已注册 Agent 提供运行、会话与记忆管理接口。<br>2. **条件**：会话持久化需配置数据库；外部 Agent 需通过适配器接入。 | **本机任务交接**：将任务文本、启动参数和配置传给本机客户端。 [SRC01、SRC20] |

### C.2 与 Hyprland 对照：布局算法与使用流程分别归属

Hyprland 负责窗口合成和布局，Omarchy 在其上增加默认配置、工作区状态和操作流程。例如 Dwindle 的窗口分割与尺寸计算由 Hyprland 实现；Omarchy 选择这一布局，再组织用户如何切换和管理窗口。 [SRC15]

| 对照点 | Hyprland 提供 | Omarchy 补充 |
| --- | --- | --- |
| 平铺布局 | 分割窗口并重新计算位置和大小 | 默认布局、间距与边框参数 |
| 工作区浮动模式 | 单窗口浮动、标签和事件接口 | 为被模式改变的窗口加标签，退出时只还原这些窗口 |
| 多显示器工作区 | 显示器与工作区能力 | 为每块屏幕分配工作区，并在重连时识别屏幕与原有状态 |
| Agent 与系统任务 | 提供窗口和进程启动所需的桌面基础 | 安装、启动适配、skills、诊断、账号和模型入口 |

工作区浮动模式给出了具体区别：Omarchy 给受该模式影响的窗口加标签，退出模式时只还原这些窗口。标签跟着窗口移动，配置重载后也能继续识别。这里增加的是状态管理，窗口布局算法仍来自 Hyprland。 [SRC15]

### C.3 底层资源与存储能力的归属

CPU 配额与写时复制分别由 Linux 资源控制和 Btrfs 提供。历史环境的 BORE、Kyber、zram 配置，以及配额和文件实验，集中保留在实验报告第6节。评价 Omarchy 的改进，应看正文第5节的维护判断与状态管理，而不把这些基础机制计作项目独创。 [SRC16、SRC17；O001–O017]

### C.4 对 Agent OS 建设的参考

可以按建设场景参考本文五项实现：系统操作 skills 的分发与版本对应、崩溃任务交接、账号状态共享、Pi 网页输入整理，以及更新状态管理。分别明确适用对象、客户端范围和验收条件。

| 可以参考的做法 | 对应具体发现 | 适用的建设目标 |
| --- | --- | --- |
| 维护系统 skills 的分发与版本对应 | 升级迁移补齐 skills；开发切换指向相应源码，保留用户同名内容 | 普通用户获得新增 skills；开发者减少代码与说明的版本错配 |
| 分项验收 Agent 能力 | 分别检查启动、继续对话和状态集成 | 按实际完成的适配评估工作量 |
| 区分规则、会话和长期记忆 | 共享规则、历史对话、下次登录续接 | 明确状态归属和共享边界 |
| 交接事实与指南路径 | 崩溃诊断可交给不同客户端 | 复用系统工作流，集中维护指导内容 |
| 检查真实请求与最终结果 | 特殊文本、任务结束、后台服务归属 | 避免只凭启动成功或退出码判断接入 |

Omarchy 的参考价值集中在具体行为变化：skills 能及时分发并对应源码，崩溃事实与方法一起交接，同客户端账号共享指定状态，网页输入先整理，更新有明确完成条件。各项分别与现有能力对照，不以编号表达优先级。

## 附录D 各客户端的安装、规则与恢复支持

下表用于逐个查阅客户端支持。“恢复入口”表示 Omarchy 已将统一恢复选项转换为该客户端的参数；空缺不代表客户端自身不能继续对话。“状态集成”表示脚本已登记 Herdr 这一外部集成组件，不代表已完成真实客户端的全部功能测试。 [SRC01、SRC02、SRC04、SRC07；N001–N093]

| 客户端 ID | 安装包或方式 | 规则文件位置 | 恢复入口 | 状态集成 |
| --- | --- | --- | --- | --- |
| opencode | opencode | 配置目录/opencode/AGENTS.md | 是 | 登记 |
| agy | antigravity-cli | ~/.gemini/config/AGENTS.md | 是 | 登记 |
| copilot | github-copilot-cli | COPILOT_HOME/copilot-instructions.md | — | 登记 |
| crush | crush-bin | ~/.config/AGENTS.md（共用） | — | — |
| claude | claude-code | ~/.claude/CLAUDE.md | 是 | 登记 |
| grok | grok-cli | ~/.grok/AGENTS.md | — | 登记 |
| openclaw | 专用安装器 | 人格文件，不建立本项链接 | — | — |
| codex | openai-codex | ~/.codex/AGENTS.md | 是 | 登记 |
| cursor-agent | cursor-cli | 云端用户规则，不建立本项链接 | — | 登记 |
| hermes | 专用安装器 | 人格文件，不建立本项链接 | — | — |
| muse | muse-code | 复用 Claude 规则位置 | — | — |
| omp | oh-my-pi | 原生读取 ~/.agents/AGENTS.md | — | 登记 |
| ori | openrouter-ori | 无此全局规则文件映射 | — | — |
| pi | 基础包 | PI_CODING_AGENT_DIR/AGENTS.md | 是 | 登记 |
| kimi | kimi-code | 原生读取 ~/.agents/AGENTS.md | — | 登记 |
| qwen | qwen-code | QWEN_HOME/AGENTS.md | — | 登记 |
| dsh | deepseek-dsh | 原生读取 ~/.agents/AGENTS.md | — | — |
| mcode | minimax-code | MINIMAX_DATA_DIR/AGENTS.md | — | — |
| freebuff | freebuff | ~/.AGENTS.md | — | — |
| kilo | kilocode-cli | 配置目录/kilo/AGENTS.md | 是 | 登记 |
| devin | devin-cli | 复用 Claude 规则位置 | — | 登记 |
| amp | amp-cli | ~/.config/AGENTS.md（共用） | — | — |

表中的配置目录默认为 `~/.config`。`COPILOT_HOME`、`PI_CODING_AGENT_DIR`、`QWEN_HOME`、`MINIMAX_DATA_DIR` 分别默认为 `~/.copilot`、`~/.pi/agent`、`~/.qwen`、`~/.minimax`；用户设置环境变量时，以对应脚本处理结果为准。

安装方式分三类：Pi 随基础环境提供，OpenClaw 和 Hermes 使用专用安装器，其余19种通过包名对应关系安装。`local` 是借助 Pi 运行本地模型的模式，供应商入口则借助 OpenCode，均不另算入22种客户端。7个 skills 连接到6个根目录；是否能发现和调用指南，仍需按客户端分别核验。 [SRC01、SRC02、SRC05]

## 附录E 源码与证据索引

SRC编号用于源码或上游机制，A/W/Z/M/S/O/G等记录编号用于既有实验，N与V编号用于2026年12月3日新增补测。V编号与原始Pi结果中的P编号一一对应，避免与历史P组冲突。R001–R008为本次命令示例复核，比较已安装、未安装及增加启动代码后的结果。源码链接固定到表中提交。

| 对象 | 固定版本／提交 | 对照用途 |
| --- | --- | --- |
| Omarchy | 固定提交；58a8c6aec092 | 本报告主体 |
| Hyprland | v0.56.2；efb509937800 | 布局算法归属 |
| Pi 上游 | 固定提交；4fcd17e92ada | 客户端基础与扩展增量 |
| AIOS | v0.3.0；63120812f13a | 请求调度与向量记忆 |
| Agno AgentOS | v3.1.12；9195f9e2a293 | 服务接口、外部适配与数据库状态 |
| Cerebrum（AIOS SDK） | 固定提交；ab7e434aa9cf | Agent 程序包下载、版本与加载 |

表列项目均依据本地固定源码快照核对，提交与读取文件哈希另存证据。Pi 对照快照为12月3日提交，用于确认客户端职责，不作为11月30日 Omarchy 包的依赖锁定版本。

补充对照使用2026年12月3日拉取的 Cerebrum 固定快照，检查其 Agent 程序包管理实现；该快照不作为上表 AIOS 版本的依赖锁定证明。SK001–SK004 为本轮 Agno 隔离函数检查，采用原始加载/重载方法与合成目录，关闭格式校验，仅验证目录发现及列表更新。

**SRC01　客户端分派与默认选择。** [bin/omarchy-agent，L1–469](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent#L1-L469)；[bin/omarchy-default-agent，L44–101](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-default-agent#L44-L101)。

**SRC02　安装映射与基础包。** [bin/omarchy-install-ai-cli，L1–89](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-install-ai-cli#L1-L89)；[install/omarchy-base.packages，L122–122](../../../../../../source-code/omarchy/58a8c6aec092/install/omarchy-base.packages#L122-L122)。

**SRC03　终端容器与客户端桌面入口。** [bin/omarchy-launch-tui，L1–44](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-launch-tui#L1-L44)；[bin/omarchy-agent-launcher，L1–23](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-launcher#L1-L23)。

**SRC04　共享全局指令。** [bin/omarchy-agent-instructions，L1–124](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-instructions#L1-L124)。

**SRC05　skills 目录链接与系统操作说明。** [bin/omarchy-agent-skills-link，L1–50](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-skills-link#L1-L50)；[default/agents/skills/omarchy/SKILL.md，L1–180](../../../../../../source-code/omarchy/58a8c6aec092/default/agents/skills/omarchy/SKILL.md#L1-L180)。

**SRC06　命令元数据、发现与路由。** [bin/omarchy，L270–365](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy#L270-L365)；[bin/omarchy，L970–1020](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy#L970-L1020)。

**SRC07　Herdr 集成登记。** [bin/omarchy-agent-integrate-herdr，L1–38](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-integrate-herdr#L1-L38)。

**SRC08　登录后一次性续接。** [bin/omarchy-agent-resume，L1–200](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-resume#L1-L200)。

**SRC09　Claude、Codex、Grok 的同客户端多账号状态共享。 **[bin/omarchy-agent-account-state，L40–79](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-account-state#L40-L79)。

**SRC10　Pi 网页工具与上下文显示。** [default/agents/pi/extensions/web-fetch.ts，L1–31](https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/default/agents/pi/extensions/web-fetch.ts#L1-L31)；[default/agents/pi/extensions/web-fetch.ts，L124–278](https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/default/agents/pi/extensions/web-fetch.ts#L124-L278)；[default/agents/pi/lib/html-to-markdown.ts，L93–217](https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/default/agents/pi/lib/html-to-markdown.ts#L93-L217)；[default/agents/pi/lib/web-search.ts，L1–366](https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/default/agents/pi/lib/web-search.ts#L1-L366)；[default/agents/pi/extensions/footer.ts，L60–76](https://github.com/omacom/omarchy/blob/58a8c6aec092c4dd92fce019d941d0dc63794209/default/agents/pi/extensions/footer.ts#L60-L76)。

**SRC11　本地模型入口与 Pi 默认配置。** [bin/omarchy-models，L1–78](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-models#L1-L78)；[bin/omarchy-agent-pi-defaults，L1–43](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-pi-defaults#L1-L43)。

**SRC12　Agent 面板的状态和用量契约。** [shell/plugins/agents/README.md，L1–170](../../../../../../source-code/omarchy/58a8c6aec092/shell/plugins/agents/README.md#L1-L170)。

**SRC13　更新顺序及结果处理。** [bin/omarchy-update，L1–168](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-update#L1-L168)。

**SRC14　迁移执行与完成状态。** [bin/omarchy-migrate，L1–119](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-migrate#L1-L119)。

**SRC15　Hyprland 布局基础与 Omarchy 状态增量。** [src/layout/algorithm/tiled/dwindle/DwindleAlgorithm.cpp，L26–115](../../../../../../source-code/hyprland/efb509937800/src/layout/algorithm/tiled/dwindle/DwindleAlgorithm.cpp#L26-L115)；[default/hypr/looknfeel.lua，L22–46](../../../../../../source-code/omarchy/58a8c6aec092/default/hypr/looknfeel.lua#L22-L46)；[default/hypr/workspace-modes.lua，L1–60](../../../../../../source-code/omarchy/58a8c6aec092/default/hypr/workspace-modes.lua#L1-L60)；[default/hypr/monitor-workspaces.lua，L1–100](../../../../../../source-code/omarchy/58a8c6aec092/default/hypr/monitor-workspaces.lua#L1-L100)。

**SRC16　systemd 原生资源控制。** [systemd.resource-control：CPUQuota、MemoryMax、TasksMax](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)。

**SRC17　Btrfs 写时复制机制。** [Btrfs Introduction：copy-on-write 与 snapshots](https://btrfs.readthedocs.io/en/latest/Introduction.html)。

**SRC18　崩溃任务事实与诊断 skill 交接。** [bin/omarchy-agent-crash，L1–52](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-agent-crash#L1-L52)；[default/agents/skills/omarchy-diagnose-crash/SKILL.md，L1–129](../../../../../../source-code/omarchy/58a8c6aec092/default/agents/skills/omarchy-diagnose-crash/SKILL.md#L1-L129)。

**SRC19　AIOS 请求调度与记忆管理。** [aios/scheduler/fifo_scheduler.py，L33–102](../../../../../../source-code/aios/63120812f13a/aios/scheduler/fifo_scheduler.py#L33-L102)；[aios/scheduler/fifo_scheduler.py，L206–346](../../../../../../source-code/aios/63120812f13a/aios/scheduler/fifo_scheduler.py#L206-L346)；[aios/memory/base.py，L17–126](../../../../../../source-code/aios/63120812f13a/aios/memory/base.py#L17-L126)；[aios/memory/base.py，L289–328](../../../../../../source-code/aios/63120812f13a/aios/memory/base.py#L289-L328)。

**SRC20　Agno AgentOS 服务与外部客户端接入。** [libs/agno/agno/os/app.py，L1319–1380](../../../../../../source-code/agno/9195f9e2a293/libs/agno/agno/os/app.py#L1319-L1380)；[libs/agno/agno/agents/base.py，L211–260](../../../../../../source-code/agno/9195f9e2a293/libs/agno/agno/agents/base.py#L211-L260)；[libs/agno/agno/os/routers/memory/memory.py，L90–147](../../../../../../source-code/agno/9195f9e2a293/libs/agno/agno/os/routers/memory/memory.py#L90-L147)；[libs/agno/agno/os/routers/memory/memory.py，L262–327](../../../../../../source-code/agno/9195f9e2a293/libs/agno/agno/os/routers/memory/memory.py#L262-L327)。

**SRC21　Pi 上游的 skills、扩展与上下文压缩。** [packages/coding-agent/src/core/skills.ts，L420–499](../../../../../../source-code/pi/4fcd17e92ada/packages/coding-agent/src/core/skills.ts#L420-L499)；[packages/coding-agent/src/core/agent-session.ts，L2986–3065](../../../../../../source-code/pi/4fcd17e92ada/packages/coding-agent/src/core/agent-session.ts#L2986-L3065)；[packages/coding-agent/src/core/extensions/types.ts，L1725–1739](../../../../../../source-code/pi/4fcd17e92ada/packages/coding-agent/src/core/extensions/types.ts#L1725-L1739)；[packages/coding-agent/src/core/tools/truncate.ts，L82–126](../../../../../../source-code/pi/4fcd17e92ada/packages/coding-agent/src/core/tools/truncate.ts#L82-L126)。

**SRC22　Omarchy skills 的升级补齐与开发切换。** [migrations/1794988405.sh，L1–6](../../../../../../source-code/omarchy/58a8c6aec092/migrations/1794988405.sh#L1-L6)；[bin/omarchy-dev-link，L117–123](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-dev-link#L117-L123)；[bin/omarchy-provision-user，L84–86](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-provision-user#L84-L86)；[bin/omarchy-update，L110–119](../../../../../../source-code/omarchy/58a8c6aec092/bin/omarchy-update#L110-L119)。

**SRC23　Agno 本地 skills 加载、重载及 AgentOS 接入。** [libs/agno/agno/skills/loaders/local.py，L12–63](../../../../../../source-code/agno/9195f9e2a293/libs/agno/agno/skills/loaders/local.py#L12-L63)；[libs/agno/agno/skills/agent_skills.py，L29–61](../../../../../../source-code/agno/9195f9e2a293/libs/agno/agno/skills/agent_skills.py#L29-L61)；[cookbook/05_agent_os/23_skills/basic.py，L33–56](../../../../../../source-code/agno/9195f9e2a293/cookbook/05_agent_os/23_skills/basic.py#L33-L56)。

**SRC24　Pi 资源包更新、版本固定与 skills 重载。** [packages/coding-agent/docs/packages.md，L1–76](../../../../../../source-code/pi/4fcd17e92ada/packages/coding-agent/docs/packages.md#L1-L76)；[packages/coding-agent/src/core/package-manager.ts，L1193–1243](../../../../../../source-code/pi/4fcd17e92ada/packages/coding-agent/src/core/package-manager.ts#L1193-L1243)；[packages/coding-agent/src/core/resource-loader.ts，L888–909](../../../../../../source-code/pi/4fcd17e92ada/packages/coding-agent/src/core/resource-loader.ts#L888-L909)。

**SRC25　AIOS 与 Cerebrum 的 Agent 程序包分发。** [aios/hooks/modules/agent.py，L10–45](https://github.com/agiresearch/AIOS/blob/63120812f13a8f00f5c1e5eaed8bc9fd66d9f48b/aios/hooks/modules/agent.py#L10-L45)；[cerebrum/manager/agent.py，L103–155](https://github.com/agiresearch/Cerebrum/blob/ab7e434aa9cf3109ffd819779c06c08569218c71/cerebrum/manager/agent.py#L103-L155)；[cerebrum/manager/agent.py，L342–349](https://github.com/agiresearch/Cerebrum/blob/ab7e434aa9cf3109ffd819779c06c08569218c71/cerebrum/manager/agent.py#L342-L349)；[cerebrum/manager/agent.py，L451–543](https://github.com/agiresearch/Cerebrum/blob/ab7e434aa9cf3109ffd819779c06c08569218c71/cerebrum/manager/agent.py#L451-L543)。
