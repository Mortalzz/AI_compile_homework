2026-12-15T16:56:40+08:00 在 datasets/caltech101 中核对分支与远端、检查 500 份 NPY 的单文件大小和清单 SHA256；执行 make test。
2026-12-15T16:57:01+08:00 500 份 SHA256、形状和数据校验通过，总计 579305488 字节，最大 25804928 字节。按 manifests/matrices.csv 的 matrix 列逐项加入普通 Git，提交前逐个比对暂存对象与原文件摘要。克隆后在仓库根目录运行 make -C datasets/caltech101 test。
