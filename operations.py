"""One Beijing-time operations journal per checkout (Linux/WSL)."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import fcntl
import re


def record(topic, text):
    root = Path(__file__).resolve().parent
    text = " ".join(text.split()).replace(str(root), ".").replace(str(Path.home()), "~")
    text = re.sub(r"/mnt/[a-z]/[^ ]+", "$DATA", text)
    with (root / "OPERATIONS.md").open("a+", encoding="utf8") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stamp = datetime.now(timezone(timedelta(hours=8)))
        day = stamp.date().isoformat()
        stream.seek(0)
        if f"## {day}\n" not in stream.read():
            print(f"\n## {day}\n", file=stream)
        print(f"- {stamp:%H:%M:%S} 【{topic}】{text}", file=stream)
        stream.flush()
