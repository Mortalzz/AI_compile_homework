from pathlib import Path
import csv, io, tarfile, zipfile, hashlib, time, sys, os, subprocess, tempfile, shutil, re
from collections import Counter
from datetime import datetime, timezone, timedelta
import numpy as np
from PIL import Image

base = Path(__file__).resolve().parents[1]
raw = Path(os.environ['RAW'])
start = time.monotonic()

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from operations import record

def log(text):
    record('原图复核', f'{text} 累计 {time.monotonic()-start:.3f} 秒。')
    print(text, flush=True)

def check(ok, name):
    if not ok:
        raise ValueError(name)

def read(name):
    with (base/'manifests'/name).open() as f:
        return list(csv.DictReader(f))

def sha(b):
    return hashlib.sha256(b).hexdigest()

def cache():
    check(raw.resolve(strict=True)==raw and raw.parent==Path('/var/tmp') and re.fullmatch('caltech101-[a-zA-Z0-9_]{8}',raw.name) and raw.stat().st_uid==os.getuid() and raw.stat().st_mode & 0o077 == 0, 'RAW')
    files = list(raw.iterdir())
    check(all(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and p.stat().st_uid==os.getuid() for p in files),'cache path')
    package = raw/'caltech-101.zip'
    data = package.read_bytes()
    check(sha(data)=='331234750fc7f77520e50d9565e8b6907b03565e30320da1401130db08c61f91' and hashlib.md5(data).hexdigest()=='3138e1922a9193bfa496528edbbc45d0', 'ZIP digest')
    parts = [p for p in files if p!=package]
    step = 2097152
    if parts:
        check({p.name for p in parts}=={f'{i}.part' for i in range(0,len(data),step)}, 'part list')
        for p in parts:
            i = int(p.stem)
            check(p.read_bytes()==data[i:i+step], p.name)
    log(f'核实 {raw} 为当前用户私有实际路径，无符号链接、硬链接或其他文件。官方 ZIP MD5、SHA256 及 {len(parts)} 份分片逐字节通过。共 {len(files)} 文件、{sum(p.stat().st_size for p in files)} 字节，解压落盘图片 0 张。')
    return files

def verify():
    src = read('source_images.csv')
    dst = read('matrices.csv')
    cls = read('source_classes.csv')
    classes = {r['category']:int(r['count']) for r in cls}
    images = {(r['category'],r['filename']):r for r in src}
    matrices = {r['source']:r for r in dst}
    check(len(classes)==len(cls)==102 and len(images)==len(src)==9145 and len(dst)==len(matrices)==500,'manifest cardinality')
    counts = Counter()
    paths = set()
    gray = total = values = 0
    with zipfile.ZipFile(raw/'caltech-101.zip') as z, z.open('caltech-101/101_ObjectCategories.tar.gz') as stream, tarfile.open(fileobj=stream,mode='r|gz') as tar:
        for m in tar:
            if m.isdir(): continue
            path = Path(m.name)
            check(m.isfile() and len(path.parts)==3 and '..' not in path.parts,m.name)
            _, c, n = path.parts
            s = images.pop((c,n))
            counts[c] += 1
            if path.as_posix() not in matrices: continue
            row = matrices.pop(path.as_posix())
            payload = tar.extractfile(m).read()
            check(len(payload)==int(s['bytes']) and sha(payload)==s['sha256']==row['input_sha256'],m.name)
            target = base/'matrices'/c/(path.stem+'.npy')
            check(target.resolve(strict=True)==target and target==base/row['matrix'] and target not in paths and row['category']==c,m.name)
            paths.add(target)
            buf = target.read_bytes()
            check(sha(buf)==row['output_sha256'],m.name)
            total += len(buf)
            a = np.load(io.BytesIO(buf),allow_pickle=False)
            with Image.open(io.BytesIO(payload)) as im:
                w,h = im.size
                check(im.mode==row['mode'] and im.mode in ('L','RGB') and int(s['components'])==len(im.getbands()),m.name)
                check((w,h)==(int(s['width']),int(s['height']))==(int(row['width']),int(row['height'])) and a.shape==(h,3*w)==(int(row['rows']),int(row['cols'])),m.name)
                check(a.dtype.str==row['dtype']=='<f4' and a.flags.c_contiguous and row['order']=='C' and row['channels']=='RGB' and row['status']=='ok',m.name)
                channels = im.split()
                if len(channels)==1:
                    gray += 1
                    channels *= 3
                for i,band in enumerate(channels):
                    check(np.array_equal(a[:,i::3], np.asarray(band)),f'{m.name} {i}')
            values += a.size
            if len(paths)%2000==0: log(f'逐通道精确比对通过 {len(paths)} 张。')
    check(not images and not matrices and classes==dict(counts) and counts['BACKGROUND_Google']==468 and len(paths)==500,'coverage')
    files = list((base/'matrices').rglob('*'))
    check(not any(p.is_symlink() for p in files) and paths=={p for p in files if p.is_file()} and total==579305488 and values==144810372,'outputs')
    log(f'原包102目录，选中子集，{len(paths)} 张、灰度 {gray} 张。三份清单的类别、数量、输入输出 SHA256、尺寸、类型与全部 {values} 个 RGB 分量零差异。8 位净载荷 {values/2**30:.4f} GiB；H×3W FP32 加 NPY 文件头共 {total} 字节（{total/2**30:.2f} GiB）。')

