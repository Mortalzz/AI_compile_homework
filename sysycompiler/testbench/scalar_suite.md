# S 组 AArch64 正确性测试

在 sysycompiler 目录运行，依赖 Python 3.11+、NumPy、AArch64 GCC 静态库、qemu-aarch64。输出目录须不存在。

```sh
cargo build --release --offline --locked
OPENBLAS_NUM_THREADS=1 python3 testbench/scalar_suite.py --output /tmp/s-quick
OPENBLAS_NUM_THREADS=1 python3 testbench/scalar_suite.py --full --output /tmp/s-full
```

快速模式使用原始三组 M,K,N 和种子 2026。完整模式共 37 组不同输入，每组运行默认档和 -O1。mm 只计算 A@B；fc 计算 ReLU(A@B+bias)；mlp 计算 ReLU(A@B+bias)@W+c，第二层输出 10 列。偏置均按列广播。定向输入覆盖全零、单位阵、逐列偏置、全负、零附近、先负后正、相消。

T 组按文件名匹配 .in、.npy 和 .sy。将 .in 原样作为标准输入：每行是元素个数和行主序十六进制 FP32，顺序为 A[M,K]、B[K,N]，fc 和 mlp 再读 bias[N]，mlp 再读 W[N,10] 和 c[10]。用 numpy.load 读取 .npy 参考，或在 Python 中调用 scalar_suite.sample(*case) 生成相同输入与参考。

results.csv 每行记录输入 SHA256、优化档、最大绝对误差及从零开始的行列和对应数值。逐元素要求 abs(actual-ref) <= 1e-4 + 1e-4*abs(ref)。非有限、长度不符、超时或非零退出均失败，详情见 failures.log，存在失败时套件退出码为 1。

## S/T 同输入验收

在 sysycompiler 下运行 `OPENBLAS_NUM_THREADS=1 python3 -B testbench/verify_st.py /tmp/st-new`，使用新的输出目录。纯矩阵乘共 120 个互异 (M,K,N)，方阵、高瘦、矮宽、长归约、单维和边界各 20 个；另含 34 组 FC、MLP 和定向数据。每个输入在默认和 -O1 下各运行一次 S 和 T。numeric.csv 中 S、T 分别对照 NumPy，T-S 直接对照两者。每条记录含输入 SHA256、尺寸、种子、最大绝对误差和零基行列。numeric.log 记录失败。
