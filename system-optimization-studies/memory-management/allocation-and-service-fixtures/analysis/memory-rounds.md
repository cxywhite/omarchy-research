# NT03 逐轮工作集边界记录

每轮实际读取资源组参数，逐页校验；全部24轮无OOM、正常退出。

| 工作集 | 阈值 | 轮次 | high事件 | PSI秒 | 耗时秒 | 初始占用MiB | 峰值MiB | 交换MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 MiB | 48 MiB | [1](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w16-h48-r1.json) | 0 | 0.000000 | 0.106929 | 5.539 | 21.902 | 0.000 |
| 16 MiB | 48 MiB | [2](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w16-h48-r2.json) | 0 | 0.000000 | 0.010776 | 5.535 | 21.535 | 0.000 |
| 16 MiB | 48 MiB | [3](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w16-h48-r3.json) | 0 | 0.000000 | 0.010780 | 5.535 | 21.535 | 0.000 |
| 16 MiB | 96 MiB | [1](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w16-h96-r1.json) | 0 | 0.000000 | 0.029181 | 5.539 | 21.535 | 0.000 |
| 16 MiB | 96 MiB | [2](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w16-h96-r2.json) | 0 | 0.000000 | 0.031363 | 5.543 | 21.543 | 0.000 |
| 16 MiB | 96 MiB | [3](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w16-h96-r3.json) | 0 | 0.000000 | 0.011832 | 5.539 | 21.539 | 0.000 |
| 32 MiB | 48 MiB | [1](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w32-h48-r1.json) | 0 | 0.000000 | 0.134245 | 5.527 | 37.777 | 0.000 |
| 32 MiB | 48 MiB | [2](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w32-h48-r2.json) | 0 | 0.000000 | 0.070321 | 5.531 | 37.781 | 0.000 |
| 32 MiB | 48 MiB | [3](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w32-h48-r3.json) | 0 | 0.000000 | 0.020757 | 5.535 | 37.535 | 0.000 |
| 32 MiB | 96 MiB | [1](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w32-h96-r1.json) | 0 | 0.000000 | 0.043750 | 5.535 | 37.535 | 0.000 |
| 32 MiB | 96 MiB | [2](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w32-h96-r2.json) | 0 | 0.000000 | 0.051674 | 5.789 | 38.141 | 0.000 |
| 32 MiB | 96 MiB | [3](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w32-h96-r3.json) | 0 | 0.000000 | 0.042013 | 5.543 | 37.543 | 0.000 |
| 48 MiB | 48 MiB | [1](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w48-h48-r1.json) | 39 | 1.860048 | 4.847253 | 5.539 | 50.180 | 22.602 |
| 48 MiB | 48 MiB | [2](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w48-h48-r2.json) | 47 | 2.872856 | 4.838543 | 5.539 | 49.895 | 19.570 |
| 48 MiB | 48 MiB | [3](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w48-h48-r3.json) | 43 | 1.108636 | 2.671867 | 5.531 | 49.969 | 18.332 |
| 48 MiB | 96 MiB | [1](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w48-h96-r1.json) | 0 | 0.000000 | 0.123606 | 5.582 | 53.832 | 0.000 |
| 48 MiB | 96 MiB | [2](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w48-h96-r2.json) | 0 | 0.000000 | 0.089799 | 5.574 | 53.824 | 0.000 |
| 48 MiB | 96 MiB | [3](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w48-h96-r3.json) | 0 | 0.000000 | 0.034761 | 5.535 | 53.535 | 0.000 |
| 64 MiB | 48 MiB | [1](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w64-h48-r1.json) | 139 | 4.280281 | 10.113107 | 5.535 | 49.977 | 62.273 |
| 64 MiB | 48 MiB | [2](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w64-h48-r2.json) | 134 | 4.361147 | 11.355925 | 5.531 | 50.090 | 58.809 |
| 64 MiB | 48 MiB | [3](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w64-h48-r3.json) | 109 | 3.356190 | 10.927479 | 5.785 | 50.027 | 51.551 |
| 64 MiB | 96 MiB | [1](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w64-h96-r1.json) | 0 | 0.000000 | 0.307465 | 5.551 | 69.801 | 0.000 |
| 64 MiB | 96 MiB | [2](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w64-h96-r2.json) | 0 | 0.000000 | 0.141633 | 5.531 | 69.922 | 0.000 |
| 64 MiB | 96 MiB | [3](../../../kernel-and-service-fixtures/evidence/case-set-02/mem-w64-h96-r3.json) | 0 | 0.000000 | 0.178822 | 5.535 | 69.785 | 0.000 |

本组阈值为合成诊断值；48MiB工作集的实际组占用还包含运行时，因此48MiB阈值已经触发回收。96MiB组为同工作集不触发对照。
