import os, zipfile, tarfile, hashlib, csv, io, re, struct
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
root = Path(__file__).resolve().parents[1]
raw = Path(os.environ["RAW"]).resolve()
if root.parents[1] in raw.parents or raw == root.parents[1]:
    raise ValueError("RAW 必须位于仓库外")
def now():
    return datetime.now(timezone(timedelta(hours=8)))
start = now()
def log(msg):
    with (root/"logs/inventory.md").open("a", encoding="utf8") as out:
        print(f"\n{now().isoformat(timespec='seconds')}｜{msg}（累计 {(now()-start).total_seconds():.3f} 秒）", file=out)
    print(msg)
def dimensions(data):
    stream = io.BytesIO(data)
    if stream.read(2) != b"\xff\xd8":
        raise ValueError("不是 JPEG")
    while stream.read(1) == b"\xff":
        tag = stream.read(1)
        while tag == b"\xff":
            tag = stream.read(1)
        size, = struct.unpack(">H",stream.read(2))
        if tag in (b"\xc0", b"\xc1", b"\xc2"):
            depth,h,w,c = struct.unpack(">BHHB",stream.read(6))
            if depth != 8 or c not in (1,3) or min(w,h) == 0:
                raise ValueError("异常图像规格")
            return w,h,c
        if size < 2: break
        stream.seek(size-2,1)
    raise ValueError("缺少 JPEG 尺寸")
def main():
    log('在仓库根目录运行 `python3 datasets/caltech101/scripts/inventory.py`。输入 `$RAW/caltech-101.zip`。先检查官方长度、MD5，再扫描分类图像头、计算逐图 SHA-256；不解压到仓库。')
    package = raw/"caltech-101.zip"
    data = package.read_bytes()
    if len(data)!=137414764 or hashlib.md5(data).hexdigest()!="3138e1922a9193bfa496528edbbc45d0":
        raise ValueError("请核对下载完整性，重新获取官方 ZIP")
    log(f"长度及 MD5 一致；ZIP SHA-256：{hashlib.sha256(data).hexdigest()}。")
    rows = []
    counts = Counter()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = [n for n in z.namelist() if Path(n).name == "101_ObjectCategories.tar.gz"]
        if len(names)!=1: raise ValueError("未找到唯一的分类包")
        archive = z.read(names[0])
        log(f"分类包 {names[0]}，SHA-256：{hashlib.sha256(archive).hexdigest()}。")
    skipped = Counter()
    with tarfile.open(fileobj=io.BytesIO(archive),mode="r|gz") as tar:
        for entry in tar:
            if entry.isdir(): continue
            path = Path(entry.name)
            if path.name.startswith("."):
                skipped[path.name[:2]] += 1
                continue
            if not entry.isfile() or path.as_posix()!="101_ObjectCategories/BACKGROUND_Google/tmp" and not re.fullmatch(r"101_ObjectCategories/[a-zA-Z0-9_]+/image_[0-9]+\.jpg",path.as_posix()):
                raise ValueError("出现未识别成员："+entry.name)
            image = tar.extractfile(entry).read()
            w,h,c = dimensions(image)
            rows.append((path.parent.name,path.name,w,h,c,len(image),hashlib.sha256(image).hexdigest()))
            counts[path.parent.name]+=1
    bg = counts["BACKGROUND_Google"]
    if len(rows)!=9145 or len(counts)!=102 or bg!=468 or len(set(r[:2] for r in rows))!=len(rows):
        raise ValueError(f"规模或唯一性异常：{len(rows)} 张、{len(counts)} 类、背景 {bg}")
    for name,fields,items in [("source_images", "category filename width height components bytes sha256",rows),("source_classes","category count",counts.items())]:
        out = root/"manifests"/(name+".csv")
        with out.with_suffix(".tmp").open("w",newline="",encoding="utf8") as f:
            writer = csv.writer(f,lineterminator="\n")
            writer.writerow(fields.split())
            writer.writerows(sorted(items))
        out.with_suffix(".tmp").replace(out)
    total=sum(r[2]*r[3]*3 for r in rows)
    log(f"输出 datasets/caltech101/manifests/source_images.csv 与 source_classes.csv。101 个物体类 8677 张，背景 {bg} 张，共 {len(rows)} 张，路径唯一；单通道 {sum(r[4]==1 for r in rows)} 张；跳过隐藏元数据 {dict(skipped)}。RGB 每通道一字节净载荷 {total} 字节（{total/2**30:.4f} GiB），未含格式头及文件系统开销。")
if __name__ == "__main__":
    try: main()
    except Exception as err:
        log(f"清点失败：{type(err).__name__}。检查数据包、分类结构与写权限，修复后重跑同一命令。")
        raise
