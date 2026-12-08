# Windows宿主CUDA环境缺口

## 已核验资产

| 项目 | 实测结果 | 路线2用途 |
| --- | --- | --- |
| GPU | NVIDIA GeForce RTX 4060 Laptop GPU，8,188 MiB | 宿主推理加速 |
| 驱动与CUDA | 驱动576.57；`nvidia-smi`报告CUDA 12.9 | 驱动层可用 |
| PyTorch | 2.14.0+cu126，CUDA可用，设备能力8.9 | 已验证CUDA实际计算 |
| 显存 | 盘点时约6,992 MiB空闲 | 足够容纳0.5B基线；正式启动前重测 |
| 模型 | Qwen2.5-0.5B-Instruct Q4_K_M GGUF，468.64 MiB | 共享真实模型基线 |
| Host-only地址 | 192.0.2.10/24 | 只向VirtualBox客体提供端点 |

CUDA烟雾测试在GPU上计算`sum(arange(1024)^2)`，返回357,389,824，说明PyTorch确实使用RTX 4060完成计算。

## 当前缺口

1. Windows没有`llama-server`、Ollama或其他可直接加载GGUF并提供OpenAI兼容接口的CUDA运行时。
2. Python只有CUDA版PyTorch，没有Transformers、llama-cpp-python、tokenizer或可加载的Hugging Face模型权重。
3. 现有Linux llama.cpp包不能在Windows直接执行。
4. 因此当前不能安全启动真实CUDA模型API，也不能生成端点密钥和客户端overlay。

## 后续最小补充方案

优先补充一个可解压到本目录、无需安装和全局配置的固定版本Windows CUDA llama.cpp包。复用现有GGUF，不再下载模型。运行时需提供：

- `llama-server.exe`及同包CUDA DLL；
- 固定版本或提交号和SHA256；
- 支持OpenAI兼容聊天接口和结构化`tool_calls`；
- 只绑定`192.0.2.10`，不监听`0.0.0.0`；
- 支持API密钥或由精确地址与Windows防火墙规则共同限制。

下载前仍需确认D盘保留至少15 GiB余量。若运行时本身不支持结构化工具调用，普通文本实验可以完成，但工具链在协议层停止。