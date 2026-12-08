# 路线2：Windows宿主GPU服务，Omarchy客体连接

## 当前状态

Windows宿主已使用RTX 4060真实运行Qwen2.5-0.5B-Instruct。llama.cpp b13043 Vulkan便携运行时通过官方SHA256校验，服务仅监听`127.0.0.1`并要求独立API密钥。三轮普通推理和复合结构化工具链已经完成；服务随后正常清理，端口和GPU显存已经释放。

```text
Windows宿主 RTX 4060
        │ llama.cpp Vulkan GPU卸载
        │ 127.0.0.1:56471 + 随机实验密钥
        ▼
普通推理三轮             已通过
复合结构化工具调用       已通过
多轮自主工具规划         0.5B模型未通过
        │
        ▼
Omarchy客体接入           内存安全门未通过，未启动
```

完整数字、原始证据和归因见[真实部署结果](../../../../../../agent-integration-studies/local-model-services/deployment-tests/host-gpu/real-deployment-result.md)。本轮GPU吞吐、显存和功耗属于Windows宿主与llama.cpp后端；Omarchy的Pi/OpenCode端点转换、客体连接和用量归类仍需在客体安全门通过后继续。

- [experiment-plan.md](../../../../../../agent-integration-studies/local-model-services/deployment-tests/host-gpu/experiment-plan.md)：安全网络、执行顺序、指标和成功判据。
- [environment-gap.md](../../../../../../agent-integration-studies/local-model-services/deployment-tests/host-gpu/environment-gap.md)：已有资产、缺口和预算。
- [real-deployment-result.md](../../../../../../agent-integration-studies/local-model-services/deployment-tests/host-gpu/real-deployment-result.md)：宿主GPU真实部署、性能、工具调用和归因。
- [pitfalls-real-deployment.md](../../../../../../agent-integration-studies/local-model-services/deployment-tests/host-gpu/pitfalls-real-deployment.md)：下载、工具调用、统计和正常停止的失败根因与复测。
- [coordination-status.json](coordination-status.json)：供路线1与主任务读取的机器可读状态。
- `scripts/probe-openai-endpoint.py`：健康、认证、模型身份和普通推理探针。
- `scripts/collect-host-metrics.ps1`：Windows CPU/RAM与NVIDIA GPU指标采集。
- `runs/`：逐轮原始请求、响应和客户端日志。
- `analysis/`：三轮汇总与归因。

路线2与上级目录共用`create-fixture.py`、`verify-fixture.py`、`validate-tool-trace.py`和`run-summary-header.csv`。