# 12月8日 Agent 闭环证据索引

本索引只列进入最终报告的成功结果。实验原始文件保持原样；表中的“归属”用于区分固定 Omarchy 入口、正式连接组件和研究适配。

| 能力 | 归属 | 已验收结果 | 原始结果 |
| --- | --- | --- | --- |
| Skill 生命周期 | 固定 Omarchy 分发脚本 | 7类客户端入口完成初始化、升级、开发源码切换和切回；新增 `beta` 自动出现；用户目录与外部链接保留 | [skill-lifecycle-02](../materials/closure/results/skill-lifecycle-02.json) |
| Codex 新建与恢复 | 固定 `omarchy-agent` 入口 | Codex 0.174.0 完成新会话、指定会话恢复和最近会话恢复；隔离会话记录生成 | [codex-omarchy-closure-11](../materials/closure/results/codex-omarchy-closure-11.json) |
| DSH Web 新任务 | 固定 `omarchy-agent` 入口 | 真实 Chromium 完成工作区选择、任务粘贴与提交；本地模型请求成功并生成会话文件 | [dsh-omarchy-web-closure-21](../materials/closure/results/dsh-omarchy-web-closure-21.json) |
| Pi 文件读取 | 固定入口消费正式 Pi overlay | 真实本地模型调用 `read`，工具结果和最终回答包含夹具标记 | [pi-formal-path-06](../materials/closure/results/pi-formal-path-06.json) |
| Pi 会话恢复 | 固定入口消费正式 Pi overlay | 两个独立进程复用会话文件，第二轮请求包含首轮历史并返回首轮标记 | [pi-session-resume-02](../materials/closure/results/pi-session-resume-02.json) |
| OpenCode 文件读取 | 正式 OpenCode overlay | 普通回答与 `read` 工具成功，回答包含夹具标记；本轮直接运行 OpenCode | [opencode-formal-generator-02](../materials/closure/results/opencode-formal-generator-02.json) |
| Qwen Code 文件读取 | 正式 Qwen overlay | Qwen Code 0.29.5 调用 `read_file`，最终答案精确匹配夹具标记 | [qwen-final-answer-11](../materials/closure/results/qwen-final-answer-11.json) |
| Cline 读写与恢复 | 未登记客户端研究适配，15行 | Cline 3.0.76 完成 MCP 读写、输出文件精确核验和第二进程原生恢复 | [cline-research-closure-13](../materials/closure/results/cline-research-closure-13.json) |
| Aider 修改与恢复 | 未登记客户端研究适配，19行 | Aider 0.86.2 精确修改文件并创建历史；第二进程恢复首轮标记 | [aider-research-closure-06](../materials/closure/results/aider-research-closure-06.json) |
| Herdr 会话钩子 | Omarchy 映射＋Herdr 钩子 | 有效 `SessionStart` 发送窗格与会话关联；错误事件和继承会话不一致事件不发送 | [herdr-session-hook-closure-01](../materials/closure/results/herdr-session-hook-closure-01.json) |
| 登录续接状态机 | 固定 Omarchy 源码顺序检查 | 服务启用失败保留原待办；并发新待办不被旧流程清除；待办在目录检查和启动前消费 | [login-resume-state-machine-closure-01](../materials/closure/results/login-resume-state-machine-closure-01.json) |

## 结果解释

```text
固定入口成功
  → 说明 Omarchy 已有启动或恢复转换实际命中客户端

正式 overlay 成功
  → 说明 Omarchy 连接生成器能把受管模型交给目标客户端

研究适配成功
  → 接入方法和工作量已经实测；固定产品源码状态仍为未登记
```

Codex 和 DSH 使用4K测试模型时分别采用了实验层上下文缩减，该处理属于实验夹具。Cline、Aider 的工具和会话能力来自客户端自身，研究适配负责入口、模型连接和恢复参数转换。

