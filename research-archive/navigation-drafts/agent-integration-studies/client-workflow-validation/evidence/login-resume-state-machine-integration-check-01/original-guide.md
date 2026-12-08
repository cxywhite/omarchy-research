# 登录续接状态机检查

## 目的

核对 `omarchy-agent-resume` 在设置待办、消费待办和并发设置新待办时的真实顺序。

## 方法

从固定源码提取关键操作顺序，并用只追加状态模型重放四个场景：服务启用失败、服务启用成功、工作目录缺失、旧任务消费后并发设置新任务。客户端自身的会话恢复复用已完成的 Pi 两进程恢复实验。

## 结果

- 用户服务启用成功后才发布新待办；启用失败时旧待办保持不变。
- 旧待办在锁内取出后，再释放锁并启动客户端；此后设置的新待办不会被旧流程清除。
- 待办在工作目录检查和 `omarchy-agent` 启动前已经消费。工作目录缺失或客户端启动失败时，源码没有重新写回该待办。

因此，报告应把保护范围写成“服务启用失败保留旧待办、并发新待办不被旧流程清除”，不能概括为“续接失败都会保留待办”。

结构化结果：[login-resume-state-machine-closure-01.json](../../../../../../agent-integration-studies/client-workflow-validation/results/login-resume-state-machine-integration-check-01.json)。
