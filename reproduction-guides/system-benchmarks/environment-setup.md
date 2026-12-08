# 克隆后如何准备环境和进行系统实验

下面从最小模型测试、CPU分组、内存归属和纯函数夹具逐步展开。所有新结果写入新建目录，保留仓库中的已发表结果。完整实验数据可先直接阅读，本节命令供读者在自己的隔离实验环境中执行。

## 1 环境与不随仓库分发的资产

| 资产/环境 | 本研究使用的版本或条件 | 获取和校验依据 |
| --- | --- | --- |
| CPU小模型 | Qwen2.5-0.5B-Instruct，GGUF Q4_K_M，491400032字节；固定修订`9217f5db79a29953eb74d5343926648285ec7e67` | [固定模型地址](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf)；SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` |
| CPU推理引擎 | llama.cpp b11046，Ubuntu x86-64发布包 | [固定发布包](https://github.com/ggml-org/llama.cpp/releases/download/b11046/llama-b11046-bin-ubuntu-x64.tar.gz)；SHA-256 `ca14dec04b4c5725b6373681cc3685c5dbb914301f7f8be6c89649c0a68734a9` |
| 历史Arch云镜像 | `Arch-Linux-x86_64-cloudimg-20261101.620452.qcow2` | [固定版本镜像](https://geo.mirror.pkgbuild.com/images/v20261101.620452/Arch-Linux-x86_64-cloudimg-20261101.620452.qcow2)、[官方校验文件](https://geo.mirror.pkgbuild.com/images/v20261101.620452/Arch-Linux-x86_64-cloudimg-20261101.620452.qcow2.SHA256)、[本次校验记录](../../system-optimization-studies/cross-system-baselines/arch-omarchy-agentos/validation/historical-image-verification.json) |
| 系统级CPU/内存夹具 | Linux，cgroup v2（按进程组管理资源的内核接口），systemd用户会话，Python 3；CPU逻辑编号0和2均存在；客体可用内存超过3 GiB | [Nice实验方法](../../system-optimization-studies/cpu-scheduling/group-versus-task-priority/analysis/protocol.md)、[CPU完整指标方法](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/analysis/protocol.md) |
| 解压路径夹具 | Linux，`libzstd.so.1.6.0`及`/usr/include/zstd.h`；128 MiB进程组硬上限、16个任务上限 | [原实验脚本](../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/path-fixtures/scripts/zstd-paths.py)、[记录中的库和头文件指纹](../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-03/zstd-paths-01.json) |
| C原函数夹具 | 支持C11的C编译器；原归档也保留Zig 0.13.0下载记录 | [工具链版本和来源](../../system-optimization-studies/kernel-and-service-fixtures/sources/toolchain-and-systemd-downloads)、[内存申请基础夹具](../../system-optimization-studies/memory-management/allocation-and-service-fixtures/scripts/mm-request-fixture.c) |
| NVIDIA显式搬运 | Windows、NVIDIA驱动提供的`nvcuda.dll`、已有CUDA Toolkit 12.9中的NVRTC、RTX 4060 | [实际实现](../../system-optimization-studies/gpu-memory-management/nvidia-transfer-costs/experiment/scripts/driver-probe.py)、[资源门槛和方法](../../system-optimization-studies/gpu-memory-management/nvidia-transfer-costs/experiment/analysis/native-protocol.md) |

虚拟磁盘和保存状态记录了当时完整客体环境，继续作为本地资产保留。复测者用自己的独立Linux虚拟机或实验主机运行这些夹具即可；本仓库提供的是可核对的代码、参数、输入和结果。历史镜像环境与本机不同的读者应把自己的内核、CPU预算、库版本写入新记录，再比较同一环境内的对照条件。

## 2 下载模型和引擎，执行一次真实CPU推理基准

在Linux x86-64下，从仓库根目录执行。需要Python 3与网络连接；下载器核对上述SHA-256，只写入指定的新目录，不安装全局依赖。约需600 MiB下载空间及至少3 GiB可用内存。

```bash
set -e
REPO="$PWD"
BASE="$REPO"
LAB="$(mktemp -d "${TMPDIR:-/tmp}/omarchy-cpu-repro.XXXXXX")"
python3 -B "$BASE/reproduction-guides/system-benchmarks/prepare-cpu-model.py" --output "$LAB/assets"
LD_LIBRARY_PATH="$LAB/assets/llama-b11046" ldd "$LAB/assets/llama-b11046/llama-bench"
LD_LIBRARY_PATH="$LAB/assets/llama-b11046" "$LAB/assets/llama-b11046/llama-bench" --version
python3 -B "$BASE/reproduction-guides/system-benchmarks/run-cpu-model.py" \
  --assets "$LAB/assets" --output "$LAB/cpu-two-threads" --threads 2
