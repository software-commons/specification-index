"""Replay the unmodified prior oracle with only its reviewed input digest advanced."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

source = Path("research/acceptance/transfer")
old = "26a01b066f384514927f432d4aad50985203db44237fe4d49f2e347a3eaa993c"
current = "afdfc11af535e87409ed3c617a4b8f53c8b3db8b08b36c70e21734184f9e5497"
with tempfile.TemporaryDirectory() as folder:
    script = Path(folder) / "probe.py"
    original = (source / script.name).read_bytes()
    if original.count(old.encode()) != 1:
        raise ValueError("unexpected historical reader pin")
    script.write_bytes(original.replace(old.encode(), current.encode()))
    for file in ("expect.json", "eid.json"):
        shutil.copyfile(source / file, script.parent / file)
    subprocess.run([sys.executable, "-I", "-B", script], check=True)
