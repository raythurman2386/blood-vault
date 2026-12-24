---
name: verify
description: Prove a blood-vault change end to end with the pinned Blood 0.0.22 toolchain, fixture CLI and MCP smokes, and a read-only vault hash.
---

# Verify blood-vault

Blood stays on `0.0.22`. Never build Blood from source or use `blood-dev`. Never write inside a vault.

## 1. Install the pinned compiler

```sh
tmp="$(mktemp -d)"
cd "$tmp"
base="https://github.com/anomalyco/blood/releases/download/v0.0.22"
# Linux x86_64. On macOS arm64 use blood-0.0.22-macos-arm64.tar.gz.
# On Windows x86_64 use blood-0.0.22-windows-x86_64.zip and put its bin/ directory on PATH.
curl -fsSLO "${base}/blood-0.0.22-linux-x86_64.tar.gz"
curl -fsSLO "${base}/SHA256SUMS.txt"
python3 - <<'PY'
import hashlib, pathlib
name = "blood-0.0.22-linux-x86_64.tar.gz"
want = [line.split()[0] for line in pathlib.Path("SHA256SUMS.txt").read_text().splitlines() if line.endswith(name)][0]
got = hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest()
assert got == want, (got, want)
print("sha256 ok", name)
PY
mkdir -p "$HOME/.blood-toolchain"
tar -xzf blood-0.0.22-linux-x86_64.tar.gz -C "$HOME/.blood-toolchain"
export PATH="$HOME/.blood-toolchain:$PATH"
blood --version   # must print 0.0.22
```

Linux and macOS builds need Clang. Windows also needs `lld-link`.

## 2. Check, test, lint

From the repo root:

```sh
git submodule update --init
blood pkg fetch
blood check
blood test .
blood lint vault_core
blood lint vault_cli
blood lint vault_mcp
blood build vault_cli.main -o vault
blood build vault_mcp.main -o vault-mcp
```

On Windows the binaries are `vault.exe` and `vault-mcp.exe`.

## 3. CLI on the fixture vault

```sh
./vault scan fixtures/edge_cases
./vault stats fixtures/edge_cases
./vault lint fixtures/edge_cases; test $? -eq 1
./vault search fixtures/edge_cases orchard
./vault read fixtures/edge_cases Locked
```

Expect these lines:

- `notes: 19`, `links: 27`, `locked: 2`, `skipped: 1`
- scan lists `Locked.md [locked]` and `LockedLink.md [locked]`, and does not list `AliasLink.md`
- lint prints `links: 27` and `broken links: 4`, and does not print `ZLOCKEDLINK`
- search prints `Search Body.md` and `Search Title.md`
- locked read prints `Locked`, `Locked.md`, `locked: true` and does not print `LOCKEDBODYSECRET`

## 4. MCP stdio and the Python client

```sh
python3 scripts/test_stdin_recovery.py ./vault-mcp fixtures/edge_cases
python3 - <<'PY'
import json, subprocess
proc = subprocess.Popen(["./vault-mcp", "--vault", "fixtures/edge_cases"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
def rpc(obj):
    proc.stdin.write(json.dumps(obj) + "\n"); proc.stdin.flush()
    if "id" not in obj: return None
    return json.loads(proc.stdout.readline())
init = rpc({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"verify","version":"0"}}})
assert init["result"]["protocolVersion"] == "2025-11-25", init
rpc({"jsonrpc":"2.0","method":"notifications/initialized"})
listed = rpc({"jsonrpc":"2.0","id":2,"method":"tools/list"})
assert len(listed["result"]["tools"]) == 13, listed
locked = rpc({"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"read_note","arguments":{"note":"Locked"}}})
assert "LOCKEDBODYSECRET" not in json.dumps(locked), locked
lint = rpc({"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"lint_vault","arguments":{}}})
assert lint["result"]["structuredContent"]["links"] == 27, lint
assert "ZLOCKEDLINK" not in json.dumps(lint), lint
proc.stdin.close(); proc.wait(timeout=10)
print("mcp stdio ok")
PY
python3 -m venv .venv-mcp
.venv-mcp/bin/python -m pip install 'mcp==2.4.1'
.venv-mcp/bin/python scripts/mcp_client_smoke.py ./vault-mcp fixtures/edge_cases
# Windows: .venv-mcp/Scripts/python.exe
```

`test_stdin_recovery.py` must print `stdin recovery ok`: one oversize line and one invalid UTF-8 line each produce exactly one `-32700` with `id` null, then `ping` still works.

## 5. Read-only vault hash

Hash the fixture vault, run the CLI and MCP commands above, then hash again. The two hashes must match.

```sh
python3 - <<'PY'
import hashlib, os, pathlib
root = pathlib.Path("fixtures/edge_cases")
h = hashlib.sha256()
for dirpath, dirnames, filenames in os.walk(root):
    dirnames.sort(); filenames.sort()
    for name in filenames:
        path = pathlib.Path(dirpath) / name
        h.update(str(path.relative_to(root)).encode())
        h.update(path.read_bytes() if not path.is_symlink() else os.readlink(path).encode())
print(h.hexdigest())
PY
```