```

`ldd`用于核对该已校验二进制所需的动态库；结果不能含`not found`，`--version`应正常退出并显示b11046对应构建。缺少库时先在自己的隔离Linux环境准备相应运行库，再运行测试；上述脚本不安装或升级全局依赖。

下载后目录为：

```text
LAB/
├─ assets/
│  ├─ qwen2.5-0.5b-instruct-q4-k-m.gguf
│  ├─ llama-b11046/llama-bench
│  └─ asset-manifest.json
└─ cpu-two-threads/
   ├─ invocation.json  命令、线程数、模型指纹和内核
   ├─ stdout.json      512 token输入处理、64 token生成结果
   └─ stderr.txt       推理引擎诊断
```

`invocation.json`在成功、执行错误和180秒超时路径均写出；超时记录`exit_code=124`及`timed_out=true`，同时保留已生成的stdout/stderr。`scope_bounded=true`表示本次使用了systemd用户scope的2 GiB内存和64任务边界；用户管理器不可用时记录为false，按普通子进程执行。

同一目录中的`llama-bench`会读取实际模型；`-ngl 0`和`-dev none`选择CPU。一次调用分别测输入处理与生成速度，每秒token数越高，完成同样工作所需时间越短。要比较线程数，分别用`--threads 1`、`2`、`4`写入不同的新输出目录。发表的36轮模型数据见[模型汇总](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/analysis/paired-model-final-01/summary.json)与[原始逐轮记录](../../system-optimization-studies/cross-system-baselines/interactive-resource-workloads/evidence)。

## 3 CPU：组间权重、组内Nice和完整性能指标

先在Linux实验机检查用户管理器可用、逻辑CPU 0和2存在、`MemAvailable`超过3 GiB。原夹具把采集进程固定到CPU 0，三个计算进程固定到CPU 2，并逐项读回实际组权重和Nice；组祖先若配置了CPU总配额会停止，便于保持对照条件。

```bash
systemctl --user is-system-running
lscpu
cat /proc/meminfo
```

下面分别执行一次原夹具。`CPUWeight`决定同级资源组竞争时的分配；`Nice`决定同组任务的优先级。每个计算块为50000次固定整数运算，结果包含校验值、计算块耗时和实际CPU记账。

```bash
set -e
set -o noclobber
BASE="$PWD"
LAB="$(mktemp -d "${TMPDIR:-/tmp}/omarchy-cpu-groups.XXXXXX")"
BG_WEIGHT=100 NICE_LAYOUT=mixed python3 -B \
  "$BASE/system-optimization-studies/cpu-scheduling/group-versus-task-priority/scripts/guest-probe.py" > "$LAB/weight100-mixed.json"
BG_WEIGHT=20 NICE_LAYOUT=mixed python3 -B \
  "$BASE/system-optimization-studies/cpu-scheduling/group-versus-task-priority/scripts/guest-probe.py" > "$LAB/weight20-mixed.json"
SCENARIO=100-equal10 MODE=window python3 -B \
  "$BASE/system-optimization-studies/cpu-scheduling/foreground-background-performance/scripts/guest-window.py" > "$LAB/window100.json"
SCENARIO=20-equal10 MODE=window python3 -B \
  "$BASE/system-optimization-studies/cpu-scheduling/foreground-background-performance/scripts/guest-window.py" > "$LAB/window20.json"
SCENARIO=100-equal10 MODE=fixed BLOCKS=200 python3 -B \
  "$BASE/system-optimization-studies/cpu-scheduling/foreground-background-performance/scripts/guest-fixed.py" > "$LAB/fixed100.json"
SCENARIO=20-equal10 MODE=fixed BLOCKS=200 python3 -B \
  "$BASE/system-optimization-studies/cpu-scheduling/foreground-background-performance/scripts/guest-fixed.py" > "$LAB/fixed20.json"
