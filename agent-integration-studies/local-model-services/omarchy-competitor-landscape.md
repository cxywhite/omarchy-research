# Omarchy 竞品版图与分层对照报告

## 1 为什么做

前期研究把 AIOS、Agno AgentOS、Ollama 和 LM Studio 分别放在请求运行时、工作流服务和模型运行时层。这个分层是正确的，但“网上没有与 Omarchy 类似的竞品”已经不符合 2026 年 12 月的公开产品状态。

本报告选取三类与 Omarchy 多个能力面重叠的系统产品：Olares 已经把本地模型引擎、统一模型 Router、Agent 客户端和系统 Agent 放进个人云操作系统；Bluefin 已经把本地推理和 Agent 工具放进 Linux 产品族；KORA 公布了把本地模型、云端模型、记忆、上下文和硬件协同放进 AI 原生 Linux 的路线。它们与 Omarchy 的形态不同，可以作为系统级近邻对照候选，而不是同构替代品或已经确认的直接市场竞品。

本报告回答两个问题：

1. 哪些项目可以与 Omarchy 做同层比较。
2. 后续实验怎样区分操作系统、模型运行时和 Agent 运行时，避免把不同层次合成一个排名。

## 2 比较方法

在线产品状态按 2026-12-08 的官方文档核对。比较使用七个能力面：

| 能力面 | 观察内容 |
| --- | --- |
| 系统形态 | 桌面 Linux、个人云、设备操作系统或应用服务 |
| 本地模型 | 模型下载、引擎、硬件选择、服务生命周期和 API |
| Agent 客户端 | 安装、启动、模型连接、工具和系统能力接入 |
| 本地与云端路由 | provider、模型选择、访问控制、配额和用量 |
| 会话与记忆 | 会话由系统、客户端还是应用运行时管理 |
| 系统资源 | systemd/cgroup、容器、GPU、CPU、I/O 和内存策略 |
| 运维闭环 | 更新、回退、日志、诊断和故障恢复 |

公开产品定位和本地固定版本实验分开使用。在线文档说明“当前产品提供什么”；现有 Omarchy 源码、生成配置和真实部署记录说明“本研究实际测到了什么”。

## 3 实际结果：存在系统级近邻对照候选，但没有单一同构产品

### 3.1 Olares：系统服务层重叠较多的个人云近邻对照

Olares 是基于 Kubernetes 的个人云操作系统，源码公开，官方称其为开源项目。根仓库同时包含 AGPL-3.0 `LICENSE` 与另一份 `LICENSE.md`；后者把使用限定为内部业务用途或非商业、个人用途，并只允许免费、非商业分发。因此许可证必须按具体组件和适用文件核对，不能把整个项目简单标成单一标准开源许可证。

Olares Engine Base 统一管理本地推理引擎，官方列出的后端包括 llama.cpp、Ollama、vLLM、SGLang 和 Strata。Olares Router 同时连接本地模型与外部 provider，提供 OpenAI 兼容接口、访问控制、配额和用量记录。官方应用模板已经覆盖 Codex CLI 和 OpenCode；Agent Skills 由系统统一存储和分发；Lares 作为第一方 Agent，可以调用系统服务和用户安装的应用。

```text
Olares 应用 / Codex / OpenCode / Lares
                 |
                 v
        Olares Router
   本地模型 + 云端 provider + 工具
                 |
                 v
         Engine Base
 llama.cpp / Ollama / vLLM / SGLang
                 |
                 v
 Kubernetes 个人云与设备资源
```

Olares 与 Omarchy 值得做分层近邻比较的是：相同本地模型如何登记和启动、官方 OpenCode 模板覆盖哪些连接流程、同一应用如何在本地和云端 provider 间选择、凭据与用量如何管理、系统 Agent 能调用哪些操作系统能力。两者的主要形态差异是 Olares 面向浏览器与个人云，Omarchy 面向本机 Linux 桌面和终端 Agent；这里的功能重叠不代表市场意义上的直接竞品关系。

### 3.2 Bluefin：桌面 Linux 形态的近邻对照

截至 2026-12-08，官方镜像目录列出 Bluefin、Bluefin Classic 和 Utah，并将 Bluefin 标为 stable。Bluefin 的构建源码仓库仍名为 `projectbluefin/dakota`；Bluefin Classic 由 `ublue-os/bluefin` 发布，基于 Fedora Silverblue；Utah 基于 Fedora Hummingbird，仓库将其标为 pre-alpha。旧 `projectbluefin/bluefin` 仓库已于 2026-09-26 归档，旧 `bluefinctl` 仓库也已归档并明确说明不再随镜像交付。

