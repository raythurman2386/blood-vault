# Summary: pure-Blood vault toolkit + read-only MCP server

Raymond picked a pure-Blood toolkit for Markdown vaults, with a read-only MCP server for coding agents. The suggested private repo name is `blood-vault`. The full plan is in BRIEF.md.

The toolkit builds on his `blood-wikilink` v0.1.0 and `blood-frontmatter` v0.1.0, used as-is. It also uses `muninn-vault-lint` v0.1.1 for lint and list-links. That package keeps its scan and resolve code private, so the index re-implements Muninn's rules with parity tests. Those rules: skip dot-folders and symlinks, go at most 12 folders deep, match path links before titles, and let the smallest path win on duplicates. Tags follow Muninn's rules, and locked notes expose only their title and path.

It ships three workspace packages: `vault_core`, `vault_cli` and `vault-mcp` over stdio. v1 has 13 read-only MCP tools, including search, read, resolve, outlinks, backlinks, orphans, tags and lint. The work is planned as seven stacked PRs, M1 to M7.

Main blocker: Blood's `pkg/mcp` is not in the latest release, v0.0.22. It exists only on the `dev` branch. The options are to build the compiler from dev, vendor `pkg/mcp`, write a small MCP layer on `pkg/jsonrpc` (which is in v0.0.22), or wait for the next release. This needs Raymond's decision before M5.

Other open questions: which Blood version to pin for the core, whether to support Obsidian extras (aliases, Markdown links), the repo name, and the locked-note policy.
