# 源码来源与版本记录

源码映射保存每个文件的稳定编号、仓库内位置、上游地址、版本信息和 SHA-256。公开上游的作者署名、邮件、代码常量和测试样例保留原文；本目录没有复制本机凭据文件或用户配置。

- Git 仓库文件通过 `git show <commit>:<path>` 读取，或按已有下载清单的 SHA-256 核验。
- 早期内核、Arch 配置、AIOS 与 Agno 的下载材料保留原清单中的版本。
- `omarchy-local-ai/snapshot-7e6/` 的原归档没有 Git 元数据，使用目录内容摘要标识；与固定提交版本分开保存。
- `retrieved-*` 是公开分支文件的下载快照，名称取文件 SHA-256。该类文件只在原引用使用动态分支、没有可用固定提交信息时出现。
- `llama.cpp` 的 `60081bb2b` 是报告提供的短提交引用，下载来源保留这个原始引用。

## 许可证与署名

Omarchy、Omarchy-local-ai、Omarchy-pkgs、Agno、AIOS、Pi、Herdr、Hyprland、Snapper、UWSM 等项目的许可证原文位于对应版本目录。Linux 的 COPYING、GPL-2.0 和 Linux-syscall-note 一并保存；systemd 的 LGPL2.1 与 GPL2 文本分别保存。内核与补丁中的 SPDX 标识、版权头及作者字段保留，不用打包仓库的 MIT 声明覆盖它们。

BORE 固定版本的根 `LICENSE` 和 `LICENSE.md` 地址返回404；保存的补丁保留原作者字段和源码中的许可证说明，并随 Linux GPL-2.0 文本一并提供。实验目录内的 Linux/systemd/Btrfs 源码输入同样按其原始版权头和许可证处理，实验包装代码与上游代码分别保留。

## 原引用路径的变化

原竞品分析中的动态链接 `omacom/omarchy/quattro/manual/17-ai.md` 下载返回404。报告采用的固定版本手册已保存在 [58a8c6aec092 的 AI 手册](omarchy/58a8c6aec092/manual/17-ai.md)。源码映射保留两个来源的区别，不给不存在的动态文件伪造内容。
