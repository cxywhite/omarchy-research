# Aider 研究适配最小闭环

本实验验证研究适配的 Omarchy 统一入口能启动 Aider、让 Aider 通过宿主本地模型修改隔离文件，并使用 Aider 原生历史文件恢复会话。

```text
omarchy-agent-research --agent aider --prompt "末尾增加一个换行"
        |
        v
Aider 0.86.2 + qwen2.5-0.5b-instruct-q4-k-m
        |
        v
path/to/fixture.txt: 24 字节 → 25 字节
        |
        v
--session history → 返回 AIDER_MEMORY_2026_12_08_EDIT_R6
```

结果记录在 `result.json`。文件前后哈希为：

- 改前：`9d23a7eb672c82394d38bded16718601bf471c35c11f8303224995fdba24681f`
- 改后：`310c28140591c6d009689910f39b0aedd0ace7252b478860b14f024807a17004`

该实验属于研究适配验证：统一入口中的 Aider 分支是本轮为未登记客户端增加的适配代码，原 Omarchy 源码副本哈希保持不变。
