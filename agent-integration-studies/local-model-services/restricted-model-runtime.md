# Omarchy 受限模型运行环境：把本地模型变成可验证、可回退的系统服务

## 1 结论

Omarchy 的核心改进不是发明新的容器隔离技术，也不是修改 llama.cpp 等推理引擎，而是把 Linux、systemd 和 rootless Podman 已有的安全能力组合成一套本地模型运行规则，并让模型目录、硬件选择、密钥、健康检查、Agent 接口和失败恢复共同遵守这套规则。

普通 Arch Linux 可以手工安装 Podman、下载模型并启动推理服务，但系统不会自动决定模型能访问哪些设备、是否允许联网、是否挂载用户目录、接口是否只对本机开放，也不会在每次启动后检查认证和模型身份。Omarchy 将这些选择写入统一引擎：一个模型只有在受限容器中启动、拒绝无密钥请求、接受正确密钥并报告目标模型后，才算完成激活。

这项优化把本地模型服务从“用户启动的普通进程”变成“受限、可检查、失败可恢复的用户级系统服务”。它直接降低三类风险：模型运行时读取工作区或用户文件、接口意外暴露给局域网、更新后的模型服务看似启动但实际没有认证或加载了错误模型。

## 2 普通 Arch 与 Omarchy 的运行流程

**rootless Podman** 是普通用户身份运行的容器引擎。它利用 Linux 用户命名空间把容器中的 root 与主机管理员权限隔开，适合运行不应获得主机管理权限的模型服务。

**Quadlet** 是 Podman 与 systemd 的集成格式。Omarchy 生成 `.container` 和 `.network` 文件，systemd 用户服务据此管理模型的启动、停止、健康状态和会话退出。

普通 Arch 的典型手工流程如下：

```text
用户选择模型与推理引擎
        |
手工下载镜像和权重
        |
手工拼接 podman run / systemd 参数
        |
启动服务
        |
用户自行确认端口、认证、模型和设备是否正确
```

Omarchy 将同一过程固化为受控生命周期：

```text
模型目录匹配硬件、内存和运行配方
        |
主机下载并校验镜像、权重
        |
生成 rootless Podman Quadlet
        |
        +-- 无外网内部网络
        +-- API 只发布到 127.0.0.1
        +-- 根文件系统和 /models 只读
        +-- capabilities 全部删除
        +-- NoNewPrivileges
        +-- 只添加配方声明的 GPU / RDMA 设备
        +-- 密钥通过 Podman secret 注入
        |
systemd 用户服务启动并等待健康探针
        |
        +-- 无密钥请求必须被拒绝
        +-- 正确密钥请求必须成功
        +-- 服务必须报告当前 recipe 对应的模型
        |
成功：记录当前配置              失败：恢复旧 unit 和原运行状态
```

