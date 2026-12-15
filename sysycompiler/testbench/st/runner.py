"""Run from sysycompiler via make. Case JSON files are atomic checkpoints."""
import argparse
import csv
import hashlib
import json
import os
import shlex
import statistics
import struct
import subprocess as sp
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo

import numpy as np
import inputs

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from operations import record

ST = Path("testbench/st")
CC = "aarch64-linux-gnu-gcc"
COMPILER = Path("target/release/compiler")
CLOCK = ZoneInfo("Asia/Shanghai")
MODES = ("default", "O1")


def now():
    return datetime.now(CLOCK).isoformat(timespec="seconds")


def log(out, event, **fields):
    if event in ('start', 'complete', 'test.test_asm', 'retry') or fields.get('passed') is False:
        record('S/T ' + event, json.dumps(fields, ensure_ascii=False))
    # Per-command machine evidence remains alongside the case checkpoints.
    with (out / "events.jsonl").open("a") as f:
        print(json.dumps(dict(time=now(), event=event, **fields), ensure_ascii=False), file=f)


def command(out, purpose, cmd, stdin=None, timeout=120):
    start = time.monotonic_ns()
    result = "exception"
    try:
        p = sp.run(cmd, stdin=stdin, capture_output=True, timeout=timeout)
        wall = time.monotonic_ns() - start
        result = p.returncode
        p.check_returncode()
        return p, wall
    finally:
        log(out, purpose, command=shlex.join(map(str, cmd)), result=result,
            elapsed_ns=time.monotonic_ns()-start, timeout_s=timeout)


