# Omarchy 的 AMD 与 NVIDIA 改动：源码归因与实际作用

## 结论

| 对象 | Omarchy 相比同版本 Arch 增加了什么 | 归因 |
| --- | --- | --- |
| AMD APU | 在满足硬件与 IOMMU 条件时启用 PerfOpt，减少 GPU DMA 经过 IOMMU 的处理开销 | Linux／AMD 相关内核补丁的提前集成，不是 Omarchy 独有算法 |
| AMD 显示 | 提前带入 HDMI 2.1 VRR、ALLM、FRL 及状态一致性修复 | AMD 显示驱动补丁的集成与回移 |
| NVIDIA 模块交付 | 在 Omarchy 内核构建中同时编译、签名并打包匹配版本的 NVIDIA 模块 | Omarchy 的内核打包与升级集成 |
| NVIDIA 580xx 显示 | 默认启用原子模式设置；修复硬件光标涉及的帧缓冲表面注册 | 外部 NVIDIA 补丁，由 Omarchy 580xx 包采用 |

这里需要区分两件事：**“同版本 Arch 没有、Omarchy 包里增加了”是 Omarchy 的系统增量；“补丁代码由谁提出”决定它是否属于 Omarchy 原创。** AMD 功能和 NVIDIA 显示修复主要是相关补丁的集成；NVIDIA 模块随自定义内核一起构建、签名和交付，是 Omarchy 在系统集成层做的工作。

## 1 AMD APU：IOMMU PerfOpt 降低 DMA 路径开销

IOMMU 位于设备和内存之间，负责设备 DMA 地址的转换与隔离。DMA 是 GPU 直接读写系统内存的通道。身份域（identity domain）表示设备地址与物理地址保持一一对应，不需要重新映射。

Omarchy 内核包中的两份补丁把 AMD IOMMU 的 PerfOpt 开关接到 `amdgpu`：

```text
AMD GPU 初始化
     ↓
是否为 APU？
     ├─ 否：不启用
     └─ 是
          ↓
IOMMU 是否使用身份域？
     ├─ 否：不启用
     └─ 是
          ↓
IOMMU 硬件是否声明支持 PerfOpt？
     ├─ 否：保持原路径
     └─ 是
          ↓
暂时重新挂接到同一身份域
     ↓
关闭 ATS、PRI、PASID 和 SVA 等高级地址转换能力
     ↓
设置 IOMMU 的 PERF_OPT_EN
     ↓
GPU 使用面向低 DMA 延迟的直通路径
```

`0712`补丁默认把`amdgpu_iommu_perfopt`设为自动模式，只在APU和身份域同时成立时调用`amd_iommu_enable_perfopt()`。`0711`补丁负责底层控制：检测硬件能力、写入并读回PerfOpt寄存器、用引用计数管理同一IOMMU后的多个设备，并在挂起、恢复和驱动解绑时清除或恢复状态。

这项优化的核心是：**已经采用身份映射的受支持APU，不再保留本路径用不到的高级地址翻译能力，换取更短的DMA处理路径。** 它不是GPU缓存或BO回收优化，也不作用于AMD独立显卡。PerfOpt模式关闭ATS、PRI、PASID和SVA，并移除该GPU的IOMMU DMA隔离，因此源码把它限制在身份域APU，并提供关闭参数。

源码：[IOMMU PerfOpt控制](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/0711-iommu-amd-perfopt-support.patch)、[amdgpu启用条件](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/0712-drm-amdgpu-perfopt-in-identity-domain.patch)。

## 2 AMD 显示：提前集成 HDMI 2.1 功能和状态修复

Omarchy 的 AMD 显示补丁可以归为两组。

第一组补足 HDMI 2.1 功能：

1. 当显示器没有AMD FreeSync专用信息、但声明支持标准HDMI VRR时，使用HDMI VRR范围。
2. 在FRL和符合条件的TMDS链路上生成VTEM信息包，使标准HDMI VRR生效。
3. 生成ALLM信息包，让电视或显示器进入低延迟模式。

第二组修正状态与并发：

