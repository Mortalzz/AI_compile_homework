"""Run original assembly regression without invoking the destructive clear.py."""
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, "testbench")
import test
from runner import log

out = Path("target/st/regression")
out.mkdir(parents=True, exist_ok=True)
failed = False
for flag in (False, True):
    for suite, count in (("functional", 140), ("hidden_functional", 40)):
        import time
        start = time.monotonic_ns()
        with tempfile.TemporaryDirectory(dir=out) as tmp, tempfile.TemporaryFile(mode="w+") as buf:
            with redirect_stdout(buf):
                test.test_asm("testcase/"+suite+"/", tmp+"/", flag)
            buf.seek(0)
            lines = [line.strip() for line in buf if line.startswith(("···Passed:","···Failed:","···Failed File:"))]
        passed = lines == [f"···Passed: {count}/{count}", "···Failed: 0"]
        log(out, "test.test_asm", suite=suite, O1=flag, elapsed_ns=time.monotonic_ns()-start, passed=passed, results=lines)
        print(suite, flag, lines, flush=True)
        failed |= not passed
sys.exit(failed)
