## 2026-12-15T16:16:50+08:00 北京时间｜建立工作区与追加日志

工作目录：WSL 正式仓库根目录（下同）。为防止误写其他分支，先用 `find /home -maxdepth 8 -path '*/a/tensor-v1'` 定位，再在仓库用 `git worktree list` 核对。16:16:31 至 16:16:36（约 5 秒）确认 a/tensor-v1，基点 da173c5。以下命令按 Bash 重放；不公布账户目录。

输入：空分区或已有目录。运行 `mkdir -p datasets/caltech101/{matrices,manifests,logs,reports,docs}`；用 `export RAW=$(mktemp -d /tmp/caltech101-XXXXXXXX)` 隔离下载。输出：上述五个分区、仓库外临时目录及本日志。创建成功，耗时 0.006 秒，无异常。

2026-12-15T16:16:50+08:00｜检查本机工具与容量（不足 1 秒）。重放：`df -B1 .`、`which git-lfs gh curl python3`、`python3 -m PIL`。可用 1020047212544 字节，已装 git-lfs、curl、python3；缺 gh 与系统 Pillow，故暂不判断账户余额，用标准库先清点。

2026-12-15T16:17:01+08:00｜确定来源。`curl -fsSL --max-time 15 https://data.caltech.edu/api/records/mzrjq-6wc02 -o "$RAW/record.json"` 返回成功（约 1 秒），元数据列明 CC BY 4.0、137414764 字节和 MD5 3138e1922a9193bfa496528edbbc45d0。

2026-12-15T16:17:10+08:00｜获取 caltech-101.zip：`curl -fsSL --max-time 38 https://data.caltech.edu/api/records/mzrjq-6wc02/files/caltech-101.zip/content -o "$RAW/caltech-101.zip"`。退出码 28，耗时 38.301 秒。失败，须重试。

2026-12-15T16:18:01+08:00｜获取 lfs.html：`curl -fsSL --max-time 12 https://docs.github.com/en/billing/concepts/product-billing/git-lfs -o "$RAW/lfs.html"`。退出码 0，耗时 0.972 秒。下载完成，待核对内容。

2026-12-15T16:18:02+08:00｜获取 license.html：`curl -fsSL --max-time 12 https://creativecommons.org/licenses/by/4.0/legalcode.en -o "$RAW/license.html"`。退出码 0，耗时 0.825 秒。下载完成，待核对内容。

2026-12-15T16:17:54+08:00｜首轮已收 7473460 字节，执行 `curl -fsSL --max-time 1200 --retry 2 -C - https://data.caltech.edu/api/records/mzrjq-6wc02/files/caltech-101.zip/content -o "$RAW/caltech-101.zip"`，从断点续传，最终结果另记。

2026-12-15T16:18:10+08:00｜执行 `git lfs version`、`git lfs ls-files -s`（不足 1 秒）：3.4.1，三条引用、两个不同对象约 262 MB。对照 record.json 的 rights 与 creators、license.html 第 2、3 节及 lfs.html 的 GitHub Free 行。

2026-12-15T16:18:31+08:00｜将来源、署名范例及上限整理至 `datasets/caltech101/docs/source.md`，用 `cat datasets/caltech101/docs/source.md` 复核。CC BY 4.0 要求保留署名并说明更改；免费存储和下载各 10 GiB，账户实际余量未知，暂停公开。整理耗时约 21.3 秒。

2026-12-15T16:18:58+08:00｜新增标准库清点脚本 `datasets/caltech101/scripts/inventory.py`，编译检查通过，重放 `python3 -m py_compile datasets/caltech101/scripts/inventory.py`。从来源说明写完计约 27.4 秒。

2026-12-15T16:21:05+08:00｜续传约 191 秒后 HTTP/2 退出 92。`curl -fsSL --range 137414636-137414763 --max-time 10 https://data.caltech.edu/api/records/mzrjq-6wc02/files/caltech-101.zip/content -o "$RAW/tail"`（约 2 秒）返回 128 字节，改用分段下载。

2026-12-15T16:21:20+08:00｜运行 `python3 datasets/caltech101/scripts/download.py`，从 19414152 字节处补齐官方 ZIP。8 路并发，HTTP/1.1，每段 2 MiB，最多四次。（累计 0.000 秒）

2026-12-15T16:22:35+08:00｜分段 42482824 第 1 次失败，退出码 28。（累计 75.169 秒）

2026-12-15T16:23:15+08:00｜分段 55065736 第 1 次失败，退出码 28。（累计 115.031 秒）

2026-12-15T16:23:35+08:00｜分段 61357192 第 1 次失败，退出码 28。（累计 135.577 秒）

2026-12-15T16:23:47+08:00｜分段 76037256 第 1 次失败，退出码 28。（累计 147.550 秒）

2026-12-15T16:23:57+08:00｜分段 88620168 第 1 次失败，退出码 28。（累计 156.746 秒）

