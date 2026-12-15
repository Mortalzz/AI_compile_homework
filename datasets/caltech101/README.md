# Caltech-101 二维 RGB 矩阵交接

当前使用 500 份矩阵（579,305,488 字节），覆盖 102 类和 500 种不同形状。450 份列数为 4 的倍数，50 份用于尾列；按形状筛选，未经性能排名。原始 9,145 份的统计仅供历史追溯。见[筛选日志](../../OPERATIONS.md)和[固定名单](manifests/selected.txt)。公开分支 `a/tensor-v1` 已直接收录这 500 份 NPY，普通 Git 即可取回。克隆该分支并安装依赖后直接执行 `make -C datasets/caltech101 test`。仅缺失或损坏时需要 prepare。见[发布日志](../../OPERATIONS.md)。

## 从仓库根目录开始

在 Linux / WSL 使用 Python 3.12.3、GNU Make、curl 和支持 venv 的 Python，预留至少 2 GiB 可用磁盘空间。依赖锁定为 NumPy 2.2.6、Pillow 11.3.0。若系统缺少 ensurepip，请安装对应 Python venv 包，或按[转换日志](../../OPERATIONS.md)使用 virtualenv。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r datasets/caltech101/requirements.txt
make -C datasets/caltech101 test
```

已有本地矩阵时，激活依赖环境后只需最后一条命令。`prepare` 默认下载到自动释放的临时目录，按固定名单仅重建 500 份并更新矩阵清单，复用相同文件。用 `git diff -- datasets/caltech101/manifests/matrices.csv` 对照公开版本；预期无差异。`test` 离线校验文件集合、映射、摘要、形状、类型、整数范围和灰度复制，成功返回 0。运行会向日志追加记录。

## 读取一个文件

```bash
python3 datasets/caltech101/scripts/read_matrix.py datasets/caltech101/matrices/BACKGROUND_Google/image_0003.npy
```

输出为矩阵尺寸、类型和首像素。只需 NumPy 和这一份 NPY。每张图保留原高 H、宽 W，按行存储为 H × 3W 小端 FP32，零基坐标 (y,x) 的 R、G、B 对应第 y 行第 3x、3x+1、3x+2 列。灰度值复制三次，范围 0–255，不缩放、不裁剪、不归一化。

## 目录和复核

- `matrices/<类别>/<文件主名>.npy`：本地数据。`manifests/source_classes.csv` 和 `source_images.csv` 记录类别计数及原图属性，`manifests/matrices.csv` 按来源路径给出矩阵位置、布局及输入输出 SHA256。
- `scripts/`：download.py 分段下载，inventory.py 清点，matrix.py 转换和离线检查，verify.py 独立逐通道核对，read_matrix.py 读取单文件。
- [来源及署名](docs/source.md)：CaltechDATA [Caltech 101](https://doi.org/10.22002/D1.20086)，CC BY 4.0；转换内容、许可范围及署名要求见该页。
- [验证报告与时间线](docs/report.md) · [清点记录](../../OPERATIONS.md) · [转换记录](../../OPERATIONS.md) · [逐图核对和清理](../../OPERATIONS.md)。

若离线校验失败，先保留异常文件及清单，在干净副本重跑 prepare 和 test。确认矩阵齐全后，如需重新下载并独立比对原图，运行以下命令。仅对新建的私有缓存使用 `--cleanup`，省略该选项可保留缓存。

```bash
export RAW=$(mktemp -d /var/tmp/caltech101-XXXXXXXX)
python3 -B datasets/caltech101/scripts/download.py
python3 -B datasets/caltech101/scripts/verify.py --cleanup
unset RAW
```
