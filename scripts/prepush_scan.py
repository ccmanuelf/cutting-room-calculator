"""Pre-push scan: stop a push that would carry private words or private check files.

The private word list (company, client, people, internal hosts, real values) lives outside the repo, beside the
private check. Point to its folder with PRIVATE_CHECK_DIR or the first argument. The scan:

- fails when the word list is missing or empty;
- reads every tracked file and every commit message from the base (default origin/main, or the root) to HEAD;
- fails when any file or message holds a listed word, printing where (file and line, or commit) but never the word;
- fails when the repo holds a file whose name or content matches a file in the private folder.

Usage: python3 scripts/prepush_scan.py [/path/to/private-checks/cutting-room-calculator] [--base origin/main]
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def load_words(folder: Path) -> list[str]:
    path = folder / "private-words.txt"
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [w.strip().lower() for w in lines if w.strip() and not w.strip().startswith("#")]


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    base = None
    if "--base" in argv:
        base = argv[argv.index("--base") + 1]
        args = [a for a in args if a != base]
    folder = Path(args[0] if args else os.environ.get("PRIVATE_CHECK_DIR", "")).expanduser()
    words = load_words(folder) if str(folder) else []
    if not words:
        print("Pre-push scan: the private word list was not found or is empty. Set PRIVATE_CHECK_DIR. Push stopped.")
        return 1

    root = Path(git("rev-parse", "--show-toplevel").strip())
    findings: list[str] = []
    private_files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()}
    private_hashes = set(private_files.values())

    for rel in git("ls-files", "-z").split("\0"):
        if not rel:
            continue
        path = root / rel
        if not path.is_file():
            continue
        data = path.read_bytes()
        if Path(rel).name in private_files or hashlib.sha256(data).hexdigest() in private_hashes:
            findings.append(f"{rel}: a file from the private check folder")
            continue
        text = data.decode("utf-8", errors="ignore").lower()
        for number, line in enumerate(text.splitlines(), 1):
            if any(w in line for w in words):
                findings.append(f"{rel}:{number}: holds a private word")

    if base is None:
        has_main = subprocess.run(["git", "rev-parse", "--verify", "-q", "origin/main"], capture_output=True).returncode == 0
        base = "origin/main" if has_main else None
    rev_range = f"{base}..HEAD" if base else "HEAD"
    for entry in git("log", "--format=%H%x00%B%x01", rev_range).split("\x01"):
        if not entry.strip():
            continue
        sha, _, body = entry.strip().partition("\0")
        if any(w in body.lower() for w in words):
            findings.append(f"commit {sha[:12]}: its message holds a private word")

    if findings:
        print("Pre-push scan found private material. Push stopped.")
        print("\n".join(findings))
        return 1
    print(f"Pre-push scan clean: {len(words)} private words, tracked files and commit messages checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
