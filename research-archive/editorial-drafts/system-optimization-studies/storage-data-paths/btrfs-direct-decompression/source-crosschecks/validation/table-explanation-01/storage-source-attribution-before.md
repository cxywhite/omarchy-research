# 存储数据路径：Omarchy采用了什么优化，省下哪次复制

**相较本次核对的Arch内核，Omarchy采用了一份上游Btrfs补丁，让需要交付的解压数据直接写入目标内存页，省去从临时缓冲区搬过去的一次复制。** 补丁由Usama Arif提交，Omarchy打包的实际增删代码与上游版本一致；应归为“采用上游系统优化”。

## 1 原有能力与Omarchy增量分开看

Btrfs是Linux文件系统，负责组织磁盘上的文件，并支持透明压缩：程序正常读取文件，文件系统自动解压。Zstd是其中使用的一种无损压缩格式及算法，解压后恢复原数据。

| 对象 | 原来已有的能力 | 本次看到的增量及归属 |
| --- | --- | --- |
| Linux/Btrfs/Zstd | 读取压缩文件、流式解压、维护文件缓存 | 这些是原有机制 |
| 固定Arch内核 | 解压到临时缓冲，再复制请求内容到目标页 | 所核对版本仍采用这条路径 |
| 上游补丁 | 为每次解压选择目标位置；能写目标页就直接写入 | 作者Usama Arif；上游提交7d5319be… |
| Omarchy内核包 | 基于Linux源码构建并应用补丁 | 把0302补丁纳入构建；其增删代码与上游相同 |

本次从Arch仓库下载v7.3.6-arch1的`fs/btrfs/zstd.c`，与已保存Linux 7.3.6基线逐字节相同。Omarchy的0302补丁四个修改块都能在该文件上精确匹配；新增56行、删除13行与上游提交和公开投稿完全一致。核对对象是这些固定源码版本。

