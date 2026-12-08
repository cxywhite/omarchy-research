# 外部大文件与恢复实验环境

仓库内保存研究源码、实验实现、合成输入、测量结果和分析；下面的大文件按固定版本另行获取。

| 资产 | 获取与核验 | 如何在本地测试 |
| --- | --- | --- |
| Qwen2.5-0.5B-Instruct Q4_K_M 权重 | [固定修订、下载URL、491400032字节及SHA-256](../experiments/agent/materials/environment-setup.md#外部大文件及获取位置) | [文件工具闭环](../experiments/agent/materials/environment-setup.md#第二步真实模型api与文件工具最小闭环)或[CPU推理基准](../experiments/system/materials/environment-setup.md#2-下载模型和引擎执行一次真实cpu推理基准) |
| llama.cpp Windows Vulkan b13043 | [官方包、构建号与SHA-256](../experiments/agent/materials/environment-setup.md#外部大文件及获取位置) | 使用已有 NVIDIA 驱动，按指南启动本机服务 |
| llama.cpp Linux CPU b11046 | [下载和哈希校验工具](../experiments/system/materials/reproduction/prepare-cpu-model.py) | [单次CPU基准入口](../experiments/system/materials/reproduction/run-cpu-model.py) |
| Arch Linux 历史镜像 | [版本、官方镜像与校验记录](../experiments/system/materials/environment-setup.md#1-环境与不随仓库分发的资产) | 在独立虚拟机运行系统夹具，并记录本次内核与CPU预算 |
| Agent 客户端运行时 | [各受测版本、下载记录与隔离配置](../experiments/agent/materials/environment-setup.md) | 按具体客户端的闭环脚本重建测试目录与认证 |
| 已有虚拟磁盘、保存状态和浏览器会话 | 作为原实验本地档案保存；仓库提供脚本、配置证据和逐轮结果 | 使用新实验环境生成运行态，不导入个人浏览器或会话数据 |

建议把下载内容放在仓库根目录的 `external/`，新测试输出放在 `reproduction-output/` 下的不同批次。两者已被 `.gitignore` 排除。首次运行下载器会检查目标目录尚不存在；校验失败保留下载文件并停止，不覆盖已有文件。
