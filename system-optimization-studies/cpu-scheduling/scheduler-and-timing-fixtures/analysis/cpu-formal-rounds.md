# NT02 正式持续竞争逐轮记录

相同Arch内核，同级用户scope。外部控制器从CPU0观察CPU2，8秒中间窗口；每轮全程12秒。

| 后台权重 | Nice | 轮次 | 前台份额 | 前台CPU秒 | 后台CPU秒 | 最大边界晚到ms | 记账相对差 | 验收 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 100 | 0 | [1](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w100-n0-r1.json) | 50.1857% | 3.898849 | 3.869998 | 0.003844 | 0.00000008 | True |
| 20 | 0 | [1](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w20-n0-r1.json) | 82.1240% | 6.387968 | 1.390474 | 0.004493 | 0.00127145 | True |
| 20 | 10 | [1](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w20-n10-r1.json) | 84.2734% | 6.623370 | 1.236018 | 0.003882 | 0.00000008 | True |
| 100 | 10 | [1](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w100-n10-r1.json) | 50.7786% | 3.893658 | 3.774247 | 0.004364 | 0.00000001 | True |
| 100 | 10 | [2](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w100-n10-r2.json) | 49.6845% | 3.879113 | 3.928375 | 0.004197 | 0.00000003 | True |
| 20 | 10 | [2](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w20-n10-r2.json) | 82.0445% | 6.393082 | 1.399129 | 0.026346 | 0.00000005 | True |
| 20 | 0 | [2](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w20-n0-r2.json) | 81.4767% | 6.373541 | 1.448992 | 0.003902 | 0.00000005 | True |
| 100 | 0 | [2](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w100-n0-r2.json) | 49.9971% | 3.914230 | 3.914688 | 1.986390 | 0.00000006 | True |
| 20 | 0 | [3](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w20-n0-r3.json) | 83.1730% | 6.587905 | 1.332823 | 0.003613 | 0.00000011 | True |
| 100 | 0 | [3](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w100-n0-r3.json) | 48.5013% | 3.775828 | 4.009183 | 0.003400 | 0.00000009 | True |
| 100 | 10 | [3](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w100-n10-r3.json) | 50.5930% | 3.907172 | 3.815581 | 0.003893 | 0.00000007 | True |
| 20 | 10 | [3](../../../kernel-and-service-fixtures/evidence/case-set-03/cpu-w20-n10-r3.json) | 83.3730% | 6.511045 | 1.298489 | 0.004356 | 0.00000004 | True |

只分析窗口CPU分配。总工作块覆盖预热及收尾，未拿来除以8秒作为窗口吞吐。完整程序输出包含计算摘要与有效参数。
