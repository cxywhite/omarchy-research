# 会话内存保护迁移：隔离闭环实验

## 目的

验证 Omarchy 迁移 `1795790700.sh` 如何等待设置包提供的 systemd drop-in、读取当前管理器值、按需触发 reload/restart，并由迁移管理器写入完成标记。drop-in 是附加到既有 systemd 单元或管理器配置上的小配置文件，本实验中的文件用于写入会话内存保护和 oomd 压力响应参数。

## 方法

实验运行固定源码中的原始迁移及 `omarchy-migrate` 管理器副本。只将迁移脚本写死的 `/etc/systemd/` 读取路径重定向到本轮新建的隔离目录；`systemctl`、`sudo`、`oomctl`、`id` 和通知调用均由 Bash 测试函数拦截。包配置内容从本地固定 Omarchy 源码快照复制。测试管理器在 reload/restart 后根据配置返回模拟有效值。

流程：

```text
缺少三个系统 drop-in
  → 迁移返回 75，管理器不写完成标记
  → 把源码中的配置文件放入隔离目录
  → 原迁移脚本检查旧值并记录 system reload、oomd restart、user reload
  → 测试管理器读回 MemoryLow=805306368、oomd=60%/10s
  → 管理器写完成标记
  → 第二次执行跳过迁移，不增加 systemd 调用
```

## 结果

所有断言通过。第一次缺依赖时迁移保持待执行；配置文件到位后，三个系统级 MemoryLow 单元和用户 `session.slice` 的测试读回值均变为 805306368 字节（768 MiB），oomd 测试读回值变为 60%/10 秒。完成标记生成后第二次运行没有新增服务管理调用；管理器仍按原逻辑清理一次迁移通知。逐次输出与调用顺序见 `evidence/result.json` 和 `evidence/case-01/evidence/boundary-calls.log`。

## 结论

该实验闭环了 Omarchy 会话内存保护迁移的配置检测、延期、reload/restart 分派和完成记录行为。管理器有效值由隔离测试替身产生，因此结果归类为“原迁移脚本 + 原迁移管理器的隔离集成测试”；没有运行真实 systemd，也没有改变系统配置。

源码指纹和改写范围见 `evidence/result.json`；完整实验程序为 `scripts/run-experiment.py`。

## 核验补充

源码在发现第一个系统单元 `MemoryLow` 旧值后会停止继续查询其余系统单元；随后一次 `daemon-reload` 使隔离测试替身按三个 drop-in 分别生成读回值。`oomd` 与用户 `session.slice` 则各自执行独立的状态检查与重载分支。第二次调用跳过迁移本体和所有 `systemctl` 调用，但迁移管理器仍按原逻辑调用一次通知清理。逐轮核验见 `analysis/result-verification.md`。
