# 实验虚拟机接入速查（供协作 AI 使用）

更新：2026-12-04。内部操作指南，依据已有执行脚本与实验记录整理。CLI 实验直接使用现有密钥 SSH；桌面锁屏不影响这条执行路径。本文保留必要的本地操作入口，凭据内容不写入文档。

## 1. 先选对实验副本

| 用途 | VirtualBox 虚拟机名 | 宿主 SSH 端口 | 客体账户 / SSH 端口 |
| --- | --- | ---: | --- |
| Omarchy 实验 | `Omarchy-Resume-Comparison-20261204` | 22407 | `wt` / 2222 |
| Arch 对照及已部署的 Agno 服务实验 | `Arch-Matched-Comparison-20261204` | 22408 | `lab` / 22 |

两条连接都使用宿主 `127.0.0.1` 的 NAT 转发。日用虚拟机名是 `Omarchy`；性能实验使用上表副本。已完成基准采用 6 vCPU、6144 MiB、100% CPU 执行上限；日用机另有 85% 的记录。

先核对当前运行实例与实验占用。已有完成记录中的“虚拟机已保存”是当时状态，其他 AI 可能已经恢复运行。

```text
确认实验窗口与目标 → 检查运行实例 → 密钥 SSH → 检查身份和 sudo → 执行本轮夹具
```

## 2. 一次接入检查

在 Windows PowerShell 中执行。使用现有 `python.exe`，无需另装 `pwsh`。先运行虚拟机列表命令；目标正在运行且当前操作者已交接窗口后，再执行 SSH 检查。

```powershell
$labRoot = '<workspace>\experiments\cross-system-lab-2026-12-04'
& 'D:\App\VirtualBox\VBoxManage.exe' list runningvms

$port = 22407 # Omarchy；Arch 改成 22408
$runLabel = 'access-check-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
& 'D:\python\python.exe' "$labRoot\scripts\lab-ssh.py" `
  $runLabel --port $port `
  --command 'id -un; uname -r; sudo -n true'
```

成功时返回预期账户、当前内核，证据中的 `exit_code` 为 0。`sudo -n true` 成功时没有额外输出；失败会直接报错，不会等待输入密码。

**每次显式传入 `--port` 和 `--command`。** 现有脚本默认端口为旧入口 22404，默认命令为 `python -`。

现有 SSH 入口已指定专用身份文件和已知主机文件，开启 `BatchMode=yes` 与 `StrictHostKeyChecking=yes`。身份资产位于实验目录的 `access/`，直接由脚本引用即可。遇到权限失败，检查当前账户和具体命令授权；不把密码写进命令、日志或文档。

## 3. 权限、登录与连接问题怎样处理

| 现象 | 已有处理方式 / 接手时检查项 |
| --- | --- |
| 桌面锁屏、无法粘贴、模拟键盘响应慢 | CLI 实验使用上述密钥 SSH。需要窗口交互的实验另约桌面操作窗口。 |
| `sudo -n` 报错 | 先核对端口、账户及允许执行的具体命令。已有实验用过非交互 sudo；本次仍以实际检查为准。保留报错并处理精确授权，不重建账户或改 sudoers。 |
| VirtualBox 返回 `E_ACCESSDENIED` 或对象未就绪 | 先区分宿主工具访问与客体 Linux 权限。此前经针对具体命令的宿主审批恢复访问；按平台流程申请所需权限，不改 ACL、注册表或驱动。 |
| SSH 报 `Load key … Permission denied`，随后认证失败 | 已有原始记录确认身份文件读取被拒绝。先定位宿主执行身份与文件访问授权；增加远端 sudo 权限或修改客体密码不处理这个失败点。 |
| 申请宿主权限后，自动审批超时，进程创建前取消 | 用户本轮反馈的独立故障。请求尚未进入 SSH 执行；处理工具审批链路并保留请求标识及原始取消消息。不要通过增加 SSH 超时、复制私钥或修改客体配置处理。 |
| SSH 拒绝连接或超时 | 依次核对运行实例、当前操作者、22407/22408 端口和 NAT 转发。已保存的虚拟机不会响应 SSH。先查状态，不重复部署。 |
| SSH 主机密钥校验失败 | 核对所连副本及已有可信主机记录；保留严格校验和原记录，不用关闭校验来通过连接。 |
| Guest Control 返回 `VERR_DUPLICATE` | 既有记录中这条路径未完成会话建立；后续实验通过 SSH 执行。接手时优先复用已验证入口。 |

