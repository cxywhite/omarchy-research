# 第八批：更新流程入口与包事务进程隔离

## 1 入口守卫把系统升级引回完整维护流程

pacman是Arch的软件包管理器。Omarchy在包升级事务前配置检查钩子，判断命令是否同时请求同步操作与系统升级；默认提示使用omarchy update，将快照、包升级、迁移和完成检查纳入同一流程。更新入口自身传入内部标记，显式允许直连的标记也可放行。

**实验。** 执行原守卫脚本，通过其支持的环境字段供给14组参数输入。没有启动pacman，也没有提交包事务。

| 输入类别 | 代表输入 | 守卫返回 |
| --- | --- | --- |
| 合并短选项的系统升级 | -Syu、-Suu | 1，提示统一入口 |
| 分开短选项或长选项 | -S -y -u、--sync --sysupgrade | 1 |
| 单包安装、仅刷新、查询、本地包 | -S package、-Sy、-Qu、-U package | 0 |
| 系统升级参数带下载选项 | -Syu --downloadonly | 函数判定仍返回1 |
| 更新流程标记等于1 | 内部标记 + -Syu | 0 |
| 显式放行标记等于1 | 放行标记 + -Syu | 0 |
| 两种标记都为2 | -Syu | 1，只有值1被接受 |

钩子配置限定为Upgrade/PreTransaction，并设置AbortOnFail。上表是守卫函数收到这些参数后的实际分类；是否触发真实包事务钩子由pacman事务决定，例如下载类参数的函数输入并不表示实际发生了包升级。

对灵玑 OS的借鉴是将系统维护的推荐入口与底层包管理入口联系起来，明确哪些操作需要完整维护流程，哪些操作可以单独进行，并对显式绕过路径留下清楚约定。

来源：[守卫脚本](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-update-pacman-guard)、[事务前钩子](../../source-snapshots/omarchy/58a8c6aec092/default/libalpm/hooks/00-omarchy-update-guard.hook)；实验：[14组输入和输出](../../system-optimization-studies/updates-and-recovery/transaction-and-migration-fixtures/evidence/pacman-guard-01/results.json)。

## 2 维护事务交给系统管理器，离开用户会话组

Omarchy的包事务包装器在systemd存在时，使用系统级scope启动pacman。scope是systemd跟踪一组进程的管理单元。源码给出的动机是系统更新可能触发用户管理器重新执行，将包事务放到系统管理器下可避免它继续属于用户会话的进程组。

~~~text
普通用户scope                     Omarchy事务包装器选择的system scope
user.slice                        system.slice
  user@...service                   run-....scope
    app.slice                         包事务进程
      run-....scope
        用户任务
~~~

**原脚本参数记录。** 在隔离客体执行原包装脚本，sudo被事先核验的记录器截获。三组结果都包含系统级systemd-run --scope及内部更新标记；LC_ALL=C按原值传递；带空格的合成参数保持为一个argv项。记录器没有调用真正的sudo或pacman。

**真实进程组核验。** 再独立启动无副作用的Python探针，用户级scope与系统级scope各三次。探针只读取自身组路径、内存和任务上限后退出。

| 启动位置 | 三次实际组路径 | 参数读回 |
| --- | --- | --- |
| 用户管理器 | 均在/user.slice/.../user@...service/app.slice下 | 64MiB硬上限、16任务 |
| 系统管理器 | 均在/system.slice下 | 64MiB硬上限、16任务 |

六次结果明确验证了管理归属的变化。本轮没有执行真实包升级或重新启动管理器；跨管理器重启时的事务存活由后续专用环境验证。

灵玑 OS可以借鉴这种系统维护生命周期设计：关键升级事务的进程归属应独立于发起操作的用户会话，同时保留统一入口的状态标记、日志和后续检查。

来源：[包事务包装脚本](../../source-snapshots/omarchy/58a8c6aec092/bin/omarchy-update-pacman)；实验：[登记与边界](../../system-optimization-studies/kernel-and-service-fixtures/analysis/transaction-protocol.md)、[原包装argv](../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-08/transaction-wrapper-01.json)、[六次实际组路径](../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-08/scope-placement-01.json)。

## 3 收尾

测试没有执行软件包事务、服务重启、用户管理器重执行或Windows配置修改。用户级和系统级探针全部退出，两个管理器均无遗留测试scope；客体可用内存5556MiB、交换0。新夹具和结果文件保留，来源哈希已核验。

汇总：[第八批证据索引](../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-set-08.json)。