来源：[Arch源码副本](../../../../../../../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/source-crosschecks/sources/arch-zstd.c#L592)、[Omarchy补丁清单](../../../../../../../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/PKGBUILD#L91)、[构建时应用补丁](../../../../../../../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/PKGBUILD#L741)、[上游作者与提交](../../../../../../../../source-snapshots/linux/7d5319be57fe/btrfs-zstd-commit.patch#L1)、[本轮独立比对记录](../../../../../../../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/source-crosschecks/validation/independent-source-and-results-check.json)。

## 2 改了哪一步：解压后少搬一次

“目标页”是文件系统准备用来保存读取结果的内存块。“临时缓冲区”是中转区域：旧代码先把解压结果放在这里，再把请求需要的部分复制到目标页。

```text
Arch固定版本：
磁盘中的压缩数据 → Zstd解压 → 临时缓冲区 → 复制请求内容 → 目标页

Omarchy采用补丁后：
磁盘中的压缩数据 → Zstd解压 ─────────────────────────→ 目标页
                           └→ 不属于本次请求的前缀/空隙 → 临时缓冲区
```

旧代码把输出地址固定为`workspace->buf`，随后调用`btrfs_decompress_buf2page()`把请求内容搬到目标页。补丁新增`zstd_map_dest()`：根据“现在解压到哪里”和“下一个需要交付的位置”选择输出地址；已有目标位置就写目标页，还没到目标位置则使用临时缓冲。

下面只摘取判断结构，省略映射、解映射和错误处理：

```c
/* 原来：先放到临时区域 */
workspace->out_buf.dst = workspace->buf;

/* 补丁：根据当前输出位置选择去处 */
dstlen = zstd_map_dest(cb, total_out, &kaddr);
if (kaddr)
    workspace->out_buf.dst = kaddr;          /* 直接写目标页 */
else
    workspace->out_buf.dst = workspace->buf; /* 前缀或空隙 */
```

写入目标页后，补丁推进读取请求的当前位置；写入临时区域时不推进目标位置。这样前缀、空隙、目标数据不会混在一起。

来源：[旧输出和复制路径](../../../../../../../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/source-crosschecks/sources/arch-zstd.c#L627)、[目标位置判断](../../../../../../../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0302-btrfs-zstd-decompress-direct-to-page.patch#L19)、[输出位置选择与请求推进](../../../../../../../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0302-btrfs-zstd-decompress-direct-to-page.patch#L73)。

## 3 三个例子：请求不同，省下的复制不同

### 例一：读取完整128 KiB

KiB是容量单位，1 KiB为1024字节。解压后全部128 KiB都需要交付给读取者：

```text
原来：解压128 KiB到临时区 → 再复制128 KiB到目标
改后：解压128 KiB直接到目标
省下：128 KiB复制
```

### 例二：只读取这段数据的最后1字节

流式解压需要依次处理前面的内容才能得到最后一个字节。补丁仍把前面的131071字节解压到临时区域，最后1字节直接放入目标。

```text
解压输出： [前面131071字节] [最后1字节]
去向：      临时缓冲区         目标
省下：                        1字节复制
```

因此，“请求很小”不意味着“只需解压很少”。本补丁消除的是目标输出的一次额外复制，解码前缀的工作仍然存在。

### 例三：只要三个相隔的4 KiB片段

请求范围分别为0—4 KiB、16—20 KiB、64—68 KiB：

```text
输出范围： 0—4      4—16      16—20      20—64      64—68 KiB
去向：     目标A     临时区      目标B       临时区      目标C
大小：      4         12          4           44          4 KiB
```

这次直接交付12 KiB，省下12 KiB复制；中间56 KiB仍写入临时区域。文件缓存中已经存在的页面可能使一个读取请求只剩若干分散片段，这也是补丁保留空隙处理的原因。

来源：[原函数对前缀和空隙的处理](../../../../../../../../source-snapshots/omarchy-pkgs/339f9b9c91fe/pkgbuilds/linux-omarchy/0302-btrfs-zstd-decompress-direct-to-page.patch#L8)、[上游设计说明](../../../../../../../../source-snapshots/linux/7d5319be57fe/btrfs-zstd-commit.patch#L6)。

## 4 我们的实验验证了什么

**方法。** 使用真实Zstd 1.6.0解码库，把补丁的“输出到目标或临时区域”逻辑改写为普通程序中的测试实现。普通程序运行在用户态，即操作系统内核之外；本轮调用真实解码库，目标页布局由测试内存模拟。

两份128 KiB输入、五种请求布局、两种压缩输入分块，分别执行中间复制和直接输出，共40次解码。目标输出逐字节与原数据核对；目标缓冲两端另放固定标记，用于发现越界写入。另测试8个损坏或截断输入。

**结果。** 40次正确恢复请求内容，目标两端标记均保持；8次损坏输入均返回错误。下表是混合输入、4096字节压缩输入分块的记录，属于确定的字节计数，不需要以平均数替换：

| 请求 | 原路径额外复制 | 直接输出额外复制 | 直接路径仍写入临时区 | 解码调用次数：原→改后 |
| --- | ---: | ---: | ---: | ---: |
| 完整128 KiB | 131072字节 | 0 | 0 | 48→48 |
| 跳过8 KiB后取16 KiB | 16384字节 | 0 | 8192字节 | 22→22 |
| 三个相隔的4 KiB片段 | 12288字节 | 0 | 57344字节 | 33→33 |
| 仅末尾1字节 | 1字节 | 0 | 131071字节 | 48→49 |
| 两个非页对齐片段 | 5119字节 | 0 | 7169字节 | 19→21 |

“非页对齐”指请求起止位置没有落在内存页边界上，例如从一页中间开始读。直接输出需要跟随目标边界切换缓冲，可能增加解码调用次数。

**结果含义。** 实验直接验证了“省下多少目标数据复制”和“改写后结果是否正确”。文件系统在内核里的实际读取耗时，需要在同一基线内核的补丁前后版本上测量。40次测试没有计入真实磁盘、内核页面映射或文件缓存管理成本。

来源：[实际实验脚本](../../../../../../../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/path-fixtures/scripts/zstd-paths.py#L40)、[40次与8次原始记录](../../../../../../../../system-optimization-studies/kernel-and-service-fixtures/evidence/case-set-03/zstd-paths-01.json)、[本轮结果复核](../../../../../../../../system-optimization-studies/storage-data-paths/btrfs-direct-decompression/source-crosschecks/validation/independent-source-and-results-check.json)。

## 5 对灵玑 OS有什么参考价值

1. **参考的是减少数据搬运的设计。** 解压结果能直接落到最终目标时，省去中转复制；还要保留无目标的前缀和空隙处理。
2. **按真实请求形态评价收益。** 分别测整段读取、部分读取、分散片段和不对齐请求，记录读取耗时、每秒完成的数据量、CPU时间和复制量。连续大请求省下的复制字节更多。
3. **把采用来源写清楚。** 本项是Omarchy内核包采用上游补丁带来的源码差异；实现算法及公开提交归于上游作者。

本轮只新增源码副本、比对记录和说明文档；没有执行内核构建、修改系统或启动虚拟机实验。
