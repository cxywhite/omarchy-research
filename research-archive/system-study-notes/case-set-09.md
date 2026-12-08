# 第九批：补齐快照配置不可读时的处理

## 1 普通用户读不到配置时，原迁移会尝试root读取

Omarchy的时间线快照迁移先检查配置是否明确关闭时间线。Snapper配置可能只允许root读取，原代码为此增加了读取回退：普通用户可读就直接grep，否则通过sudo grep检查同一项。

此前实验只覆盖可读配置、缺失配置和合成快照列表；早期把不可读配置直接当作无输入的Python例子已排除。本批创建新的root所有、0600权限的合成配置，实际验证普通测试用户无法读取，再执行原脚本删除循环之前的选择部分。

~~~text
配置存在
  +-- 普通用户可读 -> 直接检查精确配置行
  +-- 普通用户不可读 -> sudo grep检查
                              |
                 确认为TIMELINE_CREATE="no"
                              |
                     查询时间线候选编号
~~~

## 2 五组结果

| 输入 | 实际读取路径 | 拟处理编号 |
| --- | --- | --- |
| root-only配置，值为no | 普通用户不可读；真实sudo grep成功 | 22、23 |
| root-only配置，值为yes | 真实sudo grep不匹配 | 无 |
| root-only配置为no，模拟提权读取失败 | 进入回退请求，替身返回失败 | 无 |
| 普通用户可读配置，值为no | 直接grep，无提权读取配置请求 | 22、23 |
| root-only配置，等号两侧有空格 | 真实sudo grep按原精确文本检查，不匹配 | 无 |

所有用例退出0。模拟读取失败用例同时记录没有继续查询快照，真实no用例则记录先读取配置、再查询清单的顺序。带空格一例仅说明原脚本采用精确文本匹配；没有把这种文本作为有效Snapper配置格式推广。

快照查询由替身返回固定CSV，删除后半段从执行副本中抽离。原用户配置、既有权限和真实快照均未参与测试。新建root-only文件使用独占创建，创建时即为0600，没有变更任何既有文件的访问权限。

## 3 对系统维护的启发

这条处理体现了Omarchy对系统配置访问条件的适配：读不到配置时先使用对应读取路径确认用户设置，而不是把读取失败直接解释为用户开启或关闭了功能。灵玑 OS可以把“配置不存在”“当前用户不可读”“提权读取失败”“成功读取但值不同”作为独立输入，检查每一步是否会继续维护动作。

来源：[固定迁移源码](../../source-snapshots/omarchy/58a8c6aec092/migrations/1784809452.sh)；实验：[登记协议](../../system-optimization-studies/updates-and-recovery/snapshot-retention/analysis/snapshot-access-protocol.md)、[五组实际读取与sudo调用记录](../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-09/guest-files/results.json)、[19份导出文件及哈希](../../system-optimization-studies/kernel-and-service-fixtures/analysis/case-set-09.json)。

## 4 收尾

十九份指定配置、脚本和日志已复制到宿主证据目录并逐份核验哈希；客体原文件保留。测试进程退出，客体可用内存5550MiB、交换0。Windows配置、驱动、安全设置、客体内核与启动项均未修改。
