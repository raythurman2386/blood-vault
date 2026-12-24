#!/usr/bin/env python3
"""Refresh catches content edits, locks, unreadable notes, and atomic replace."""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BODY = 240
LOCK = (
    "MUNINN-NOTE-LOCK v1\n"
    "kdf=argon2id;m=19456;t=2;p=1;salt=AAAAAAAAAAAAAAAAAAAAAA\n"
    "aead=aes-256-gcm;nonce=AAAAAAAAAAAAAAAA\n"
    "note=TG9ja2Vk\n"
    "rev=1\n"
)


def padded(text: str) -> str:
    if len(text) > BODY:
        raise SystemExit("fixture text is longer than the fixed note size")
    return text + ("x" * (BODY - len(text)))


def wait_for_ctime(path: Path, previous: int) -> None:
    deadline = time.time() + 1.0
    while time.time() < deadline:
        if path.stat().st_ctime_ns != previous:
            return
        time.sleep(0.005)
    raise SystemExit(f"ctime did not change for {path}")


def rewrite_same_stat(path: Path, text: str) -> None:
    before = path.stat()
    time.sleep(0.02)
    path.write_text(padded(text), encoding="utf-8")
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    if os.name != "nt":
        wait_for_ctime(path, before.st_ctime_ns)
    after = path.stat()
    if after.st_size != before.st_size or after.st_mtime_ns != before.st_mtime_ns:
        raise SystemExit("rewrite did not keep size and mtime")


def main() -> None:
    binary = sys.argv[1] if len(sys.argv) > 1 else "./vault-mcp"
    root = Path(tempfile.mkdtemp(prefix="vault-refresh-"))
    note = root / "Home.md"
    note.write_text(padded("# Home\nquiet\n"), encoding="utf-8")
    proc = subprocess.Popen(
        [binary, "--vault", str(root)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )

    def rpc(obj):
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()
        if "id" not in obj:
            return None
        return json.loads(proc.stdout.readline())

    rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "refresh", "version": "0"}}})
    rpc({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def revision():
        reply = rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "vault_stats", "arguments": {}}})
        return reply["result"]["structuredContent"]["revision"]

    start = revision()
    os.chmod(note, 0o600)
    after_chmod = revision()
    if after_chmod != start:
        raise SystemExit(f"chmod refreshed the index: {start} -> {after_chmod}")

    rewrite_same_stat(note, "# Home\nother\n")
    after_edit = revision()
    if after_edit <= after_chmod:
        raise SystemExit("same-size edit with restored mtime did not refresh")

    rewrite_same_stat(note, LOCK)
    after_lock = revision()
    if after_lock <= after_edit:
        raise SystemExit("same-size lock with restored mtime did not refresh")

    rewrite_same_stat(note, "# Home\nopen again\n")
    after_unlock = revision()
    if after_unlock <= after_lock:
        raise SystemExit("same-size unlock with restored mtime did not refresh")

    os.chmod(note, 0)
    after_unreadable = revision()
    stats = rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "vault_stats", "arguments": {}}})
    if stats.get("error") or stats.get("result", {}).get("isError"):
        raise SystemExit(f"chmod 000 crashed the server: {stats}")
    if after_unreadable <= after_unlock:
        raise SystemExit("chmod 000 did not refresh")
    os.chmod(note, 0o600)

    current = note.stat()
    replacement = root / "Home.md.tmp"
    replacement.write_text(padded("# Home\nopen again\n"), encoding="utf-8")
    os.utime(replacement, ns=(current.st_atime_ns, current.st_mtime_ns))
    os.replace(replacement, note)
    after_replace = revision()
    proc.stdin.close()
    code = proc.wait(timeout=10)
    if code != 0:
        raise SystemExit(f"server exit {code}")
    if after_replace <= after_unreadable:
        raise SystemExit("atomic replace did not refresh")
    print("refresh metadata ok")


if __name__ == "__main__":
    main()