def negative():
    with tempfile.TemporaryDirectory() as d:
        sandbox = Path(d) / 'datasets/caltech101'
        sandbox.mkdir(parents=True)
        shutil.copyfile(base.parents[1]/'operations.py', Path(d)/'operations.py')
        for folder in ('scripts','manifests'): (sandbox/folder).mkdir()
        for name in ('Makefile','scripts/matrix.py','manifests/source_images.csv','manifests/matrices.csv','manifests/selected.txt'):
            shutil.copyfile(base/name,sandbox/name)
        item = read('matrices.csv')[0]
        p = sandbox/item['matrix']
        p.parent.mkdir(parents=True)
        data = bytearray((base/item['matrix']).read_bytes())
        data[-1] ^= 1
        p.write_bytes(data)
        result = subprocess.run(['make','test','PYTHON='+sys.executable],cwd=sandbox,capture_output=True,text=True)
        check(result.returncode!=0 and 'ValueError: '+item['source'] in result.stderr,'negative')
        log(f'隔离副本 {item["matrix"]} 末字节翻转一位，`make test` 命中该图 SHA256 错误并返回 {result.returncode}。副本自动释放，正式矩阵未改。')

def offline():
    log('仓库根目录 `make -C datasets/caltech101 test`，入口 scripts/matrix.py；清除进程 RAW。')
    t = time.monotonic()
    subprocess.run(['make','-C','datasets/caltech101','test','PYTHON='+sys.executable],cwd=base.parents[1],env={k:v for k,v in os.environ.items() if k!='RAW'},check=True)
    log(f'全量离线恢复检查通过，500 份矩阵与清单路径、形状、类型、数值范围、灰度通道和 SHA256 一致，退出 0，耗时 {time.monotonic()-t:.3f} 秒。')

def main():
    check(sys.argv[1:] in ([],['--cleanup']), 'arguments')
    log('仓库根目录运行 `python3 -B datasets/caltech101/scripts/verify.py '+ ' '.join(sys.argv[1:])+'`。内存流式读取已验证 ZIP 内的 TAR，Pillow 重新解码，按色带与 NPY 每隔三列精确比较，灰度逐带复核。')
    files = cache()
    verify()
    negative()
    offline()
    if sys.argv[1:]:
        os.sync()
        check(set(cache())==set(files),'changed cache')
        log('正式矩阵已同步。仅移除上述本次下载 ZIP 和已核对的分片，再删除空目录。')
        for p in files: p.unlink()
        raw.rmdir()
        check(not os.path.lexists(raw),'residue')
        log('该缓存目录已不存在，残留 0 文件、0 字节。')
        offline()

if __name__=='__main__':
    try: main()
    except Exception as e:
        log(f'中止：{type(e).__name__}。检查路径、校验值和空间，确认缓存状态后在新空目录重取。')
        raise