2026-12-15T16:23:58+08:00｜分段 90717320 第 1 次失败，退出码 28。（累计 158.174 秒）

2026-12-15T16:23:58+08:00｜分段 92814472 第 1 次失败，退出码 28。（累计 158.275 秒）

2026-12-15T16:24:09+08:00｜分段 97008776 第 1 次失败，退出码 28。（累计 169.516 秒）

2026-12-15T16:25:25+08:00｜分段 128466056 第 1 次失败，退出码 28。（累计 245.587 秒）

2026-12-15T16:25:31+08:00｜$RAW/caltech-101.zip 已完整，官方 MD5 校验通过。（累计 250.944 秒）

2026-12-15T16:25:31+08:00｜在仓库根目录运行 `python3 datasets/caltech101/scripts/inventory.py`。输入 `$RAW/caltech-101.zip`。先检查官方长度、MD5，再扫描分类图像头、计算逐图 SHA-256；不解压到仓库。（累计 0.000 秒）

2026-12-15T16:25:31+08:00｜长度及 MD5 一致；ZIP SHA-256：331234750fc7f77520e50d9565e8b6907b03565e30320da1401130db08c61f91。（累计 0.297 秒）

2026-12-15T16:25:32+08:00｜分类包 caltech-101/101_ObjectCategories.tar.gz，SHA-256：af6ece2f339791ca20f855943d8b55dd60892c0a25105fcd631ee3d6430f9926。（累计 0.729 秒）

2026-12-15T16:25:32+08:00｜清点失败：ValueError。检查数据包、分类结构与写权限，修复后重跑同一命令。（累计 0.730 秒）

2026-12-15T16:25:51+08:00｜首次清点因 BACKGROUND_Google/tmp 未匹配命名规则中断。16:25:40 查明它是 5642 字节的 JFIF，保留该无扩展名图像并按 9144 张常规图加 1 张额外背景图复核；从首轮失败到修订 19.8 秒。重放下列清点命令。

2026-12-15T16:25:51+08:00｜在仓库根目录运行 `python3 datasets/caltech101/scripts/inventory.py`。输入 `$RAW/caltech-101.zip`。先检查官方长度、MD5，再扫描分类图像头、计算逐图 SHA-256；不解压到仓库。（累计 0.000 秒）

2026-12-15T16:25:52+08:00｜长度及 MD5 一致；ZIP SHA-256：331234750fc7f77520e50d9565e8b6907b03565e30320da1401130db08c61f91。（累计 0.362 秒）

2026-12-15T16:25:52+08:00｜分类包 caltech-101/101_ObjectCategories.tar.gz，SHA-256：af6ece2f339791ca20f855943d8b55dd60892c0a25105fcd631ee3d6430f9926。（累计 0.764 秒）

2026-12-15T16:25:53+08:00｜输出 datasets/caltech101/manifests/source_images.csv 与 source_classes.csv。101 个物体类 8677 张，背景 468 张，共 9145 张，路径唯一；单通道 411 张；跳过隐藏元数据 {}。RGB 每通道一字节净载荷 2138634825 字节（1.9918 GiB），未含格式头及文件系统开销。（累计 1.947 秒）

2026-12-15T16:25:53+08:00｜在 source_images.csv 中按 tmp 行末 SHA-256 复核，重放 `grep 0e4a0f92d8c41008625ecfb62c895b712be3cfcbbe8a3dde152f3efe6f1c8edc datasets/caltech101/manifests/source_images.csv`。命中 ['BACKGROUND_Google/tmp']，按路径完整保留；总耗时 2.061 秒。

2026-12-15T16:29:57+08:00｜运行 `python3 datasets/caltech101/scripts/download.py`，从 0 字节处补齐官方 ZIP。8 路并发，HTTP/1.1，每段 2 MiB，最多四次。（累计 0.000 秒）

2026-12-15T16:31:07+08:00｜分段 6291456 第 1 次失败，退出码 28。（累计 70.067 秒）

2026-12-15T16:32:06+08:00｜分段 75497472 第 1 次失败，退出码 28。（累计 128.576 秒）

2026-12-15T16:33:37+08:00｜分段 119537664 第 1 次失败，退出码 28。（累计 219.557 秒）

2026-12-15T16:34:47+08:00｜分段 119537664 第 2 次失败，退出码 28。（累计 289.573 秒）

2026-12-15T16:35:16+08:00｜$RAW/caltech-101.zip 已完整，官方 MD5 校验通过。（累计 318.562 秒）

2026-12-15T16:35:42+08:00｜运行 `python3 datasets/caltech101/scripts/download.py`，从 137414764 字节处补齐官方 ZIP。8 路并发，HTTP/1.1，每段 2 MiB，最多四次。（累计 0.000 秒）

2026-12-15T16:35:43+08:00｜$RAW/caltech-101.zip 已完整，官方 MD5 校验通过。（累计 0.230 秒）
