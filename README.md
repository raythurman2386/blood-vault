# blood-vault

Pure-Blood, read-only toolkit for Muninn vaults: scan, link resolution, backlinks, tags,
search, orphans, lint, a CLI, and a stdio MCP server.

Work in progress. Milestones land as stacked pull requests. The build plan is in
[docs/BRIEF.md](docs/BRIEF.md).

## Dependencies

This workspace depends on these packages by Git tag and does not vendor them:

- [`wikilink` v0.1.0](https://github.com/raythurman2386/blood-wikilink) — wikilink parsing
- [`frontmatter` v0.1.0](https://github.com/raythurman2386/blood-frontmatter) — flat frontmatter
- [`muninn-vault-lint` v0.1.1](https://github.com/raythurman2386/muninn-vault-lint) — lint and
  `list_links` (workspace member pinned to tag `v0.1.1`, because Blood cannot fetch a
  hyphenated package name)

The compiler pin is Blood `0.0.22`.

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Muninn contributors.
