# NT13 更新入口判定与事务进程归属

## 原始依据

固定Omarchy的00-omarchy-update-guard.hook在包升级事务前调用守卫，AbortOnFail使守卫失败阻止事务。守卫从参数判断sync+sysupgrade，并允许更新流程显式标记。omarchy-update-pacman在systemd系统存在时通过系统级systemd-run --scope执行包管理事务，源码说明是让事务离开用户会话管理器的资源组。

## 两层验证

1. 原守卫14组参数输入：短选项合并、分离、长选项、普通安装、仅刷新、查询、本地包、下载式升级及内部/显式放行标记。只执行判断，没有pacman进程。
2. 隔离Arch客体执行原事务包装脚本，但PATH首项sudo为新建测试记录器，启动前确认解析到此文件。记录器仅打印完整argv，不调用sudo/env/systemd-run/pacman。核对systemd scope、内部标记、LC_ALL以及带空格包参数的参数边界。
3. 单独启动无副作用Python进程，分别用用户级scope与系统级scope读取/proc/self/cgroup和父链。两个条件各3次，所有进程立即正常退出。此项验证进程归属，不重启或reexec用户管理器，也不宣称已经验证升级跨重启存活。

只新增专属测试目录、记录器和证据；不升级包、不重启服务、不修改系统配置或Windows。系统级scope如需授权按工具流程申请，拒绝后只保留原脚本记录层结果。
