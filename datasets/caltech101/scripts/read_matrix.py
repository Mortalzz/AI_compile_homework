"""Read one self-contained Caltech RGB matrix without images or manifests."""
import argparse
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("matrix")
args = parser.parse_args()
a = np.load(args.matrix, allow_pickle=False)
if a.ndim != 2 or a.dtype.str != "<f4" or a.shape[1] % 3 or not a.size:
    parser.error("expected a nonempty H x 3W float32 matrix")
print(f"shape={a.shape} dtype={a.dtype} RGB(0,0)={a[0, :3].tolist()}")
