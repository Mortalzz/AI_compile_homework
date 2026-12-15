"""Scalar AArch64 correctness suite. See scalar_suite.md."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import traceback

import numpy as np

from scalar_baseline import CASES, ROOT, SEED


def cases(full):
    for shape in CASES:
        yield "fc", shape, "random", SEED
    if not full:
        return
    for size in (32, 128, 256):
        yield "mm", (size, size, size), "random", SEED
    for batch in (1, 16, 64):
        for op in ("fc", "mlp"):
            yield op, (batch, 128, 64), "random", 700 + batch
    for shape in [(1, 9, 13), (11, 7, 1), (7, 1, 9), (2, 127, 3), (101, 3, 5),
                  (3, 7, 101), (3, 3, 3), (4, 4, 4), (5, 5, 5), (7, 8, 9),
                  (8, 9, 7), (9, 7, 8), (15, 16, 17), (16, 17, 15), (17, 15, 16)]:
        yield "fc", shape, "random", 42
    for pattern in ("zero", "identity", "columns", "negative", "near", "partial", "cancel"):
        yield "fc", (4, 4, 4), pattern, SEED
    for seed in (13, 99, 4001):
        yield "fc", (33, 37, 35), "random", seed


def sample(op, shape, pattern, seed):
    m, k, n = shape
    rng = np.random.default_rng(seed)
    shapes = [(m, k), (k, n)]
    if op != "mm":
        shapes.append((n,))
    if op == "mlp":
        shapes.extend([(n, 10), (10,)])
    arrays = [rng.uniform(-1, 1, s).astype(np.float32) for s in shapes]
    a, b = arrays[:2]
    ref = a @ b
    if op != "mm":
        bias = arrays[2]
        if pattern != "random":
            a.fill(0)
            b.fill(0)
            bias.fill(0)
            if pattern == "identity":
                np.fill_diagonal(a, 1)
                b[:] = np.arange(16).reshape(4, 4) / 8
            elif pattern == "columns":
                bias[:] = [1, 2, 3, 4]
            elif pattern == "negative":
                for arr in arrays:
                    arr.fill(-0.125)
            elif pattern == "near":
                bias[:] = [-0.001, -1e-6, 1e-6, 0.001]
            elif pattern in ("partial", "cancel"):
                a[:, :2] = 1
                b[0] = -2
                b[1] = 3 if pattern == "partial" else 2
            elif pattern != "zero":
                raise ValueError(pattern)
            ref = a @ b
        ref = np.maximum(ref + bias, np.float32(0))
        if op == "mlp":
            ref = ref @ arrays[3] + arrays[4]
    data = "".join(f"{x.size} " + " ".join(float(v).hex() for v in x.flat) + "\n"
                   for x in arrays)
    return data, ref


def program(op, shape):
    m, k, n = shape
    names = {"a": m*k, "b": k*n, "bias": n, "w": n*10, "c": 10}
    inputs = list(names)[:{"mm": 2, "fc": 3, "mlp": 5}[op]]
    layers = [("a", "b", "out", k, n, "" if op == "mm" else "bias", True)]
    if op == "mlp":
        layers.append(("out", "w", "y", n, 10, "c", False))
    code = [f"float {v}[{names[v]}];" for v in inputs]
    code.extend(f"float {dst}[{m*cols}];" for _, _, dst, _, cols, _, _ in layers)
    code.append("int main() {")
    code.extend(f"getfarray({v});" for v in inputs)
    for left, right, dst, inner, cols, bias, relu in layers:
        code.extend(["{ int i = 0;", f"while (i < {m}) {{", "int j = 0;",
                     f"while (j < {cols}) {{", "float sum = 0.0; int k = 0;",
                     f"while (k < {inner}) {{",
                     f"sum = sum + {left}[i*{inner}+k] * {right}[k*{cols}+j];",
                     "k = k + 1; }"])
        if bias:
            code.append(f"sum = sum + {bias}[j];")
            if relu:
                code.append("if (sum < 0.0) sum = 0.0;")
        code.extend([f"{dst}[i*{cols}+j] = sum;", "j = j + 1; }", "i = i + 1; } }"])
    code.append(f"putfarray({m*cols}, {dst}); return 0; }}")
    return "\n".join(code) + "\n"


def execute(text, data, opt, work, tensor_mode=False):
    src, asm, exe = [work / f for f in ("s.sy", "s.s", "s")]
    src.write_text(text)
    flags = [] if opt == "default" else [opt]
    for cmd in ([ROOT / "target/release/compiler", *(["-tensor"] if tensor_mode else []), src, "-S", "-o", asm, *flags],
                ["aarch64-linux-gnu-gcc", "-O0", "-static", asm, ROOT / "testcase/sylib.c", "-o", exe],
                ["qemu-aarch64", exe]):
        result = subprocess.run(cmd, input=data if cmd[0] == "qemu-aarch64" else "",
                                text=True, capture_output=True, timeout=45)
        if result.returncode:
            raise RuntimeError(f"{cmd}: {result.returncode} {result.stderr} {result.stdout[:500]}")
    return result.stdout


def compare(stdout, ref):
    count, values = stdout.split(":", 1)
    tokens = values.split()
    if int(count) != ref.size or len(tokens) != ref.size:
        raise ValueError(f"declared {count}, got {len(tokens)}, expected {ref.size}")
    actual = np.array([float.fromhex(x) for x in tokens]).reshape(ref.shape)
    if not np.isfinite(actual).all() or not np.isfinite(ref).all():
        raise ValueError("non-finite value")
    delta = np.abs(actual - ref)
    pos = np.unravel_index(delta.argmax(), ref.shape)
    limit = 1e-4 + 1e-4 * np.abs(ref.astype(np.float64))
    return delta[pos], *pos, actual[pos], ref[pos], np.all(delta <= limit)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True)
    seen = set()
    failed = 0
    with (out / "results.csv").open("w", newline="") as report, (out / "failures.log").open("w") as log:
        writer = csv.writer(report)
        writer.writerow("case sha256 opt max_abs row col actual ref passed".split())
        for case in cases(args.full):
            op, shape, pattern, seed = case
            name = f"{op}_{shape[0]}x{shape[1]}x{shape[2]}_{pattern}_{seed}"
            data, ref = sample(*case)
            digest = hashlib.sha256(data.encode()).hexdigest()
            if digest in seen:
                raise ValueError(f"duplicate input {name}")
            seen.add(digest)
            text = program(op, shape)
            (out / (name + ".in")).write_text(data)
            (out / (name + ".sy")).write_text(text)
            np.save(out / name, ref)
            for opt in ("default", "-O1"):
                result = (None, None, None, None, None, False)
                try:
                    with TemporaryDirectory() as tmp:
                        stdout = execute(text, data, opt, Path(tmp))
                    result = compare(stdout, ref)
                    if not result[-1]:
                        raise ValueError(f"tolerance exceeded: {result}")
                except Exception:
                    failed += 1
                    print(name, opt, traceback.format_exc(), file=log)
                writer.writerow([name, digest, opt, *result])
                report.flush()
    print(f"{len(seen)} distinct inputs; {2*len(seen)} runs; {failed} failures")
    return int(failed != 0)


if __name__ == "__main__":
    raise SystemExit(main())
