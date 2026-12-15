# S/T 验收与复现

WSL Ubuntu-24.04，仓库根目录，准备 Make、Rust/Cargo、Python 3.11+、NumPy、aarch64-linux-gnu-gcc 静态库和 qemu-aarch64。将 CIFAR_DIR 环境变量设为已有 t9-source 的绝对路径，使用 a1cbdb1 的 Caltech-101 矩阵。

默认 make test-all 按 quick.txt 校验输入、配对运行和汇总。make test-s 和 make test-t 分组验收，make test-compare 与 make benchmark 配对，make progress 查看进度，make report 汇总。360 项原回归另用 make test-regression。

同命令续跑会复用成功例；复测时分别执行以下命令，使用未占用的目录：

```bash
/usr/bin/time make test-s ARGS='--out target/st/freshS'
/usr/bin/time make test-t ARGS='--out target/st/freshT'
```

结果位于 sysycompiler/target/st 下对应目录。quick-correct.csv 和 [操作日志](../../../OPERATIONS.md) 是本次逐例结果和选样依据。固定 48 例覆盖 26 Gram、10 Sobel、10 Gaussian 和两组 CIFAR 测试，替代早期 505 项估算。-O1 单轮 S/T 各 48/48 通过，NumPy 最大绝对误差 0，输出摘要逐对一致。内核合计 39.903186/39.361977 秒，QEMU 含 I/O 40.800651/40.252086 秒，含准备、构建、校验共 71.06/50.98 秒；S 重编译、T 增量构建，不能据此判断稳定加速。

make full 仅预览 1504 例，inputs.csv 已记录全部 NumPy 参考和输入摘要，未跑完整 S/T。全部优化完成后才用 make test-compare 指定 ARGS 参数 --suite full --repeat 1 或 2，总计仅 1–2 轮。

[V1.1 交接](../HANDOFF.md)
