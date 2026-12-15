from pathlib import Path
from datetime import datetime,timezone,timedelta
import sys, os, io, csv, hashlib, zipfile, tarfile, subprocess, time, tempfile
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
manifest=root/"manifests/matrices.csv"
start=time.monotonic()
def log(msg):
    stamp=datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    with (root/"logs/convert.md").open("a") as f: print(stamp,msg,"累计 %.3f 秒。\n"%(time.monotonic()-start),file=f)
    print(msg,flush=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def require(condition,label):
    if not condition: raise ValueError(label)
def index():
    with (root/"manifests/source_images.csv").open() as f: items=list(csv.DictReader(f))
    result={}
    for x in items:
        c,n=x["category"],x["filename"]
        require(all(Path(v).name==v and v not in ("..",".","") for v in (c,n)),"路径异常")
        source=f"101_ObjectCategories/{c}/{n}"
        target=f"matrices/{c}/{Path(n).stem}.npy"
        w,h=int(x["width"]),int(x["height"])
        result[source]=dict(source=source,category=c,mode="L" if x["components"]=="1" else "RGB",width=str(w),height=str(h),rows=str(h),cols=str(3*w),dtype="<f4",order="C",channels="RGB",transform="native;gray-repeat;no-scale;no-crop",input_sha256=x["sha256"],matrix=target,status="ok")
    require(len(items)==len(result)==len({x["matrix"] for x in result.values()})==9145,"数量异常")
    with (root/"manifests/selected.txt").open() as f: selected=set(f.read().splitlines())
    require(len(selected)==500 and selected<=result.keys(),"筛选清单异常")
    return {k:v for k,v in result.items() if k in selected}
def prepare(raw):
    require(root.parents[1] not in raw.parents and raw!=root.parents[1],"请设置仓库外 RAW")
    raw.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,"-B",str(root/"scripts/download.py")],check=True,env={**os.environ,"RAW":str(raw)})
    package=raw/"caltech-101.zip"
    require(sha(package.read_bytes())=="331234750fc7f77520e50d9565e8b6907b03565e30320da1401130db08c61f91","ZIP SHA256")
    log("官方包 SHA256 一致。按原宽高解码并复制灰度通道，行优先 H×3W FP32，保留 0–255。")
    with zipfile.ZipFile(package) as z: data=z.read("caltech-101/101_ObjectCategories.tar.gz")
    rows=index(); done=set(); changed=0
    with tarfile.open(fileobj=io.BytesIO(data),mode="r|gz") as tar:
        for m in tar:
            if m.isdir(): continue
            key=Path(m.name).as_posix()
            if key not in rows: continue
            require(key in rows and key not in done,key)
            row=rows[key]; b=tar.extractfile(m).read()
            require(sha(b)==row["input_sha256"],key)
            with Image.open(io.BytesIO(b)) as im:
                require(im.mode==row["mode"] and im.size==(int(row["width"]),int(row["height"])),key)
                a=np.asarray(im.convert("RGB"),dtype="<f4").reshape(im.height,im.width*3)
            buf=io.BytesIO(); np.save(buf,a,allow_pickle=False); payload=buf.getvalue()
            out=root/row["matrix"]; out.parent.mkdir(parents=True,exist_ok=True)
            require(not out.is_symlink() and out.resolve().is_relative_to(root/"matrices"),key)
            if not out.exists() or out.read_bytes()!=payload:
                tmp=out.with_suffix(".partial"); tmp.write_bytes(payload); tmp.replace(out); changed+=1
            row["output_sha256"]=sha(payload); done.add(key)
            if len(done)%2000==0: log(f"已核对 {len(done)} 张；写入 {changed} 张。")
    require(done==rows.keys(),"来源不完整")
    tmp=manifest.with_suffix(".partial")
    with tmp.open("w",newline="") as f:
        wr=csv.DictWriter(f,fieldnames=list(next(iter(rows.values()))),lineterminator="\n")
        wr.writeheader(); wr.writerows(rows.values())
    tmp.replace(manifest)
    log(f"已生成 manifests/matrices.csv，写入 {changed}，复用 {len(done)-changed}。")
def test():
    expected=index(); total=0; outputs=set()
    with manifest.open() as f:
        for row in csv.DictReader(f):
            key=row["source"]; digest=row.pop("output_sha256")
            require(row==expected.pop(key),key)
            p=root/row["matrix"]; outputs.add(p)
            require(not p.is_symlink() and p.resolve().is_relative_to(root/"matrices"),key)
            data=p.read_bytes(); total+=len(data); require(sha(data)==digest,key)
            a=np.load(io.BytesIO(data),allow_pickle=False)
            require(a.shape==(int(row["rows"]),int(row["cols"])) and a.dtype.str=="<f4" and a.flags.c_contiguous,key)
            require(a.min()>=0 and a.max()<=255 and np.equal(a,np.floor(a)).all(),key)
            if row["mode"]=="L": require(np.all(a.reshape(-1,3)==a[:,::3].reshape(-1,1)),key)
    require(not expected and outputs=={p for p in (root/"matrices").rglob("*") if p.is_file()},"矩阵文件集合错误")
    log(f"离线校验通过：{len(outputs)} 个独立矩阵，共 {total} 字节；路径、摘要、形状、类型、数值范围及灰度通道一致。")
if __name__=="__main__":
    action=sys.argv[1]; require(action in ("prepare","test"),"prepare/test")
    log(f"仓库根目录执行 `make -C datasets/caltech101 {action}`，入口 scripts/matrix.py。输入 manifests/source_images.csv 和 "+("仓库外 $RAW/caltech-101.zip；输出 matrices/ 和 manifests/matrices.csv。" if action=="prepare" else "manifests/matrices.csv、matrices/；结果追加本日志。"))
    try:
        if action=="test": test()
        elif os.environ.get("RAW"): prepare(Path(os.environ["RAW"]).resolve())
        else:
            with tempfile.TemporaryDirectory(prefix="caltech101-",dir="/var/tmp") as d: prepare(Path(d))
    except BaseException as e:
        log(f"中止：{type(e).__name__}。检查来源、空间及权限，再运行 prepare 后 test。")
        raise
