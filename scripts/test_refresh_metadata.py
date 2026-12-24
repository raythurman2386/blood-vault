#!/usr/bin/env python3
"""A readable chmod must not refresh; content edits and atomic replace must."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> None:
    binary = sys.argv[1] if len(sys.argv) > 1 else "./vault-mcp"
    root = Path(tempfile.mkdtemp(prefix="vault-refresh-"))
    note = root / "Home.md"
    note.write_text("# Home\nquiet\n", encoding="utf-8")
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

    before = note.stat()
    note.write_text("# Home\nother\n", encoding="utf-8")
    os.utime(note, ns=(before.st_atime_ns, before.st_mtime_ns))
    after_edit = revision()
    if after_edit <= after_chmod:
        raise SystemExit("same-size edit with restored mtime did not refresh")

    current = note.stat()
    replacement = root / "Home.md.tmp"
    replacement.write_text("# Home\nother\n", encoding="utf-8")
    os.utime(replacement, ns=(current.st_atime_ns, current.st_mtime_ns))
    os.replace(replacement, note)
    after_replace = revision()
    proc.stdin.close()
    proc.wait(timeout=10)
    if after_replace <= after_edit:
        raise SystemExit("atomic replace did not refresh")
    print("refresh metadata ok")


if __name__ == "__main__":
    main()
