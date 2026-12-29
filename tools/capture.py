"""Private HTTPS capture. Inspect the body before admitting a receipt."""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from uuid import uuid4


def capture(folder, execution, source, url):
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", source):
        raise ValueError("invalid source identifier")
    directory = Path(folder)
    directory.mkdir(parents=True, exist_ok=True)
    token = str(uuid4())
    body = directory / (token + ".body")
    result = subprocess.run([
        "curl", "--disable", "--fail", "--silent", "--show-error", "--location",
        "--proto", "=https", "--proto-redir", "=https", "--max-time", "60",
        "--max-filesize", "50000000", "--output", str(body),
        "--write-out", "%{url_effective}", "--", url
    ], capture_output=True, text=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if result.returncode:
        raise RuntimeError(f"{source} {timestamp} {result.stderr.strip()}")
    data = body.read_bytes()
    if not data:
        raise ValueError("empty response")
    event = dict(capture=token, execution=execution, event="direct-inspection",
                 retrieved_at=timestamp, source=dict(kind="source", id=source, revision=1),
                 locator=url, sha256=sha256(data).hexdigest())
    row = dict(receipt=event, effective=result.stdout, size=len(data))
    (directory / (token + ".json")).write_text(json.dumps(row), encoding="utf-8")
    print(source, token, len(data), result.stdout, flush=True)


if __name__ == "__main__":
    capture(*sys.argv[1:])
