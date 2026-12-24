---
name: verify
description: Prove a blood-vault change end to end with the pinned Blood 0.0.22 toolchain, fixture CLI and MCP smokes, and a read-only hash of a temporary vault copy.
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

## 3. Temporary vault copy

Copy the fixture vault to a temp directory and run the CLI and MCP checks against that copy. Do not hash or serve `fixtures/edge_cases` in place.

```sh
vault_copy="$(mktemp -d)/edge_cases"
cp -a fixtures/edge_cases "$vault_copy"
```

Take the before hash from step 6 now, before the CLI and MCP commands.

## 4. CLI on the temporary vault

```sh
./vault scan "$vault_copy"
./vault stats "$vault_copy"
./vault lint "$vault_copy"; test $? -eq 1
./vault search "$vault_copy" orchard
./vault read "$vault_copy" Locked
```

Expect these lines:

- `notes: 19`, `links: 27`, `locked: 2`, `skipped: 1`
- scan lists `Locked.md [locked]` and `LockedLink.md [locked]`, and does not list `AliasLink.md`
- lint prints `links: 27` and `broken links: 4`, and does not print `ZLOCKEDLINK`
- search prints `Search Body.md` and `Search Title.md`
- locked read prints `Locked`, `Locked.md`, `locked: true` and does not print `LOCKEDBODYSECRET`

## 5. MCP stdio and the Python client

```sh
python3 scripts/test_stdin_recovery.py ./vault-mcp "$vault_copy"
python3 - "$vault_copy" <<'PY'
import json, subprocess, sys
proc = subprocess.Popen(["./vault-mcp", "--vault", sys.argv[1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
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
.venv-mcp/bin/python scripts/mcp_client_smoke.py ./vault-mcp "$vault_copy"
# Windows: .venv-mcp/Scripts/python.exe
```

`test_stdin_recovery.py` must print `stdin recovery ok`: one oversize line and one invalid UTF-8 line each produce exactly one `-32700` with `id` null, then `ping` still works. The same single parse error is required when either bad line ends at EOF with no trailing newline, and the server then exits 0.

## 6. Read-only vault hash

Take the before hash immediately after the temporary copy in step 3, then hash again after the CLI and MCP commands. Include each relative path, file bytes or symlink target, mode, mtime, and size. The two hashes must match.

```sh
python3 - "$vault_copy" <<'PY'
import hashlib, os, pathlib, stat, sys
root = pathlib.Path(sys.argv[1])
h = hashlib.sha256()
for dirpath, dirnames, filenames in os.walk(root):
    dirnames.sort(); filenames.sort()
    for name in filenames:
        path = pathlib.Path(dirpath) / name
        info = path.lstat()
        h.update(str(path.relative_to(root)).encode())
        h.update(str(stat.S_IMODE(info.st_mode)).encode())
        h.update(str(info.st_mtime_ns).encode())
        h.update(str(info.st_size).encode())
        if path.is_symlink():
            h.update(os.readlink(path).encode())
        else:
            h.update(path.read_bytes())
print(h.hexdigest())
PY
```