class Progress:
    def __init__(self, args, cases):
        self.args = args
        self.total = len(cases)
        self.passed = self.failed = self.cached = 0
        self.start = time.monotonic()
        self.case = cases[0]
        self.variant = args.variants
        self.mode = args.mode
        self.path = Path("target/st/progress.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def show(self, phase, status="running"):
        elapsed = time.monotonic()-self.start
        done = self.passed+self.failed
        fresh = done-self.cached
        eta = "估算中" if fresh == 0 else f"{elapsed*(self.total-done)/fresh:.1f}s"
        if done == self.total:
            eta = "0s"
        c = self.case
        size = "×".join(str(c[k]) for k in "mkn")
        ratio = done/self.total
        bar = ("#"*int(20*ratio)).ljust(20, "-")
        text = (f"{now()} {status} {self.args.suite} {self.variant}/{self.mode} [{bar}] "
                f"{done}/{self.total} {ratio:.1%} {c['case_id']} {size} {phase} "
                f"通过{self.passed} 失败{self.failed} 复用{self.cached} 耗时{elapsed:.1f}s ETA {eta}")
        data = dict(updated=now(), status=status, text=text, done=done, total=self.total,
                    passed=self.passed, failed=self.failed, cached=self.cached, stage=phase)
        for path in (self.args.out / "progress.json", self.path):
            tmp = path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(json.dumps(data,ensure_ascii=False))
            tmp.replace(path)
        tty = sys.stderr.isatty()
        print(("\r\033[K" if tty else "") + text, file=sys.stderr, flush=True,
              end="" if tty and status == "running" else "\n")


def build(out, c, variant, mode, progress):
    progress.variant, progress.mode = variant, mode
    m, k, n = (c[key] for key in "mkn")
    folder = out / "bin" / f"{m}-{k}-{n}"
    folder.mkdir(parents=True, exist_ok=True)
    exe = folder / f"{variant}-{mode}"
    if exe.exists():
        progress.show("复用编译结果")
        return exe
    src = exe.with_suffix(".sy")
    asm = exe.with_suffix(".s")
    template = ST / ("scalar.sy" if variant == "S" else "tensor.sy")
    flags = ["-tensor"] if variant == "T" else []
    if mode == "O1":
        flags.append("-O1")
    # Equivalent shapes can be requested by several correctness workers.
    import fcntl
    with (folder / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not exe.exists():
            src.write_text(Template(template.read_text()).substitute(M=m, K=k, N=n, MK=m*k, KN=k*n, MN=m*n))
            progress.show("编译")
            command(out, "compile", [COMPILER, *flags, "-S", "-o", asm, src])
            tmp = exe.with_suffix(".tmp")
            progress.show("链接")
            command(out, "link", [CC, "-static", "-O2", f"-DM={m}", f"-DK={k}", f"-DN={n}",
                                  ST / "io.c", asm, "-o", tmp])
            tmp.replace(exe)
    return exe


def run_case(c, args, progress):
    progress.case = c
    progress.variant, progress.mode = args.variants, args.mode
    out = args.out
    label = c["case_id"]
    start = time.monotonic_ns()
    path = out / (label + ".json")
    if path.exists() and not args.force:
        old = json.loads(path.read_text())
        if old["passed"]:
            progress.cached += 1
            return old
    rows = []
    info = dict(case_id=label, passed=False, rows=rows)
    log(out, "retry" if path.exists() else "begin", **c)
    try:
        progress.show("输入")
        x, b = inputs.load_case(c)
        digest = inputs.input_sha256(x, b)
        if digest != args.expected[label]:
            raise ValueError("unexpected input digest")
        ref = x @ b
        with tempfile.TemporaryFile(dir=out) as stream:
            stream.write(struct.pack("<3i", *x.shape, b.shape[1]))
            stream.write(x)
            stream.write(b)
            del x, b
            if args.action == "data":
                progress.show("校验")
                if digest != args.expected[label] or not np.isfinite(ref).all():
                    raise ValueError("invalid operands or reference")
                info.update(input_sha256=digest)
            for mode in args.modes:
                programs = {v: build(out, c, v, mode, progress) for v in args.variants}
                for repeat in range(1-args.warmup, args.repeat+1):
                    actual = {}
                    order = args.variants if repeat % 2 else args.variants[::-1]
                    for v in order:
                        progress.variant = v
                        stream.seek(0)
                        progress.show("QEMU")
                        p, wall = command(out, label, ["qemu-aarch64", programs[v]], stream, args.timeout)
                        ns = int(p.stderr)
                        if not 0 < ns <= wall:
                            raise ValueError("invalid timer")
                        a = np.frombuffer(p.stdout, dtype="<f4")
                        actual[v] = a
                        progress.show("校验")
                        result = inputs.check(a, ref)
                        row = dict(**c, input_sha256=digest, variant=v, mode=mode, repeat=repeat,
                                   kernel_ns=ns, wall_ns=wall, **result,
                                   output_sha256=hashlib.sha256(a).hexdigest(),
                                   pair_passed=None, pair_max_abs=None, pair_max_rel=None,
                                   pair_row=None, pair_col=None, pair_fail_row=None, pair_fail_col=None)
                        rows.append(row)
                    if len(actual) == 2:
                        pair = inputs.check(actual["T"], actual["S"].reshape(ref.shape))
                        for row in rows[-2:]:
                            row.update({"pair_"+key: value for key, value in pair.items()})
        info["passed"] = (args.action == "data" or bool(rows)) and all(
            r["passed"] and r["pair_passed"] is not False for r in rows)
    except Exception as e:
        info["error"] = type(e).__name__
        if isinstance(e, sp.CalledProcessError):
            info.update(stage=str(e.cmd[0]), returncode=e.returncode)
        print(label, str(e)[:200], file=sys.stderr)
    info.update(finished=now(), elapsed_ns=time.monotonic_ns()-start)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(info))
    tmp.replace(path)
    log(out, "finish", **{k:v for k,v in info.items() if k != "rows"})
    return info


def report(out, results):
    rows = [r for info in results for r in info["rows"]]
    failed = [info["case_id"] for info in results if not info["passed"]]
    (out / "failed.txt").write_text("".join(x+"\n" for x in failed))
    with (out / "results.csv").open("w") as f:
        if rows:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    with (out / "summary.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("case_id op mode S_median_ns T_median_ns T_over_S".split())
        for info in results:
            if not info["passed"]:
                continue
            for mode in MODES:
                group = [r for r in info["rows"] if r["mode"] == mode and r["repeat"] > 0]
                if {r["variant"] for r in group} == {"S", "T"}:
                    s,t = [statistics.median(r["kernel_ns"] for r in group if r["variant"] == v) for v in "ST"]
                    writer.writerow([info["case_id"], group[0]["op"], mode, s,t,t/s])
    print(out, "cases", len(results), "samples including warmups", len(rows), "failures", len(failed))
    return bool(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["data", "S", "T", "compare", "benchmark", "report", "progress"])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--suite", choices=["quick", "full"], default="quick")
    parser.add_argument("--mode", choices=[*MODES, "both"], default="O1")
    parser.add_argument("--cases", help="comma separated case IDs")
    parser.add_argument("--list", type=Path, default=ST / "quick.txt")
    parser.add_argument("--repeat", type=int, choices=[1,2], default=1)
    parser.add_argument("--timeout", type=float, default=1800)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    base = Path("target/st")
    if args.action == "progress":
        print(json.loads(((args.out or base) / "progress.json").read_text())["text"])
        return False
    root = base / args.suite / args.mode
    if args.action == "report":
        out = args.out or root / "compare"
        meta = json.loads((out / "config.json").read_text())
        return report(out, [json.loads((out / (label+".json")).read_text()) for label in meta["cases"]])
    args.variants = args.action if args.action in ("S","T") else "ST"
    args.out = out = args.out or root / args.action
    args.warmup = 0
    args.modes = MODES if args.mode == "both" else [args.mode]
    if args.action == "data":
        args.modes = []
        args.variants = "data"
    catalog = {c["case_id"]:c for c in inputs.cases()}
    ids = list(catalog) if args.suite == "full" else args.list.read_text().split()
    if args.cases:
        ids = args.cases.split(",")
    if not ids or len(ids) != len(set(ids)) or not set(ids) <= set(catalog):
        parser.error("empty, duplicate or unknown case ID")
    cases = [catalog[i] for i in ids]
    if args.dry_run:
        print(args.suite,args.action,args.mode,len(ids),"cases",args.repeat,"repeat",
              sum(c["m"]*c["k"]*c["n"] for c in cases), "MAC per variant/mode/repeat")
        return False
    out.mkdir(parents=True, exist_ok=True)
    with (ST / "inputs.csv").open() as f:
        args.expected = {r["case_id"]:r["input_sha256"] for r in csv.DictReader(f)}
    fingerprint = hashlib.sha256()
    sources = [ST / name for name in ("runner.py", "inputs.py", "scalar.sy", "tensor.sy", "io.c", "cifar.sha256", "inputs.csv")]
    if args.modes:
        sources.append(COMPILER)
    for path in sources:
        fingerprint.update(path.read_bytes())
    config = dict(action=args.action, mode=args.mode, repeat=args.repeat, suite=args.suite,
                  sha256=fingerprint.hexdigest(), cases=ids)
    meta = out / "config.json"
    if meta.exists() and config != json.loads(meta.read_text()):
        parser.error("incompatible checkpoint: choose another --out")
    meta.write_text(json.dumps(config))
    progress = Progress(args, cases)
    start = time.monotonic_ns()
    log(out, "start", command=shlex.join(sys.argv), **config)
    results = []
    try:
        for c in cases:
            info = run_case(c, args, progress)
            results.append(info)
            if info["passed"]:
                progress.passed += 1
            else:
                progress.failed += 1
            progress.show("用例完成")
        failed = report(out, results)
    except BaseException:
        progress.show("中断", "failed")
        raise
    progress.show("结束", "failed" if failed else "completed")
    log(out, "complete", elapsed_ns=time.monotonic_ns()-start, failed=failed)
    return failed


if __name__ == "__main__":
    sys.exit(main())
