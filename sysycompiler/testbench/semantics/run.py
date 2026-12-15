#!/usr/bin/env python3
"""Run from sysycompiler: python3 testbench/semantics/run.py (requires NumPy)."""
import subprocess as sp
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def cases():
    rng = np.random.default_rng(17)
    def data(*shape):
        return rng.integers(-8, 9, shape).astype(np.float32) / 4

    x, w, b = data(3, 5), data(5, 7), data(7)
    yield "matmul-tail", dict(X=x, W=w), [("Y", "X @ W")], x @ w
    yield "bias", dict(X=x @ w, b=b), [("Y", "X + b")], x @ w + b
    yield "relu", dict(X=x), [("Y", "relu(X)")], np.maximum(x, 0)
    u = np.array([[-2, 3]], dtype=np.float32)
    v = np.ones((2, 1), dtype=np.float32)
    yield "partial", dict(X=u, W=v, b=np.zeros(1, np.float32)), [
        ("P", "X @ W"), ("A", "P + b"), ("Y", "relu(A)")], np.maximum(u @ v, 0)
    z, c = data(7, 3), data(3)
    yield "mlp", dict(X=x, W=w, b=b, Z=z, c=c), [
        ("P", "X @ W"), ("A", "P + b"), ("H", "relu(A)"),
        ("D", "H @ Z"), ("Y", "D + c")], np.maximum(x @ w + b, 0) @ z + c

    x, w, b = data(3, 3), data(3, 3), data(3)
    p = x @ w
    r, q = np.maximum(p, 0), p + b
    y = r @ q
    for branch, mutant in [("skip-relu", p @ q), ("skip-bias", r @ p)]:
        if np.allclose(mutant, y, rtol=1e-4, atol=1e-4):
            raise ValueError(f"shared fixture missed {branch}")
        print(branch, "detected; max delta", np.max(np.abs(mutant - y)))
    yield "shared", dict(X=x, W=w, b=b), [
        ("P", "X @ W"), ("R", "relu(P)"), ("Q", "P + b"), ("Y", "R @ Q")], y


def source(inputs, steps, tensor):
    shapes = {k: a.shape for k, a in inputs.items()}
    decls, body = [], []

    def declare(name, expr=None):
        shape = shapes[name]
        if tensor:
            dims = "".join(f"[{n}]" for n in shape)
            init = f" = {expr}" if expr else ""
            decls.append(f"tensor {name}{dims}{init};")
        else:
            decls.append(f"float {name}[{np.prod(shape)}];")

    for name in inputs:
        declare(name)
        body.append(f"getfarray({name});")
    for name, expr in steps:
        if expr.startswith("relu("):
            shapes[name] = shapes[expr[5:-1]]
            op = f"{name}[i] = {expr[5:-1]}[i]; if ({name}[i] < 0.0) {name}[i] = 0.0;"
        else:
            a, kind, b = expr.split()
            m, k = shapes[a]
            n = shapes[b][-1]
            shapes[name] = (m, n)
            if kind == "+":
                op = f"{name}[i] = {a}[i] + {b}[i % {n}];"
            else:
                op = (f"int j = 0; float s = 0.0; while (j < {k}) {{ "
                      f"s = s + {a}[i / {n} * {k} + j] * {b}[j * {n} + i % {n}]; "
                      f"j = j + 1; }} {name}[i] = s;")
        declare(name, expr)
        body.append(f"{{ int i = 0; while (i < {np.prod(shapes[name])}) {{ {op} i = i + 1; }} }}")
    if not tensor:
        body.append(f"putfarray({np.prod(shapes['Y'])}, Y); return 0;")
        decls.extend(["int main() {", *body, "}"])
    return "\n".join(decls) + "\n"


def check(actual, ref):
    if not np.isfinite(actual).all() or not np.isfinite(ref).all():
        raise ValueError("nonfinite output")
    np.testing.assert_allclose(actual, ref, rtol=1e-4, atol=1e-4)
    return np.max(np.abs(actual - ref))


def run(tmp):
    compiler = ROOT / "target/release/compiler"
    src, asm, exe = tmp / "input.sy", tmp / "out.s", tmp / "guest"
    for expr, reason in [("X @ X", "MatMul"), ("X + b", "BiasAdd")]:
        src.write_text(f"tensor X[3][5]; tensor b[3]; tensor Y[3][5] = {expr};")
        err = sp.run([compiler, "-tensor-ir", tmp / "bad.ir", src],
                     capture_output=True, text=True, timeout=15)
        if err.returncode != 1 or reason not in err.stderr or (tmp / "bad.ir").exists():
            raise ValueError(f"expected rejection: {reason}, {err.returncode}, {err.stderr}")
        print(reason, "invalid shape rejected")

    count = 0
    for label, inputs, steps, ref in cases():
        sizes = ",".join(str(a.size) for a in inputs.values())
        data = b"".join(a.astype("<f4").tobytes() for a in inputs.values())
        for mode in [[], ["-O1"]]:
            results = []
            for variant in ["S", "T"]:
                tensor = variant == "T"
                src.write_text(source(inputs, steps, tensor))
                flags = ["-tensor"] if tensor else []
                sp.run([compiler, *flags, *mode, "-S", "-o", asm, src],
                       check=True, timeout=15, stdout=sp.DEVNULL)
                sp.run(["aarch64-linux-gnu-gcc", "-static", "-O2", f"-DINPUTS={sizes}",
                        f"-DOUTPUT={ref.size}", HERE / "io.c", asm, "-o", exe],
                       check=True, timeout=15)
                raw = sp.check_output(["qemu-aarch64", exe], input=data, timeout=15)
                actual = np.frombuffer(raw, dtype="<f4").reshape(ref.shape)
                print(label, mode or "default", variant, "max abs", check(actual, ref))
                results.append(actual)
                count += 1
            check(results[1], results[0])
    print(f"PASS: {count} guest runs, 2 invalid shapes, 2 branch sensitivity checks")


if __name__ == "__main__":
    sp.run(["cargo", "build", "--release", "--bin", "compiler"], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory() as work:
        run(Path(work))
