# 路线2环境门槛

## 当前结论

状态为`blocked_by_missing_host_cuda_runtime`。GPU、CUDA版PyTorch、Host-only地址和0.5B GGUF均已核验；缺少Windows CUDA GGUF服务，因此当前不能启动真实模型API。

## 启动前逐项检查

1. **固定运行时：** `llama-server.exe`及CUDA DLL来自同一固定版本，记录SHA256；不用安装器，不写全局PATH。
2. **固定模型：** 复用已有Qwen2.5-0.5B-Instruct Q4_K_M，启动前再次核对SHA256。
3. **宿主内存：** 可用内存覆盖Omarchy VM、模型服务和至少3 GiB Windows余量。
4. **显存：** RTX 4060可用显存高于模型预估峰值1 GiB；本次0.5B基线以实测峰值为准。
5. **磁盘：** D盘在运行时解压、日志和虚拟磁盘增长后仍保留至少15 GiB。
6. **网络：** `192.0.2.10`仍是VirtualBox Host-only宿主地址；端口未监听；命令中没有`0.0.0.0`或WLAN地址。
7. **虚拟机：** 其他任务使用的VM已经正常结束；不得强制结束VirtualBox进程。
8. **认证：** 本轮新生成随机实验密钥；只把密钥文件路径摘要写入共享状态。
9. **客户端配置：** Pi和OpenCode只使用专用环境变量或一次性overlay；运行前后核对长期配置摘要。

任一项不满足时不启动服务，只保存只读证据。