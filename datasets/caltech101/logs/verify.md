# 原图对照、缓存清理与离线复测（北京时间）

2026-12-15T16:37:07+08:00 以 `find /home /var/tmp/caltech101-qrwp5l8d /tmp/caltech101-jntay6ib -name matrix.py -o -name caltech-101.zip` 定位文件（不足一秒）；旧 /tmp 目录不存在，退出 1。使用转换阶段在 /var/tmp/caltech101-qrwp5l8d 重取并校验的官方包，见 logs/convert.md。

在仓库根目录启用 `source /var/tmp/caltech101-env/bin/activate`，本次 `export RAW=/var/tmp/caltech101-qrwp5l8d`。如需重新比对，在已安装 requirements.txt 依赖的 Linux 环境中依次运行：

```bash
export RAW=$(mktemp -d /var/tmp/caltech101-XXXXXXXX)
python3 -B datasets/caltech101/scripts/download.py
python3 -B datasets/caltech101/scripts/verify.py --cleanup
```

只在新建的专用下载目录使用 --cleanup；省略此参数则保留缓存。仅复测矩阵运行 `make -C datasets/caltech101 test`。
2026-12-15T16:38:36+08:00 仓库根目录运行 `python3 -B datasets/caltech101/scripts/verify.py --cleanup`。内存流式读取已验证 ZIP 内的 TAR，Pillow 重新解码，按色带与 NPY 每隔三列精确比较，灰度逐带复核。 累计 0.000 秒。

2026-12-15T16:38:38+08:00 核实 /var/tmp/caltech101-qrwp5l8d 为当前用户私有实际路径，无符号链接、硬链接或其他文件。官方 ZIP MD5、SHA256 及 66 份分片逐字节通过。共 67 文件、274829528 字节，解压落盘图片 0 张。 累计 1.203 秒。

2026-12-15T16:38:47+08:00 逐通道精确比对通过 2000 张。 累计 10.754 秒。

2026-12-15T16:38:53+08:00 逐通道精确比对通过 4000 张。 累计 16.541 秒。

2026-12-15T16:38:59+08:00 逐通道精确比对通过 6000 张。 累计 22.690 秒。

2026-12-15T16:39:04+08:00 逐通道精确比对通过 8000 张。 累计 27.079 秒。

2026-12-15T16:39:06+08:00 102 目录（8677 前景、468 背景，含无扩展名 tmp），9145 张、灰度 411 张。三份清单的类别、数量、输入输出 SHA256、尺寸、类型与全部 2138634825 个 RGB 分量零差异。8 位净载荷 1.9918 GiB；H×3W FP32 加 NPY 文件头共 8555709860 字节（7.97 GiB）。 累计 29.849 秒。

2026-12-15T16:39:07+08:00 隔离副本 matrices/BACKGROUND_Google/image_0001.npy 末字节翻转一位，`make test` 命中该图 SHA256 错误并返回 2。副本自动释放，正式矩阵未改。 累计 30.256 秒。

2026-12-15T16:39:07+08:00 仓库根目录 `make -C datasets/caltech101 test`，入口 scripts/matrix.py；清除进程 RAW。 累计 30.256 秒。

2026-12-15T16:39:36+08:00 全量离线恢复检查通过，9145 份矩阵与清单路径、形状、类型、数值范围、灰度通道和 SHA256 一致，退出 0，耗时 29.649 秒。 累计 59.905 秒。

2026-12-15T16:39:37+08:00 核实 /var/tmp/caltech101-qrwp5l8d 为当前用户私有实际路径，无符号链接、硬链接或其他文件。官方 ZIP MD5、SHA256 及 66 份分片逐字节通过。共 67 文件、274829528 字节，解压落盘图片 0 张。 累计 60.527 秒。

2026-12-15T16:39:37+08:00 正式矩阵已同步。仅移除上述本次下载 ZIP 和已核对的分片，再删除空目录。 累计 60.533 秒。

2026-12-15T16:39:37+08:00 该缓存目录已不存在，残留 0 文件、0 字节。 累计 60.566 秒。

2026-12-15T16:39:37+08:00 仓库根目录 `make -C datasets/caltech101 test`，入口 scripts/matrix.py；清除进程 RAW。 累计 60.566 秒。

2026-12-15T16:39:58+08:00 全量离线恢复检查通过，9145 份矩阵与清单路径、形状、类型、数值范围、灰度通道和 SHA256 一致，退出 0，耗时 21.034 秒。 累计 81.600 秒。
