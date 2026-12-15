from pathlib import Path
import sys,subprocess,csv,hashlib,traceback
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
import numpy as np
from scalar_suite import cases, sample, program, compare, execute, ROOT

def shapes():
    groups = {
        "square": [(i,i,i) for i in (2,3,4,5,7,8,9,15,16,17,31,32,33,48,63,64,65,96,128,256)],
        "tall": [(61+3*i, 17+i, 2+i%9) for i in range(20)],
        "wide": [(2+i%9, 17+i, 61+3*i) for i in range(20)],
        "long_k": [(3+i%5, 129+19*i, 7+i%7) for i in range(20)],
        "unit": [(1,7+i,13+i) for i in range(7)] + [(7+i,1,13+i) for i in range(7)] + [(7+i,13+i,1) for i in range(6)],
        "tail": [(s-1,s,s+1) for s in (4,8,16,32)] + [(s,s+1,s-1) for s in (4,8,16,32)] + [(s+1,s-1,s) for s in (4,8,16,32)] + [(s+1,s+3,s+5) for s in (4,8,16,32)] + [(s+3,s+5,s+1) for s in (4,8,16,32)],
    }
    assert all(len(v)==20 for v in groups.values())
    assert len({s for v in groups.values() for s in v}) == 120
    for group, items in groups.items():
        for shape in items:
            yield group, ("mm", shape, "random", 2026)
    for case in cases(True):
        if case[0] != "mm":
            yield case[0], case

def tensor(op, shape):
    m,k,n = shape
    src = f"tensor X[{m}][{k}]; tensor W[{k}][{n}]; "
    if op == "mm":
        return src + f"tensor Y[{m}][{n}] = X @ W;"
    src += f"tensor b[{n}]; "
    if op == "mlp":
        src += f"tensor V[{n}][10]; tensor c[10]; "
    src += f"tensor H[{m}][{n}] = relu(X @ W + b);"
    if op == "mlp":
        src += f"tensor Y[{m}][10] = H @ V + c;"
    return src

def check(item):
    group,case = item
    op,shape,pattern,seed = case
    data,ref = sample(*case)
    digest = hashlib.sha256(data.encode()).hexdigest()
    rows = []
    for opt in ("default", "-O1"):
        outputs = {}
        for mode,text in [("S",program(op,shape)), ("T",tensor(op,shape))]:
            try:
                with TemporaryDirectory() as tmp:
                    outputs[mode] = execute(text,data,opt,Path(tmp),tensor_mode=mode=="T")
            except Exception:
                outputs[mode] = None
                rows.append(([group,*shape,pattern,seed,digest,opt,mode,None,None,None,None,None,False],traceback.format_exc()))
        for mode in ("S","T","T-S"):
            if outputs[mode[0]] is None:
                continue
            try:
                expected = ref
                if mode == "T-S":
                    expected = np.array([float.fromhex(v) for v in outputs["S"].split(":")[1].split()]).reshape(ref.shape)
                result = compare(outputs[mode[0]],expected)
                error = "" if result[-1] else "tolerance exceeded"
            except Exception:
                result = (None,None,None,None,None,False)
                error = traceback.format_exc()
            rows.append(([group,*shape,pattern,seed,digest,opt,mode,*result],error))
    return rows

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    failures = 0
    with (out/"numeric.csv").open("x") as f, (out/"numeric.log").open("x") as log, ThreadPoolExecutor(4) as pool:
        writer = csv.writer(f)
        writer.writerow("group M K N pattern seed sha256 opt mode max_abs row col actual ref passed".split())
        for rows in pool.map(check,shapes()):
            for row,error in rows:
                writer.writerow(row)
                if error:
                    failures += 1
                    print(row,error,file=log)
    print("failed comparisons:", failures)
    sys.exit(int(failures != 0))
