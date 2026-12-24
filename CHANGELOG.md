# Changelog

## 0.1.0

- M1: workspace scaffold, Blood 0.0.22 pin, synthetic fixture vault
- M2: Muninn vault scan and locked-note detection
- M3: link resolution, outlinks, backlinks, attachments, list-links parity
- M4: tags, search, orphans, lint adapter, CLI
- M5: read-only stdio MCP server with 13 tools
- M6: stat-based index refresh and JSON-RPC hardening
- M7: docs and MCP client smoke test
- Follow-ups: one parse error for oversize or invalid UTF-8 stdin, lint link totals omit locked bodies, refresh fingerprint includes ctime and inode, verify skill, macOS and Windows CI
- Follow-ups 2: EOF parse errors, temp-vault verify hash, lint cache, chmod-stable refresh, Windows stat limitation
- Shared scan: MCP reload walks and reads each note once for the index, list-links and lint; `vault_stats` and `list_notes` answer from the in-memory index
