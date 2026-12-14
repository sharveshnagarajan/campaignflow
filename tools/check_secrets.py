"""Lightweight tracked-file check. Never print matching values."""
import re
import subprocess
from pathlib import Path

pattern = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{36}|github_pat_[A-Za-z0-9_]{70,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{40,}")
bad = []
for raw in subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]).split(b"\0"):
    if not raw:
        continue
    path = Path(raw.decode())
    if path.is_symlink() or not path.is_file():
        continue
    if path.name == ".env" or path.suffix in {".key", ".sqlite3", ".pem"} or pattern.search(path.read_bytes()):
        bad.append(str(path))
if bad:
    raise SystemExit("Review suspected sensitive files: " + ", ".join(bad))
print("No matching key formats or private files")
