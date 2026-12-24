#!/usr/bin/env python3
"""Oversize and invalid UTF-8 stdin must yield exactly one parse error."""

import json
import subprocess
import sys
import time


def read_available(proc, wait_s):
    import os

    os.set_blocking(proc.stdout.fileno(), False)
    buf = b""
    deadline = time.time() + wait_s
    while time.time() < deadline:
        try:
            data = proc.stdout.read()
        except BlockingIOError:
            data = None
        if data:
            buf += data
        else:
            time.sleep(0.05)
    return buf.decode()


def frames(text):
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def main() -> None:
    binary = sys.argv[1] if len(sys.argv) > 1 else "./vault-mcp"
    vault = sys.argv[2] if len(sys.argv) > 2 else "fixtures/edge_cases"
    proc = subprocess.Popen(
        [binary, "--vault", vault],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None
    proc.stdin.write(b"y" * (2 * 1024 * 1024) + b"\n")
    proc.stdin.write(b"\xff\xfe not utf-8\n")
    proc.stdin.write(b'{"jsonrpc":"2.0","id":9,"method":"ping"}\n')
    proc.stdin.flush()
    out = read_available(proc, 2.0)
    got = frames(out)
    errors = [item for item in got if item.get("error", {}).get("code") == -32700]
    pings = [item for item in got if item.get("id") == 9]
    proc.stdin.close()
    proc.wait(timeout=10)
    if len(errors) != 2:
        raise SystemExit(f"expected two parse errors, got {len(errors)}: {out!r}")
    for item in errors:
        if item.get("id") is not None:
            raise SystemExit(f"parse error id was not null: {item}")
    if len(pings) != 1 or pings[0].get("result") != {}:
        raise SystemExit(f"server did not keep serving after bad frames: {out!r}")
    eof_case(binary, vault, b"y" * (1024 * 1024 + 8), "oversize EOF")
    eof_case(binary, vault, b"\xff\xfe not utf-8", "invalid UTF-8 EOF")
    print("stdin recovery ok")


def eof_case(binary: str, vault: str, payload: bytes, label: str) -> None:
    proc = subprocess.Popen(
        [binary, "--vault", vault],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None
    proc.stdin.write(payload)
    proc.stdin.close()
    out = proc.stdout.read().decode()
    code = proc.wait(timeout=10)
    got = frames(out)
    errors = [item for item in got if item.get("error", {}).get("code") == -32700]
    if code != 0:
        raise SystemExit(f"{label}: server exit {code}")
    if len(errors) != 1 or len(got) != 1:
        raise SystemExit(f"{label}: expected one parse error, got {out!r}")
    if errors[0].get("id") is not None:
        raise SystemExit(f"{label}: parse error id was not null: {errors[0]}")


if __name__ == "__main__":
    main()
