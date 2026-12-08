# Omarchy 升级前核对

核对日期：2026 年 12 月 2 日。

## 版本与参数

| 对象 | 核对结果 |
|---|---|
| 虚拟机安装包 | Omarchy 4.5.0-3，stable 通道 |
| 官方 stable 仓库当前包 | 4.5.0-3，与实机相同 |
| 官方 rc 仓库当前包 | 4.6.0rc2-1，预发布版 |
| 当前启动器 | 不识别 --agent、--check；文件及符号链接均符合安装包清单 |
| RC 启动器 | 已包含 --agent 和 --check 参数分支 |

本次从官方仓库读取包索引，并下载 RC 包到内存检查。RC 包 SHA-256 与仓库索引一致：

`b931d11ef15649d427ce629a55687d2b079d466224d55e53bd59ad3e3bf25ed7`

参数差异来自版本差异。实机安装包构建于 2026 年 11 月 5 日；此前参考的源码快照提交日期为 2026 年 11 月 30 日。

## 升级操作涉及的范围

实机的通道切换脚本会替换 Omarchy 包并继续运行系统更新。更新脚本包含旧包缓存清理、系统包替换、迁移、孤立包处理、服务重启和启动文件处理。

现有 AGENTS.md 禁止删除已有内容、未经明确允许替换系统内容以及修改启动配置。切换到 RC 和执行上述流程需要用户明确允许相应例外。当前只完成了只读核对，没有切换通道、安装升级、重启或删除文件。

## 记录

- [安装包来源与参数错误复现](03-launcher-provenance.json)
- [符号链接及文件完整性核对](04-resolved-integrity.json)
- [实机更新脚本与空间检查](05-update-audit.json)
- [官方仓库版本核对](06-repository-releases.json)
- [RC 包参数检查](07-rc-package-inspection.json)
- [官方 stable 仓库索引](https://pkgs.omarchy.org/stable/x86_64/omarchy.db)
- [官方 rc 仓库索引](https://pkgs.omarchy.org/rc/x86_64/omarchy.db)
