# blood-vault

Pure-Blood, read-only toolkit for Muninn vaults: scan, link resolution, backlinks, tags,
search, orphans, lint, a CLI, and a stdio MCP server for coding agents.

The compiler pin is Blood `0.0.30`. The toolkit never writes inside a vault, including caches. A vault path may be a symlink to a
directory; the root is resolved once. Symlinks inside the vault are still skipped.

## Dependencies

This workspace depends on these packages and does not vendor copies of their source:

- [`wikilink` v0.1.0](https://github.com/raythurman2386/blood-wikilink) — wikilink parsing, by Git tag
- [`frontmatter` v0.1.0](https://github.com/raythurman2386/blood-frontmatter) — flat frontmatter, by Git tag
- [`muninn-vault-lint` v0.1.1](https://github.com/raythurman2386/muninn-vault-lint) — lint and
  `list_links`. Blood cannot fetch a package whose published name contains a hyphen, so this
  package is pinned as the `third_party/muninn-vault-lint` submodule, at commit
  [`9d7680ad`](https://github.com/raythurman2386/muninn-vault-lint/commit/9d7680ad920fa605db1bfc62fd71c2f3d65b6e03)
  (the Blood 0.0.30 toolchain bump after tag v0.1.1; no newer tag exists).

## Build

```sh
git submodule update --init
blood pkg fetch
blood check
blood test .
blood build vault_cli.main -o vault
blood build vault_mcp.main -o vault-mcp
```

## CLI

```sh
vault scan fixtures/edge_cases
vault list fixtures/edge_cases
vault search fixtures/edge_cases orchard
vault read fixtures/edge_cases Home
vault resolve fixtures/edge_cases Target
vault outlinks fixtures/edge_cases Home
vault backlinks fixtures/edge_cases Home
vault links fixtures/edge_cases
vault orphans fixtures/edge_cases --kind isolated
vault tags fixtures/edge_cases
vault tagged fixtures/edge_cases work
vault lint fixtures/edge_cases
```

`vault links` matches `muninn --list-links` except that a locked note contributes no outgoing
lines. Muninn `--list-links` and `Vault::resolve` resolve note targets only, so an existing
attachment such as `[[manual.pdf]]` is printed as `missing:manual.pdf`. `get_outlinks` still
classifies that same target as an attachment, and lint does not count an attachment that
exists on disk as broken. muninn-vault-lint's public API only lints a vault path, so it cannot reuse a scan that
blood-vault already read. `vault lint` applies the same Muninn lint rules to that scan, then
drops findings whose referrer is a locked note and leaves links inside locked-note bodies out
of the `links` total. `vault stats` `broken` counts unique missing targets, case-insensitively,
the same grouping Muninn shows in `broken_links`. `vault lint` keeps muninn-vault-lint rows:
one finding per referrer and target, so a repeated target in one note is one lint row and a
target missing from two notes is two lint rows. CI checks that those findings match muninn-vault-lint after the same
locked-note filter. Exit codes: 0 clean,
1 lint problems, 2 usage or read error. An unknown `vault orphans --kind` is a usage error.

## MCP server

```sh
vault-mcp --vault fixtures/edge_cases
```

The server speaks newline-delimited JSON-RPC on stdio for protocol versions `2025-06-18` and
`2025-11-25`. A reload after a vault change walks the vault once and reads each note once,
then builds the index, list-links and lint from that scan. `vault_stats` and `list_notes`
answer from the in-memory index. Every response is exactly one line of JSON. A stdin line over 1 MiB, or a line
that is not UTF-8, gets exactly one parse error (`-32700`, id `null`). A truly empty line
between messages is ignored. A non-empty line that is only whitespace is invalid JSON, so it
gets the same single parse error and the next request is still served. The rest of an oversize
line is discarded through the next newline, and the server keeps serving.
Tools are read-only: `vault_stats`, `list_notes`, `search_notes`, `read_note`,
`get_frontmatter`, `resolve_link`, `get_outlinks`, `get_backlinks`, `list_links`,
`find_orphans`, `list_tags`, `notes_by_tag`, `lint_vault`. `read_note` accepts `section` and
returns frontmatter `aliases` as display metadata only. Wrong argument types, a `limit`
outside 1..500, a negative `offset`, an unknown search `mode` or list-links `format`, and
`arguments` that is not an object return a tool error with `isError` true. An unknown tool
name is a JSON-RPC `-32602` error, matching the MCP tools specification. `limit` 0 is an
error. CLI `--limit` must be a positive integer or the command exits 2.

Example client config:

```json
{
  "mcpServers": {
    "blood-vault": {
      "command": "vault-mcp",
      "args": ["--vault", "/path/to/vault"]
    }
  }
}
```

## Muninn compatibility

v1 follows Muninn rules only:

- `.md` notes, skip dot files/folders and symlinks, at most 12 folder levels
- path links before titles; smallest `rel` wins on duplicate titles
- no frontmatter alias resolution, no Markdown-link internal links, no `.obsidian` excluded-files handling
- locked notes (`MUNINN-NOTE-LOCK v<digits>`) expose title and path only; lint and MCP
  `lint_vault` drop line-based findings whose referrer is locked and omit that body's links
  from the `links` total, while duplicate-title groups may still name that path

## Refresh metadata

Refresh stats each visible note and attachment by path, size, mtime, ctime, inode, and
readability. An unchanged call does not read file bytes. Content is hashed only when ctime
changed, or on Windows where ctime and file ID may not move. A chmod that leaves the file
readable does not refresh. A same-size edit with the mtime restored, including locking or
unlocking that way, and an atomic replace, do refresh. A note that becomes unreadable is
skipped and does not crash the server.

On Windows, Blood `0.0.30` does not give refresh a stable stat signal for every rewrite:
CI has seen both an unchanged ctime and a changed ctime after an in-place edit. Refresh
therefore hashes file content on Windows even when size, mtime, and file ID match. The
Windows CI test overwrites a note in place, restores its mtime, and asserts that the
fingerprint and the refresh gate still notice the edit.

## CI platforms

Blood `v0.0.30` publishes `linux-x86_64`, `linux-arm64`, `macos-arm64`, and `windows-x86_64`.
CI runs `ubuntu-latest`, `macos-latest` (Apple Silicon), and `windows-latest`. There is no
macOS Intel or Windows ARM64 release asset, so those runners are not in the matrix.

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Muninn contributors.
