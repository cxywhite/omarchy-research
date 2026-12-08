# 路线2实验计划

## 目标与归因

路线2把模型放在Windows宿主RTX 4060上，Omarchy客体只运行Agent客户端和工具。它回答三个问题：

1. Omarchy客体能否通过Host-only网络连接受保护的宿主模型端点；
2. Pi和OpenCode能否使用一次性overlay完成普通推理与结构化工具链；
3. Omarchy用量统计能否把该端点归入本地或局域网模型。

```text
宿主负责：CUDA模型加载、token生成、GPU资源
Omarchy负责：端点适配、客户端启动、工具执行、用量归类
Agent负责：工具请求、结果回传后的继续推理
```

## 安全网络

- 服务地址：`192.0.2.10`，即VirtualBox Host-only宿主地址。
- 端口：正式启动前从高位端口中选择未占用端口，并写入`coordination-status.json`。
- 禁止：监听`0.0.0.0`、监听WLAN地址、复用现有API密钥、修改客户端长期配置。
- 认证：每次实验生成随机密钥，密钥只写到路线2专用文件；共享状态只记录该文件路径摘要。
- 客体连接：只允许精确的Omarchy Host-only地址访问。需要防火墙规则时先记录精确命令与影响，再等待明确授权。

## 执行阶段

### R2-0 运行前安全门

1. 宿主可用内存足以同时运行Omarchy VM和模型服务，并保留Windows余量；
2. RTX 4060空闲显存高于模型预计峰值1 GiB；
3. D盘余量大于15 GiB；
4. Host-only地址存在；选择的高位端口未监听；
5. 运行时与模型SHA256已记录；
6. 另一任务使用的VM已正常结束，不强制停止进程。

### R2-1 宿主CUDA服务

- 使用现有GGUF与固定Windows CUDA运行时；
- 绑定Host-only精确地址；
- 检查无密钥拒绝、正确密钥通过、模型列表与实际模型ID一致；
- 固定普通提示预热一次、正式三轮；
- 保存请求、响应、服务日志和启动命令；
- 采集首token、生成速度、总耗时、GPU显存/利用率/功耗、宿主CPU/RAM。

### R2-2 客体连通和临时overlay

- 客体先请求`/v1/models`和普通聊天接口；
- Pi和OpenCode各自使用只对本次进程生效的配置；
- 运行前后计算长期配置摘要，确认没有改变用户配置；
- 各客户端普通推理三轮。

### R2-3 结构化工具调用

共用上级目录的随机nonce夹具。每个客户端连续三轮执行：

```text
读取input.txt
  → sha256sum input.txt
  → 读取missing.txt并得到ENOENT
  → 失败后继续创建agent-output.json
  → 读回并把工具结果交给模型
  → 模型继续推理并完成最终答案
  → 两个独立校验器检查事件链和文件
```

成功判据为`validate-tool-trace.py`与`verify-fixture.py`均返回通过。正文中出现工具JSON不计入结构化工具调用。

### R2-4 用量统计

真实会话完成后读取Omarchy用量面板与原始会话记录，核对Pi、OpenCode请求是否归入Local models或局域网自托管模型，且复制历史没有重复累计。

## 结果字段

逐轮使用共享`run-summary-header.csv`：

- `execution_target=windows_host`
- `accelerator=rtx4060`
- `connection_path=host_only_api`
- `condition=route_2_host_gpu`

结果分别报告三轮原始值、算术平均数、P95、最小值、最大值和失败阶段。