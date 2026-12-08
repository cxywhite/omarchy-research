# NT08 CPU分组结构逐轮记录

| 布局 | 轮次 | 前台份额 | 后台0份额 | 后台1份额 | 最大边界晚到ms | 记账相对差 | 验收 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| S0 | [1](../../../kernel-and-service-fixtures/evidence/case-set-04/topology-s0-r1.json) | 32.7938% | 31.8939% | 35.3123% | 0.004235 | 0.000000024 | True |
| S10 | [1](../../../kernel-and-service-fixtures/evidence/case-set-04/topology-s10-r1.json) | 82.3055% | 8.8164% | 8.8781% | 0.024074 | 0.000000037 | True |
| MIX | [1](../../../kernel-and-service-fixtures/evidence/case-set-04/topology-mix-r1.json) | 49.8502% | 44.9559% | 5.1940% | 1.889120 | 0.000000053 | True |
| MIX | [2](../../../kernel-and-service-fixtures/evidence/case-set-04/topology-mix-r2.json) | 49.6328% | 45.5447% | 4.8226% | 0.003561 | 0.000000117 | True |
| S10 | [2](../../../kernel-and-service-fixtures/evidence/case-set-04/topology-s10-r2.json) | 82.8584% | 9.0006% | 8.1409% | 0.004192 | 0.000000011 | True |
| S0 | [2](../../../kernel-and-service-fixtures/evidence/case-set-04/topology-s0-r2.json) | 33.4454% | 33.0958% | 33.4588% | 0.003915 | 0.000000024 | True |
| S10 | [3](../../../kernel-and-service-fixtures/evidence/case-set-04/topology-s10-r3.json) | 80.4391% | 9.5664% | 9.9945% | 0.030744 | 0.000000044 | True |
| S0 | [3](../../../kernel-and-service-fixtures/evidence/case-set-04/topology-s0-r3.json) | 32.8950% | 34.3412% | 32.7638% | 0.003705 | 0.000000077 | True |
| MIX | [3](../../../kernel-and-service-fixtures/evidence/case-set-04/topology-mix-r3.json) | 49.9794% | 44.2795% | 5.7411% | 0.003654 | 0.000000037 | True |

S0：三任务同组Nice0；S10：同组前台Nice0、两个后台Nice10；MIX：前台独立组、后台同另一个组且Nice分别0/10。所有组权重100，每次8秒外部记账窗口。

表格各列中位数在汇总JSON中独立计算，不要求三列中位数相加恰好100%。逐轮三任务份额总和为100%。
