# blood-vault

This is a Blood workspace (`workspace.blood` lists member packages). The compiler pin is
Blood `0.0.30`.

- `pkg/vault_core` — read-only vault index: scan, resolve, links, tags, search, orphans, lint adapter.
- `pkg/vault_cli` — `vault` CLI. Entry `vault_cli.main`.
- `pkg/vault_mcp` — `vault-mcp` stdio MCP server. Entry `vault_mcp.main`.
- Runtime dependencies: `wikilink` v0.1.0 and `frontmatter` v0.1.0 by Git tag.
  `muninn-vault-lint` v0.1.1 is a workspace member at `third_party/muninn-vault-lint`
  (git submodule pinned to commit `9d7680ad`, the Blood 0.0.30 toolchain bump after tag v0.1.1;
  no newer tag exists). Do not vendor copies of these packages.
- The toolkit is strictly read-only. Never write inside a vault, including caches.
- Locked notes (`MUNINN-NOTE-LOCK v<digits>`) expose title and path only.
- Muninn rules only: no frontmatter aliases, no Markdown-link internal links, no `.obsidian`
  excluded-files handling.
- Run `blood check`, `blood test .`, and `blood lint <pkg>` after edits.
- End-to-end proof is in `.cursor/skills/verify/SKILL.md`.
- `blood guide` covers syntax; `blood guide std` lists stdlib signatures.