```

每个角色的`completed`和校验值先通过，再比较固定窗口内的CPU份额、吞吐、等待，以及相同工作量的`release_to_complete`。正式方案每个条件三轮，用不同的新文件名记录；对照[冻结工作量](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/analysis/fixed-work-freeze.json)和[三角色完整结果](../../system-optimization-studies/cpu-scheduling/foreground-background-performance/analysis/aligned-results.json)。报告中的优势是前台获得更多CPU，后台承担延迟代价；需要同时检查三个角色。

## 4 内存：相同请求由谁真正分配

`guest-rpc-budget.py`自行创建两个临时用户scope：客户端发出分配64 MiB的请求，服务端真正创建内存。两个条件分别把48 MiB软阈值放到客户端和服务端，每组硬上限256 MiB、任务数上限32。

```bash
set -e
set -o noclobber
BASE="$PWD"
LAB="$(mktemp -d "${TMPDIR:-/tmp}/omarchy-memory-repro.XXXXXX")"
python3 -B "$BASE/system-optimization-studies/memory-management/allocation-and-service-fixtures/scripts/guest-rpc-budget.py" > "$LAB/rpc-boundary.json"
```

核对分配量、校验值1856、两个执行者的资源组以及`memory.events.local`中的`high`增量。`high`表示超过组软阈值后进入内存回收或限速处理；实际数据来自执行服务。实验记录和失败修复保存在[补充证据](../../repository-validation/reference-indexes/evidence-8e94c50a.md)。

## 5 内核补丁原函数和直接解压路径

请求语义与oomd候选判断使用小型用户态C夹具，可在新目录编译运行；它们不修改Linux内核，也不向真实进程发送OOM处置信号。

```bash
set -e
set -o noclobber
BASE="$PWD"
LAB="$(mktemp -d "${TMPDIR:-/tmp}/omarchy-functions.XXXXXX")"
cc -std=c11 -O0 -UNDEBUG "$BASE/system-optimization-studies/memory-management/allocation-and-service-fixtures/scripts/mm-request-extended.c" -o "$LAB/mm-request"
"$LAB/mm-request" > "$LAB/mm-request.txt"
cc -std=c11 -O0 -UNDEBUG "$BASE/system-optimization-studies/memory-management/allocation-and-service-fixtures/scripts/oomd-decision-fixture.c" -o "$LAB/oomd-fixture"
"$LAB/oomd-fixture" > "$LAB/oomd-decisions.txt"
```

直接解压夹具要求上表所列libzstd和头文件。它生成合成压缩输入、记录输入指纹和base64内容，对同样的完整区段、偏移和稀疏读取比较临时区复制量与目标页直接输出：

```bash
set -e
set -o noclobber
BASE="$PWD"
LAB="$(mktemp -d "${TMPDIR:-/tmp}/omarchy-zstd-repro.XXXXXX")"
systemd-run --user --scope -p MemoryMax=128M -p TasksMax=16 -- \
  python3 -B "$BASE/system-optimization-studies/storage-data-paths/btrfs-direct-decompression/path-fixtures/scripts/zstd-paths.py" > "$LAB/zstd-paths.json"
```

对比[原始结果](../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-03/zstd-paths-01.json)中的每个请求：输入/输出哈希一致、守卫区完好后，再比较额外复制字节、临时区写入和解码调用次数。Xe控制夹具与迁移夹具在[source和scripts](../../system-optimization-studies/kernel-and-service-fixtures/README.md)中保留了原始输入和实现；运行它们需要按脚本顶部的源码路径及输出目录安排独立工作树。

## 6 原脚本中的环境依赖

本目录同时保存了当时的实验编排脚本。凡出现`<workspace>`或示例内网地址的文件，保留的是脱敏后的实验实现，需按自己的独立实验机配置入口；这些文件的来源/发布指纹记录在清单中。不要把历史SSH参数、虚拟机名称或旧输出目录直接当成本机设置。

本节提供的CPU模型下载器、单次模型测试、CPU用户scope、内存RPC和C夹具均有明确入口及新输出目录。它们没有在本次资料整理中执行；读者运行产生的结果应与仓库原始结果分开保存。