1. 只有显示流内容确实变化时才提交更新。
2. FRL状态轮询与链路检测使用同一把锁，避免同时改动链路。
3. 链路已经断开时停止FRL轮询。
4. 重新读取缓存的HDMI FreeSync状态，并拒绝不能形成有效可变刷新区间的时序。

```text
显示器接入或模式改变
          ↓
读取 HDMI VRR / FreeSync / FRL 能力
          ↓
校验刷新范围和当前链路状态
          ↓
生成 VTEM 或 ALLM 信息包
          ↓
只有内容变化时更新显示流
          ↓
FRL 轮询与链路重检按顺序执行
```

这些补丁让Omarchy在固定内核版本上提前获得AMD显示驱动的新功能与修复。它们属于驱动补丁集成，不是Omarchy设计的新显示协议。

源码：[AMD显示补丁目录](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/PKGBUILD)。

## 3 NVIDIA：把模块交付并入自定义内核构建

### 3.1 真正解决的问题：自定义内核需要自己的 NVIDIA 模块

NVIDIA 驱动分为用户态库和内核模块。用户态库向应用提供 OpenGL、Vulkan、CUDA 等接口；`nvidia.ko`、`nvidia_drm.ko`、`nvidia_modeset.ko`、`nvidia_uvm.ko` 等内核模块负责与 GPU、显示和内存管理交互。

外部内核模块必须按目标内核的构建接口编译。Omarchy 同时维护 `linux-omarchy`、`linux-omarchy-eevdf` 和 `linux-omarchy-muqss` 等内核，Arch 为标准内核提供的预编译模块不能直接替代这些模块。传统 DKMS 路径是在用户安装新内核后，使用本机编译器和内核头文件重新编译一次 NVIDIA 模块。

```text
DKMS 路径

下载新内核与驱动源码
          ↓
用户机器安装内核头文件、编译器和 DKMS
          ↓
在本机为新内核编译 NVIDIA 模块
          ↓
编译成功后生成模块并更新启动镜像
          ↓
重启进入新内核

Omarchy 预编译路径

构建服务器编译新内核
          ↓
立即用同一内核源码树编译 NVIDIA 模块
          ↓
发布“内核包 + 对应 NVIDIA 模块子包”
          ↓
用户机器只下载、安装并更新启动镜像
          ↓
重启进入新内核
```

Omarchy 没有发明“预编译外部模块”这一方法。它的系统增量是把该方法扩展到自己的多个内核变体，并把内核、NVIDIA 模块和用户态驱动作为一个版本联动组维护。

源码：[内核构建配方](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/PKGBUILD)、[开放模块 DKMS 备用包](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/nvidia-open-dkms/PKGBUILD)。

### 3.2 构建时如何得到与内核完全匹配的模块

内核配方先固定两套驱动版本：Turing 及更新 GPU 使用 NVIDIA 开放内核模块；Maxwell、Pascal 和 Volta 使用闭源 580xx 分支。驱动源码与 Linux 内核源码一起进入同一构建作业。

```text
linux-omarchy 7.3.6-13
├─ NVIDIA open 620.85.02
└─ NVIDIA 580xx 580.196.11
```

构建顺序是关键：

1. 先完成目标内核的 `make all`，得到该内核的配置、生成头文件、发布版本和 `Module.symvers`。
2. 开放模块使用 `SYSSRC` 和 `SYSOUT` 指向这棵内核树进行编译。
3. 580xx 安装包先只提取 `kernel/` 源码，再应用 Omarchy 采用的显示兼容补丁，随后指向同一内核树编译。
4. 三种 x86 内核分别执行这一过程，因此每种内核都有自己的 NVIDIA 模块子包。

`Module.symvers`记录本次内核导出的符号，供外部模块在 `modpost` 阶段解析引用。该内核没有启用 `CONFIG_MODVERSIONS`，因此这里的重点是按本次内核源码、配置和导出符号完成编译，而不是依靠逐符号 CRC 保证稳定 ABI。模块还会带有本次内核的 `vermagic`；包依赖再把它绑定到准确的内核版本和发布号。

