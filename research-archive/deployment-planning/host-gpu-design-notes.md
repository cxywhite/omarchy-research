# 路线2：Windows宿主GPU服务，Omarchy客体连接

## 当前状态

当前状态为`blocked_by_missing_host_cuda_runtime`。Windows宿主的RTX 4060 Laptop GPU与CUDA版PyTorch已通过实际计算检查，但工作区内没有能加载现有GGUF权重并提供OpenAI兼容接口的Windows CUDA推理服务。按本轮约束，不下载或安装新运行时。

```text
Windows宿主 RTX 4060
        │ 精确绑定192.0.2.10:高位端口
        │ 随机实验密钥
        ▼
Omarchy客体
   ├─ Pi临时overlay
   └─ OpenCode临时overlay
        │
        ▼
同一工具夹具与独立校验
```

这条路线验证Omarchy能否把局域网或宿主模型端点转换为Pi、OpenCode可用的临时连接，并完成真实工具调用。模型运行在Windows宿主，因此GPU吞吐、显存和功耗属于宿主推理服务结果，不能写成Omarchy客体内的模型资源治理收益。

- [experiment-plan.md](../editorial-drafts/agent-integration-studies/local-model-services/deployment-tests/host-gpu/analysis/experiment-plan.md)：安全网络、执行顺序、指标和成功判据。
- [environment-gap.md](../editorial-drafts/agent-integration-studies/local-model-services/deployment-tests/host-gpu/analysis/environment-gap.md)：已有资产、缺口和预算。
- [coordination-status.json](../editorial-drafts/agent-integration-studies/local-model-services/deployment-tests/host-gpu/analysis/coordination-status.json)：供路线1与主任务读取的机器可读状态。
- `scripts/probe-openai-endpoint.py`：健康、认证、模型身份和普通推理探针。
- `scripts/collect-host-metrics.ps1`：Windows CPU/RAM与NVIDIA GPU指标采集。
- `runs/`：逐轮原始请求、响应和客户端日志。
- `analysis/`：三轮汇总与归因。

路线2与上级目录共用`create-fixture.py`、`verify-fixture.py`、`validate-tool-trace.py`和`run-summary-header.csv`。