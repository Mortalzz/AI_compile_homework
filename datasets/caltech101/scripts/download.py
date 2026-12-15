from concurrent.futures import ThreadPoolExecutor
import subprocess, hashlib
from inventory import raw, log
url="https://data.caltech.edu/api/records/mzrjq-6wc02/files/caltech-101.zip/content"
target=raw/"caltech-101.zip"
size=137414764
start=target.stat().st_size if target.exists() else 0
log(f"运行 `python3 datasets/caltech101/scripts/download.py`，从 {start} 字节处补齐官方 ZIP。8 路并发，HTTP/1.1，每段 2 MiB，最多四次。")
def get(i):
    end=min(i+2097152,size)
    part=raw/f"{i}.part"
    for attempt in range(4):
        if part.exists() and part.stat().st_size==end-i: return part
        rc=subprocess.run(["curl","--http1.1","-fsSL","--range",f"{i}-{end-1}","--max-time","70",url,"-o",part]).returncode
        if rc==0 and part.stat().st_size==end-i: return part
        log(f"分段 {i} 第 {attempt+1} 次失败，退出码 {rc}。")
    raise RuntimeError(i)
with ThreadPoolExecutor(max_workers=8) as pool:
    parts=list(pool.map(get,range(start,size,2097152)))
with target.open("ab") as f:
    for part in parts: f.write(part.read_bytes())
if hashlib.md5(target.read_bytes()).hexdigest()!="3138e1922a9193bfa496528edbbc45d0":
    log("MD5 错误，请在新的空临时目录重试。")
    raise ValueError("MD5")
log("$RAW/caltech-101.zip 已完整，官方 MD5 校验通过。")
