# S/T 输入与结果协议 v1

Ubuntu-24.04, a/tensor-v1, a1cbdb1fb15f5f15775cacf943bca2597edff37d。datasets/caltech101/manifests/matrices.csv 文件 SHA256 9b5f900b0d0b9e46d48af6632ad0da93ca39b2a206d0cfca4e696731cb756bcd，按原顺序从 0001 到 0500。逐项核对 output_sha256，原始 H×3W 小端 C 连续 FP32 RGB，不缩放。

每图 gram-0001、sobel-0001、gauss5x5-0001 依此类推；另 cifar10-test、cifar10-train、cifar100-test、cifar100-train。共 1504 个逻辑用例，每例统一计算 X[M,K] @ B[K,N]。

- gram：X=A，B=A.T，M=N=H，K=3W。

- sobel/gauss5x5：恢复 HWC，窗口左上角按 y,x 扫描，valid 无补边，步长 1，窗口内按 c,dy,dx 展平，无翻核。M=(H-f+1)(W-f+1)，K=3f²。Sobel f=3，N=2，首列核 [-1,0,1;-2,0,2;-1,0,1]/2，次列为转置。Gaussian f=5，N=1，[1,4,6,4,1] 自外积 /256。每核三通道复制，直接求和。

- CIFAR 测试/附加训练 M=10000/50000，K=512，N=10/100，输入 softmax_inputs 与 softmax_W，去偏置乘积，与 outputs-b 辅助复核，不做 softmax。现有 16 个文件按 cifar.sha256 校验，缺损即停。

依据 [Bolt](https://github.com/dblalock/bolt/blob/e7726a4c165cc45ac117e9eabd8761013a26640e/experiments/python/matmul_datasets.py) 322–429、485–512、593–698 及 [窗口实现](https://raw.githubusercontent.com/dblalock/bolt/e7726a4c165cc45ac117e9eabd8761013a26640e/experiments/python/window.py)。与 [论文](https://proceedings.mlr.press/v139/blalock21a.html) 的 Gaussian 两列、500 训练和 510 测试、近似乘法 NMSE 不同，此处按代码单列，对 102 类固定 500 图做精确乘法核对。

输入模块 inputs.py 提供 cases() 返回 dict 迭代器，键 case_id,op,m,k,n；load_case(case,cifar_dir) 返回 C 连续 <f4 X,B；check(actual,ref) 返回 dict：passed,max_abs,max_rel,row,col（最大绝对误差零基坐标，相对误差分母 max(abs(ref),1e-12)）。参考 X@B 为 NumPy FP32。拒绝长度错误和非有限值，逐元素 abs(err)<=1e-4+1e-4*abs(ref)。

运行器负责序列化、程序、计时、汇总。逻辑格式为 M K N 后接 X、B，输出仅 M*N 项，均行优先小端 FP32，维度小端 int32；input_sha256 对上述整串字节计算。允许物理分块，保持逻辑顺序和摘要。结果 CSV 至少含 case_id,op,m,k,n,input_sha256,variant,mode,repeat,kernel_ns,wall_ns,passed,max_abs,max_rel,row,col；S/T 同档配对，单调时钟纳秒，内核排除 IO、展开和验证，另记端到端。审计负责回归、复核与发布说明。

预算：每档每实现 Gram 61608053028、Sobel 2575092492、Gaussian 3533075400、CIFAR 3379200000 MAC。按 10–100 MMAC/s 估每遍约 12–119 分钟，四遍约 47 分钟至 7.9 小时，另计 IO、启动和重复，以实测校正。最大单例 X+B+C 为 162522123 个浮点数（约 620 MiB），逐例释放，建议每并发预留 3 GiB；仅三组图像全部物化约 19.7 GiB/遍。
