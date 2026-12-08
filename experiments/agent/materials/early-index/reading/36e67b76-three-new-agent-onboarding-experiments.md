历史实验材料阅读副本：[原文件](../../legacy/agent-onboarding-from-zero-20261202-01/results/three-new-agent-onboarding-experiments.md)。本副本只调整链接，原始记录和测试结果保持。

# Omarchy 4.5.0-3：三款未登记 Agent 的接入实验

实验日期：2026 年 12 月 2 日

Cline、Aider 和 mini-SWE-agent 均已完成从独立部署到 Omarchy 统一终端入口的接入。三款客户端在全新配置目录中启动，经入口适配后打开真实 Foot 窗口，并通过带初始提示词的任务验证。Omarchy 两份入口脚本的隔离副本合计产生 `+17/-2` 的补丁；实际准备工作还包括运行时、启动包装器和客户端配置。

本次使用真实客户端与本地合成模型接口，实际检查启动、参数传递、模型请求响应和工具动作。接口返回固定文本与固定工具调用，结果用于比较接入流程和适配工作。

## 1. 候选与实测结果

选取 Cline、Aider、mini-SWE-agent，覆盖独立二进制 CLI、Python 编程助手和可执行命令的轻量 Agent 三种接入对象。[官方项目及安装资料见文末](#sources)。

实验开始时，三个命令均未安装，也未出现在当前版本的 `omarchy-default-agent` 名称名单中。分别执行原版默认选择命令，三者均返回用法说明和退出码 1。这里的接入差异以本机 Omarchy 4.5.0-3 的原生入口为依据。

| 对象 | 实际版本 | 本次部署 | 原版入口 | 适配后的桌面窗口 | 统一入口任务 |
| --- | --- | --- | --- | --- | --- |
| Cline | 3.0.76 | 官方 npm Linux x64 平台二进制 | 拒绝名称，退出码 1 | 进入 Cline 主界面 | 返回标记，退出码 0 |
| Aider | 0.86.2 | 独立 Python 3.12.16；108 个 wheel 包，含自身 | 拒绝名称，退出码 1 | 进入 `ask>` 提示符 | 返回标记，退出码 0 |
| mini-SWE-agent | 2.4.6 | 复用独立 Python 3.12.16；72 个 wheel 包，含自身 | 拒绝名称，退出码 1 | 进入任务输入界面 | 完成工具动作，状态 `Submitted`，退出码 0 |

共同返回标记为 `OMARCHY_PROTOCOL_OK`。实测还向三者传入包含中文、空格、单双引号、前导 `-` 和字面量 `$(...)` 的提示词，记录的实际参数均与输入一致。

证据：[起始环境](../../legacy/agent-onboarding-from-zero-20261202-01/b01-inventory.json)、[三款集成结果](../evidence/3786af5b1bb3-integration-results.json)、[完整命令与输出](2582bb95-complete-commands-and-output.md)。

## 2. 实际接入链路

三个实验均从新建的安装目录、HOME、配置目录和工作目录开始。发布包先在宿主机下载并核对摘要，再传入虚拟机解包。Cline 使用 npm 完整性校验，Python wheel 使用 PyPI 提供的 SHA-256；传输后再次校验部署内容。

```text
官方发布包
    |
    v
校验包完整性 --> 独立部署 CLI / Python 依赖
    |
    v
全新配置目录 --> 首次启动 --> 配置本地模型接口
    |
    v
omarchy-default-agent 副本
    +-- 增加名称映射
    +-- 写入实验默认 Agent
    |
    v
omarchy-agent 副本
    +-- 映射各客户端的交互启动参数
    +-- 映射初始提示词参数
    |
    v
原生 omarchy-launch-tui
    --> uwsm-app --> xdg-terminal-exec --> Foot
    --> 实验启动包装器 --> 真实 Agent CLI
```

启动包装器恢复每款客户端的独立 HOME、PATH、PYTHONPATH 和模型配置，使桌面启动后的进程继续使用对应实验环境。共享记录程序同时保存真实 argv 和终端日志。

桌面测试由默认选择入口拉起窗口；带提示词测试通过适配后的 `omarchy-agent --inline --prompt` 执行。两条路径分别核对界面启动和任务参数传递。

## 3. 三款客户端分别完成了哪些操作

### Cline：独立二进制部署，显式映射交互模式

1. 下载并校验 `@cline/cli-linux-x64` 3.0.76，解包独立二进制。
2. 在新建 HOME 中执行版本、帮助和首次任务检查，版本输出为 `3.0.76`。
3. 首次任务自动选择默认免费 provider，在本次隔离网络环境中超时结束。随后执行 `cline auth`，配置本地兼容接口、模型名和合成测试 key。
4. 配置命令使用 `--provider openai`，客户端保存的 provider 名称为 `openai-compatible`。
5. 在 Omarchy 副本中登记 `cline`。无提示词时映射为 `cline --plan --tui`，带提示词时映射为 `cline --plan -- "$PROMPT"`。
6. 通过默认选择入口启动真实窗口，关闭首次出现的介绍弹窗后进入主界面；通过统一任务入口取得返回标记。
7. 收尾检查发现首次任务留下实验 Hub，核对 PID、命令行和工作目录后发送正常终止信号，确认进程退出。

该平台包本身可以直接执行，本次部署没有额外安装 Node 或 Bun。接入需要处理交互参数、provider 配置以及后台 Hub 的生命周期。

![Cline 经 Omarchy 入口启动后的真实主界面](../../../../../evidence/reviewed-images/case-04.png)

证据：[版本](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/cline-version.json)、[首次任务](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/cline-no-auth.json)、[接口配置](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/cline-integrated-auth.json)、[桌面启动](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/cline-integrated/desktop-launch.json)、[Hub 收尾](../../legacy/agent-onboarding-from-zero-20261202-01/b16-owned-hub-shutdown.json)。

### Aider：先满足 Python 版本要求，再配置模型与入口

1. 核对包要求为 Python `>=3.10,<3.13`；本机系统 Python 为 3.14.8。
2. 部署独立 Python 3.12.16，解包经过校验的 108 个 wheel 包到 Aider 专用依赖目录；执行版本与帮助检查。
3. 使用全新配置运行首次任务。缺少 key 时输出 `AuthenticationError`，该次 CLI 退出码为 0。
4. 配置本地模型接口后，任务取得返回标记。首次运行同时尝试获取远程模型价格元数据，产生网络错误输出。
5. 在后续全新集成环境中，采用依赖包自带的价格元数据文件初始化 Aider 缓存；创建 `.aider.conf.yml`，设置模型、接口和 `ask` 模式。
6. 在 Omarchy 副本中登记 `aider`，将初始提示词映射为 `--message=TEXT`；由包装器恢复独立解释器与依赖路径。
7. 经默认选择入口进入 `ask>` 界面；集成任务返回标记、退出码 0，输出中不再出现前述元数据获取错误。

Aider 的额外准备集中在解释器兼容和依赖配置。首次鉴权失败而退出码仍为 0 的记录，也使验收增加了实际接口请求与返回内容核对。

![Aider 经 Omarchy 入口启动后的真实 ask 界面](../../../../../evidence/reviewed-images/case-05.png)

证据：[Python 版本](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/python312-version.json)、[缺少鉴权配置时的输出](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/aider-no-auth.json)、[首次接口任务](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/aider-local-protocol.json)、[集成配置](../../legacy/agent-onboarding-from-zero-20261202-01/referenced-evidence/aider-integrated-home-.aider.conf.yml)、[集成任务复测](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/aider-adapted-inline.json)。

### mini-SWE-agent：补齐首次配置，核对动作与提交状态

1. 将 72 个 wheel 包部署到单独依赖目录，复用实验中的 Python 3.12.16，执行帮助检查。
2. 首次启动进入模型和 key 配置向导；该次输入流结束后，程序输出 `Aborted` 并以退出码 1 结束。
3. 按客户端提供的手动配置方式创建 `.env`，写入已配置标记、模型名和合成测试 key。
4. 保留内置 `mini.yaml` 模板，叠加本地 `fixture-config.yaml`，指定接口、实验工作目录和三步上限。
5. 在 Omarchy 副本中登记 `mini`，同时接受 `mini-swe-agent` 别名；初始任务映射为 `--task=TEXT --exit-immediately`。
6. 经默认选择入口进入任务输入界面，再通过统一入口实际执行本地接口返回的两步命令。
7. 核对第一步 stdout、完整轨迹及最终 `Submitted` 状态，CLI 退出码为 0。

实际执行的两步动作为：

```bash
printf 'OMARCHY_PROTOCOL_OK\n'
echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
```

第一步返回标记和退出码 0。第二步输出完成标记，触发客户端的提交协议。交互日志中的 `returncode: -1 / action was not executed` 是提交过程中生成的占位观察记录；结合执行器源码与轨迹核对，最终状态为 `Submitted`。

![mini-SWE-agent 经 Omarchy 入口启动后的真实任务输入界面](../../../../../evidence/reviewed-images/case-06.png)

证据：[首次向导](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/mini-first-wizard.json)、[任务配置](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/mini-integrated/fixture-config.yaml)、[完整执行轨迹](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/cases/mini-integrated/home/.config/mini-swe-agent/last_mini_run.traj.json)、[执行器源码快照](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/upstream-source/mini-local.py)、[交互层源码快照](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/upstream-source/mini-interactive.py)。

## 4. 相比已支持 Agent，增加的工作在哪里

前一轮 OpenCode 1.19.6 实验已验证：配置好客户端后，可以直接复用当前 Omarchy 的名称登记与启动参数映射，入口源码改动为 0。本次三款需补充这两部分，再处理各自的运行环境与首次配置。

| 工作项 | 已登记的 OpenCode 对照 | 本次三款新增 Agent |
| --- | --- | --- |
| 部署客户端、配置模型 | 需要 | 需要；依赖准备因客户端而异 |
| 名称登记 | 复用现有分支 | 每款增加 1 行映射 |
| 启动与提示词映射 | 复用现有分支 | 每款增加 4 行启动分支 |
| 共用终端启动链 | 直接复用 | 直接复用 |
| 本次 Omarchy 补丁 | 0 | 两个脚本合计 `+17/-2`，净增 15 行 |
| 实验运行环境 | 独立客户端和配置 | 3 个包装器、各自配置及共享环境恢复程序 |
| 验收记录 | 界面、参数与接口结果 | 界面、参数与接口结果；mini 另核对动作轨迹 |

两个脚本补丁中的 15 行净增来自三款名称映射和启动分支；另有 2 行帮助列表替换。实际适配工作还包含下载校验、Python 运行时选择、依赖部署、模型配置和问题复测。

启动分支的实际补丁为：

```bash
cline)
  command=(cline --plan)
  if [[ -n ${prompt:-} ]]; then command+=(-- "$prompt"); else command+=(--tui); fi
  ;;
aider)
  command=(aider)
  [[ -n ${prompt:-} ]] && command+=("--message=$prompt")
  ;;
mini)
  command=(mini)
  [[ -n ${prompt:-} ]] && command+=("--task=$prompt" --exit-immediately)
  ;;
```

Cline 通过独立的 `--` 分隔提示词；Aider 和 mini 使用 `--参数=值`，将前导连字符保留为参数值的一部分。三者均采用 Bash 数组组装命令，实际 argv 记录保留了完整的中文和特殊字符。

由本次结果可见，对已经提供可执行 CLI 的 Agent，Omarchy 的终端入口适配主要是名称、参数与运行环境的衔接。不同客户端之间，准备和调试工作更多地受依赖、首次配置及进程行为影响。

证据：[前轮接入流程对照](6e5f8c65-integration-workflow-comparison.md)、[名称登记补丁](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/omarchy-default-agent.patch)、[启动参数补丁](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/omarchy-agent.patch)、[环境恢复与记录程序](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/run_agent.py)。

## 5. 交付与收尾状态

本次适配保存在独立实验目录。Omarchy 保持 4.5.0-3，系统中的三个入口脚本及原默认 Agent 配置的 SHA-256 均与实验前一致。实验窗口、本地模型服务和 Cline 实验 Hub 已结束；宿主机与虚拟机之间的实验通信通道也已正常关闭。先前报告保持原样。

虚拟机导出的 146 个证据文件已经逐项核对大小与 SHA-256。详细操作按实际执行顺序记录，保留了首次失败、修复和复测结果。

- [操作清单与证据索引](43927229-operation-checklist-and-evidence-index.md)：按阶段查看做过哪些操作、发生过哪些问题。
- [完整命令与输出](2582bb95-complete-commands-and-output.md)：阶段脚本、全部捕获输出、子命令退出码与执行时间。
- [终端完整会话](6a74678c-complete-terminal-session.md)：六份终端记录及原始日志链接。
- [最终系统完整性核对](../../legacy/agent-onboarding-from-zero-20261202-01/guest-evidence/evidence/final-integrity-completed.json)。
- [导出证据包](../../../../../docs/assets/agent-onboarding-from-zero-20261202-01-expanded-evidence.md)与[逐文件清单](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/guest-evidence/export-manifest.json)。

<a id="sources"></a>

## 官方项目与安装资料

实验版本以本地版本输出和已保存的包元数据为准；以下链接用于查阅项目说明、安装方式与发布包信息。

- Cline：[项目仓库](https://github.com/cline/cline)、[CLI 说明](https://github.com/cline/cline/blob/main/apps/cli/README.md)、[分发方式](https://github.com/cline/cline/blob/main/apps/cli/DISTRIBUTION.md)、[3.0.76 Linux 平台包元数据](https://registry.npmjs.org/@cline%2fcli-linux-x64/3.0.76)。
- Aider：[项目仓库](https://github.com/Aider-AI/aider)、[安装说明](https://aider.chat/docs/install.html)、[0.86.2 包元数据](https://pypi.org/project/aider-chat/0.86.2/)。
- mini-SWE-agent：[项目仓库](https://github.com/SWE-agent/mini-swe-agent)、[快速开始](https://mini-swe-agent.com/latest/quickstart/)、[CLI 用法](https://mini-swe-agent.com/latest/usage/mini/)、[2.4.6 包元数据](https://pypi.org/project/mini-swe-agent/2.4.6/)。
- 独立 Python：[python-build-standalone 项目](https://github.com/astral-sh/python-build-standalone)、[本次实际下载地址与 SHA-256](../../../../../evidence/referenced/experiments/agent-onboarding-from-zero-20261202-01/artifacts/python-manifest.json)。
