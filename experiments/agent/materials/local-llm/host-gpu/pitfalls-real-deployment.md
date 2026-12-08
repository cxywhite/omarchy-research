# 路线2真实部署踩坑记录

## GitHub直链下载极慢

PowerShell下载器未产生数据；单连接`curl`约10—35 KiB/s，CUDA主程序和运行库合计约732 MiB，预计需要数小时。改用同一官方Release的37 MiB Vulkan包，并通过12个不重叠HTTP Range分片下载。组合后的文件大小为38,686,035字节，SHA256与GitHub官方元数据一致。

分片脚本的诊断输出曾预填错误的期望摘要，显示`hash_match=false`。随后直接读取保存的GitHub Release元数据重新验证，实际摘要与官方值一致。错误输出保留，正确结果写入独立验证文件。

## 工具调用事件通过但结果错误

首次模型一次并行发出三个工具调用，在读取真实nonce前就以全零占位值写文件。事件链验证通过，但文件验证失败。实验必须同时检查协议事件和最终文件，不能只看到`tool_calls`就算成功。

## 0.5B模型不能稳定完成多轮工具规划

逐步开放工具、指定函数、关闭或省略并行参数后，模型仍在第二轮改为自然语言说明，没有继续返回结构化调用。最终用复合工具验证了接口完整链路，同时将多轮自主规划判定为失败。

## PowerShell汇总变量冲突

首次资源汇总使用`$host`变量，与PowerShell只读内置变量`$Host`冲突，导致宿主指标无效。GPU和推理数据未受影响。改用`$hostMetrics`重新计算，正确结果保存为`inference-and-resource-summary-corrected.json`，错误文件保留。

## PTY没有转发Ctrl+C

两次写入Ctrl+C和一次Ctrl+Break字符都没有被PTY转发。`taskkill`不带`/F`也明确返回只能强制终止，因此没有使用`/F`。最后通过Windows控制台API向专用测试控制台发送标准`CTRL_BREAK_EVENT`；服务日志出现`cleaning up before exit`，进程退出、端口释放，未使用强制终止。
