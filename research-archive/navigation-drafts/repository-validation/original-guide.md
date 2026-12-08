# 发布核验记录

## 引用与材料

四份报告、专题文档、实验方法和早期HTML索引的链接在仓库内核验。源码行号指向实际收录文件；Agent的SRC编号有本地索引。检查器命令：

```bash
python -B repository-validation/check-repository.py
```

[文件清单](../../../repository-validation/file-inventory/repository-files.json)用于核对每份材料的内容；清单自身不列入自己的哈希，避免循环。上游源码原件里的完整网站导航保留原样，研究导航的检查范围见[navigation-files.json](../../../repository-validation/check-results/navigation-files.json)。

## 原始结果与发布结果

逐文件比较了2642份JSON中的984,953个数值和布尔值，全部保持一致。此项专门检查脱敏和链接调整没有改变测量值及结果状态。逐项记录见[结果值核验](../../../repository-validation/check-results/result-value-preservation.json)。

## 复现帮助脚本

模型文件工具测试及CPU基准帮助脚本完成5组合成环境验证，含11种错误URL输入；核对了工具调用、认证不随重定向转发、代理隔离、响应限额和超时记录。Windows换行引起的夹具哈希误判已修复。见[测试结果](../../../repository-validation/check-results/helper-safety-tests.json)及[测试实现](../../../repository-validation/tests/model-helpers-test.py)。

本轮整理没有重新运行真实模型或系统性能负载；报告中的实测结果来自随仓库保存的原实验记录。新增测试入口和获取步骤见[复现说明](../../../reproduction-guides/reproduction-workflows.md)。

## 隐私与来源

公开映射保留仓库内路径、来源编号、上游URL、版本与校验值。原工作区位置和迁移映射保存在仓库外。实验中参数化的`<workspace>`和上游系统路径继续用于解释执行条件。

终端提示、账号/主机组合以及截图中的无关桌面区域已处理；[提示串脱敏记录](../../../repository-validation/check-results/prompt-redaction.json)、[截图裁剪记录](../../../repository-validation/source-provenance/illustration-crops.json)和[隐私说明](../../../repository-validation/data-handling.md)给出发布处理方式。上游源码原文按其许可证保留公开作者信息。
