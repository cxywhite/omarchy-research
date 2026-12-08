历史实验材料阅读副本：[原文件](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/results/integration-workflow-comparison.md)。本副本只调整链接，原始记录和测试结果保持。

# Omarchy 已支持与新增 Agent 的终端接入对照

实验日期：2026 年 12 月 2 日

在 Omarchy 4.5.0-3 的统一终端入口中，OpenCode 可以直接复用现有的名称登记和启动参数映射。Goose 的真实客户端能够独立运行，但原版入口不接受该名称。在两个脚本的隔离副本中补充登记和参数映射后，Goose 成功完成默认选择、终端启动、初始任务执行和交互会话保留。

## 实验环境与方法

| 项目 | 实际使用的版本或方式 |
| --- | --- |
| 操作系统包 | Omarchy 4.5.0-3 |
| 已登记客户端 | OpenCode 1.19.6，Linux x64 baseline 发布包 |
| 新增客户端 | Goose 1.59.0，Linux x86_64 发布包 |
| 部署方式 | 校验发布包后解压，使用独立测试目录中的客户端和配置 |
| 系统接入入口 | `omarchy-default-agent`、`omarchy-agent`、`omarchy-launch-tui` |
| 接口验证 | 本地合成模型接口，固定返回 `OMARCHY_PROTOCOL_OK` |
| 记录方式 | 命令、标准输出、标准错误、退出状态、HTTP 请求记录、终端原始日志和实机截图 |

两种客户端均使用真实可执行文件。本地接口用于核验请求发送、返回内容显示和启动参数传递。客户端部署完成后，实验通过 Omarchy 的用户安装检测路径进入启动流程，复用统一终端启动器。

## 已支持的 OpenCode：部署客户端后复用原版入口

1. 校验并解压 OpenCode 发布包，确认 `--version` 与 `--help` 的实际输出。
2. 在测试环境中配置本地接口，将客户端接入用户可执行路径。
3. 执行原版 `omarchy-default-agent opencode`。隔离配置写入 `opencode`，原版启动器构造 `opencode --auto`。
4. 执行原版 `omarchy-agent --prompt "任务文本"`。客户端实际收到 `--auto --prompt "任务文本"`。
5. 初始任务出现在输入框中，按回车提交后，界面显示 `OMARCHY_PROTOCOL_OK`。

OpenCode 的直接命令行请求与独立复跑均以退出码 0 完成。其 Omarchy 入口适配改动为 0。

## 新增 Goose：先复现拒绝，再补充两处适配

原版默认选择入口返回用法说明并以退出码 1 结束。在隔离默认配置中填入 `goose` 后，原版启动器输出：

```text
Unsupported default agent: goose
```

这两个结果分别对应名称登记和启动命令映射。因此，实验在两个脚本的副本中进行局部修改。

默认选择脚本增加一条映射：

```bash
goose) agent="goose"; name="Goose" ;;
```

启动脚本增加七行分支：

```bash
goose)
  if [[ -n ${prompt:-} ]]; then
    command=(goose run --interactive --text "$prompt")
  else
    command=(goose session)
  fi
  ;;
```

适配后的默认选择入口写入 `goose` 并启动真实的 `goose session`。首次交互中选择不分享匿名使用数据后，会话进入输入状态。带任务启动时，统一入口将任务映射为 `goose run --interactive --text "任务文本"`，界面显示固定回包，并继续接受后续输入。

Goose 的直接命令行请求与独立复跑均以退出码 0 完成；交互会话通过 EOF 正常退出，终端记录的退出码为 0。

## 接入流程与实际改动量

下面的流程图对应本次已执行的终端接入路径：

```text
OpenCode
  release package + isolated configuration
      |
      v
  native default-agent registry
      |
      v
  native agent launcher
  opencode --auto [--prompt TEXT]
      |
      v
  shared terminal launcher --> actual OpenCode UI


Goose
  release package + isolated configuration
      |
      v
  default-agent copy: add name mapping
      |
      v
  agent launcher copy: add argument mapping
  goose session
  goose run --interactive --text TEXT
      |
      v
  shared terminal launcher --> actual Goose UI
```

| 对比项 | OpenCode | Goose |
| --- | --- | --- |
| 原版名称登记 | 已有 | 原版拒绝；副本增加一条映射 |
| 原版启动参数映射 | 已有 | 副本增加七行分支 |
| Omarchy 适配文件数 | 0 | 2 |
| 适配补丁统计 | 0 | 新增 10 行、删除 2 行 |
| 补丁内容 | 复用原版实现 | 8 行新增运行分支代码；另替换 2 行帮助说明 |
| 初始任务行为 | 填入输入框，回车提交 | 执行任务后保留交互模式 |
| 直接 CLI 接口验证 | 返回固定标记，退出码 0 | 返回固定标记，退出码 0 |
| 独立复跑 | PASS | PASS |

改动量按 Omarchy 适配源文件统计。发布包获取、隔离配置和日志采集属于两组实验的共同准备工作。本次结果表明，对于已经部署好的 CLI 客户端，新增接入工作集中在名称登记、启动命令和任务参数的对应关系。

## 证据与来源

- [完整命令与输出](532d724f-complete-commands-and-output.md)
- [实机并排结果截图](../../../../../evidence/reviewed-images/case-09.png)
- [默认选择脚本补丁](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/guest-evidence/omarchy-default-agent.patch)
- [启动脚本补丁](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/guest-evidence/omarchy-agent.patch)
- [原版默认选择脚本快照](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/guest-evidence/originals/omarchy-default-agent)
- [原版启动脚本快照](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/guest-evidence/originals/omarchy-agent)
- [原系统文件完整性核对](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/guest-evidence/final-integrity.json)
- [OpenCode 1.19.6 Linux 发布包](https://registry.npmjs.org/opencode-linux-x64-baseline/-/opencode-linux-x64-baseline-1.19.6.tgz)
- [Goose 1.59.0 Linux 发布包](https://github.com/aaif-goose/goose/releases/download/v1.59.0/goose-x86_64-unknown-linux-gnu.tar.gz)
- [Goose 1.59.0 发布附件与校验信息](https://github.com/aaif-goose/goose/releases/expanded_assets/v1.59.0)

实验结束时，三个原版 Omarchy 脚本与原默认 Agent 配置的 SHA-256 均与实验前一致。系统包保持 4.5.0-3，测试会话和临时接口服务已结束。
