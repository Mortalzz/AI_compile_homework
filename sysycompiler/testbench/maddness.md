# MADDNESS CIFAR Softmax 稠密矩阵复现

Davis Blalock 与 John Guttag，[Multiplying Matrices Without Multiplying](https://proceedings.mlr.press/v139/blalock21a.html)，ICML 2021，第 5.3 节图 5。ICML 的 [CCF A 类记录](https://github.com/ccfddl/ccf-deadlines/blob/main/conference/AI/icml.yml)为第三方转录，[CCF 目录](https://www.ccf.org.cn/Academic_Evaluation/AI/)本次访问遇到验证码。

[作者工件](https://github.com/dblalock/bolt/tree/e7726a4c165cc45ac117e9eabd8761013a26640e/experiments/assets)的 CIFAR-10 与 CIFAR-100 Softmax 两套共 16 个文件。按[作者加载器](https://github.com/dblalock/bolt/blob/e7726a4c165cc45ac117e9eabd8761013a26640e/experiments/python/matmul_datasets.py)计算 X @ W，去除偏置影响。两套各含测试 X[10000,512] 和训练 X[50000,512]，分别配本套 W[512,10] 或 W[512,100]。测试集是图 5 的输入，训练集单列为附加验证。每轮四对合计 3379200000 次乘加。覆盖范围限于完整 Softmax 工件，不含论文其他任务。DeepBench 的 [GEMM 形状清单](https://github.com/baidu-research/DeepBench/blob/master/code/kernels/gemm_problems.h)未提供数值对，故不采用。

在 sysycompiler 下先执行 `cargo build --release --offline --locked`，再执行 `OPENBLAS_NUM_THREADS=1 python3 testbench/maddness.py /tmp/maddness-new`，使用新目录。需 NumPy、aarch64-linux-gnu-gcc 静态库、qemu-aarch64。下载文件按固定版本实测 SHA256 验证；[仓库许可 MPL 2.0](https://github.com/dblalock/bolt/blob/e7726a4c165cc45ac117e9eabd8761013a26640e/LICENSE.md)，未确认数据另有再分发授权，数据留本地。

原始 FP32 按行写出 9 位有效数字，同一输入供 S/T 默认与 -O1。逐元素对照 NumPy FP32，要求有限、长度一致、绝对误差 ≤ 1e-4 + 1e-4 × abs(ref)。results.csv 给出每项最大误差和零基坐标，runs.log 保留日志，每条子命令超时 900 秒。
