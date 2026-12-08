# 环境搭建与真实工具任务复现

## 实验使用的组件与职责

```text
Windows宿主：RTX 4060 + llama.cpp Vulkan + Qwen2.5权重
                        ↑ 本地认证API
Omarchy客体：Codex / DSH / Pi / OpenCode / Qwen Code / Cline / Aider
                        ↓
              每次新建的隔离HOME、配置、任务目录和输出
```

本批11项最终闭环使用`Qwen2.5-0.5B-Instruct Q4_K_M`。Qwen Code是客户端名称，不是Qwen3模型。Pi 1.8.0、OpenCode 2.4.5、Qwen Code 0.29.5、Codex 0.174.0、Cline 3.0.76、Aider 0.86.2的实际启动、版本及参数保存在各job脚本和结果中。宿主GPU推理与Omarchy客体入口分别记录，实验层对小模型上下文的缩减见Codex和DSH方法说明。

## 外部大文件及获取位置

模型权重、运行时压缩包和客户端安装包由下载地址与哈希复核，研究仓库保存对应代码和测量数据。

| 依赖 | 固定版本与用途 | 获取地址 | 本地复现建议位置 / 已有SHA256 |
| --- | --- | --- | --- |
| 模型 | Qwen2.5-0.5B-Instruct，Q4_K_M，模型库修订`9217f5db79a29953eb74d5343926648285ec7e67` | [固定权重文件](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf) | `external/models/qwen2.5-0.5b-instruct-q4_k_m.gguf`；491400032字节；`74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` |
| 推理引擎 | llama.cpp `b13043`，构建`6606b17dd`，Windows Vulkan | [官方运行时](https://github.com/ggml-org/llama.cpp/releases/download/b13043/llama-b13043-bin-win-vulkan-x64.zip) | `external/llama-b13043/`；压缩包`d5a066fc096a97da4e26a37050bdcdaa18404f596dc59d147a771db0be13fc87` |
| Codex | CLI 0.174.0，Linux musl | [固定发布包](https://github.com/openai/codex/releases/download/rust-v0.174.0/codex-package-x86_64-unknown-linux-musl.tar.gz) | `external/codex-0.174.0/`；[原下载与校验记录](../../agent-integration-studies/client-workflow-validation/results/codex-standalone-download-05.json) |
| 其他客户端 | Pi/OpenCode/Qwen Code/Cline/Aider按上述受测版本 | 安装来源与版本记录见各实验部署脚本；客户端安装目录作为外部依赖 | 分别置于`external/clients/<client-version>/`；[Aider运行时记录](../../agent-integration-studies/client-workflow-validation/results/aider-runtime-inventory-01.json)、[Qwen Code版本记录](../../agent-integration-studies/client-workflow-validation/results/qwen-standalone-isolated-suite.json) |

运行时哈希依据：[官方包校验](../../agent-integration-studies/local-model-services/deployment-tests/host-gpu/validation/vulkan-package-official-hash-verification.json)。模型参数依据：[实际服务配置](../../agent-integration-studies/local-model-services/deployment-tests/host-gpu/test-cases/real-deployment-01/service-config.json)、[服务模型属性](../../agent-integration-studies/local-model-services/deployment-tests/host-gpu/test-cases/real-deployment-01/server-props.json)。这里的下载和启动命令是复现步骤，本轮归档未重新下载、启动模型或运行虚拟机。

## 第一步：建立独立实验目录

使用一个尚不存在的目录，并为本次实验生成新的密钥文件。服务仅监听回环地址。下方以`external/`保存已核验的大文件，`reproduction-output/case-001/`保存本次输出。

```powershell
# 在独立实验目录执行；模型和运行时先按上表获取并核验。
Get-FileHash -Algorithm SHA256 ./external/models/qwen2.5-0.5b-instruct-q4_k_m.gguf
Get-FileHash -Algorithm SHA256 ./external/llama-b13043-bin-win-vulkan-x64.zip
```

先生成本次专用密钥文件；以下命令只设置当前PowerShell会话的环境变量，不写系统环境变量，也不输出密钥。文件在仓库之外的新目录中使用独占创建方式写入。模型服务读取`LOCAL_MODEL_KEY_FILE`，测试客户端从同一文件设置`LOCAL_MODEL_API_KEY`。

```powershell
$privateCase = Join-Path ([System.IO.Path]::GetTempPath()) ("omarchy-model-" + [guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $privateCase) { throw 'Use a new private case directory' }
New-Item -ItemType Directory -Path $privateCase | Out-Null
$env:LOCAL_MODEL_KEY_FILE = Join-Path $privateCase 'model-api-key.txt'
python -c "import os,secrets; from pathlib import Path; f=Path(os.environ['LOCAL_MODEL_KEY_FILE']).open('x',encoding='ascii'); f.write(secrets.token_urlsafe(32)); f.close()"
$env:LOCAL_MODEL_API_KEY = [System.IO.File]::ReadAllText($env:LOCAL_MODEL_KEY_FILE).Trim()
```

模型服务的示例命令对应原记录中的Vulkan后端和4096窗口：

```powershell
./external/llama-b13043/llama-server.exe --model ./external/models/qwen2.5-0.5b-instruct-q4_k_m.gguf --alias qwen2.5-0.5b-instruct-q4-k-m --ctx-size 4096 --n-gpu-layers 99 --host 127.0.0.1 --port 56471 --api-key-file $env:LOCAL_MODEL_KEY_FILE --jinja
```

上述服务在当前终端前台运行。另开终端执行测试时，将同一私密密钥文件的路径填入`LOCAL_MODEL_KEY_FILE`，再从文件读取`LOCAL_MODEL_API_KEY`；不要在命令行参数或输出中粘贴密钥。

```powershell
# 新终端：输入的是密钥文件路径，不是密钥内容。
$env:LOCAL_MODEL_KEY_FILE = Read-Host '本次私密密钥文件的绝对路径'
$env:LOCAL_MODEL_API_KEY = [System.IO.File]::ReadAllText($env:LOCAL_MODEL_KEY_FILE).Trim()
```

Omarchy虚拟机通过宿主接口访问模型时，按自己的虚拟网络设置填写地址。发布脚本中的`192.0.2.*`是脱敏地址，需要替换为实验环境值。客户端HOME、XDG、配置和输出目录使用新的测试目录；不要使用已有用户会话或生产密钥。

## 第二步：真实模型API与文件工具最小闭环

新增[verify-local-model-tool.py](verify-file-tool.py)完成一个可直接核对的任务：模型选择`read_file` → 程序只读取新建测试目录的`input.txt` → 将结果回传模型 → 核对最终回答与随机标记完全一致。脚本只允许读取该夹具，不执行任意Shell工具，且拒绝复用已存在的输出目录。

```powershell
# 从仓库根目录执行，LOCAL_MODEL_API_KEY在当前进程环境中提供。
python -B reproduction-guides/agent-model-tests/verify-file-tool.py --base-url http://127.0.0.1:56471/v1 --model qwen2.5-0.5b-instruct-q4-k-m --case-dir ./reproduction-output/case-001
```

```text
input.txt（随机标记）
        ↓ read_file工具参数仅允许input.txt
模型结构化请求 → 实际文件读取 → 工具结果回传 → 最终答案精确比较
                                                   ↓
                           reproduction-output/case-001/result.json
```

输出包含两轮请求/响应、HTTP状态、耗时、工具名称/路径检查、最终答案及文件未修改检查。认证头和密钥不写入输出。入口只接受`/v1`路径、有效端口和回环/明确私网地址，支持`127.0.0.1`与`[::1]`；查询参数、片段、userinfo和重定向均被拒绝。请求不使用环境代理，每轮网络读取超时为180秒，单次响应最多4 MiB。该脚本是本次补充的最小复现入口；报告里的历史结果仍由上表对应的原job脚本生成。

## 第三步：按客户端复核Omarchy接入

1. [Pi原job](../../agent-integration-studies/client-workflow-validation/scripts/job-pi-formal-path-06.py)准备受测模型状态，调用正式overlay生成器，再通过`omarchy-agent --local-model`进入Pi；[生成字段](../../agent-integration-studies/client-workflow-validation/evidence/pi-formal-path-06/formal-overlay.txt)和[原始参数](../../agent-integration-studies/client-workflow-validation/evidence/pi-formal-path-06/original-pi-args.json)一起核对。
2. [OpenCode原job](../../agent-integration-studies/client-workflow-validation/scripts/job-opencode-formal-generator-02.py)和[Qwen Code原job](../../agent-integration-studies/client-workflow-validation/scripts/job-qwen-final-answer-11.py)保存正式生成器输出，再由客户端调用本地模型。执行时在新的HOME/XDG和工作目录中运行，按job内参数保持工具白名单、上下文窗口和stdin处理一致。
3. Codex用同一隔离`CODEX_HOME`进行四轮新建/恢复；Cline/Aider先应用研究入口补丁，再在对应独立配置目录中执行。具体命令、随机夹具内容、接口转换和恢复参数均在对应job脚本中。
4. 历史脚本中的`CASE`、状态根、runtime路径、API密钥文件和网络地址需要指向新建实验资源。每次输出使用新CASE，脚本中的`exist_ok=False`保留。完整会话库、浏览器profile和密钥文件由新环境产生，不从研究档案复制。

## 离线核验

只读验证全部入包材料的哈希及JSON语法：

```powershell
python -B repository-validation/verify-agent-records.py
```

复制后的原脚本可用于逐步复核实施方法；包含服务、下载、进程结束或系统命令的历史代码不属于上述离线校验的执行范围。本次没有重跑历史实验，已有失败轮次、根因和复测结果一起保留。
