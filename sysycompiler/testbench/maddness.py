import sys,os,subprocess,hashlib,numpy as np,csv,tempfile,traceback,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
data=Path(sys.argv[1]).resolve()
compiler=root/"target/release/compiler"
import urllib.request
data.mkdir(parents=True,exist_ok=True)
checks = {
    "cifar100_labels_test.npy": "a7951b0610e7ac95370ff67a550b0ea7e5be7512bf888dd710b3041c6006db8a",
    "cifar100_labels_train.npy": "31c9dcbe1d155240c098bb39ebf7f07d84f8139982ed45a6e60aa4f58218acd0",
    "cifar100_softmax_W.npy": "4dc2420a0d32fc14129c71122d51f4bc57535843fcdc29bbdbfa57a3e826c1f4",
    "cifar100_softmax_b.npy": "731d5c370db07b14cfe846a88bbcaf638c1b0e387cbe00a46b22378a9649f7b4",
    "cifar100_softmax_inputs_test.npy": "0979c8e231c5507fdf8cb4717b225eee0d2579485163ac0cfcb7a952f797c3b4",
    "cifar100_softmax_inputs_train.npy": "095c70a7d3e244843148e0ccc7f8465ed3c4b3428240788b86609fe64dff7e38",
    "cifar100_softmax_outputs_test.npy": "28a0e52bafdd32848976eba39d7f1c6f20d38626cd557609f765e28247e665c6",
    "cifar100_softmax_outputs_train.npy": "17035f78ca6aa2b3e46d3b36cc38ac5df45f3f6cdd9a5710d727a6eaf28bd45a",
    "cifar10_labels_test.npy": "2e9a01f82d731637ad62122627ee712bf7f0ec126ae96987c091ab4d1353369b",
    "cifar10_labels_train.npy": "84482566dc577c91dd6a9c267b8804f52388123866afa56dd05c27a0e9bd8b9c",
    "cifar10_softmax_W.npy": "f035fb60c76e9cee0f578fce0eca5acad67c6dc6b8196dfb233007e892d574d9",
    "cifar10_softmax_b.npy": "894349465ce050b33908a34408c702999229b056dacec91a0654694cc50d0fd5",
    "cifar10_softmax_inputs_test.npy": "792896326cd23c3c84430e4bd0181a1446ccbeadb09d590c4f63b83e7ebd104d",
    "cifar10_softmax_inputs_train.npy": "9aa5d1f3974792f16866c95426567ab6d8530f16d86b6250414619ff38d3481d",
    "cifar10_softmax_outputs_test.npy": "1016f780a9cbc79fce4e80642018af8896d10fa233ae3b85ab1e14d1a192ea5b",
    "cifar10_softmax_outputs_train.npy": "2b38535bd58d01b74f4396215c3bdf0f1d7b0df57c9e537321eefeda75d4eb6c"
}
for filename, expected in checks.items():
    path = data / filename
    if not path.exists():
        group = filename.split(chr(95))[0]
        url = f'https://raw.githubusercontent.com/dblalock/bolt/e7726a4c165cc45ac117e9eabd8761013a26640e/experiments/assets/{group}-softmax/{filename}'
        urllib.request.urlretrieve(url, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(filename)
def execute(cmd,**kwargs):
    subprocess.run(cmd,check=True,timeout=900,**kwargs)
def run():
    with open(data/"results.csv","x") as f,open(data/"runs.log","x") as log:
        writer=csv.writer(f);writer.writerow("library split M K N source config count max_abs row col actual ref violations status seconds".split())
        for n in (10,100):
            for split,m in [("test",10000),("train",50000)]:
                a=np.load(data/f"cifar{n}_softmax_inputs_{split}.npy");b=np.load(data/f"cifar{n}_softmax_W.npy")
                assert a.shape==(m,512) and b.shape==(512,n) and a.dtype==b.dtype==np.float32
                assert np.isfinite(a).all() and np.isfinite(b).all()
                ref=a@b
                assert np.isfinite(ref).all()
                with tempfile.TemporaryDirectory() as tmp:
                    tmp=Path(tmp);inp=tmp/"input";exe=tmp/"a";asm=tmp/"a.s"
                    with open(inp,"w") as stream:
                        for mat in (a,b):
                            print(mat.size,file=stream);np.savetxt(stream,mat,fmt="%.9g")
                    for mode in ("S","T"):
                        src=tmp/("a.sy" if mode=="S" else "a.tensor")
                        scalar=f"float a[{m*512}], b[{512*n}], c[{m*n}]; int main() {{ getfarray(a); getfarray(b); int i=0; while(i<{m}) {{ int j=0; while(j<{n}) {{ float v=0.0; int k=0; while(k<512) {{ v=v+a[i*512+k]*b[k*{n}+j]; k=k+1; }} c[i*{n}+j]=v; j=j+1; }} i=i+1; }} putfarray({m*n},c); return 0; }}"
                        tensor=f"tensor A[{m}][512]; tensor B[512][{n}]; tensor C[{m}][{n}] = A @ B;"
                        src.write_text(scalar if mode=="S" else tensor)
                        for opt in ("default","-O1"):
                            start=time.monotonic();res=[None]*7;status="ERROR"
                            try:
                                execute([compiler, *(["-tensor"] if mode=="T" else []),src,"-S","-o",asm,*([opt] if opt!="default" else [])],stdout=log,stderr=log)
                                execute(["aarch64-linux-gnu-gcc","-static",asm,root/"testcase/sylib.c","-o",exe],stdout=log,stderr=log)
                                with open(inp) as stdin,open(tmp/"result","w") as stdout:
                                    execute(["qemu-aarch64",exe],stdin=stdin,stdout=stdout,stderr=log)
                                count,vals=(tmp/"result").read_text().split(":",1)
                                actual=np.fromiter(map(float.fromhex,vals.split()),dtype=np.float64).reshape(ref.shape)
                                if int(count)!=ref.size or not np.isfinite(actual).all():raise ValueError("invalid output")
                                err=np.abs(actual-ref);i,j=np.unravel_index(err.argmax(),ref.shape)
                                bad=np.count_nonzero(err>1e-4+1e-4*np.abs(ref.astype(np.float64)))
                                res=[ref.size,err[i,j],i,j,actual[i,j],ref[i,j],bad];status="FAIL" if bad else "PASS"
                            except Exception as exc:
                                if isinstance(exc,subprocess.TimeoutExpired):status="TIMEOUT"
                                traceback.print_exc(file=log)
                            writer.writerow([f"CIFAR-{n}",split,m,512,n,mode,opt,*res,status,time.monotonic()-start]);f.flush();log.flush()
    with open(data/'results.csv') as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=16 or any(r['status']!='PASS' for r in rows):
        raise SystemExit(1)
if __name__=="__main__":run()
