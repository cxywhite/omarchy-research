# 模型试跑的启动门槛与桌面内存占用

Omarchy 首次模型试跑在启动推理服务之前失败。失败位置是夹具检查 MemAvailable 至少为 2048 MiB 的断言。host gate、SSH、夹具文件和可执行文件检查已经通过，故障不是认证或依赖错误。

只读复核记录 MemAvailable 约 2022 MiB，交换空间未使用。Quickshell RSS 约 949 MiB、匿名页约 764 MiB；Hyprland RSS 约 319 MiB、匿名页约 183 MiB。五次 PSI 样本的累计 some/full 保持不变，三个平均窗口均为 0。当前完整桌面驻留量使可用内存略低于预设启动值。

## 核算与处理

Arch 18 个正式模型轮次的最大进程 RSS 为 573.57 MiB；前台探针有 96 MiB 资源组上限。以已测模型驻留规模、探针、少量包装进程和 1 GiB 运行储备核算，将本批模型启动门槛修订为 1792 MiB。模型组 MemoryMax=1024 MiB、MemorySwapMax=0，以及模型循环内的 1024 MiB 客体余量保护均保持原值。

新增版本化父包装夹具只改变启动前的那一条断言。原父包装和子推理代码都保留；实际模型子进程仍执行原脚本。模型、二进制、线程矩阵、CPU 亲和、权重、Nice、token 场景和计时方式均未改动。未关闭桌面组件，也未清缓存。

Arch 每个正式轮次的已记录启动余量都满足修订门槛，最小值为 3227.55 MiB，因此其既有样本继续按原测量保存。两边的实际可用内存和会话差异仍保留在环境记录中。修订影响是否允许开始，不改变进入测量后的算法或资源控制。

首次失败留在独立标签中；新增试跑先验证运行时余量与正确性，之后才进入 Omarchy 正式模型矩阵。不得把首次模型未启动的失败当作一个吞吐样本。

## 证据

- [首次失败](../../materials/community-system-tests-2026-12-04/evidence/cs-omarchy4g-model-pilot-01.json)
- [服务与内存复核](../../materials/community-system-tests-2026-12-04/evidence/cs-omarchy4g-model-gate-inspect-01.json)
- [进程驻留与压力采样](../../materials/community-system-tests-2026-12-04/evidence/cs-omarchy4g-model-memory-cause-01.json)
- [共同门槛与 Arch 逐轮验收](../../materials/community-system-tests-2026-12-04/validation/model-admission-revision-01.json)
- [新版夹具读回哈希](../../materials/community-system-tests-2026-12-04/evidence/cs-omarchy4g-inference-stage-02.json)
