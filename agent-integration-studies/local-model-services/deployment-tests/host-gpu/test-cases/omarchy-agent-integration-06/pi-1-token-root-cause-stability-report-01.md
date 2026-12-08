# Pi 1.8.0 单 token 根因、隔离修复与稳定性实验报告

## 为什么做

本实验验证 Omarchy 本地模型接入 Pi 1.8.0 时出现的“一次只生成 1 token”问题，并在不重启虚拟机、不停止 Windows 宿主 llama.cpp 服务、不修改长期配置内容的条件下完成根因定位、隔离修复和持续稳定性评测。

Pi 是一个终端 Agent 客户端，负责组织对话、声明工具并调用兼容 OpenAI API 的模型服务。Overlay 是 Omarchy 为具体本地模型动态生成的扩展配置，在本实验中负责把 Pi 的 provider、model、上下文窗口和输出上限映射到宿主模型服务。

问题发生在以下调用链中：

```text
Omarchy 用户命令
  |
  v
omarchy-agent --local --local-model
  |
  v
omarchy-models overlay pi <recipe>
  |  生成隔离 overlay：provider / model / base URL / token 参数
  v
Pi 1.8.0 --extension <overlay> --provider omarchy-local --model <model>
  |  OpenAI-compatible chat/completions 请求
  v
VirtualBox NAT 192.0.2.10:56472
  |
  v
Windows llama.cpp b13043 + RTX 4060
  |
  v
Qwen2.5-0.5B-Instruct Q4_K_M
```

实验回答五个问题：为什么 4096 token 上下文只留下 1 token 输出；隔离配置能否恢复普通推理和真实工具闭环；请求实际发送了什么字段；长时间运行是否再次出现 `Resource temporarily unavailable`；客户端、宿主服务和虚拟机的资源状态是否稳定。

## 方法

### 隔离与安全边界

Windows 宿主 llama.cpp 服务保持原 PID 2608 和原监听地址 `127.0.0.1:56472`，实验只观察，不停止、不替换、不重启。Omarchy 客体通过 VirtualBox NAT 地址 `192.0.2.10:56472` 访问服务。Pi 使用 `bwrap` 隔离 HOME、Agent、Session 和 XDG 目录；认证材料只读挂载到运行时路径，日志与报告不记录其内容。

正式修复只存在于实验 overlay 和隔离 settings 中：

```text
overlay.contextWindow = 8192
overlay.maxTokens = 256
overlay.compat.maxTokensField = max_tokens
settings.reserveTokens = 4608
settings.keepRecentTokens = 1024
```

其中 8192 是 Pi 的记账窗口，不是把模型真实上下文扩大到 8192。Pi 内部扣除固定 4096 token 安全垫后，剩余空间与 llama.cpp 的真实 4096 token 上下文对齐；`reserveTokens=4608` 使压缩阈值为 `8192 - 4608 = 3584`。

### 分层实验

1. 源码与梯度实验：读取 Pi 1.8.0 打包源码中的 `clampMaxTokensToContext()`，并对 `contextWindow=4096、4097、4608、8192` 做输出上限梯度测试。
2. 修复短测：普通推理重复 3 次；真实 `read` 工具重复 3 次；另测不存在文件，使工具返回结构化错误。
3. 请求字段检查：通过隔离代理记录脱敏后的请求结构、HTTP 状态和响应时序，检查 `max_tokens`、`max_completion_tokens`、消息角色、`tool_calls` 与 `tool_call_id`。
4. 稳定性长跑：持续到北京时间 2026-12-08 07:00，按固定间隔交替执行普通推理、真实工具调用和长输出任务，并加入 2500、3000、3400 重复词压力输入。
5. 资源采样：宿主每 5 秒采集 CPU、可用内存、llama-server 工作集、线程、句柄、GPU 利用率、显存、功耗和温度；客体记录 1 分钟负载、可用内存及进程/文件描述符限制。

三个成功口径分别计算：

- 协议成功：进程正常退出且请求得到有效响应。
- 指令精确命中：普通推理输出与要求的标记完全一致。
- 任务完整性：长输出实际完整列出 1 至 80，不能用 HTTP 200、`rc=0` 或 `stop` 代替。

