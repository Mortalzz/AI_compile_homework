"""Stream verified real FP32 operands and independently check outputs."""
import argparse
import csv
import hashlib
import os
import resource
import struct
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "datasets/caltech101"
DEFAULT_CIFAR = Path(os.getenv("CIFAR_DIR", "/mnt/d/software_data/project/science_project/AI_compile_homework/4.测试基线/t9-source"))
MANIFEST = "9b5f900b0d0b9e46d48af6632ad0da93ca39b2a206d0cfca4e696731cb756bcd"


def verify(path, expected):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"SHA256 mismatch: {path}")


def manifest():
    path = DATA / "manifests/matrices.csv"
    verify(path, MANIFEST)
    with path.open() as f:
        return list(csv.DictReader(f))


ROWS = manifest()
HASHES = {f: h for h, f in (line.split() for line in
          (HERE / "cifar.sha256").read_text().splitlines())}


def cases():
    for i, row in enumerate(ROWS, 1):
        h, w = int(row["height"]), int(row["width"])
        for op, m, k, n in (("gram", h, 3*w, h),
                            ("sobel", (h-2)*(w-2), 27, 2),
                            ("gauss5x5", (h-4)*(w-4), 75, 1)):
            yield dict(case_id=f"{op}-{i:04d}", op=op, m=m, k=k, n=n)
    for n in (10, 100):
        for split, m in (("test", 10000), ("train", 50000)):
            yield dict(case_id=f"cifar{n}-{split}", op="cifar", m=m, k=512, n=n)


def asset(directory, name):
    path = Path(directory or DEFAULT_CIFAR) / name
    verify(path, HASHES[name])
    return np.load(path, allow_pickle=False)


def filters(size):
    if size == 3:
        v = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], np.float32) / 2
        pair = np.column_stack((v.ravel(), v.T.ravel()))
    else:
        v = np.array([1, 4, 6, 4, 1], np.float32)
        pair = np.outer(v, v).reshape(-1, 1) / 256
    return np.tile(pair, (3, 1))


def load_case(case, cifar_dir=None):
    op = case["op"]
    label, suffix = case["case_id"].split("-")
    m, k, n = (case[key] for key in ("m", "k", "n"))
    if op == "cifar":
        x = asset(cifar_dir, f"{label}_softmax_inputs_{suffix}.npy")
        b = asset(cifar_dir, f"{label}_softmax_W.npy")
    else:
        row = ROWS[int(suffix)-1]
        path = DATA / row["matrix"]
        verify(path, row["output_sha256"])
        a = np.load(path, allow_pickle=False)
        if op == "gram":
            x, b = a, a.T
        elif op in ("sobel", "gauss5x5"):
            size = 3 if op == "sobel" else 5
            rgb = a.reshape(a.shape[0], -1, 3)
            # NumPy appends the two window axes after the channel axis.
            windows = np.lib.stride_tricks.sliding_window_view(
                rgb, (size, size), axis=(0, 1))
            x = np.ascontiguousarray(windows).reshape(-1, k)
            b = filters(size)
        else:
            raise ValueError(op)
    if x.shape != (m, k) or b.shape != (k, n) or x.dtype != "<f4" or b.dtype != "<f4":
        raise ValueError(case)
    return np.ascontiguousarray(x), np.ascontiguousarray(b)


def input_sha256(x, b):
    digest = hashlib.sha256(struct.pack("<3i", *x.shape, b.shape[1]))
    digest.update(x)
    digest.update(b)
    return digest.hexdigest()


def check(actual, ref):
    a, r = np.asarray(actual), np.asarray(ref)
    bad = dict(passed=False, max_abs=None, max_rel=None, row=-1, col=-1, fail_row=-1, fail_col=-1)
    if not r.size or a.size != r.size or (a.ndim != 1 and a.shape != r.shape):
        return bad
    invalid = ~(np.isfinite(a.reshape(r.shape)) & np.isfinite(r))
    if invalid.any():
        bad["fail_row"], bad["fail_col"] = divmod(int(invalid.argmax()), r.shape[-1])
        return bad
    delta = np.abs(a.reshape(r.shape).astype(np.float64) - r)
    scale = np.abs(r.astype(np.float64))
    row, col = divmod(int(delta.argmax()), r.shape[-1])
    failed = delta > 1e-4 + 1e-4*scale
    passed = not failed.any()
    fr, fc = (-1, -1) if passed else divmod(int(failed.argmax()), r.shape[-1])
    return dict(passed=passed, fail_row=fr, fail_col=fc,
                max_abs=float(delta.max()), row=row, col=col,
                max_rel=float((delta / np.maximum(scale, 1e-12)).max()))


def audit(directory, output):
    counts = Counter()
    peak = 0
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow("case_id op m k n k_mod4 n_mod4 input_sha256 ref_sha256 bytes".split())
    for case in cases():
        x, b = load_case(case, directory)
        ref = x @ b
        if not np.isfinite(ref).all():
            raise ValueError(case)
        if case["op"] == "cifar":
            name, split = case["case_id"].split("-")
            asset(directory, f"{name}_labels_{split}.npy")
            bias = asset(directory, f"{name}_softmax_b.npy")
            y = asset(directory, f"{name}_softmax_outputs_{split}.npy")
            result = check(y - bias, ref)
            print(name, split, result)
            if not result["passed"]:
                raise ValueError(case)
        size = x.nbytes + b.nbytes + ref.nbytes
        peak = max(peak, size)
        k, n = case["k"] % 4, case["n"] % 4
        counts[case["op"], k == 0, n == 0] += 1
        writer.writerow([*case.values(), k, n, input_sha256(x, b),
                         hashlib.sha256(ref).hexdigest(), size])
        del x, b, ref
    print("op,K aligned,N aligned:", counts)
    print("peak bytes", peak, "RSS KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cifar-dir", type=Path, default=DEFAULT_CIFAR)
    parser.add_argument("--output", default="inputs.csv")
    args = parser.parse_args()
    with open(args.output, "x", newline="") as stream:
        audit(args.cifar_dir, stream)