```text
同一次构建

Linux 源码 + Omarchy 配置与补丁
              ↓ make all
  内核映像 + 生成头文件 + Module.symvers
              │
              ├─────────────→ NVIDIA open 源码
              │                 ↓
              │              *.ko 模块
              │
              └─────────────→ NVIDIA 580xx kernel 源码
                                + 两项兼容补丁
                                ↓
                             *.ko 模块
```

源码：[开放模块和 580xx 的编译入口](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/PKGBUILD)、[EEVDF 内核配方](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy-eevdf/PKGBUILD)、[MuQSS 内核配方](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy-muqss/PKGBUILD)。

### 3.3 打包时如何阻止“内核、模块和用户态库各升各的”

这里的“一起打包”是同一份内核 PKGBUILD 生成多个独立子包。以 `linux-omarchy` 为例，构建结果包含主内核包、头文件包、开放 NVIDIA 模块包和 580xx 模块包。用户只安装与显卡分支匹配的一套 NVIDIA 模块。

每个 NVIDIA 模块子包有两条精确依赖：

```text
linux-omarchy-nvidia-open
├─ 必须匹配 linux-omarchy 的完整版本与 pkgrel
└─ 必须匹配 nvidia-utils 的完整驱动版本

linux-omarchy-nvidia-580xx
├─ 必须匹配 linux-omarchy 的完整版本与 pkgrel
└─ 必须匹配 nvidia-580xx-utils 的完整驱动版本
```

这两条依赖分别拦住两种错配：

1. 新模块配旧内核，或者旧模块配新内核。
2. 内核模块版本与用户态 OpenGL、Vulkan、CUDA 库版本不同。

模块包统一提供 `NVIDIA-MODULE` 能力，并与对应 DKMS 包冲突。开放模块包不能和 `nvidia-open-dkms` 同时安装；580xx 预编译包不能和 `nvidia-580xx-dkms` 或同一内核的开放模块包同时安装。这样系统中不会同时出现两套可被 `depmod` 选中的 NVIDIA 模块。

源码：[开放模块子包依赖与冲突](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/PKGBUILD)、[580xx DKMS 包约束](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/nvidia-580xx-utils/PKGBUILD)。

### 3.4 模块签名具体做了什么

内核配置启用了模块签名、SHA-512 摘要、ECDSA 密钥和 Zstandard 模块压缩。构建内核时，内核构建系统在 `certs/` 中准备签名私钥和 X.509 证书，并用它签署内核自身编译出的模块。Omarchy 在打包 NVIDIA 模块时复用同一组密钥材料：

```text
每个 NVIDIA *.ko
      ↓ strip --strip-debug
去除调试信息
      ↓ scripts/sign-file sha512
使用本次内核构建的私钥签名
      ↓ zstd -19
压缩为 *.ko.zst
      ↓
放入 /usr/lib/modules/<准确内核版本>/extramodules/
```

顺序不能交换。签名附加在模块文件末尾，因此必须先去除调试信息，再签名；签名后只做不会改变解压内容的整体压缩。对应证书进入该内核的模块信任范围，私钥留在构建目录中，不进入 NVIDIA 模块包。

这里的签名是 **Linux 内核模块签名**：运行中的内核用它判断模块是否由可信密钥签发。它与 **UEFI Secure Boot 对启动文件的签名** 是两层机制；前者保护加载进内核的 `.ko`，后者保护固件到引导程序、内核映像或 UKI 的启动链。Omarchy 的配置没有设置 `CONFIG_MODULE_SIG_FORCE`，但在 Secure Boot 触发内核锁定策略时，可信模块签名仍是加载外部模块的重要条件。

源码：[NVIDIA 模块安装、签名和压缩](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/PKGBUILD)、[内核模块签名配置](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/config.x86_64)。

### 3.5 驱动升级为何不是只改一个版本号

开放驱动升级涉及一个完整联动组：