## 实际结果

### 根因与修复

实验使用 Pi 1.8.0，二进制 SHA-256 为 `72aa83c6fbfb1ff3bf40a61251180f346cecd2ddff0f89e1da838aed679699bd`。打包源码显示，`clampMaxTokensToContext()` 会先估算输入 token，再从声明的 `contextWindow` 中扣除安全垫，最后用 `MIN_MAX_TOKENS` 把输出下限钳到 1。实测对应关系为：

```text
margin = max(4096, ceil(input_tokens * 0.15))
room   = contextWindow - input_tokens - margin
output = min(configured_max_tokens, max(1, room))

声明 contextWindow = 4096
        |
        v
room = 4096 - input_tokens - 4096 < 0
        |
        v
max(1, room) = 1 token
```

梯度实验直接复现并越过了这个边界：

| 声明窗口 | 配置输出上限 | 实际输出 | stop reason | 实际文本 |
|---:|---:|---:|---|---|
| 4096 | 64 | 1 | `length` | `PI` |
| 4097 | 64 | 1 | `length` | `PI` |
| 4608 | 64 | 4 | `stop` | `PI_WINDOW_OK` |
| 8192 | 8 / 32 / 64 / 256 | 各 4 | `stop` | `PI_WINDOW_OK` |

这排除了 llama.cpp 主动截断、`max_tokens` 字段名错误和单纯 compaction reserve 设置三个假设。隔离 overlay 改为 `contextWindow=8192`、`maxTokens=256` 后，Pi 不再把常规请求压到 1 token。

修复前后路径如下：

```text
修复前                                  隔离修复后
contextWindow=4096                      contextWindow=8192
      |                                       |
扣除固定 4096 安全垫                   扣除固定 4096 安全垫
      |                                       |
可用输出空间 < 1                        Pi 可记账空间约 4096
      |                                       |
max_tokens=1                            max_tokens=256
      |                                       |
每次仅 1 token                           普通推理与工具闭环恢复
```

### 修复短测

普通推理 3/3 精确成功，总进程耗时平均 3726.3 ms，范围 3284—4087 ms；模型 turn 平均 381.7 ms，每轮输出 6 token。真实 `read` 工具 3/3 完成结构化调用和结果回传，总进程耗时平均 3884.7 ms，范围 3501—4108 ms；每个工具用例的两轮模型 turn 合计平均 752.0 ms。

不存在文件用例也形成完整闭环：工具返回 `tool_result.isError=true`，随后模型明确报告文件不存在。这说明工具成功不是从模型文本推断，而是由实际工具调用、结构化结果和第二轮模型响应共同确认。

短测共记录 12 个请求，全部 HTTP 200，全部使用 `max_tokens=256`，没有出现 `max_completion_tokens`。工具第二轮请求包含 `system`、`user`、`assistant`、`tool` 四类消息，assistant 消息带有 `tool_calls`，工具结果带有匹配的 `tool_call_id`。

### 稳定性长跑

长跑从首个请求到最后响应覆盖 2026-12-08 北京时间 00:47:41 至 06:58:05；客体归档于 06:58:06 完成，宿主资源采样于 07:05:00 完成。结果如下：

| 用例 | 协议结果 | 任务结果 | 总进程耗时 |
|---|---:|---:|---|
| 普通推理 | 75/75 | 60/75 精确命中，80% | 平均 3607.56 ms，范围 3100—4401 ms，P95 3980 ms |
| 真实工具调用 | 25/25 | 25/25 结构化闭环 | 平均 4124.84 ms，范围 3488—5059 ms，P95 4769 ms |
| 长输出 | 12/12 | 0/12 完整列出 1—80 | 平均 3846.83 ms，范围 3386—4177 ms |

普通推理的模型 turn 平均 438.733 ms，P95 644 ms；按 Pi usage/turn 计算的有效输出速率平均 24.505 token/s。15 次非精确结果返回了工作目录、`/README.md` 等文本，属于 0.5B 模型的指令遵循偏差。工具调用的两轮模型 turn 合计平均 870.04 ms，P95 1370 ms。

