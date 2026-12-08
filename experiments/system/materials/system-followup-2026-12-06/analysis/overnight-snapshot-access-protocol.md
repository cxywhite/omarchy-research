# G3 不可读配置的实际root读取回退

此前只有读取正常、缺失等分支，不可读配置的Python简化已排除。本批用新建root所有、0600权限的合成配置，验证普通测试用户无法读取时原迁移是否使用root grep。

只执行1784809452.sh到删除循环之前的原选择前缀。snapper是只输出固定CSV的替身。sudo包装器仅允许两条精确操作：对本用例配置的grep -qFx由真实sudo -n /usr/bin/grep读取；snapper查询由合成替身返回。任何其他命令拒绝。记录每次sudo请求与返回路径。

五用例：root-only配置no；root-only配置yes；root-only配置no但模拟sudo读取失败；普通可读配置no；root-only配置带不同空格（不匹配原精确文本）。所有文件均在新建/var/tmp/omarchy-night-snapshot-access-20261207-01，root文件用O_EXCL创建0600，既有配置和权限完全不动。创建时已知文本与摘要输出给宿主保存，原件保留。

此项验证配置读取回退及拟处理名单，不执行快照创建/删除、权限变更或真实迁移。每条子命令有5秒期限，测试总SSH期限40秒。
