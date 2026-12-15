"""Run after cargo build --release; use the same inputs and flags as S."""
from scalar_baseline import ROOT, SEED, CASES, inputs
from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
import numpy as np


def check(text, data, ref, flags, work):
    src, asm, exe = [work / name for name in ("t.tensor", "t.s", "t")]
    src.write_text(text)
    subprocess.run([ROOT / "target/release/compiler", "-tensor", src, "-S", "-o", asm,
                    *flags], check=True, timeout=30)
    subprocess.run(["aarch64-linux-gnu-gcc", "-O0", "-static", asm,
                    ROOT / "testcase/sylib.c", "-o", exe], check=True, timeout=30)
    result = subprocess.run(["qemu-aarch64", exe], input=data, text=True,
                            stdout=subprocess.PIPE, check=True, timeout=30)
    size, values = result.stdout.split(":", 1)
    if int(size) != ref.size:
        raise ValueError(size)
    out = np.array([float.fromhex(v) for v in values.split()], np.float32).reshape(ref.shape)
    np.testing.assert_allclose(out, ref, rtol=1e-4, atol=1e-4, equal_nan=False)
    print(ref.shape, flags or "default", "max_abs_error", np.max(np.abs(out - ref)))


def cases():
    for m, k, n in CASES:
        text = (f"tensor X[{m}][{k}]; tensor W[{k}][{n}]; tensor b[{n}]; "
                f"tensor Y[{m}][{n}] = relu(X @ W + b);")
        yield text, *inputs(m, k, n)
    for batch in (1, 16, 64):
        text = Path(__file__).with_name("mlp.tensor").read_text().replace("[1]", f"[{batch}]")
        rng = np.random.default_rng(SEED)
        x, w, b, v, c = arrays = [rng.uniform(-1, 1, shape).astype(np.float32)
                                for shape in [(batch, 128), (128, 64), (64,), (64, 10), (10,)]]
        ref = np.maximum(x @ w + b, np.float32(0)) @ v + c
        data = "".join(f"{a.size} " + " ".join(float(y).hex() for y in a.flat) + "\n"
                       for a in arrays)
        yield text, data, ref


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        for source, data, ref in cases():
            for flags in ([], ["-O1"]):
                check(source, data, ref, flags, Path(tmp))
