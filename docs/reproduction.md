# 从克隆仓库到本地测试

```text
阅读报告
   ↓
检查仓库文件、结果格式和引用
   ↓
选择复测路径
   ├── Windows + NVIDIA：本地模型 API → 文件工具 → 答案核对
   ├── Linux CPU：下载模型 → llama-bench → 线程数对照
   └── Linux 系统机制：CPU权重 / memory.high / C函数 / zstd夹具
```

## 1 离线核验

需要 Python 3.10 或更新版本。从仓库根目录运行：

```bash
python -B scripts/check-repository.py
```

检查入口、文件指纹、结构化数据、Markdown 与 HTML 实验索引的跳转，以及 `#L` 源码行号。检查器只读已有文件，不启动实验。

## 2 真实模型与工具调用

[Agent 环境准备](../experiments/agent/materials/environment-setup.md)提供 Qwen2.5-0.5B Q4_K_M 的固定修订与校验值、llama.cpp Vulkan 版本、启动命令、认证设置和文件工具测试。模型请求读取新夹具的随机标记，程序实际读取文件、回传结果，再核对最终回答。

这一最小测试先确认模型接口与工具协议。七种客户端的 Omarchy 接入实验继续从 [11项闭环索引](../experiments/agent/materials/README.md)进入；每项列出原始实施脚本、输入、结果及根因复测。运行原始实施脚本前，按环境说明设置新的 HOME/XDG、测试目录、客户端版本和服务地址。

## 3 系统策略和性能对照

[系统环境准备](../experiments/system/materials/environment-setup.md)给出可逐项执行的 CPU 模型、资源组权重、组内 Nice、内存执行者、请求分类函数和解压路径测试。先比较任务输出和校验值，再比较前台收益、每个后台的代价及总工作量。

原始逐轮结果保留在实验包，复测写入独立新目录。核对 CPU 预算、内核、引擎和库版本后，解释本次对照；不同机器产生的耗时应结合各自环境分析。

## 4 源码核对

[源码目录](../source-code/README.md)按项目和版本提供实际文件。系统报告中的补丁链接直接打开仓库内补丁，Agent 的 SRC 引用进入 [编号索引](../source-code/agent-source-index.md)。无 Git 元数据的原始归档用内容指纹标识，和固定提交分别保存。