Bluefin 当前 AI 文档以 Goose 为主要 Agent，本地模型路径使用 `llmman` 或 Docker Model Runner，并提供 OpenAI 兼容端点。AI 文档还描述 OpenCode 等 CLI 的安装路径；实验时应把“可安装客户端”与发行版实际完成的系统级接入分别记录。旧 `bluefinctl` 的控制职责已由 ChairLift 接替，历史 Agent Mode 流程不再代表当前镜像实现。

```text
Bluefin 产品族
  Bluefin         -> projectbluefin/dakota（stable production）
  Bluefin Classic -> ublue-os/bluefin（Fedora Silverblue）
  Utah            -> Fedora Hummingbird（pre-alpha）
                    |
                    v
        选定镜像中的当前 AI 组件
        Goose / 其他 Agent 客户端
                    |
             +------+------+
             v             v
          llmman   Docker Model Runner
             \             /
              +-----------+
                    |
                    v
          OpenAI 兼容本地模型端点
```

Bluefin 与 Omarchy 的实验必须固定具体产品线、镜像版本、实际模型引擎和 Agent 客户端，再比较本地模型首次启用、Agent 获取系统信息、更新后配置保持和资源服务归属。不能把旧 Bluefin/`bluefinctl` 的功能自动扩展到 Dakota 或 Utah。Omarchy 还需要单独验证它的硬件感知模型目录、临时客户端 overlay、本地与云端模型面板、模型资源优先级和跨客户端用量统计是否减少更多人工配置。

### 3.3 KORA：AI 原生操作系统路线的后续观察对象

KORA 的官方定位是面向“intelligence”的操作系统，强调模型、记忆、上下文、应用和芯片之间的系统级协同，并采用本地优先、需要时调用前沿云模型的混合路径。其官网将产品描述为面向 AI 原生 PC 的路线；本报告不据此指定可部署日期。

KORA 与 Omarchy 都把问题放在模型与操作系统、硬件和应用的协同，而不是单独做聊天应用。KORA 当前没有可用于本轮对照的公开 PC 镜像，因此进入架构和产品路线观察，不进入部署耗时和真实 Agent 工具调用排名。本次核验的官网入口未关联可供本轮复核的完整源码仓库或许可证；这只描述本次核验范围内的公开入口。

### 3.4 主流相邻产品仍然必须保留

系统级近邻对照候选不能替代成熟组件基线。下面这些项目各自负责一层，是解释 Omarchy 工程增量所必需的对照：

