# 报告引用的源码快照

本目录保存报告分析使用的源码、配置、补丁、系统指南和测试源码。每个版本独立保存；文件内容保持来源字节，具体来源与 SHA-256 见[源码映射](../source-attribution/source-closure-map.json)。

[Agent 报告 SRC 编号索引](agent-source-index.md)将附录中的源码编号对应到本仓库内的实际文件。

## 项目与版本

| 项目/版本 | 文件数 | 位置 |
| --- | ---: | --- |
| `adios/8e7feddde8a3` | 9 | [源码目录](adios/8e7feddde8a3/) |
| `agno/2a536810bb49` | 218 | [源码目录](agno/2a536810bb49/) |
| `agno/9195f9e2a293` | 12 | [源码目录](agno/9195f9e2a293/) |
| `agno/retrieved-ced3370bfb5f` | 1 | [源码目录](agno/retrieved-ced3370bfb5f/) |
| `aios.server/retrieved-dc40a1a6bdb4` | 1 | [源码目录](aios.server/retrieved-dc40a1a6bdb4/) |
| `aios/292d98f78c83` | 130 | [源码目录](aios/292d98f78c83/) |
| `aios/63120812f13a` | 12 | [源码目录](aios/63120812f13a/) |
| `aios/retrieved-01ba4719c80b` | 1 | [源码目录](aios/retrieved-01ba4719c80b/) |
| `aios/retrieved-e5c3c527f187` | 1 | [源码目录](aios/retrieved-e5c3c527f187/) |
| `arch-base-package/28c49e8bd1ec` | 1 | [源码目录](arch-base-package/28c49e8bd1ec/) |
| `arch-linux-package/20c6d386a067` | 3 | [源码目录](arch-linux-package/20c6d386a067/) |
| `arch-systemd-package/c5437d9974d8` | 4 | [源码目录](arch-systemd-package/c5437d9974d8/) |
| `arch-zram-package/afa8e7a23725` | 2 | [源码目录](arch-zram-package/afa8e7a23725/) |
| `bore-scheduler/575c13bd2d8a` | 11 | [源码目录](bore-scheduler/575c13bd2d8a/) |
| `cerebrum/retrieved-01ba4719c80b` | 1 | [源码目录](cerebrum/retrieved-01ba4719c80b/) |
| `herdr/e8d7d9705a7a` | 8 | [源码目录](herdr/e8d7d9705a7a/) |
| `hyprland/efb509937800` | 4 | [源码目录](hyprland/efb509937800/) |
| `linux/1a0388846138` | 38 | [源码目录](linux/1a0388846138/) |
| `linux/497791a0a96b` | 17 | [源码目录](linux/497791a0a96b/) |
| `linux/7d5319be57fe` | 1 | [源码目录](linux/7d5319be57fe/) |
| `llama.cpp/retrieved-1944ab221658` | 1 | [源码目录](llama.cpp/retrieved-1944ab221658/) |
| `llama.cpp/retrieved-94f29bbed6a2` | 1 | [源码目录](llama.cpp/retrieved-94f29bbed6a2/) |
| `lms/retrieved-caf8c6e6782b` | 1 | [源码目录](lms/retrieved-caf8c6e6782b/) |
| `olares/retrieved-8486a10c4393` | 1 | [源码目录](olares/retrieved-8486a10c4393/) |
| `olares/retrieved-a1dc9dfdf26a` | 1 | [源码目录](olares/retrieved-a1dc9dfdf26a/) |
| `ollama/retrieved-5934ed2ce0d1` | 1 | [源码目录](ollama/retrieved-5934ed2ce0d1/) |
| `omarchy-local-ai/a2bdadce7a84` | 154 | [源码目录](omarchy-local-ai/a2bdadce7a84/) |
| `omarchy-local-ai/retrieved-74c18833a637` | 1 | [源码目录](omarchy-local-ai/retrieved-74c18833a637/) |
| `omarchy-local-ai/snapshot-7e6` | 154 | [源码目录](omarchy-local-ai/snapshot-7e6/) |
| `omarchy-pkgs/339f9b9c91fe` | 143 | [源码目录](omarchy-pkgs/339f9b9c91fe/) |
| `omarchy-pkgs/e557477a1753` | 41 | [源码目录](omarchy-pkgs/e557477a1753/) |
| `omarchy/58a8c6aec092` | 338 | [源码目录](omarchy/58a8c6aec092/) |
| `omarchy/retrieved-717ba1949502` | 1 | [源码目录](omarchy/retrieved-717ba1949502/) |
| `omarchy/retrieved-8d379aa85890` | 1 | [源码目录](omarchy/retrieved-8d379aa85890/) |
| `pi/4fcd17e92ada` | 10 | [源码目录](pi/4fcd17e92ada/) |
| `snapper/da931ed12d9e` | 178 | [源码目录](snapper/da931ed12d9e/) |
| `systemd/2a622db7ddbe` | 10 | [源码目录](systemd/2a622db7ddbe/) |
| `uwsm/b1881e52bfde` | 7 | [源码目录](uwsm/b1881e52bfde/) |

## 版本说明

`omarchy-local-ai/snapshot-7e6/` 来自既有完整归档，完整目录摘要为 `7e6fdbfa4f4c` 开头的 SHA-256；原归档没有 Git 提交信息。它与 `a2bdadce7a84/` 的固定提交分开保存。

内核补丁保留原始作者、说明和代码标识。包仓库的根许可证与补丁作用的内核文件分别列出；Linux 文件中的 SPDX 标识和 COPYING/许可证文本一并保存。

源码目录中的脚本用于阅读和复核，没有在此次归档中执行。
