# NT12 空闲CPU利用逐轮记录

| 权重 / Nice | 轮次 | CPU秒 | 实际窗口秒 | 单CPU利用率 | 配额节流次数 | 最大边界ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 100 / 0 | [1](../../../kernel-and-service-fixtures/evidence/case-set-07/idle-w100-n0-r1.json) | 7.767855 | 8.000002 | 97.0982% | 0 | 0.005104 |
| 20 / 10 | [1](../../../kernel-and-service-fixtures/evidence/case-set-07/idle-w20-n10-r1.json) | 7.880922 | 8.000000 | 98.5115% | 0 | 0.003265 |
| 20 / 10 | [2](../../../kernel-and-service-fixtures/evidence/case-set-07/idle-w20-n10-r2.json) | 7.836818 | 8.000000 | 97.9602% | 0 | 0.003444 |
| 100 / 0 | [2](../../../kernel-and-service-fixtures/evidence/case-set-07/idle-w100-n0-r2.json) | 7.765869 | 7.999948 | 97.0740% | 0 | 0.056389 |
| 100 / 0 | [3](../../../kernel-and-service-fixtures/evidence/case-set-07/idle-w100-n0-r3.json) | 7.857413 | 8.000001 | 98.2177% | 0 | 0.004432 |
| 20 / 10 | [3](../../../kernel-and-service-fixtures/evidence/case-set-07/idle-w20-n10-r3.json) | 7.798022 | 8.000001 | 97.4753% | 0 | 0.004757 |

只在CPU2运行一个合成工作进程；CPU0观察者统一用于两个条件。所有可读祖先cpu.max均为max，未设置硬配额。
