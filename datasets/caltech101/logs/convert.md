2026-12-15T16:26:43+08:00 仓库根目录检查 `stat $RAW/caltech-101.zip`，不足一秒，原临时文件未找到。重新确认缓存并设置隔离环境。
2026-12-15T16:26:57+08:00 仓库根目录执行 `python3 -m venv /var/tmp/caltech101-env`，退出码 1 ，耗时 0.067 秒。
2026-12-15T16:26:57+08:00 仓库根目录执行 `curl -fsSL https://bootstrap.pypa.io/virtualenv.pyz -o /var/tmp/caltech101-venv.pyz`，退出码 0 ，耗时 82.596 秒。
2026-12-15T16:28:20+08:00 仓库根目录执行 `python3 /var/tmp/caltech101-venv.pyz /var/tmp/caltech101-env`，退出码 0 ，耗时 1.056 秒。
2026-12-15T16:28:21+08:00 仓库根目录执行 `/var/tmp/caltech101-env/bin/pip install numpy==2.2.6 Pillow==11.3.0`，退出码 0 ，耗时 61.336 秒。
2026-12-15T16:29:57+08:00 系统缺少 ensurepip，以上 virtualenv 替代方案成功。独立环境中 `source /var/tmp/caltech101-env/bin/activate`，`export RAW=$(mktemp -d /var/tmp/caltech101-XXXXXXXX)` 后重取，避免 /tmp 被释放。新增 Makefile、requirements.txt、scripts/matrix.py 及局部忽略规则，矩阵仅本地。
2026-12-15T16:29:57+08:00 仓库根目录执行 `make -C datasets/caltech101 prepare`，入口 scripts/matrix.py。输入 manifests/source_images.csv 和 仓库外 $RAW/caltech-101.zip；输出 matrices/ 和 manifests/matrices.csv。 累计 0.000 秒。

2026-12-15T16:35:16+08:00 官方包 SHA256 一致。按原宽高解码并复制灰度通道，行优先 H×3W FP32，保留 0–255。 累计 318.757 秒。

2026-12-15T16:35:24+08:00 已核对 2000 张；写入 2000 张。 累计 326.515 秒。

2026-12-15T16:35:28+08:00 已核对 4000 张；写入 4000 张。 累计 330.817 秒。

2026-12-15T16:35:33+08:00 已核对 6000 张；写入 6000 张。 累计 336.165 秒。

2026-12-15T16:35:39+08:00 已核对 8000 张；写入 8000 张。 累计 341.544 秒。

2026-12-15T16:35:42+08:00 已生成 manifests/matrices.csv，写入 9145，复用 0。 累计 344.950 秒。

2026-12-15T16:29:57+08:00 仓库根目录执行 `make -C datasets/caltech101 prepare`，退出码 0 ，耗时 345.167 秒。
2026-12-15T16:35:42+08:00 仓库根目录执行 `make -C datasets/caltech101 prepare`，入口 scripts/matrix.py。输入 manifests/source_images.csv 和 仓库外 $RAW/caltech-101.zip；输出 matrices/ 和 manifests/matrices.csv。 累计 0.000 秒。

2026-12-15T16:35:43+08:00 官方包 SHA256 一致。按原宽高解码并复制灰度通道，行优先 H×3W FP32，保留 0–255。 累计 0.416 秒。

2026-12-15T16:35:53+08:00 已核对 2000 张；写入 0 张。 累计 10.370 秒。

2026-12-15T16:35:58+08:00 已核对 4000 张；写入 0 张。 累计 15.793 秒。

2026-12-15T16:36:04+08:00 已核对 6000 张；写入 0 张。 累计 21.407 秒。

2026-12-15T16:36:10+08:00 已核对 8000 张；写入 0 张。 累计 27.136 秒。

2026-12-15T16:36:13+08:00 已生成 manifests/matrices.csv，写入 0，复用 9145。 累计 30.512 秒。

2026-12-15T16:35:42+08:00 仓库根目录执行 `make -C datasets/caltech101 prepare`，退出码 0 ，耗时 30.784 秒。
2026-12-15T16:36:13+08:00 仓库根目录执行 `make -C datasets/caltech101 test`，入口 scripts/matrix.py。输入 manifests/source_images.csv 和 manifests/matrices.csv、matrices/；结果追加本日志。 累计 0.000 秒。

2026-12-15T16:36:37+08:00 离线校验通过：9145 个独立矩阵，共 8555709860 字节；路径、摘要、形状、类型、数值范围及灰度通道一致。 累计 23.739 秒。

2026-12-15T16:36:13+08:00 仓库根目录执行 `make -C datasets/caltech101 test`，退出码 0 ，耗时 23.948 秒。
2026-12-15T16:39:07+08:00 仓库根目录执行 `make -C datasets/caltech101 test`，入口 scripts/matrix.py。输入 manifests/source_images.csv 和 manifests/matrices.csv、matrices/；结果追加本日志。 累计 0.000 秒。

2026-12-15T16:39:36+08:00 离线校验通过：9145 个独立矩阵，共 8555709860 字节；路径、摘要、形状、类型、数值范围及灰度通道一致。 累计 29.468 秒。

2026-12-15T16:39:37+08:00 仓库根目录执行 `make -C datasets/caltech101 test`，入口 scripts/matrix.py。输入 manifests/source_images.csv 和 manifests/matrices.csv、matrices/；结果追加本日志。 累计 0.000 秒。

2026-12-15T16:39:58+08:00 离线校验通过：9145 个独立矩阵，共 8555709860 字节；路径、摘要、形状、类型、数值范围及灰度通道一致。 累计 20.803 秒。
2026-12-15T16:52:00+08:00 仓库根目录执行 `make -C datasets/caltech101 test`，入口 scripts/matrix.py。输入 manifests/source_images.csv 和 manifests/matrices.csv、matrices/；结果追加本日志。 累计 0.000 秒。

2026-12-15T16:52:01+08:00 离线校验通过：500 个独立矩阵，共 579305488 字节；路径、摘要、形状、类型、数值范围及灰度通道一致。 累计 1.116 秒。
2026-12-15T16:56:41+08:00 仓库根目录执行 `make -C datasets/caltech101 test`，入口 scripts/matrix.py。输入 manifests/source_images.csv 和 manifests/matrices.csv、matrices/；结果追加本日志。 累计 0.000 秒。

2026-12-15T16:56:42+08:00 离线校验通过：500 个独立矩阵，共 579305488 字节；路径、摘要、形状、类型、数值范围及灰度通道一致。 累计 1.005 秒。