Omarchy 专用 SSH 单元是 `cross-system-lab-sshd.service`，配置位于 `/var/lib/cross-system-lab-20261204-ssh/sshd_config`，日志位于同目录的 `sshd-service.log`。配置脚本已存在，连接失败时先定位原因，不重跑初始化。

诊断时先标明失败阶段：

```text
工具审批 → 创建宿主命令进程 → 脚本调用 SSH → 读取身份并认证 → 客体命令 / sudo
   ↑                                ↑             ↑
审批超时                    脚本等待上限 90 秒    身份文件读取被拒绝
```

脚本的 `--timeout` 默认值 90 秒传给 `subprocess.run`，约束对 SSH 子进程的等待；SSH 另有 `ConnectTimeout=8` 参数。审批阶段取消发生在这些调用之前，调大 90 秒不改变审批结果。

工作区有 [身份文件读取失败原始输出](../evidence/community-omarchy-audit-01.json)，也有此前成功的 [Omarchy SSH 执行记录](../evidence/omarchy-native-runtime-01.json)。二者分别记录各次执行结果；本次反馈的“审批超时”尚无已成功处置的历史记录。权限申请只提交当前任务所需的精确命令，审批链路持续失败时保留现场信息，不重复启动实验。

## 4. 执行和留证的三个注意点

- **每次使用新标签。** SSH 脚本独占创建 `evidence/<label>.json`，保存返回码、完整 stdout/stderr。控制台只显示 stdout 前 6,000 个字符，完整输出查看证据文件。不要为复用标签覆盖旧记录。
- **超时先查远端。** 脚本超时可能发生在证据落盘前，远端任务也可能仍在运行。先检查对应进程、服务和夹具，再续做缺失步骤，避免重复启动。
- **共享目录与本地运行时分开。** 完整执行单元曾无法运行共享目录中的 Python；修复后使用 `/opt/cross-system-native311/bin/python3.11 -B`。两台客体的这套运行时已核对 1,886 个文件一致，共享素材仍在只读的 `/opt/cross-system-assets`。

另外两项已有经验：Agno 首次等待 30 秒时仍在导入，随后接口正常就绪，应分别检查进程与 HTTP 健康状态；Shell 脚本的 CRLF 问题通过保留原件、从固定 Git 对象取得 LF 版本解决，避免全局改写源文件。

## 5. 与其他 AI 交接实验窗口

每次只有一台实验 VM 接受基准负载。交接时说明正在运行的实例、本轮服务名和夹具、证据标签及剩余步骤。新场景仅设置自身夹具的资源参数。

现有 `save-and-resume-lab.py` 采用保存状态切换：检查日用机已保存、仅指定实验源正在运行、`crossbench-*` / `crossagent-*` 无运行服务，以及全局 CPU 分组已还原。它只适用于满足这些条件的已保存副本。自定义服务不一定被脚本识别，因此仍需与当前操作者交接；全部实例都已保存时，也不能直接套用该切换脚本。虚拟机状态操作按当前任务授权和工作区安全规则执行。

历史总控脚本含全局 CPU 分组与设备参数操作。新增场景使用现有整合方案中的独立夹具入口，先检查脚本实际行为。

## 6. 直接阅读的入口

- [SSH 执行与留证脚本](../scripts/lab-ssh.py)
- [保存状态切换脚本](../../../../../evidence/referenced/experiments/cross-system-lab-2026-12-04/scripts/save-and-resume-lab.py)
- [Omarchy SSH 服务配置脚本](../scripts/persist-lab-control.py)
- [已完成实验的问题、修复与复测](matched-troubleshooting.md)
- [补充实验踩坑记录](../../early-system-comparison/analysis/supplement-troubleshooting.md)
- [新增场景整合方案](../../../deliverables/2026-12-04/community-reproduction/integrated-experiment-plan.md)

最后一项是新增实验方案，已完成结果另见实验目录的结果索引。接手时从当前状态继续，不重放历史完成阶段。