源码依据：[容器单元与网络生成](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2114)、[生命周期说明](../../source-snapshots/omarchy-local-ai/snapshot-7e6/docs/engine.md#L82)。

## 3 六项固定运行规则

### 3.1 模型容器默认不能访问外网

普通模型使用 Podman 内部网络，生成的网络单元带有 `Internal=true`。推理引擎仍可在容器网络内提供接口，但不能借此网络主动访问互联网。Omarchy 先在主机侧下载并校验镜像与权重，模型启动后只负责本地推理。

以 llama.cpp 为例，运行配方还固定加入 `--offline` 和 `--no-webui`。配方的保留参数列表禁止模型 recipe 覆盖联网下载、Web UI、MCP、工具代理和 Hugging Face 下载参数。因此新加入的模型 recipe 不能用附加参数重新打开这些入口。

```text
主机安装阶段：镜像仓库 / 模型仓库 -> 校验后的本地存储

模型运行阶段：Agent -> 127.0.0.1 -> 模型容器
                                      X
                                   Internet
```

这里使用的内部容器网络来自 Podman；Omarchy 的增量是把“普通模型必须使用内部网络”写入统一生成器，并限制 recipe 不能覆盖关键参数。

源码依据：[内部网络生成](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2136)、[Intel llama.cpp 运行配方](../../source-snapshots/omarchy-local-ai/snapshot-7e6/runtimes/llamacpp.toml#L1)、[NVIDIA llama.cpp 运行配方](../../source-snapshots/omarchy-local-ai/snapshot-7e6/runtimes/llamacpp-cuda-x86.toml#L1)。

### 3.2 模型容器不挂载 Agent 工作区或用户主目录

Omarchy 生成的普通模型容器只把当前模型文件集挂载到 `/models`，而且使用只读挂载。源码没有把 `$HOME`、Agent 项目目录、SSH 配置或用户文档挂入模型容器。

这使模型服务和 Agent 客户端形成清晰边界：Agent 仍在主机上按自身权限读取代码、调用工具，并把必要上下文作为推理请求发送给模型；模型服务器只能处理收到的请求，不能自行浏览主机工作区。

```text
主机
├─ Agent 客户端
│  ├─ 读取项目文件
│  ├─ 调用命令和工具
│  └─ 选择必要上下文
│           |
│           | HTTP 推理请求
│           v
└─ 模型容器
   ├─ /models 只读
   ├─ 没有项目目录挂载
   └─ 没有用户主目录挂载
```

Podman 提供卷挂载和只读选项；Omarchy 的改进是只生成模型文件集这一项主机挂载，并把模型文件集设计为不可变目录，新版本激活前不触碰旧版本正在使用的文件。

源码依据：[模型只读挂载](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2140)、[不可变文件集说明](../../source-snapshots/omarchy-local-ai/snapshot-7e6/docs/engine.md#L103)。

### 3.3 容器根目录只读，禁止提升权限

每个模型单元固定生成以下三项限制：

1. `ReadOnly=true`：容器根文件系统只读。
2. `DropCapability=all`：删除 Linux capabilities。Capabilities 是把传统 root 权限拆分成若干细粒度能力的机制；全部删除后，进程不能使用修改网络、管理设备等额外系统能力。
3. `NoNewPrivileges=true`：进程及其子进程不能通过 setuid 等方式获得更高权限。

模型确实需要写临时文件时，运行配方只能申请明确的 `Tmpfs=/tmp`。tmpfs 是内存中的临时文件系统，写入内容不改变只读容器根目录。

测试还明确拒绝 recipe 声明 `privileged` 或 host IPC，避免新 runtime 绕过统一生成器取得宽泛主机权限。

底层限制由 Linux 和 Podman 执行；Omarchy 的改进是每个模型单元无条件加入这三项，并把 runtime 可声明的运行选项限制在白名单中。

源码依据：[固定容器限制](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2190)、[危险运行选项验证](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L77)、[Quadlet 解析验证](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L650)。

### 3.4 只向容器添加被选中的计算设备

Omarchy 根据硬件探测结果和 runtime 配方生成设备映射：Intel 或 AMD 可添加指定 render node，AMD 可添加 `/dev/kfd`，离散 NVIDIA GPU 按 UUID 添加，双机模型才添加 InfiniBand 设备。CPU runtime 不添加任何 GPU 设备。

例如，主机有两张 NVIDIA 卡时，选择第一张卡生成：

```text
AddDevice=nvidia.com/gpu=GPU-1111
```

而不是把两张卡和所有主机设备交给模型。测试覆盖了“两张离散 GPU 分别绑定各自 UUID”和“CPU runtime 不出现 `AddDevice`”两种情况。

设备映射和 CDI 由 Podman/NVIDIA 提供；Omarchy 的改进是把硬件目录的选择结果转换为精确设备白名单，并验证 runtime 声明的 GPU 类型与设备映射一致。

源码依据：[设备映射生成](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2114)、[NVIDIA 设备选择测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L315)、[CPU 与 GPU runtime 测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L2348)。

### 3.5 API 只对本机开放，并且必须带密钥

**loopback** 是本机回环网络，地址通常是 `127.0.0.1`。绑定 loopback 后，只有同一台机器上的进程可以直接访问该接口，局域网其他设备不能通过主机网卡连接。

普通模型的容器端口固定发布为 `127.0.0.1:<稳定端口>:<容器端口>`。不同模型获得不同且稳定的端口，Agent 指向某个模型时不会因模型重启而误连到另一个模型。

Omarchy 在用户配置目录生成随机密钥，将密钥文件权限固定为 `0600`，再通过 Podman secret 注入环境变量。生成的 unit 中只有 secret 引用，不含明文密钥。runtime 配方也不能通过 recipe 参数关闭认证或抢占密钥、host、port 等保留参数。

```text
其他机器 ───────X──────> 主机网卡

本机 Agent -- Bearer key --> 127.0.0.1:11435 --> 模型 A
本机 Agent -- Bearer key --> 127.0.0.1:11436 --> 模型 B
```

端口绑定、文件权限和 secret 来自 Linux/Podman；Omarchy 的增量是统一生成密钥、分配稳定端口、生成客户端连接信息，并在激活阶段实际请求接口验证认证。

源码依据：[稳定端口](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2291)、[密钥生成与 Podman secret](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2376)、[secret 注入测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L1095)。

### 3.6 健康检查必须验证认证和模型身份

容器健康探针先判断推理服务是否已经加载完成。Omarchy 随后做三步接口验收：

1. 不带密钥访问状态接口，必须返回 `401` 或 `403`。
2. 带正确密钥访问，必须返回 `200`。
3. OpenAI 兼容服务的 `/v1/models` 必须包含当前 recipe ID；图像和音乐运行时则检查各自的就绪状态或必要模型部件。

```text
进程已启动
   |
健康探针通过
   |
无密钥请求是否被拒绝？ -- 否 --> 激活失败
   |
  是
   |
有密钥请求是否成功？ ---- 否 --> 激活失败
   |
  是
   |
返回的是目标模型吗？ ----- 否 --> 激活失败
   |
  是
   v
模型激活成功
```

这比“端口打开就算成功”多验证了两个关键事实：认证确实生效，接口确实由目标模型提供。测试覆盖无密钥也能访问、密钥请求失败、模型仍在加载、返回错误模型以及音乐模型部件缺失等分支。

HTTP 服务和健康检查并非 Omarchy 独有；Omarchy 的优化是把安全性和模型身份纳入统一完成条件，任何 runtime 都必须通过相应接口验收。

源码依据：[启动后接口验收](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2641)、[接口验收分支测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L2270)。

## 4 激活失败时恢复原服务

Omarchy 在替换模型单元前保存旧 unit 内容，并记录旧模型是否正在运行。新配置启动后，只有通过健康、认证和模型身份检查才继续完成激活。

如果任一步骤失败，系统按以下顺序处理：

```text
新 unit 启动或验收失败
        |
停止新 unit
        |
写回旧 unit
        |
恢复旧的双机配置
        |
旧模型原来正在运行？
        +-- 是：重新启动旧模型
        +-- 否：保持停止
        |
记录可读错误，更新状态
```

这项设计解决的是模型更新失败后的服务连续性：新镜像不能启动、认证参数失效或加载错误模型时，旧配置和旧文件集仍可恢复。旧模型原来是停止状态时，回退后也不会擅自启动。

systemd 和文件原子写入提供底层执行能力；Omarchy 的改进是保留旧 unit、旧文件集和运行状态，并将接口验收失败纳入同一回退路径。

源码依据：[激活与失败恢复](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L3940)、[更新生命周期说明](../../source-snapshots/omarchy-local-ai/snapshot-7e6/docs/engine.md#L132)。

## 5 双机模型的受控例外

双机分布式模型需要通过直连网卡在两个节点之间交换张量，因此使用 `Network=host`，并添加 `/dev/infiniband`。这是普通模型“内部网络、无外网”规则的明确例外。

例外没有取消其他限制：容器仍是只读根文件系统、删除全部 capabilities、启用 `NoNewPrivileges`，模型文件仍只读；头节点的模型 API 仍通过运行参数绑定 loopback。测试也检查双机 unit 保留上述容器限制。

```text
Agent -> 头节点 127.0.0.1 API
                   |
             rank 0 容器
                   |
      直连 ConnectX-7 / RDMA
                   |
             rank 1 容器
```

**RDMA** 是允许两台机器的网络适配器直接高效传输内存数据的技术，常用于多节点模型推理。Omarchy 只为声明双机 fabric 的 runtime 开放这条路径，并通过配对配置限制参与节点。

源码依据：[双机 host network 与限制](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py#L2169)、[双机限制测试](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh#L885)、[双机生命周期](../../source-snapshots/omarchy-local-ai/snapshot-7e6/docs/engine.md#L155)。

## 6 技术归属：哪些是集成，哪些是 Omarchy 的优化

| 能力 | 底层来源 | Omarchy 的具体增量 |
| --- | --- | --- |
| 普通用户运行容器 | Linux 用户命名空间、rootless Podman | 所有本地模型统一按用户级容器和 systemd 用户服务生成 |
| 内部网络与 loopback 发布 | Podman 网络与端口映射 | 普通模型固定无外网，只发布稳定的本机端口 |
| 只读文件系统、capabilities、`NoNewPrivileges` | Linux 与 Podman 安全机制 | 每个模型 unit 强制写入，runtime recipe 不能放宽 |
| GPU 与 RDMA 设备映射 | DRM、KFD、NVIDIA CDI、Podman | 根据硬件目录和 runtime 精确生成设备白名单；CPU runtime 不添加 GPU |
| API 密钥 | 推理引擎认证、文件权限、Podman secret | 统一生成和保管密钥，注入 unit，并把认证加入启动验收 |
| 健康检查 | Podman/systemd 健康探针、模型 HTTP API | 同时检查无密钥拒绝、有密钥成功和目标模型身份 |
| 更新与回退 | systemd 服务控制、原子文件写入 | 保存旧 unit、文件集和运行状态，新版本验收失败自动恢复 |
| 推理计算 | llama.cpp、stable-diffusion.cpp 等 | 选择、打包和约束运行时；没有发明新的推理算法 |

因此，“受限模型运行环境”可以算作 Omarchy 的系统级优化：独有部分在于策略组合、生成器、目录与生命周期衔接，而不是底层隔离原语本身。

## 7 对灵玑 OS 的可直接借鉴

灵玑 OS 可以把本地模型适配的验收条件从“服务可以生成文本”提升为以下完整闭环：

1. **模型服务与 Agent 工具权限分离。** Agent 在主机上访问工作区，模型容器不挂载工作区或用户目录。
2. **运行配方采用允许列表。** 配方只能选择经过审核的设备、临时目录和运行参数，不能覆盖 host、port、认证和联网策略。
3. **接口默认只绑定 loopback。** 远程共享应作为单独功能启用，并拥有独立认证和网络策略。
4. **激活必须验证真实接口。** 同时测试未认证拒绝、认证成功、目标模型身份，以及一次真实推理或工具调用。
5. **更新以可回退为完成条件。** 新配置通过全部验收后再切换当前状态；失败时恢复旧配置和旧运行状态。
6. **例外显式建模。** 双机 RDMA、远程共享等场景使用专门 runtime 类型，不能通过普通 recipe 临时放宽限制。

可将验收链设计为：

```text
容器限制正确
   + API 只在本机
   + 认证有效
   + 模型身份正确
   + 推理成功
   + Agent 真实工具调用成功
   + 失败可回退
            |
            v
       模型适配完成
```

这里最后一项“Agent 真实工具调用成功”超出模型服务器自身的启动验收，但适合作为灵玑 OS 的上层适配标准：它能确认模型、Agent 客户端、工具协议、权限和结果回传整条链路均可工作。

## 8 当前证据范围

本报告基于 Omarchy 本地源码的运行引擎、运行配方、说明文档和测试脚本进行归因。源码测试已覆盖危险配置拒绝、生成 unit 的安全选项、稳定 loopback 端口、设备选择、密钥注入、接口认证和模型身份检查。真实虚拟机中的镜像拉取、模型加载和 Agent 工具调用由本项目的本地部署实验另行记录。

主要源码入口：

- [agent_local.py](../../source-snapshots/omarchy-local-ai/snapshot-7e6/agent_local.py)
- [engine.md](../../source-snapshots/omarchy-local-ai/snapshot-7e6/docs/engine.md)
- [engine-test.sh](../../source-snapshots/omarchy-local-ai/snapshot-7e6/tests/engine-test.sh)
- [llamacpp.toml](../../source-snapshots/omarchy-local-ai/snapshot-7e6/runtimes/llamacpp.toml)
- [llamacpp-cuda-x86.toml](../../source-snapshots/omarchy-local-ai/snapshot-7e6/runtimes/llamacpp-cuda-x86.toml)