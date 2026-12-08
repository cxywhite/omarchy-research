# Omarchy 的硬件感知模型目录：让本地模型按机器自动选型

## 结论

Omarchy 在普通 Arch Linux 之上增加了一层自己编写的**本地模型选型与部署策略**。用户执行 `omarchy models use best text` 后，系统会读取本机内存和 GPU，选择这个硬件类别下经过实测的模型，检查推理运行时是否支持该 GPU，再选择能够放入当前内存的最大上下文变体。模型权重、推理容器和启动参数都固定到明确版本。

这项能力解决的是本地模型部署中最容易出错的一段工作：**这台机器应该选哪个模型、哪个量化版本、哪个推理后端、开多大上下文，以及运行时需要保留多少桌面内存。** 普通 Arch、Podman 和 llama.cpp 提供底层能力；Omarchy 自己维护硬件分类、推荐顺序、内存适配算法、模型配方和实测记录，并把它们作为 `omarchy-local-ai` 包随系统安装。[源码：[`omarchy-base.packages`](../../source-snapshots/omarchy/58a8c6aec092/install/omarchy-base.packages#L108)，[`README.md`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/README.md#L3)]

这不是新的大模型或新的容器技术。它的独特价值是把分散在硬件查询、模型主页、推理引擎文档和人工试跑中的知识，整理成可校验、可更新、能直接执行的系统目录。

## 1. 普通 Arch 手工部署与 Omarchy 的差别

在普通 Arch 上用 Ollama、llama.cpp 或其他本地推理工具时，用户通常需要自己完成以下判断：

1. 查 GPU 型号、显存或统一内存容量。
2. 在模型仓库里选择模型和量化文件。
3. 判断模型权重、KV Cache 和运行时能否同时放入内存。KV Cache 是模型为上下文保存的中间状态；上下文越长，占用通常越大。
4. 选择 CPU、CUDA、Vulkan 或其他推理后端，并处理驱动和设备映射。
5. 决定上下文长度、并行数、采样参数和服务端口。
6. 实际启动后再观察加载失败、内存不足或速度过慢的问题。

Omarchy 把其中前五步变成目录和算法：

```text
普通 Arch / 手工 Ollama

查硬件 → 搜模型 → 猜量化与上下文 → 选运行时 → 试跑 → 失败后重新选择
  用户负责全部判断

Omarchy

查硬件 → 匹配推荐类别 → 验证运行时 → 选择能放下的最大变体 → 启动
              ↑                 ↑
          实测目录约束       内存算法约束
```

因此，Omarchy 的改进不是“多装了一个模型启动器”，而是建立了**机器硬件—模型—推理运行时—实测结果**之间的固定关系。系统指南也把该能力作为 Agent 使用入口，提示用户用 `omarchy models use best text` 设置本机推荐文本模型。[源码：[`system.md`](../../source-snapshots/omarchy/58a8c6aec092/default/agents/skills/omarchy/system.md#L86)]

## 2. 五层目录怎样关联

这里的“目录”不是文件夹列表，而是系统可读取的模型知识库。四类 TOML 文件和一段选择引擎共同工作：

```text
机器探测 machine_profile()
  │  得到 GPU family、统一/独立内存、RAM/VRAM class
  ▼
best.toml
  │  当前硬件类别的候选模型，按推荐顺序排列
  ▼
recipes/<model>.toml
  │  权重版本、上下文变体、峰值内存、参数、所需 runtime
  ▼
runtimes/<runtime>.toml
  │  容器镜像摘要、GPU 支持、设备、启动命令、健康检查
  ▼
rootless Podman 服务

measurements/<model>-<gpu>.toml
  ├─ 约束：该 GPU 类别是否有资格推荐这个 recipe
  └─ 展示：加载时间、首字延迟、prefill、decode、内存观测值
```

**Recipe（模型配方）**描述“运行哪个模型以及怎样运行”，包括固定的 Hugging Face 权重 revision、量化文件、上下文变体、峰值内存和采样参数。**Runtime（推理运行时）**描述“用什么程序承载这个模型”，包括固定摘要的容器镜像、支持的 GPU、启动命令、设备映射和健康检查。**Measurement（测量记录）**保存某个 recipe 在某类 GPU 上的真实加载时间、内存和生成速度。[源码：[`README.md`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/README.md#L24)]

Measurement 不参与每次启动时的内存计算。启动时由 runtime 判断“能不能在这块 GPU 上运行”，由 recipe 的 variant 判断“能不能放下”；measurement 用于允许某个模型进入 `best.toml`，并向面板提供实测速度。校验器明确要求：推荐项必须在同一 GPU 类别下存在 `measured` 记录，实验模型和退役模型不能进入推荐列表。[源码：[`agent_local.py`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L1234)，[`agent_local.py`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L1424)]

## 3. 硬件判定与推荐流程

Omarchy 首先把不同厂商的硬件信息转换成统一的机器画像：

- AMD：从 KFD 和 DRM 的 sysfs 节点读取架构、渲染设备、VRAM 和 GTT，并识别统一内存 GPU。
- Intel：只接纳使用 `xe` 驱动的集成 GPU，并按整机 RAM 的 75%估算 GPU 可寻址空间，同时保留桌面空间。
- NVIDIA：调用 `nvidia-smi` 读取名称、显存、CUDA Compute Capability 和设备 UUID。
- 双 DGX Spark：当系统已经记录直连配对时，增加一个双节点虚拟 GPU 类别，使双机 recipe 可以优先于单机 recipe。

“统一内存”表示 CPU 与 GPU 共用整机内存；“独立显存”表示 GPU 使用自己的 VRAM。Omarchy 对前者使用 `ram_class`，对 NVIDIA 独显使用 `vram_class`，避免把“32 GB 整机内存”和“32 GB 独立显存”当作同一种容量。[源码：[`agent_local.py`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L292)，[`agent_local.py`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L329)，[`agent_local.py`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L396)，[`agent_local.py`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L528)]

推荐算法按以下顺序执行：

```text
1. GPU 排序
   双节点 > 独显 > 集显；同类再比较容量

2. 匹配 best.toml
   GPU family + RAM/VRAM class
   当前容量没有专门条目时，继承同 GPU 最近的较小容量类别

3. 按推荐顺序检查 recipe
   runtime 是否支持 GPU 厂商/类别和 CUDA 能力？
      ├─ 否：检查下一个候选
      └─ 是：继续

4. 选择 variant
   从最长上下文开始检查：
   峰值 GPU 内存 <= GPU 可寻址上限
   峰值 RAM + 8 GiB 桌面预留 <= 整机 RAM
      ├─ 满足：返回该模型和变体
      └─ 不满足：检查较小变体或下一个候选
```

“大机器继承较小类别推荐”减少了重复条目：例如同一 GPU 的 192 GB 机器可以继续使用 128 GB 类别经过实测的推荐，除非目录为 192 GB 单独指定更强模型。测试脚本覆盖了最近较小类别继承、最大可用上下文、同上下文下不同内存方案、双机失败后回退单机等路径。[源码：[`agent_local.py`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L1433)，[`agent_local.py`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L1450)，[`engine-test.sh`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L124)]

## 4. 具体示例：Arc B390 32 GB 怎样选到 Inkling 2 Mini

当前 `best.toml` 对 Intel Arc B390、32 GB 统一内存机器的首选文本模型是 `inkling-2-mini-llamacpp`。这个 recipe 提供两个变体：

- 262,144 tokens 上下文：峰值 RAM 29 GiB，GPU 可寻址内存 28 GiB。
- 131,072 tokens 上下文：峰值 RAM 22 GiB，GPU 可寻址内存 21 GiB。

以测量记录中的 Dell XPS 16 为例，整机可用总内存约 30.9 GiB。Intel 路径按约 75% RAM 计算 GPU 可寻址上限，并保留 8 GiB 桌面内存，因此上限约为 `min(30.9 × 0.75, 30.9 - 8) = 22.9 GiB`。

```text
Arc B390 + 30.9 GiB RAM
        │
        ├─ best.toml → Inkling 2 Mini
        │
        ├─ 262K 变体
        │    GPU: 28 > 22.9 GiB       不通过
        │    RAM: 29 + 8 > 30.9 GiB   不通过
        │
        └─ 131K 变体
             GPU: 21 <= 22.9 GiB      通过
             RAM: 22 + 8 <= 30.9 GiB  通过

最终：Inkling 2 Mini，131K 上下文
```

这说明 Omarchy 的“best”不是固定模型别名。它先把硬件分到推荐类别，再根据当前机器的真实内存上限选择具体变体。对于同一个模型，64 GB 机器可以使用 262K 上下文，32 GB 机器自动降到 131K。[源码：[`best.toml`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/best.toml#L65)，[`inkling-2-mini-llamacpp.toml`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/recipes/inkling-2-mini-llamacpp.toml#L31)，[`agent_local.py`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L1395)]

该 recipe 还把两组权重固定到具体 revision：Inkling 2 Mini 的 IQ3_S 量化权重和 DFlash2 草稿模型，并设置 Flash Attention、批大小、视觉投影和草稿解码参数。对应 runtime 使用 rootless Podman 启动 llama-server，通过 Vulkan render node 使用 Intel 或 AMD GPU，镜像固定到 SHA256 摘要，关闭运行时自行联网下载，并用 API key 保护接口。[源码：[`inkling-2-mini-llamacpp.toml`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/recipes/inkling-2-mini-llamacpp.toml#L17)，[`llamacpp-inkling2.toml`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/runtimes/llamacpp-inkling2.toml#L1)]

## 5. Omarchy 自己做了什么，上游提供了什么

### 5.1 Omarchy 自己编写和维护的部分

1. **硬件画像与分类。** 把 AMD、Intel、NVIDIA 和双机硬件统一成 GPU family、RAM/VRAM class 和最大可寻址内存。
2. **推荐算法。** 依次检查硬件类别、runtime 兼容性和 variant 内存，返回第一个适配的推荐模型。
3. **模型目录格式。** 维护 `best.toml`、recipe、runtime、measurement 之间的引用和校验规则。
4. **带桌面预留的内存判断。** 模型峰值之外固定保留 8 GiB，避免推荐模型把桌面工作空间全部占满。
5. **可复现部署信息。** 权重固定到 revision，容器固定到 digest，启动参数、设备、健康检查和 API 映射写入 runtime。
6. **系统入口与包分发。** 目录随 `omarchy-local-ai` Arch 包安装，`omarchy models` 提供统一命令，系统更新后刷新本地面板缓存，不在运行时远程获取目录。
7. **针对 Inkling 2 的运行时优化。** 当前专用镜像包含 Inkling 2 的 llama.cpp 上游改动、Omarchy/Omacom 的 Vulkan 补丁和算子融合移植，并把适合该模型的 DFlash2 参数写入 recipe。[源码：[`README.md`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/README.md#L3)，[`llamacpp-inkling2.toml`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/runtimes/llamacpp-inkling2.toml#L1)]

### 5.2 Linux、Podman 和模型生态提供的部分

- Linux/Arch 提供 `/proc`、sysfs、GPU 驱动、systemd 用户服务、文件系统和包管理基础。
- Podman 是无守护进程的容器工具；Omarchy 使用其 rootless 模式隔离模型服务。
- llama.cpp、Tensorfold、Gufo 等项目提供实际推理能力。
- Mesa/Vulkan、CUDA 和 NVIDIA Container Toolkit 提供 GPU 计算与容器设备支持。
- Hugging Face 和各模型作者提供模型权重、量化版本与许可证。

因此，硬件执行、容器运行和模型推理由上游完成；**Omarchy 的核心增量是让这些能力按照本机硬件自动组成一套经过测量、可直接启动的方案。**

## 6. 已有测量和测试能说明什么

Arc B390 的 measurement 记录了一次完整基准：两次预热后，分别运行短提示、约 38.6K tokens 长提示和代码编辑任务。记录显示模型加载时观测内存为 19.8 GiB，基准期间最低可用内存为 2.8 GiB；短任务 decode 为 29.3 tok/s，长任务 decode 为 25.6 tok/s，编辑任务 decode 为 31.8 tok/s。这里的 `prefill` 是读取输入提示的速度，`decode` 是逐 token 生成回答的速度，`TTFT` 是从请求到首个输出 token 的时间。[证据：[`inkling-2-mini-llamacpp-arc-b390.toml`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/measurements/inkling-2-mini-llamacpp-arc-b390.toml#L1)]

当前 runtime 文件固定的镜像摘要为 `30fa9a...`，Arc B390 measurement 记录的镜像摘要为 `e96bdc...`。因此上述速度数字对应 measurement 中记录的上一镜像构建；当前目录在 runtime 更新后仍需要按仓库规则重新跑该 recipe 的基准。仓库维护说明本身要求：每次更新 runtime 镜像后重测所有使用该 runtime 的 recipe，并让 measurement 记录新镜像。[证据：[`llamacpp-inkling2.toml`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/runtimes/llamacpp-inkling2.toml#L7)，[`inkling-2-mini-llamacpp-arc-b390.toml`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/measurements/inkling-2-mini-llamacpp-arc-b390.toml#L3)，[`README.md`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/README.md#L48)]

本轮只读核对解析了完整快照中的 149 个 TOML 文件、30 个 recipe 和 `best.toml` 的 37 个推荐引用。按源码中的 GPU 类别映射检查后，所有推荐模型均存在对应 recipe，未推荐 experimental/retired recipe，并具有同 GPU 类别的 measurement 引用。引擎测试还覆盖以下关键行为：

1. 大内存机器继承同 GPU 最近较小类别的推荐。
2. 从最长上下文开始选择能够放下的 variant。
3. GPU 峰值超限或 RAM 未保留 8 GiB 时拒绝适配。
4. 双机模型放不下时回退到单机类别。
5. experimental 和 retired recipe 不能进入 `best.toml`。
6. CPU fallback 在同模型的 GPU 构建可用时不抢占推荐。[证据：[`engine-test.sh`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L124)，[`engine-test.sh`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L367)，[`engine-test.sh`](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L2113)]

## 7. 对灵玑 OS 的直接借鉴

灵玑 OS 可以把这一能力拆成四个可独立落地的系统模块：

1. **硬件画像服务。** 输出稳定的 GPU family、统一/独立内存、RAM/VRAM class、驱动和可寻址内存，而不是让每个 Agent 工具分别解析硬件。
2. **模型适配目录。** 用 recipe 保存权重版本、上下文变体、内存峰值和服务参数；用 runtime 保存镜像、设备和健康检查；用 measurement 保存真实机器结果。
3. **基于证据的推荐门槛。** 只有在目标 GPU 类别上有测量记录的模型才能进入推荐列表；更新 runtime 后，旧 measurement 自动标记为需要复测。
4. **真实工具调用验收。** 性能基准之外，为每个推荐文本模型增加 Agent 工具调用用例：模型必须能正确生成工具名、参数并完成一次真实的只读工具调用，才能标记为“Agent 可用”。这能防止只按 tokens/s 选出生成速度快、但工具协议不稳定的模型。

建议的验收链为：

```text
静态目录校验
   ↓
目标硬件能加载且内存满足预留
   ↓
短提示 / 长上下文 / 代码编辑性能
   ↓
真实只读工具调用成功
   ↓
进入该硬件类别的推荐列表
```

这套方案最值得借鉴的地方，是把“模型能启动”提升为“模型在这类硬件上有资源边界、有实测速度、能完成 Agent 工具任务，并且版本可追溯”。