| 项目 | GitHub | 开源状态 | 实际负责的层 | 对照价值 |
| --- | --- | --- | --- | --- |
| llama.cpp | [`ggml-org/llama.cpp`](https://github.com/ggml-org/llama.cpp) | 开源，MIT | GGUF 模型推理、服务接口和多硬件后端 | 作为手工部署基线，分离推理引擎能力与 Omarchy 系统编排增量 |
| Ollama | [`ollama/ollama`](https://github.com/ollama/ollama) | 开源，MIT | 本地模型下载、运行、OpenAI 兼容接口和工具调用 | 衡量 Omarchy 模型目录、生命周期和 Agent overlay 相比成熟模型运行时增加了什么 |
| LM Studio | 可核验的开源组件仓库：[`lmstudio-ai/lms`](https://github.com/lmstudio-ai/lms)、[`lmstudio-ai/lmstudio-js`](https://github.com/lmstudio-ai/lmstudio-js) | 两个仓库分别声明其许可证；这些组件仓库本身不能确定桌面应用本体的源码开放状态 | 桌面模型管理、本地 API、OpenAI 兼容服务和 Codex 接入 | 衡量图形化本地模型服务连接 Agent 的工作量 |
| NVIDIA DGX OS | 本报告核验的相关仓库：[`NVIDIA/deepops`](https://github.com/NVIDIA/deepops)，用于部署与参考；未据此断言产品源码仓库不存在 | 混合交付：Ubuntu 基础组件与 NVIDIA 软件栈分别按其适用许可证管理 | NVIDIA 硬件驱动、容器和 AI 系统软件交付 | 比较硬件专用 AI 系统如何管理驱动与计算栈，不比较个人桌面 Agent 会话 |
| RHEL AI | 当前推理上游：[`vllm-project/vllm`](https://github.com/vllm-project/vllm)；当前模型优化上游：[`vllm-project/llm-compressor`](https://github.com/vllm-project/llm-compressor)；历史 InstructLab 上游：[`instructlab/instructlab`](https://github.com/instructlab/instructlab)；历史开发预览：[`RedHatOfficial/rhelai-dev-preview`](https://github.com/RedHatOfficial/rhelai-dev-preview) | 通过 Red Hat 商业订阅交付和支持；核心栈包含开源组件，第三方组件沿用各自许可证，不能把商业订阅直接等同于闭源 | 可启动 bootc AI 系统镜像、Red Hat AI Inference（基于 vLLM）和 Model Optimization Toolkit | 比较企业模型推理、优化与系统镜像管理 |
| AIOS | 内核：[`agiresearch/AIOS`](https://github.com/agiresearch/AIOS)；SDK：[`agiresearch/Cerebrum`](https://github.com/agiresearch/Cerebrum)；服务端：[`agiresearch/AIOS.Server`](https://github.com/agiresearch/AIOS.Server)；Rust 实验实现：[`AIOS/aios-rs`](../../source-snapshots/aios/retrieved-e5c3c527f187/aios-rs/README.md) | AIOS 与 Cerebrum 源码公开，但根 `LICENSE` 文件为空；AIOS.Server 为 MIT；AIOS 仓库内 `aios-rs` 子目录的 README 声明 Apache-2.0 | Agent 的模型、工具、记忆、存储请求和调度 | 比较请求层调度与上下文管理，不替代 Linux 发行版 |
| Agno AgentOS | 官方产品文档：[AgentOS](https://docs.agno.com/agent-os/introduction)；关联框架仓库：[`agno-agi/agno`](https://github.com/agno-agi/agno) | 关联框架仓库中的 Agno 核心包声明 Apache-2.0；该仓库许可证不自动代表 AgentOS 全部交付内容 | Agent、工作流、会话、记忆和运行记录服务 | 比较应用服务层的会话和工作流，不替代桌面系统 |

因此，准确结论不是“Omarchy 没有竞品”，而是：

```text
系统级近邻对照候选：Olares、Bluefin 各具体产品线
AI 原生 PC 路线观察对象：KORA
模型运行时基线：Ollama、LM Studio、llama.cpp
请求与工作流基线：AIOS、Agno AgentOS
AI 系统软件基线：DGX OS、RHEL AI
```

## 4 与 Omarchy 的能力边界对照

本报告区分四种状态：`开源`表示核心源码公开且有明确开源许可证；`混合`表示开源基础与闭源、专有或商业组件共同交付；`源码公开但许可未明确或存在冲突`表示可以读取代码，但不能把整个项目归入单一标准开源许可证；`官网未关联完整核心源码`表示本次审计没有从官方入口找到可复核的完整核心实现。

| 维度 | Omarchy | Olares | Bluefin | KORA |
| --- | --- | --- | --- | --- |
| 主要形态 | Arch/Hyprland 个人桌面 | Kubernetes 个人云 | Bluefin、Bluefin Classic、Utah 三条 Linux 产品线 | 计划中的 AI 原生 PC OS |
| GitHub | [`omacom/omarchy`](https://github.com/omacom/omarchy) | [`beclab/Olares`](https://github.com/beclab/Olares) | [`projectbluefin/dakota`](https://github.com/projectbluefin/dakota)、[`ublue-os/bluefin`](https://github.com/ublue-os/bluefin)、[`projectbluefin/utah`](https://github.com/projectbluefin/utah) | 本次核验的官网入口未关联可复核的完整核心仓库 |
| 源码与许可 | 开源，MIT | 源码公开；根 `LICENSE` 为 AGPL-3.0；根 `LICENSE.md` 仅允许内部业务或非商业、个人使用，并限制为免费、非商业分发，需按组件核对 | Dakota 构建仓库为 MIT；Bluefin Classic、Utah 仓库为 Apache-2.0；ChairLift 为 GPL-3.0-or-later；镜像组件分别适用其许可证 | 本次核验的官网入口未关联可复核的完整核心源码或许可证 |
| 本地模型 | 硬件感知目录、受管服务、临时 Agent 连接 | Engine Base 多引擎和 Router | 当前 AI 文档列出 llmman 与 Docker Model Runner | 本地优先混合模型路线 |
| Agent 接入 | 统一启动器、Agent 面板、Pi 本地模型路径和多客户端安装 | Codex、OpenCode、Lares、应用模板 | Goose 为当前主要 Agent；其他 CLI 的系统级接入需实测 | 系统服务、推理和 Agent 插件路线 |
| 本地/云端 | 本地模型和云端 provider 选择，用量按推理位置归属 | Router 统一本地模型和外部 provider | 当前公开重点是本地推理与兼容 API | 本地优先，必要时调用云模型 |
| 系统资源 | systemd/cgroup、容器、CPU/I/O/OOM 策略 | Kubernetes 资源和设备管理 | 镜像化系统；服务归属需按具体产品线和镜像核对 | 面向模型与芯片协同的计划能力 |
| 当前可实验性 | 已有固定源码和真实部署证据 | 可安装，适合正式对照 | Bluefin 有 stable production 镜像；Bluefin Classic 可安装；Utah 为 pre-alpha | 当前作为产品路线观察对象，不进入部署实验 |

这张表用于选择实验对象，不作为功能打勾总分。Olares 的 Router 与 Omarchy 的模型选择入口处在相近问题域，但运行位置、客户端协议和会话所有者不同；Bluefin 与 Omarchy 都是桌面 Linux，但模型管理和 Agent 路由的实现边界不同。

## 5 有说服力的正式实验

### 5.1 第一组：同模型部署与生命周期

固定同一 GGUF、硬件预算、上下文、量化和健康检查，比较：

1. Omarchy 受管本地模型路径。
2. Olares Engine Base。
3. 固定 Bluefin 产品名、镜像版本和已安装组件，使用实际提供的 `llmman` 或 Docker Model Runner。
4. 普通 Arch + llama.cpp 手工服务。
5. 普通 Arch + Ollama。

记录配置文件数、有效配置行、命令数、交互判断点、首次健康响应时间、首次模型响应时间、日志入口、正常退出与再次启动步骤。下载等待时间和人工操作时间分开统计。Bluefin 组先记录产品名、镜像标识和实际安装组件，并以这些实测状态定义比较对象。

### 5.2 第二组：同 Agent 客户端接入

OpenCode 作为第一共同客户端，因为 Omarchy 的模型服务可暴露兼容端点，Olares 有官方 OpenCode 模板，Bluefin 当前 AI 文档也提供 OpenCode 安装路径。实验仍要实际测量把 OpenCode 接到选定模型服务和系统能力需要多少配置或适配代码，不能把软件清单、MCP、OpenAI 兼容接口或 Goose 支持直接换算成 OpenCode/Pi 的系统级集成支持。Pi 继续作为 Omarchy 原生本地模型路径的重点客户端；Bluefin 官方清单没有列出 Pi，因此在 Olares、Bluefin 上分别测量它的安装来源、手工 provider 配置和工具调用适配成本。

每组执行：模型选择、普通推理、一次真实工具调用、退出后恢复会话、切换本地/云端 provider。验收以端点日志、客户端状态和工具产生的独立文件三处一致为准。

### 5.3 第三组：路由、会话与凭据所有权

建立确定性的本地端点 L 和云端端点 C，执行以下状态序列：

```text
L1 新建本地会话
 -> L2 恢复本地会话
 -> C1 切换云端 provider
 -> C2 恢复云端会话
 -> L3 返回原本地会话
```

逐步记录路由命中、会话 ID、上下文 canary、工具状态、凭据读取位置、用量归属和配置写入。该实验可以直接比较 Omarchy 的启动路由、Olares Router 和各客户端自身会话管理之间的边界。

### 5.4 第四组：系统资源与故障恢复

模型必须运行在被测系统内部。分别制造 CPU、I/O 和可恢复内存竞争，至少预热一次、正式五轮交错执行。报告前台延迟和吞吐、模型 token/s、后台完成量、总工作量、cgroup/容器实际属性和恢复动作。

故障用例包括端点不可达、错误模型 ID、上下文声明不匹配、SSE 分帧异常和空会话恢复。每项记录根因位于实验脚本、操作系统、Agent 客户端、模型运行时还是虚拟化基础设施，并通过单变量修复复测闭环。

## 6 Omarchy 增加了什么、沿用了什么

Omarchy 沿用 Linux、systemd、Podman、OpenAI 兼容接口和上游 Agent 客户端。它的工程增量是把这些组件编排成个人桌面的系统工作流：按硬件选择模型、生成受限服务、为本次 Agent 启动注入连接、分配前后台资源、记录本地与远端用量，并把系统知识和事件交给 Agent。

Olares 的当前产品资料显示“系统级本地模型 Router + 多 Agent 客户端 + Skills”已经形成可部署路径。Bluefin 的当前产品族与 AI 文档显示“Linux 工作站 + 本地推理 + Agent 工具”也不是 Omarchy 单独覆盖的方向。Omarchy 后续最需要用实验回答的，不是功能列表是否存在，而是它在相同模型和相同客户端下能减少多少接入工作、是否更准确地管理本地与云端路由、系统资源策略带来多少前台收益，以及这些收益让后台模型付出多少代价。

## 7 官方来源

- Omarchy：[官方手册](https://learn.omacom.io/2/the-omarchy-manual)、[4.6 发布说明](https://omarchy.org/4.6/)、[MIT 许可证](../../source-snapshots/omarchy/retrieved-717ba1949502/LICENSE)
- Olares：[系统概览](https://www.olares.com/docs/manual/overview)、[版本记录](https://www.olares.com/docs/manual/release-notes)、[Agent 与 Router](https://www.olares.com/blog/olares-1-12-7/)、[Router](https://www.olares.com/docs/use-cases/olares-router)、[Engine Base](https://www.olares.com/docs/use-cases/llm-base-apps)、[OpenCode](https://www.olares.com/docs/use-cases/opencode)、[Codex CLI](https://www.olares.com/docs/use-cases/codex-cli)、[AGPL-3.0 `LICENSE`](../../source-snapshots/olares/retrieved-8486a10c4393/LICENSE)、[含附加限制的 `LICENSE.md`](../../source-snapshots/olares/retrieved-a1dc9dfdf26a/LICENSE.md)
- Bluefin：[镜像目录与产品状态](https://docs.projectbluefin.io/images/)、[AI 与本地模型](https://docs.projectbluefin.io/ai/)、[Bluefin 构建仓库与 MIT 许可证](https://github.com/projectbluefin/dakota)、[Bluefin Classic](https://docs.projectbluefin.io/classic/)、[Bluefin Classic 仓库与 Apache-2.0 许可证](https://github.com/ublue-os/bluefin)、[Utah 仓库与 Apache-2.0 许可证](https://github.com/projectbluefin/utah)、[ChairLift 与 GPL-3.0-or-later 许可证](https://github.com/projectbluefin/chairlift)、[已归档的旧 Bluefin 仓库](https://github.com/projectbluefin/bluefin)、[已归档且不再交付的 bluefinctl](https://github.com/projectbluefin/bluefinctl)
- KORA：[官方产品页](https://kora.fun/)
- llama.cpp：[官方仓库](https://github.com/ggml-org/llama.cpp)、[MIT 许可证](../../source-snapshots/llama.cpp/retrieved-94f29bbed6a2/LICENSE)
- Ollama：[官方仓库与集成入口](https://github.com/ollama/ollama)、[MIT 许可证](../../source-snapshots/ollama/retrieved-5934ed2ce0d1/LICENSE)、[导入 GGUF](https://docs.ollama.com/import)、[OpenAI 兼容接口](https://docs.ollama.com/openai)、[工具调用](https://docs.ollama.com/capabilities/tool-calling)
- LM Studio：[开发者文档](https://lmstudio.ai/docs/developer)、[桌面应用条款](https://lmstudio.ai/app-terms)、[`lms` MIT 许可证](../../source-snapshots/lms/retrieved-caf8c6e6782b/LICENSE)、[OpenAI 兼容 API](https://lmstudio.ai/docs/developer/openai-compat)、[Codex 接入](https://lmstudio.ai/docs/developer/core/agents/codex)
- NVIDIA DGX OS：[DGX OS 7 用户指南](https://docs.nvidia.com/dgx/dgx-os-7-user-guide/introduction.html)、[第三方与专有许可说明](https://docs.nvidia.com/dgx/dgx-os-7-user-guide/licenses.html)
- Red Hat Enterprise Linux AI：[3.5 产品文档](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux_ai/3.5)、[3.5 发布说明](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux_ai/3.5/html/release_notes/index)、[产品与订阅说明](https://access.redhat.com/products/red-hat-enterprise-linux-ai/)
- AIOS：[AIOS 官方仓库](https://github.com/agiresearch/AIOS)、[AIOS 空许可证文件](../../source-snapshots/aios/retrieved-01ba4719c80b/LICENSE)、[Cerebrum 官方仓库](https://github.com/agiresearch/Cerebrum)、[Cerebrum 空许可证文件](../../source-snapshots/cerebrum/retrieved-01ba4719c80b/LICENSE)、[AIOS.Server MIT 许可证](../../source-snapshots/aios.server/retrieved-dc40a1a6bdb4/LICENSE)、[aios-rs 子目录及 Apache-2.0 声明](../../source-snapshots/aios/retrieved-e5c3c527f187/aios-rs/README.md)
- Agno AgentOS：[官方介绍](https://docs.agno.com/agent-os/introduction)、[Apache-2.0 许可证](../../source-snapshots/agno/retrieved-ced3370bfb5f/libs/agno/LICENSE)

