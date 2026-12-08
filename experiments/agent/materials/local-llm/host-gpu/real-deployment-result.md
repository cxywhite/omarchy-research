# 路线2真实部署结果：RTX 4060宿主模型服务

## 结论

Windows宿主已经使用RTX 4060真实运行Qwen2.5-0.5B-Instruct，并通过受认证的OpenAI兼容接口完成三轮普通推理和一次完整复合工具调用。服务仅监听`127.0.0.1`，使用独立随机密钥，实验结束后通过标准控制台信号正常清理并释放端口。

Omarchy客体未启动。复测时Windows可用内存为5.90 GiB，另一台VirtualBox客体仍占用约6.221 GiB，没有达到9 GiB安全门。因此Pi和OpenCode接入留待客体安全门通过后继续。

```text
Qwen2.5-0.5B GGUF
        │
llama.cpp b13043 Vulkan后端
        │ RTX 4060 GPU卸载
        ▼
127.0.0.1:56471 + 独立API密钥
        │
        ├─ 三轮普通推理             已通过
        └─ 结构化复合工具调用       已通过
                  │
                  ├─ 读取input.txt
                  ├─ missing.txt返回ENOENT
                  ├─ 写入agent-output.json
                  └─ 结果回传后模型继续回答
```

## 运行时与隔离

- 运行时：llama.cpp b13043 Windows Vulkan便携包。
- 来源：llama.cpp官方GitHub Release。
- 官方与本地SHA256均为`d5a066fc096a97da4e26a37050bdcdaa18404f596dc59d147a771db0be13fc87`。
- 模型SHA256为`74A4DA8C9FDBCD15BD1F6D01D621410D31C6FC00986F5EB687824E7B93D7A9DB`。
- 服务监听证据为`127.0.0.1:56471`，没有绑定`0.0.0.0`、无线网卡或Host-only地址。
- 未认证访问返回401；认证访问返回200；模型ID为`qwen2.5-0.5b-instruct-q4-k-m`。
- 没有安装软件，没有修改驱动、PATH、注册表、Windows服务和防火墙。

## 普通推理结果

每轮使用同一中文提示、温度0、最多96个输出token。TTFT是“从发送请求到收到第一个生成token的时间”。

| 轮次 | TTFT | 总耗时 | 输出速度 | 说明 |
| --- | ---: | ---: | ---: | --- |
| 1 | 6285.582 ms | 7428.565 ms | 83.991 token/s | 首次请求包含模型预热和首次图计算 |
| 2 | 10.316 ms | 400.736 ms | 245.889 token/s | 稳态，提示缓存命中50 token |
| 3 | 7.199 ms | 399.327 ms | 244.818 token/s | 稳态，提示缓存命中50 token |
| 第2—3轮平均 | 8.758 ms | 400.031 ms | 245.353 token/s | 稳态口径 |

30个资源采样点显示：GPU利用率平均9.27%、峰值66%；显存占用平均1608.47 MiB、峰值1753 MiB；功耗平均7.13 W、峰值51.85 W。宿主CPU总利用率平均10.51%、峰值25.22%；可用内存最低5935 MiB。

## 工具调用结果

### 多轮自主工具规划

0.5B模型能在首轮产生原生结构化`tool_calls`，但不能稳定完成三步多轮工具规划：

1. 首次尝试一次并行发出读取、缺失文件和写入三个调用，在取得读取结果前使用全零占位值写文件。事件链通过，文件内容验证失败。
2. 客户端改为逐步开放工具并关闭并行后，模型完成第一次读取，但第二轮只输出“下一步读取missing.txt”的自然语言，没有返回结构化调用。
3. 指定下一函数并移除并行参数后结果仍相同。

这说明该0.5B模型适合验证接口和简单调用，不能作为多轮自主Agent能力的合格模型。

### 复合工具链

将受控步骤封装为一个`process_fixture`工具后，完整链路通过：

```text
模型返回结构化process_fixture调用
                ↓
客户端读取随机nonce与SHA256
                ↓
读取missing.txt得到真实ENOENT
                ↓
写入agent-output.json
                ↓
工具结果回传模型
                ↓
模型继续回答并复述真实结果
```

事件验证器与文件内容验证器均返回`passed=true`。写入结果包含`sum=42`、正确SHA256、随机nonce和`missing_read=failed`，输入文件保持不变。

## Omarchy归因

本轮实际验证的是宿主GPU推理服务和OpenAI兼容Agent接口。RTX 4060吞吐、显存和功耗属于Windows宿主与llama.cpp Vulkan后端，不属于Omarchy优化。

Omarchy相关部分仍需在客体启动后验证：Pi/OpenCode临时配置转换、客体到宿主端点的连接、跨客户端工具调用，以及局域网模型用量归类。

## 证据入口

- `validation/vulkan-package-official-hash-verification.json`：官方运行时SHA256校验。
- `runs/real-deployment-2026-12-07-01/authentication-and-identity.json`：认证和模型身份。
- `runs/real-deployment-2026-12-07-01/listener-netstat.txt`：回环监听。
- `runs/real-deployment-2026-12-07-01/inference-three-runs/`：逐轮请求、SSE响应和结果。
- `runs/real-deployment-2026-12-07-01/inference-and-resource-summary-corrected.json`：推理与资源汇总。
- `runs/real-deployment-2026-12-07-01/tool-call-attempt-01/`至`tool-call-attempt-04-forced-no-parallel-flag/`：失败、根因和复测。
- `runs/real-deployment-2026-12-07-01/tool-call-attempt-05-composite/`：通过的工具链及独立验证。
- `runs/real-deployment-2026-12-07-01/service-stop-verification.json`：正常清理和端口释放。
