# Omarchy Research

**Omarchy 系统与 Agent 优化调研。** 从源码和实际实验分析 Omarchy 相比 Arch/Linux 增加了哪些系统策略、客户端适配和模型管理能力，为灵玑 OS 提供参考。

## 两组报告

| 研究主题 | 先读结论 | 查看详细分析 | 查看实验实现与结果 |
| --- | --- | --- | --- |
| Agent 与本地模型 | [Agent 上层报告](reports/agent/overview.md) | [Agent 详细报告](reports/agent/detailed.md) | [Agent 实验包](experiments/agent/materials/README.md) |
| 系统优化 | [系统上层报告](reports/system/overview.md) | [系统详细报告](reports/system/detailed.md) | [系统实验包](experiments/system/materials/README.md) |

```text
报告的结论
   ├── source-code/                 引用的实际源码、补丁、配置和 skill
   └── experiments/
          ├── 实验方法与环境
          ├── scripts / fixtures    实现与输入
          ├── results / evidence    逐轮输出
          └── analysis              统计、根因与复测
```

核验记录：[引用、数据和脱敏检查](validation/README.md)。

源码入口：[项目与版本](source-code/README.md)、[Agent 的 SRC 编号](source-code/agent-source-index.md)。专题入口：[Agent 与本地模型](topics/agent-local-llm/README.md)、[CPU、内存、GPU、存储与更新](topics/system-optimizations/README.md)。

## 克隆后怎么使用

1. **阅读与核验已有结果：** 在仓库根目录运行 `python -B scripts/check-repository.py`。只检查文件、SHA-256、JSON、研究文档链接和源码行号，不启动模型。
2. **部署模型并测试文件工具：** 按 [Agent 环境准备](experiments/agent/materials/environment-setup.md) 获取固定版本权重和推理引擎，启动本机服务，再运行最小文件工具闭环。
3. **复测 CPU、内存与内核函数夹具：** 按 [系统实验环境准备](experiments/system/materials/environment-setup.md) 在独立 Linux 实验机运行。每次结果写入新目录。

[统一复现说明](docs/reproduction.md)解释这些测试的关系；[外部资产说明](docs/external-assets.md)列出权重、运行时和镜像的获取方式。

## 目录

| 目录 | 内容 |
| --- | --- |
| `reports/` | 两份上层报告和两份详细报告 |
| `topics/` | 逐项优化的专题说明 |
| `source-code/` | 按项目和固定版本保存的源码、补丁及许可证 |
| `experiments/agent/materials/` | Agent 接入、恢复、skill、工具调用及模型连接实验 |
| `experiments/system/materials/` | CPU、内存、更新、回收、存储和 GPU 实验 |
| `evidence/` | 报告引用的补充材料及裁剪后的实验截图 |
| `docs/` | 复现步骤、外部依赖、脱敏与命名说明 |
| `manifests/` | 文件清单、来源映射和校验值 |
| `validation/` | 引用完整性、格式和数据核验记录 |
| `scripts/` | 克隆后的离线检查入口 |

这是独立调研项目。研究内容的发布许可证由所有者选择；已收录上游文件的原有许可证见 [第三方来源说明](THIRD_PARTY_NOTICES.md)。