```text
nvidia-utils                 64 位用户态库
lib32-nvidia-utils           32 位用户态库
nvidia-open-dkms             非 Omarchy 内核的源码备用包
linux-omarchy-*              每种 Omarchy 内核的预编译模块
```

`bin/bump-nvidia`先下载旧版和新版的 x86、ARM 及开放模块源码，计算 SHA-512、SHA-256 和 BLAKE2 校验值。它在临时副本中完成以下修改：

1. 三个驱动配方改成同一个新版本，并把包发布号重置为1。
2. 四个 Omarchy 内核配方的 `_nvidiaver`改成新版本。
3. 每个内核的`pkgrel`增加1，强制重新构建对应 NVIDIA 模块。
4. 替换所有旧下载文件的校验值。
5. 检查非注释内容中是否仍残留旧版本或旧校验值。

只有临时副本通过检查后，脚本才把修改写回配方。它解决的是维护者容易只升级用户态库、漏掉某个内核变体的问题。

随后两组源码检查继续充当发布门禁：

- `nvidia-open-lockstep.sh`检查`nvidia-utils`、`nvidia-open-dkms`、`lib32-nvidia-utils`以及四种内核的开放模块版本完全一致；ARM补丁还要逐文件一致。
- `nvidia-580xx-lockstep.sh`检查580xx用户态库、32位库、三个x86内核的模块版本一致，并检查每个内核确实声明580xx子包，补丁数量、顺序和内容也一致。

```text
上游 NVIDIA 新版本
        ↓
bump-nvidia 同步修改整个版本组
        ↓
提高所有内核 pkgrel，触发模块重建
        ↓
lockstep 测试检查版本和补丁副本
        ↓
所有内核构建通过
        ↓
驱动与内核模块一起进入仓库
```

源码：[版本联动脚本](../../source-snapshots/omarchy-pkgs/e557477a1753/bin/bump-nvidia)、[开放模块联动检查](../../source-snapshots/omarchy-pkgs/e557477a1753/tests/nvidia-open-lockstep.sh)、[580xx 联动检查](../../source-snapshots/omarchy-pkgs/e557477a1753/tests/nvidia-580xx-lockstep.sh)、[上游同步说明](../../source-snapshots/omarchy-pkgs/e557477a1753/docs/upstream-sources.md)。

### 3.6 安装和升级时如何进入实际系统

Omarchy 安装脚本先识别 GPU 代际。带 GSP 固件的 Turing 及更新 GPU 使用开放模块；Maxwell、Pascal、Volta 使用580xx分支。开放模块迁移脚本只在机器安装的内核全部是`linux-omarchy`时，才把`nvidia-open-dkms`替换为`linux-omarchy-nvidia-open`。如果机器还保留其他内核，继续使用DKMS，因为一个 Omarchy 内核的预编译模块不能服务另一个内核。

```text
检查已安装内核
      ↓
只有 linux-omarchy？
├─ 是 → 安装对应预编译 NVIDIA 子包，替换 DKMS
└─ 否 → 保留 DKMS，为每个非 Omarchy 内核分别构建模块
```

安装模块子包会改变`/usr/lib/modules/*/extramodules/`。Omarchy 使用的 mkinitcpio 事务钩子明确监听该目录，在软件包事务结束后重建 initramfs。安装脚本还把`nvidia`、`nvidia_modeset`、`nvidia_uvm`和`nvidia_drm`加入早期加载列表，使新启动镜像包含所选驱动。

当前本地 Omarchy 主仓库快照已经为开放模块采用预编译路径，旧架构的安装分支仍选择`nvidia-580xx-dkms`；更新的包仓库已经生成三个 x86 内核各自的580xx预编译子包。说明该设计先覆盖开放驱动，随后扩展到580xx分支。

源码：[开放模块迁移](../../source-snapshots/omarchy/58a8c6aec092/migrations/1793685083.sh)、[NVIDIA 硬件安装分支](../../source-snapshots/omarchy/58a8c6aec092/install/hardware/nvidia.sh)、[GSP GPU 识别](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-hw-nvidia-gsp)、[非 GSP GPU 识别](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-hw-nvidia-without-gsp)、[initramfs 事务钩子](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/limine-mkinitcpio-hook/mkinitcpio-install.hook)。

