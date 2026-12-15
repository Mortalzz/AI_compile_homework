"""Run python3 testbench/scalar_baseline.py after cargo build --release."""

from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CASES = [(1, 1, 1), (3, 5, 7), (33, 37, 35)]  # M, K, N
SEED = 2026


def inputs(m, k, n):
    rng = np.random.default_rng(SEED)
    a, b, bias = [rng.uniform(-1, 1, shape).astype(np.float32)
                  for shape in [(m, k), (k, n), (n,)]]
    reference = np.maximum(a @ b + bias, np.float32(0))
    data = "".join(f"{x.size} " + " ".join(float(v).hex() for v in x.flat) + "\n"
                   for x in (a, b, bias))
    return data, reference


def check(shape, flags, work):
    compiler = ROOT / "target/release/compiler"
    source, asm, exe = [work / name for name in ("s.sy", "s.s", "s")]
    text = Path(__file__).with_suffix(".sy").read_text()
    for name, size in zip("MKN", shape):
        text = re.sub(rf"const int {name} = [0-9]+;", f"const int {name} = {size};", text)
    source.write_text(text)
    data, ref = inputs(*shape)
    subprocess.run([compiler, source, "-S", "-o", asm, *flags], check=True, timeout=30)
    subprocess.run(["aarch64-linux-gnu-gcc", "-O0", "-static", asm,
                    ROOT / "testcase/sylib.c", "-o", exe], check=True, timeout=30)
    result = subprocess.run(["qemu-aarch64", exe], input=data, text=True,
                            stdout=subprocess.PIPE, check=True, timeout=30)
    count, values = result.stdout.split(":", 1)
    if int(count) != ref.size:
        raise ValueError(f"unexpected output count {count} for {shape}")
    actual = np.array([float.fromhex(v) for v in values.split()], dtype=np.float32)
    actual = actual.reshape(ref.shape)
    np.testing.assert_allclose(actual, ref, rtol=1e-5, atol=1e-5, equal_nan=False)
    print(shape, flags or "default", "max_abs_error", np.max(np.abs(actual - ref)))


if __name__ == "__main__":
    for case in CASES:
        for options in ([], ["-O1"]):
            with TemporaryDirectory() as tmp:
                check(case, options, Path(tmp))