12 次长输出中，1 次返回循环代码，4 次连续列到 20，1 次列到 30，6 次列到 40，没有一次完整列到 80。2500、3000、3400 重复词压力输入均只输出 1 token，且 `stopReason=length`。这组压力用例命中了真实 4096 token 上下文的容量边界。

### 请求字段与传输

稳定性阶段共记录 143 个请求和 143 个响应，全部 HTTP 200。137 个请求使用 `max_tokens=256`，6 个压力阶段请求被 Pi 降为 `max_tokens=1`；所有请求都没有 `max_completion_tokens`。25 个工具工作流产生 50 个含工具定义或工具结果的请求。

传输层时序为：响应头平均 14.187 ms、P95 41.751 ms；首响应块平均 149.644 ms、P95 240.929 ms；响应完成平均 380.17 ms、P95 674.76 ms。总进程耗时约 3.6—4.1 秒，其中还包含 Pi 启动、隔离环境初始化、会话处理和退出时间，因此不能把总进程耗时当作模型首 token 延迟。

### 系统资源与长期配置

宿主共取得 4479 个 5 秒样本：CPU 平均 7.105%，峰值 46.672%，P95 13.05%；最低可用内存 2984 MiB。llama-server 工作集平均 742.598 MiB，首样本 518.504 MiB，末样本 742.203 MiB，峰值 747.031 MiB；线程保持 33—34，句柄保持 401—402，首末均为 401。

GPU 利用率平均 0.108%，峰值 98%；显存为 1282—1290 MiB，末值 1282 MiB；功耗峰值 26.23 W，温度 43—51°C。llama-server 累计 CPU 时间增加 355.141 秒，三个 VirtualBox 进程累计 CPU 时间增加 12359.0 秒。

客体共取得 230 个样本：1 分钟负载平均 0.358，峰值 4.34，P95 0.71；最低可用内存 2546.328 MiB；`nofile=65536`，`nproc=23511`。采样目标中的 `pids.current` 与 `pids.max` 文件不存在，原始值为 `null`，因此不采用早期汇总中的 0 作为进程数量。

143/143 请求完成，25/25 工具工作流成功，llama-server 的线程和句柄没有持续增长，长跑期间没有再次出现 `Resource temporarily unavailable`。该错误与 1 token 根因是两个独立现象；本轮稳定性数据没有显示文件描述符、线程或进程限额持续耗尽。

OpenCode 配置树哈希前后不变，长期 mise 目录前后均为 `ABSENT`。`~/.pi` 树哈希和 `~/.pi/agent` 目录 mtime 发生变化，原因是稳定性脚本有一次在 `bwrap` 外执行 `pi --version`；实验没有回滚或覆盖这项元数据变化。

## 结果分析

### 单 token 是客户端记账问题

根因位于 Pi 1.8.0 的输出上限钳制逻辑，不在 llama.cpp 生成端。声明窗口正好为 4096 时，Pi 先扣除同样大小的固定安全垫，再扣除输入 token，得到负的输出空间，最终被最小值 1 钳住。梯度中的 4096、4097 均为 1 token，4608 和 8192 恢复正常，且代理实际观察到修复后的 `max_tokens=256`，形成了源码、配置、请求字段和模型输出四层一致证据。

隔离修复的作用是校正 Pi 的记账空间。它没有改变 llama.cpp 的真实上下文，也没有改变模型文件或宿主服务。短测 3/3 普通推理和 3/3 工具闭环成功，长跑 137 个常规请求均保持 `max_tokens=256`，说明修复持续有效。

### 三种成功口径揭示不同问题

普通推理 75/75 协议成功，但只有 60/75 精确命中；长输出 12/12 协议成功，却没有一次完整列出 1—80。HTTP 200 和 `stop` 只说明请求完成，不能说明任务完成。普通推理偏差与长输出提前结束都发生在模型已经收到充足输出上限的情况下，表现为小模型的指令遵循能力，而不是 Pi 超时或传输丢包。

压力输入与上述长输出偏差不同。2500、3000、3400 重复词使 Pi 再次把请求压到 `max_tokens=1`，且三次都以 `length` 结束。这是输入逼近真实 4096 token 容量后的预期边界，说明 8192 overlay 解决了常规请求的错误记账，但不会把真实上下文容量翻倍。

### 稳定性与资源判断

