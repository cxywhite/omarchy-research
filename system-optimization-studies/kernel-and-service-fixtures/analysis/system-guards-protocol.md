# NT11 升级空间检查与高内存保护边界

读取固定提交的两个系统脚本，验证来源中的明确门槛而不是运行真实升级。

空间检查：原omarchy-update-requires-free-space，df替身供给10GiB门槛上下、相等、空值、非法字段、失败返回及显式force输入。启动Bash后先设测试PATH并确认df命中替身。记录退出码、提示和df调用；不修改真实磁盘空间。

高内存保护：原omarchy-apply-high-memory含rm/mv/chmod，因此不整体执行。只提取到第一次mkdir之前的读取、判断与算术前缀，接输出记录。合成MemTotal包含56GiB门槛前/等于/后、64/128GiB、非法或缺失值。检查总内存减11GiB及向MiB向下取整。目标是系统资源组的保护策略，不测桌面或应用界面。

高内存脚本固定使用app-graphical.slice，模型组是其同级app-models.slice。结果记录拟生成上限，不创建或应用真实systemd配置；所有合成输入保留在新目录。来源原件哈希执行前后核对。
