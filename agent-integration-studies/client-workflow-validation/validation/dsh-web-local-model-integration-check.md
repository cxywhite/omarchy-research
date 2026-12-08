# DSH Web 本地模型闭环验证

## 结论

DeepSeek Harness（DSH）是 Omarchy 已声明接入的 Agent 客户端，也提供浏览器操作界面。本轮已经完成以下真实链路：

```text
Omarchy 统一启动器
        ↓
执行真实 dsh web，并设置 Full access 权限模式
        ↓
通过一次性 token URL 登录真实 Chromium 页面
        ↓
选择隔离工作目录
        ↓
把 Omarchy 写入剪贴板的任务原样放入消息框并点击发送
        ↓
DSH 调用本机模型服务
        ↓
页面显示新随机结果，隔离目录生成会话文件
```

第 21 轮的全部验收项通过。网页显示任务在 2 秒内完成，并返回本轮随机结果 `DSHWEB21-F37F43-WEB`；完整实验从启动服务、打开浏览器到读回证据耗时 56.222 秒。

## 实验如何覆盖真实操作

1. 使用固定的 Omarchy `omarchy-agent` 副本，SHA256 为 `8d379aa8589007cf1cc71fe7204bc842bab7cbc94783d0027bc71237d9210522`。
2. 启动器实际调用 `dsh web`，并带入 `DSH_PERMISSION_MODE=danger-full-access`。
3. DSH 打印一次性 token URL；真实 Chromium 首次访问后建立 Cookie，会话页最终 URL 不再包含 token。
4. 在 DSH 的目录选择器中输入本轮隔离工作目录，按 Enter 进入目录，再点击 Open。
5. Omarchy 写入剪贴板的任务与网页消息框内容逐字一致；实验点击真实的 Send message 按钮提交。
6. DSH 向本机 `qwen2.5-0.5b-instruct-q4-k-m` 模型发出真实 HTTP 请求，返回状态为 200。
7. 页面出现本轮随机结果并显示 Completed；隔离的 DSH 会话目录生成 16,217 字节的压缩会话记录。

## 失败、根因与复测

### 工作目录没有真正进入

早期轮次只把路径写入 Edit path 输入框，没有按 Enter。随后任务文本被继续写入路径框，形成“工作目录路径 + 任务文本”的无效路径。第 20 轮增加 Enter 后，目录列表刷新、Open 按钮生效，任务被准确写入真正的消息输入框并提交。

### DSH 默认上下文超过小模型容量

第 20 轮的网页操作和会话落盘均成功。DSH 的主请求同时携带 31 个工具定义，请求体约 41–43 KB；模型服务报告 9,699 个输入 token，超过当前测试模型的 4,096-token 上限。

第 21 轮修正实验代理的任务识别条件：代理识别真实用户任务后，只为这个 4,096-token 测试模型保留用户任务，主请求由 41,055 字节缩减为 252 字节，工具定义由 31 个减为 0。模型返回 HTTP 200，网页收到正确结果。

```text
DSH 原始主请求：5 条消息 + 31 个工具，41,055 字节
                         ↓
       实验代理仅处理超过当前模型容量的本轮任务
                         ↓
转发给小模型：1 条用户消息 + 0 个工具，252 字节
                         ↓
HTTP 200 → DSH 页面显示正确随机结果 → 会话文件落盘
```

这项压缩是为了让现有 0.5B、4,096-token 本地模型完成网页闭环的实验夹具，不属于 Omarchy 或 DSH 的功能。闭环验证的是 Omarchy 入口、DSH Web、真实浏览器操作、本地模型调用、页面结果和会话落盘之间的交接。

## 证据

- [第 21 轮完整结果](../evidence/dsh-omarchy-web-integration-check-21/result.json)
- [第 21 轮执行脚本](../scripts/job-dsh-omarchy-web-integration-check-21.py)
- [第 20 轮完整结果](../evidence/dsh-omarchy-web-integration-check-20/result.json)
- [第 19 轮路径输入失败记录](../evidence/dsh-omarchy-web-integration-check-19/result.json)

上传证据中的登录 token 已替换为 `[REDACTED]`，未写入 API key；证据目录已通过凭据模式检查。