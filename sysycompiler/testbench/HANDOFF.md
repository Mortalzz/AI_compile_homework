# Tensor V1.1 交接

在 Ubuntu 24.04 仓库根使用 Rust/Cargo、Python 3.11+、NumPy、AArch64 GCC 静态库和 qemu-aarch64。快速集另需设置 CIFAR_DIR，见 [S/T 验收](st/README.md)。[操作日志](../../OPERATIONS.md) 统一使用北京时间，逐例原始数据另存。

## 复现

```bash
cd sysycompiler
cargo test --bin compiler
python3 -B testbench/semantics/run.py
target/release/compiler -tensor-ir /tmp/graph.txt -tensor-analysis /tmp/cost.txt -tensor -S -o /tmp/t.s input.sy
make test-compare ARGS="--out target/st/new-check"
make test-regression
```

将 input.sy 换成静态张量源文件。只查看图与分析可省去 -tensor -S -o /tmp/t.s。快速集指定未用过的输出目录，以免复用旧结果。make full 只预览。

## B 接口与回退

输入按声明顺序读取，FP32 连续行优先，支持一、二维。最后绑定是唯一输出，可指向早期值。独立 -tensor 入口支持张量程序；与普通语句混写不在此版本内。
在 src/frontend/tensor/pass.rs 查看只读示例。pass::run 以空列表为默认；每个 Pass 接收可变 Graph 和输入 Analysis，返回 Result。入口及各步结束验证并重算，任一步失败保留原图。若在一个 Pass 内连续决策，编辑后先重新 analyze。
用 add_input、add_op、set_output 构图。replace_all_uses 替换全部槽位和输出，拒绝异形及前向引用；erase_unused 仅删除无使用者的非输出计算，之后更大的 ID 减一。use_count 计槽，user_count 计不同消费者，均不包含输出。仅一个槽且不是输出才考虑消除；Candidate 仅为提示。共享 P 的两支最终参与 R@Q，P 必须保留。
all 为原 T 全图，reachable 为输出闭包。最后使用含端点，输出外部读取位置为节点数。临时量排除输入与输出。3×5×7 加偏置和 ReLU：105 MAC、168 B 临时、312 B 峰值活跃。逻辑字节不是硬件流量。
保留原 T 逐算子写回与 i-j-k 次序；接入新 Pass 后先以空列表复验，失败时停止发布并回退空列表。必要时用 git worktree add --detach ../tensor-base 374247d 单独构建旧 T。

## 验收结果

Rust 14/14；双档 S/T 6×4 共 24 次 QEMU、2 个非法形状和 2 个分支敏感性检查通过。基线与集成版均通过。另有 [快速集原始结果](st/v11-quick.csv) 48 对 O1、复用 0，和原回归 360/360。两套张量测试最大绝对误差为 0，要求有限、形状一致、逐元素误差不超过 1e-4 + 1e-4 × |参考值|。单轮仅供正确性复核。