稳定性阶段 143/143 请求、25/25 工具闭环完成。llama-server 句柄首末均为 401，线程维持 33—34；客体 `nofile` 和 `nproc` 上限远高于本轮工作量。结合没有再次出现 `Resource temporarily unavailable`，本轮没有观察到随请求次数累积的句柄、线程或文件描述符泄漏。

GPU 平均利用率很低，是因为请求按固定间隔运行，模型推理只占采样周期的一小部分；峰值 98% 表明实际生成阶段命中了 GPU。显存稳定在 1282—1290 MiB，末值回到 1282 MiB。llama-server 工作集从 518.504 MiB 上升到 742.203 MiB 后保持在 747.031 MiB 以下，同时句柄和线程未增长，表现为服务热身和缓存驻留，而不是资源对象持续累积。

### 优先级实验边界

本轮模型服务运行在 Windows 宿主，Omarchy 客体的 systemd `CPUWeight` 与 `Nice` 无法命中 llama.cpp 进程，因此没有把 Windows/VirtualBox 资源数据写成 Omarchy 优先级收益，也没有执行不能真实命中目标服务的前台/后台竞争对照。

## Omarchy 增加了什么/沿用了什么

### Omarchy 增加的接入层

Omarchy 增加了从 `omarchy-agent --local/--local-model` 到 `omarchy-models overlay pi <recipe>` 的本地模型选择和动态 overlay 生成流程。该层把模型 recipe 转成 Pi 可识别的扩展文件、provider 和 model 参数，使用户不需要手工拼接完整启动参数。

本实验使用 Omarchy 等价的隔离 overlay 复现了 Pi 1.8.0 的安全垫兼容问题。对真实 4096 token 模型，实验 overlay 使用 8192 记账窗口，并配合 `reserveTokens=4608`、`keepRecentTokens=1024`，使常规请求保留 256 token 输出额度，同时在约 3584 token 输入附近触发压缩。本轮没有保存正式 `omarchy-models overlay pi` 的原始输出，因此该结果归因于 Pi 客户端和实验触发配置；正式 Omarchy 适配层是否需要同一调整，应以实际 overlay 输出复核。

### 沿用的基础能力

Pi 的会话管理、OpenAI-compatible 请求、结构化 `tool_calls` 和工具结果回传来自 Pi 客户端；模型推理、Vulkan GPU 执行和 OpenAI-compatible HTTP 服务来自 llama.cpp；虚拟机到宿主的 `192.0.2.10` 通路来自 VirtualBox NAT。Omarchy 的价值位于这些组件之上的模型发现、参数转换和统一启动入口。

本轮实验沿用了 Windows 宿主现有 llama.cpp 服务和 Omarchy 虚拟机，没有修改驱动、防火墙、注册表、系统服务、全局 PATH 或长期 mise 配置，也没有重启虚拟机或模型服务。实验结束时 PID 2608 仍监听 `127.0.0.1:56472`，三个 `VBoxHeadless` 进程仍在运行，隔离代理通过控制端点正常退出。

### 证据索引

- 根因与短测汇总：`pi-fix-validation-summary-2026-12-08-02.json`
- 最终稳定性机器汇总：`pi-stability-corrected-findings-2026-12-08-03.json`
- 完整稳定性用例汇总：`pi-stability-final-summary-2026-12-08-01.json`
- 脱敏请求结构：`pi-stability-sanitized-payloads-2026-12-08-01.jsonl`
- 客体原始归档：`guest-pi-stability-until-0700-2026-12-08-01.tar.gz`
- 客体解包证据：`guest-pi-stability-extracted-2026-12-08-01/`
- 宿主资源样本：`host-resource-samples-stability-2026-12-08-01.jsonl`
- 宿主采样完成标记：`host-resource-sampler-stability-2026-12-08-01.complete`
- llama.cpp 最终日志尾部：`llama-server-final-tail-2026-12-08-01.log`
- Pi 源码证据：`guest-pi-source-evidence-extracted-2026-12-08-01/`
- 控制通道事件：`pi-stability-control-events-2026-12-08-01.log`
- 问题归因与实验踩坑：`issue-attribution-and-experiment-pitfalls-2026-12-08-01.md`
