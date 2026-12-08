# 轻量CUDA Driver API方法冻结

PyTorch方法未产出性能数字：第一轮利用率20%超过15%门槛、第二轮运行时导入后Windows余量低于4GiB。仅运行时诊断：导入前4.499GiB、导入后3.969GiB、CUDA初始化后3.878GiB，没有测试tensor。

改用系统已有nvcuda.dll和CUDA12.9的NVRTC。NVRTC是将小段GPU源程序在当前进程编译为GPU可执行输入的工具，不安装依赖。CUDA上下文只读检查后Windows余量4.33GiB，较PyTorch版本足够；各trial仍要求编译后和分配自有数据后可用>4GiB，保持门槛。

数据、模式、重复矩阵沿原协议：32/128MiB交替float32值0.75/0.25，8步乘加，每步为同一GPU kernel，关闭融合乘加便于CPU float32逐步参考。roundtrip只在步间7次GPU→pinned主存→GPU，resident无步间搬运。每trial32MiB档双向448MiB，128MiB档1792MiB。初始两模式同样在GPU生成数据，最终全数组搬回及校验都不计时。

每trial独立进程，CUDA_CACHE_DISABLE=1仅作用于此进程，避免写用户JIT缓存。不改功耗、时钟、驱动或系统环境。自有GPU和pinned各最多128MiB；校验按64KiB块读取比较。事件预先创建/记录一次，计量wall及CUDA流跨度、计算段事件合计；其差值包含搬运与队列间隙，不叫纯复制时间。

先两档各1对native-pilot（4trial），每次GPU操作串<1s、逐字节校验正确、温度<75C及可用余量满足才执行native-formal。正式每档5对交错AB/BA，失败保存并停止；不扩大负载和放宽门槛。所有原PyTorch代码、协议与失败记录保留，本方法结果单独汇总。