### 3.7 Omarchy 相比普通 Arch 真正多做了什么

| 层次 | Arch 已有能力 | Omarchy 的系统增量 |
| --- | --- | --- |
| 模块构建 | 标准 Arch 内核可使用预编译 NVIDIA 包，也可使用 DKMS | 为自己的多个自定义内核分别生成匹配模块 |
| GPU 分支 | 提供主线 NVIDIA 驱动与 DKMS 方案 | 同时维护开放模块和旧架构580xx分支，并按硬件代际选择 |
| 版本一致性 | 包依赖处理单个仓库中的版本关系 | 把64位库、32位库、DKMS备用包和所有自定义内核纳入同一联动组 |
| 构建可信链 | Linux支持模块签名 | 用每次内核构建自己的密钥签署同批外部模块 |
| 发布检查 | 软件包构建与仓库测试 | 用lockstep测试阻止漏改内核版本、驱动版本或补丁副本 |
| 升级迁移 | 用户可自行在预编译包和DKMS间选择 | 在仅运行Omarchy内核的机器上自动从开放模块DKMS切换到预编译包 |
| 启动镜像 | mkinitcpio可重建initramfs | 监听`extramodules`变化并把NVIDIA模块纳入Omarchy启动镜像更新链 |

**因此，这项工作的价值主要是驱动交付可靠性和升级一致性，不是提高 GPU 运行性能。** 用户升级 Omarchy 内核时不再承担本机编译开放模块的时间和失败风险；包管理器会阻止内核、模块与用户态库版本错配；模块在发布前已经完成目标内核编译和签名。对于灵玑 OS，最值得借鉴的是“自定义内核、关键外部模块、用户态运行库、启动镜像”作为同一发布单元进行版本联动和构建验收。
## 4 NVIDIA 580xx：两项外部显示兼容补丁

### 4.1 原子模式设置默认开启

第一份补丁把`nv_drm_modeset_module_param`从`false`改为`true`。原子模式设置让Wayland合成器通过一组完整状态提交显示模式、平面和帧缓冲更新。默认开启后，用户不需要再额外设置`nvidia_drm.modeset=1`才能进入这条Wayland显示路径。

补丁头明确记录作者为Peter Jung，因此这是Omarchy采用的外部补丁。

源码：[默认启用原子模式设置](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/nvidia580-0001-Enable-atomic-kernel-modesetting-by-default.patch)。

### 4.2 系统内存帧缓冲也注册为NVKMS表面

第二份补丁改变帧缓冲初始化：原代码发现帧缓冲位于系统内存、而显卡拥有独立显存时，把`pSurface`保留为空；补丁删除这一分支，所有帧缓冲都调用`createSurface()`注册到NVKMS。

```text
原路径：系统内存帧缓冲 → 不创建 NVKMS surface → pSurface = NULL

补丁后：系统内存帧缓冲 → createSurface() → 后续光标路径获得有效 surface
```

该补丁用于修复580xx驱动在Wayland硬件光标路径中的崩溃。它是针对NVIDIA驱动行为的兼容修复，不是Omarchy自己实现的光标或显示算法。

源码：[硬件光标修复](../../source-snapshots/omarchy-pkgs/e557477a1753/pkgbuilds/linux-omarchy/nvidia580-0002-Fix-hardware-cursor-crash.patch)。

## 5 对灵玑OS可借鉴的层次

1. **硬件策略层：** 像AMD PerfOpt一样，先用明确的硬件能力、设备类型和地址域作为启用条件，再处理挂起恢复与解绑清理。
2. **驱动回移层：** 对影响目标硬件的上游功能和修复建立固定补丁组，记录适用内核、设备和依赖顺序。
3. **内核模块交付层：** 自定义内核发布时同步构建外部模块，执行版本锁定、签名和升级检查。
4. **归因层：** 报告分别写明“系统集成增量”和“补丁原创来源”，避免把采用外部补丁表述为系统独有算法。
