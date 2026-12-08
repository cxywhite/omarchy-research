# 保存状态恢复停顿：定位与恢复记录

## 发生过程

Arch 第二窗口 52 项任务全部完成后，按用户的一次性授权保存 Arch，恢复 Omarchy。完整保护副本含同一时点的两块磁盘、配置与保存状态，保留在 backups/pressure-omarchy-preserved-01，恢复前逐文件 SHA-256 一致。

VirtualBox 返回启动成功，状态为 running，但 SSH 连续 12 次在 banner exchange 阶段超时。此时没有任何本轮负载服务启动。客体画面保留锁屏，VirtualBox 日志在恢复后记录心跳停止。

只读 vCPU 检查显示：CPU 0、1、2、4、5 的 RIP 相同，RFLAGS 的 IF 位为 0；CPU 3 停在另一地址。一次 Shift 输入中断检查和一次运行态 pause/resume 未恢复心跳或 SSH。VirtualBox 可以识别客体 Linux 版本，但内核日志读取返回 VERR_NOT_FOUND。证据确认停顿超出了 SSH 服务；尚未获得符号化内核栈，不能进一步指定某个内核函数为根因。

## 用户授权及实际恢复

用户明确同意：“允许这一次，仅重启实验副本并保留完整保护副本”。因此执行一次精确 reset；原三台虚拟机的元数据前后相同。

reset 过程中 VirtualBox 宿主进程发生写访问异常，日志为 ExceptionCode=0xc0000005、ExceptionInformation[0]=1，异常 PC 位于 VBoxVMM.DLL + 0xc8dbf。虚拟机状态变为 aborted。这个宿主进程异常与先前客体停顿分别记录；现有证据不能把两者合并为同一根因。

启动前把 4 份 VirtualBox 日志和两份配置全部复制并校验。确认没有运行中的虚拟机，也没有待消费的保存状态，随后从原实验磁盘启动，完成这次已授权重启。未更改虚拟硬件、内核、驱动或全局策略。磁盘解锁使用用户已授权的实验凭据，凭据未写入文件。

## 复测

- SSH 恢复；Hyprland 实例、1920×1080 / 60 Hz 显示配置和原软件版本可读取。
- 客体可用内存约 3.18 GiB；实验父组无活动服务。
- 共用 C 二进制、输入及两个版本化 Python 夹具哈希符合原记录。
- 14 份 tmpfs 输出的持久副本逐份校验成功。重启丢失运行中的 tmpfs 内容；持久副本及恢复前完整保护副本保留。
- 模型文件 SHA-256 与固定值相同；既有共享目录恢复为 ro,nosuid,nodev 挂载。
- 启动日志未出现 Btrfs 错误、I/O 错误或 OOM。journald 对非正常结束的活动日志作保留旧日志并建立新日志的常规处理；不能将该行泛匹配为文件系统损坏。
- 50 ms sleep 的 20 次只读计时中位数为 55.17 ms。内核启动时仍因 TSC 偏差切换至 kvm-clock。

第二窗口使用原矩阵、原二进制、原参数与完整预热重新开始。该窗口经过冷启动，后续分析保留窗口分层，不把恢复故障时段算作负载样本。

## 证据

- [切换记录](../evidence/cs-final-arch-to-omarchy-authorized-01.json)
- [恢复停顿只读诊断](../evidence/cs-omarchy-resume-diagnostic-01.json)
- [暂停继续后的 SSH 结果](../evidence/cs-omarchy4g-runtime-after-pause-01.json)
- [一次性重启及元数据核验](../evidence/cs-omarchy-authorized-reset-01.json)
- [宿主异常完整日志](../../../updates-and-recovery/vm-state-diagnostics/cold-start-log.txt)
- [保留日志后启动](../evidence/cs-omarchy-cold-start-after-authorized-reset-01.json)
- [重启后软件与桌面](../evidence/cs-omarchy4g-post-recovery-runtime-01.json)
- [重启后数据与计时验收](../evidence/cs-omarchy4g-recovery-integrity-01.json)

## 诊断实现记录

第一次本地结果检查把 journald 的“corrupted or uncleanly shut down”提示也作为失败，属于过宽的字符串匹配。复核逐项哈希、实际文件系统错误和独立 journald 行后，将其区分为非正常重启的日志处理事件。只读 findmnt 的多目标调用返回 1；根挂载与模型挂载已分别通过独立证据核验。该检查本身未修改客体数据。
