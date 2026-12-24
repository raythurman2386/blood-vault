# Build brief: pure-Blood Markdown vault toolkit + read-only MCP server

Prepared for Foreman, to create a **private** repo under `raythurman2386` and launch cloud coding agents. Research date: Dec 24, 2026 (CT). Nothing has been created, pushed or posted.

Labels used below: **[V]** = verified from source or docs (link in Sources). **[J]** = my judgment or proposal.

---

## 1. Name

- **Suggested repo: `blood-vault`** [J]. Checked Dec 24: `github.com/raythurman2386/blood-vault` is not among Raymond's repos. There is an unrelated `machillef/blood-vault` (a Linux asset indexer), so check the name again before creating it.
- Alternates: `blood-vaultkit`, `muninn-vault-mcp`.
- Package names inside the workspace [J]: `vault_core`, `vault_cli`, `vault_mcp`. Blood only lets packages share a dotted prefix when they come from one repo [V: blood-wikilink README], so a single-repo workspace is the right shape.

## 2. Goal

Build a read-only toolkit in pure Blood for folders of Markdown notes (Muninn vaults first, Obsidian vaults too). It indexes notes, resolves wikilinks with **Muninn's exact rules**, and answers questions about links, backlinks, tags, orphans and lint findings. It ships as a library, a CLI, and a local **stdio MCP server** so coding agents can search a vault and follow its links. It builds on Raymond's `blood-wikilink`, `blood-frontmatter` and `muninn-vault-lint`.

## 3. Non-goals (v1)

- No writes of any kind: no create, edit, rename, move, delete, frontmatter or tag edits, and no link rewriting.
- No writes inside the vault, including caches. Any cache goes outside the vault or is skipped in v1.
- No unlocking of Muninn locked notes and no decryption.
- No OCR or attachment text search (Muninn's OCR index is out of scope).
- No HTTP/SSE transport, no multi-vault server, no GUI.
- No semantic or embedding search. v1 search is substring/keyword only.

## 4. Verified inputs

### 4.1 Raymond's packages

| Repo | Tag / commit | Package name | Public API [V] |
|---|---|---|---|
| blood-wikilink | `v0.1.0` @ `7552a061049d` | `wikilink` (`caps: []`) | `WikiLink { start, end, target, heading: Option<str>, alias: Option<str> }`, `WikiLink.label`, `WikiLink.label_or`, `parse_links(source)`, `unclosed_link`, `headings`, `heading_offset`, `block_anchors`, `block_offset`, `jump_offset`, `valid_block_id` |
| blood-frontmatter | `v0.1.0` @ `267bdb87230e` | `frontmatter` (`caps: []`) | `FrontmatterValue.Text(str) \| List(Vec<str>)`, `Frontmatter`, `parse`, `Frontmatter.parse`, `body_start`, `get`, `entries`, `text`, `list`, `len`, `is_empty` |
| muninn-vault-lint | `v0.1.1` @ `06eedc722b69` | `muninn-vault-lint`, entry `muninn_vault_lint.main` | `Options { check_fragments = true }`, `Report`, `BrokenLink`, `BrokenFragment`, `DuplicateTitle`, `lint_vault(root, opts)`, `list_links(root)`, `normalise_target`, `line_of` |

Details that matter [V]:
- `parse_links` skips fenced code and inline code, handles escapes, strips one trailing `.md` (ASCII case-insensitive), and keeps self links `[[#H]]` with an empty target. Embeds `![[x]]` come back as links whose `start` is the inner `[[`, so the `!` is at `start - 1`. Source: blood-wikilink README, `wikilink.blood`.
- Heading matching (`heading_offset`) is ASCII case-insensitive. Block ids are ASCII letters, digits and `-`.
- muninn-vault-lint keeps its scanner and resolver **private** (`scan_vault`, `build_index`, `resolve_target`, `attachment_exists`). Only lint and list-links are public, so the index has to be **re-implemented** from those rules, with parity tests. [V from `vault.blood`]
- All three repos are MIT, "Copyright (c) 2026 Muninn contributors". Their CI pins **Blood 0.0.19**, installed from the release tarball with a SHA256SUMS check, and runs `blood check`, `blood test .`, `blood lint <pkg>`. [V: .github/workflows/ci.yml]
- Dependency form used by muninn-vault-lint: `Dep { name: "wikilink", source: .Git { url: "https://github.com/raythurman2386/blood-wikilink.git", tag: "v0.1.0" } }`. [V]

### 4.2 Muninn vault semantics (the compatibility target) [V: muninn `crates/muninn-core/src/vault.rs`, `tags.rs`, `search.rs`, `note_lock.rs`, `preview.rs`, `kanban/text.rs`]

- **Scan:** `.md` files (extension case-insensitive). Dot-prefixed files and folders are skipped, which covers `.obsidian`, `.muninn-trash` and similar. Symlinks are skipped. At most 12 folder levels. Unreadable or non-UTF-8 files are counted as skipped.
- **Title:** the file stem.
- **Resolve (`Vault::resolve`):** `normalise_target` trims, turns `\` into `/`, cuts at `#`, strips leading `./` and `/`, strips trailing slashes and one `.md`, then trims again. If the result contains `/`, it tries the exact vault-relative stem, then a suffix match (`stem` ends with `/target`), with the smallest `rel` winning (lowercase order, then exact). It does **not** fall back to the title, so a wrong folder stays missing. A bare title matches `by_title`, where duplicates resolve to the smallest `rel`. An empty target (`[[#H]]`) means the current note.
- **Links and backlinks:** `Note.links` and `Note.backlinks` are unique and sorted. Self links are not added to `links`. Unresolved targets are grouped into `broken`, keyed case-insensitively.
- **Attachments and boards:** a target with a non-`.md` extension is checked with `attachment_path`. It rejects absolute paths and `.`/`..` segments, then looks in the note's folder, the vault root, and every visible folder by relative path and by bare filename. If found, it is not broken.
- **Case:** titles and paths are compared with Unicode `to_lowercase()`. `heading_offset` is ASCII-only.
- **Tags (`note_tags`):** frontmatter `tags` and `tag`, where a scalar is split on commas and whitespace, a list item counts as one tag, and a leading `#` is stripped. Then body `#tags`: the `#` must be at line start or after whitespace, outside fences and inline code. Tag characters are alphanumeric plus `_`, `-` and `/`. A tag can't be all digits. Tags are unique by lowercase key, and the first spelling is kept.
- **Search (`Vault::search`):** case-insensitive substring match on title or body. Title matches rank first, then title, then `rel`.
- **Locked notes:** a file starting with `MUNINN-NOTE-LOCK v<digits>` is locked. Muninn skips a locked note's body for links, tags and search unless it is unlocked in the session, but other notes' links to it still resolve.
- **Aliases:** Muninn's resolver does not use frontmatter `aliases`. Obsidian documents aliases as link suggestions that insert `[[Title|alias]]` [V: help.obsidian.md/aliases].
- **list-links:** `muninn --list-links` prints sorted, deduplicated `referrer -> target` lines, with `missing:<target>` for unresolved links. muninn-vault-lint matches it byte for byte [V: its README and docs/vault-lint.md].

### 4.3 Obsidian semantics to support [V: help.obsidian.md]

- Wikilinks `[[Note]]`, `[[Note.md]]`, `[[Note|alias]]`, `[[Note#Heading]]`, subheadings `[[N#H1#H2]]`, blocks `[[N#^id]]`, and `[[#Heading]]` in the same note. Markdown links `[x](Note.md)` also count as internal links.
- Embeds are `![[...]]`. Images can carry a size: `![[img.png|100x145]]`.
- Folder paths start at the vault root and use `/`.
- "New link format" controls how links are **written** (shortest, relative, absolute). Obsidian's exact tie-break when reading duplicate names is **not confirmed**.
- Tags are case-insensitive and must contain at least one non-numeric character. `tags` in YAML is a list.
- "Excluded files" are hidden from Search, Graph and Backlinks.

### 4.4 Blood toolchain and libraries

- **Releases [V]:** v0.0.19 (Dec 22), v0.0.20, v0.0.21, and **v0.0.22** (Dec 23, 11:33 PM CT, commit `0d07ddcf8972`). v0.0.22 is the latest release.
- **`pkg/mcp` is NOT in v0.0.22 [V].** `pkg/mcp/README.md` returns 404 at tag v0.0.22 and at v0.0.21. It was added on `dev` in `3a2779ccfb4b` (Dec 24, 3:46 AM CT), with follow-ups `1d679e5d6541` (2026-07-28 protocol era) and `1aff768794c2` (stdio SIGPIPE fix). `dev` head seen: `2ec8dbf52b56`. `dev` still reports version 0.0.22 in `compiler/ir/version.blood`. I found no published dev-channel compiler download (`anoma.ly/release/blood/cli/dev.json` returned 404).
- **`pkg/mcp` API on dev [V]:**
  - `mcp.Catalog.new(tools: [...])`, `mcp.Tool.new(name, description, schema)`, `Tool.with_annotations`, `Tool.with_output_schema`, `mcp.Schema.parse`.
  - `mcp.Session.new(mcp.Session.Config.new(name, version), catalog)`.
  - Transport: `mcp.stdio.Runner` (newline-delimited JSON-RPC over stdio). Loop on `runner.next(mut session)`, which yields `Event` values: `.CallTool { call }`, `.Initialized`, `.Cancelled`, and others.
  - `Tool.Call.decode<T>()`, `session.reply_tool(call.id, result)`, `Tool.Result.text`, `Tool.Result.error`, `Tool.Result.structured<T>`.
  - `Tool.Annotations` has `read_only_hint`, `destructive_hint`, `idempotent_hint` and `open_world_hint`.
  - Protocol versions: 2025-06-18, 2025-11-25 and 2026-07-28.
  - Its README includes a minimal stdio example.
- **`pkg/jsonrpc` is in v0.0.22 [V].** It is a transport-independent JSON-RPC 2.0 codec with `jsonrpc.Id`, `ERR_*` constants, parse and encode functions, and `Server<H>`. It can back a small hand-written MCP layer.
- **Stdio [V, v0.0.22 `std/io.blood`]:** `std.io.StdinLineReader.new(opts)` and `.next_line()`, needing `std.sys.Stdio`. The default max line is 1 MiB (`std.io.DEFAULT_MAX_LINE_BYTES`), configurable through `std.io.Options.max_line_bytes`. `std.io.StdoutWriter` is also available.
- **File system [V]:** `std.sys.Fs.read_text` (fails `IoError, Malformed`), `Fs.list` (entries carry `name`, `kind`, `hidden`; `FileKind` is File/Dir/Symlink/Other), `Fs.stat` (lstat, so symlinks are visible), `Fs.exists`, `Fs.resolve`. `std.path.join` joins paths. In-memory tests use `provide { std.sys.MemFs }`. Real temp dirs use `std.r#test.TempDir`.
- **Watch [V, in v0.0.22]:** `pkg/watch` is a recursive watcher (inotify, FSEvents, ReadDirectoryChangesW). API: `Watch.open(cfg)`, `Watch.attach(root)`, `Watch.next_batch(mut out, wait_ms)`, `Watch.take_overflow`; `Event { path, kind }` with `Kind` Create/Update/Delete.
- **Walk [V]:** `pkg/walk` handles gitignore-style ignores. Not needed for v1, because Muninn's scan rules are simpler.
- **`pkg/md` [V]:** renders CommonMark/GFM to HTML or ANSI. It has no wikilink layer, which is why `wikilink` exists.
- **Args [V]:** `std.os.args()` returns `Vec<str>` and needs `std.sys.Env`. Raymond's CLIs parse arguments by hand. `@derive` generates CLI code per the Blood README, but I did not confirm the derive's name or API, so hand-parsing is the safe default.
- **Testing [V: docs/guide/testing.md]:** `test "name" { }`, `(seed: u64, mut t: std.tape)`, `verify.property(seed:, trials:)`, `blood test -k`, `--engine vm|native`.
- **Packages [V: docs/guide/packages.md]:** `.Blood` dependencies resolve at the compiler's release tag. Git dependencies use `.Git { url, tag | rev }`. `toolchain: "X.Y.Z"` pins the compiler. There is no central registry.

## 5. Architecture [J unless marked]

```
workspace.blood            toolchain pin + members
pkg/vault_core/            library: scan, parse, resolve, index, query, lint adapter (needs Fs only)
pkg/vault_cli/             binary: vault ... (human + JSON output)
pkg/vault_mcp/             binary: vault-mcp --vault PATH (stdio MCP, read-only)
fixtures/muninn_sample/    copy of muninn/vault (MIT) or a trimmed subset
fixtures/edge_cases/       hand-built vault (see 9)
```

**Reuse plan**
- Depend on `wikilink` v0.1.0 and `frontmatter` v0.1.0 by Git tag. Reuse them unchanged.
- Depend on `muninn-vault-lint` v0.1.1 for `lint_vault` and `list_links`, so lint output stays identical to Muninn's. Do not copy its lint logic.
- Port the scan, resolve and attachment rules from muninn-vault-lint `vault.blood` into `vault_core`, because they are `priv` there. Port `note_tags` rules from Muninn `tags.rs` and `kanban/text.rs`. Keep Muninn's MIT notice.

**Data model**
- `VaultIndex { root, notes: Vec<NoteRec>, by_path, by_title, attachments, backlinks, tags, broken, skipped, revision }`
- `NoteRec { rel, title, stem, source_or_locked, locked, frontmatter, tags, aliases, headings, blocks, out: Vec<LinkRec>, size, mtime }`
- `LinkRec { start, end, line, raw_target, heading, alias, embed: bool, resolved: Option<note_id | attachment_rel>, status: Resolved | Attachment | Missing | SelfLink }`
- All outputs are sorted deterministically, using Muninn's case-insensitive-then-exact order.

**Link resolution:** Muninn rules exactly as in 4.2 (default mode `muninn`). An optional `obsidian` mode [J] could add alias resolution and Markdown internal links. That is an open question.

**Locked notes:** detect the `MUNINN-NOTE-LOCK` envelope. Index the title and path, expose `locked: true`, and return no body, tags or outgoing links. Links *to* the note still resolve. `read_note` returns metadata plus `locked: true` and no content.

**Freshness / incremental reindex**
- v1 default: the CLI builds the index once per run.
- MCP server: keep the index in memory. Before each tool call, do a cheap stat pass (path, size, mtime) and re-read only changed files, then rebuild the link graph. Full rebuilds are fine for hundreds of notes: muninn-vault-lint reports 13.37 ms on a 245-note vault [V: docs/vault-lint.md].
- `pkg/watch` is optional for later. It is not needed for correctness if every call checks stats.

**Security**
- Every note argument must resolve inside the vault root. Reject absolute paths, `..` segments and symlink escapes, and compare against `Fs.resolve(root)`.
- Read files with a size cap (proposal: 8 MiB, matching Hatchdoor's documented `note_too_large` limit).
- MCP logs go to stderr only. Stdout carries protocol frames only.

## 6. MCP tools for v1 (all read-only, `read_only_hint: true`) [J]

Common conventions: `note` accepts a vault-relative path (`folder/Note.md` or `folder/Note`) or a wikilink-style target resolved with Muninn rules. Lists are paginated with `limit` (default 50, max 500) and `offset`. Errors for a missing or ambiguous note are returned as `Tool.Result.error` with a clear message. Every result includes `revision`.

| Tool | Input | Output (structured) |
|---|---|---|
| `vault_stats` | none | `{ root_name, notes, links, resolved_links, broken_links, attachments, tags, orphans, skipped, locked, revision }` |
| `list_notes` | `{ folder?, tag?, limit?, offset? }` | `{ notes: [{ rel, title, tags, locked, links_out, backlinks_in }], total }` |
| `search_notes` | `{ query, mode?: "text" \| "title", tag?, folder?, limit? }` | `{ hits: [{ rel, title, line?, snippet?, matched: "title" \| "body" }] }`. Muninn ranking: title hits first. |
| `read_note` | `{ note, include_content?: bool = true, section?: heading or "^block" }` | `{ rel, title, locked, frontmatter: [{key, value}], tags, aliases, headings: [{line, text}], content?, bytes, truncated }` |
| `get_frontmatter` | `{ note }` | `{ rel, has_frontmatter, entries: [{ key, value: str \| [str] }] }` |
| `resolve_link` | `{ target, from?: note }` | `{ target, normalized, status, rel?, candidates?: [rel], fragment?: { kind: "heading" \| "block", found } }` |
| `get_outlinks` | `{ note, include_embeds?: bool = true }` | `{ rel, links: [{ line, raw, target_rel?, status, embed, heading?, alias? }] }` |
| `get_backlinks` | `{ note }` | `{ rel, backlinks: [{ from_rel, line, raw, embed }] }` |
| `list_links` | `{ format?: "muninn" \| "json" }` | Muninn `--list-links` lines, or `{ edges: [{ from, to, status }] }` |
| `find_orphans` | `{ kind?: "isolated" \| "no_backlinks" \| "dead_end", limit?, offset? }` | `{ notes: [rel], total }`. "isolated" means no inlinks and no outlinks. |
| `list_tags` | `{ prefix?, limit? }` | `{ tags: [{ tag, count }] }` |
| `notes_by_tag` | `{ tag, nested?: bool = false }` | `{ tag, notes: [rel] }`. `nested` also matches `tag/...`, as Obsidian search does. |
| `lint_vault` | `{ check_fragments?: bool = true }` | muninn-vault-lint `Report` JSON shape: `{ notes, links, broken_links, broken_fragments, duplicates, skipped, ok }` |
| `get_neighborhood` (optional) | `{ note, depth?: 1..3 }` | `{ nodes: [rel], edges: [{ from, to }] }` |

Resources and prompts are optional in v1. A later addition could be `vault://note/{rel}` resources.

## 7. CLI [J]

```
vault stats <vault> [--json]
vault list <vault> [--folder F] [--tag T] [--json]
vault search <vault> <query> [--tag T] [--folder F] [--limit N] [--json]
vault read <vault> <note> [--section S] [--json]
vault resolve <vault> <target> [--from NOTE] [--json]
vault outlinks <vault> <note> [--json]
vault backlinks <vault> <note> [--json]
vault links <vault>                      # Muninn --list-links compatible
vault orphans <vault> [--kind isolated|no_backlinks|dead_end] [--json]
vault tags <vault> [--json]
vault tagged <vault> <tag> [--nested] [--json]
vault lint <vault> [--json] [--no-fragments]   # same results and exit codes as muninn-vault-lint
vault --version | --help
vault-mcp --vault <vault> [--max-note-bytes N]   # stdio MCP server
```
Exit codes follow muninn-vault-lint: 0 ok, 1 lint problems (lint only), 2 usage or read error.

## 8. Prior art: what to match or skip [V unless noted]

| Project | Read tools it exposes | Match in v1 | Skip |
|---|---|---|---|
| Epistates/turbovault (Rust) | get_vault_context, read_note, get_notes_info, get_links, get_related_notes, graph_report, explain_vault, search (BM25), find_similar, query_metadata, validate_vault, read_canvas, query_base, query_tasks, list_vaults | read_note, get_links (in and out), search, validate/lint | writes (write_note, edit_note, move, delete), canvas/bases/tasks, templates, multi-vault |
| BatterWorks/Hatchdoor | search_notes, get_note, get_note_outline, get_note_section, get_note_links, resolve_wikilink, get_tree, get_stats, get_graph, get_frontmatter, recently_modified, find_link_problems (broken_links, orphans, dead_ends), query_notes | get_note_links, resolve_wikilink, stats, frontmatter, orphans; outline/section via `read_note.section` | semantic search, vault management, writes |
| MarkusPfundstein/mcp-obsidian | list_files_in_vault, list_files_in_dir, get_file_contents, search, patch_content, append_content, delete_file | list, read, search | writes |
| cyanheads/obsidian-mcp-server | obsidian_get_note, obsidian_list_notes, obsidian_list_tags, obsidian_search_notes, plus write/patch tools; resources `obsidian://vault/{path}`, `obsidian://tags` | list_tags, get_note | writes, command palette |
| 0xZKnw/blood-markdown | Library: `wikilinks(text)` (unique targets, no offsets), `tags(text)`, `headings`, `snippet`, `plain_text` | Its `snippet` idea for search hits | Not a dependency: it has no byte offsets or vault resolution, and overlaps blood-wikilink [J] |

Differentiation [J]: Muninn-exact semantics, parity with `muninn --list-links`, locked-note safety, pure Blood, a single small binary, and read-only by construction.

## 9. Fixture vault (`fixtures/edge_cases/`) [J]

Must include:
- Root note, nested folders, a folder 13 levels deep (must be skipped), `.obsidian/` and `.hidden/` (skipped).
- Duplicate titles in two folders, to test smallest-`rel` wins.
- Case variants (`Case.MD`, links written `[[case]]`).
- Path links `[[sub/Deep]]`, suffix links, and a wrong-folder link `[[wrong/Deep]]` (missing).
- Aliases `[[Target|shown]]`, headings `[[Target#Part]]`, blocks `[[Target#^b1]]`, self link `[[#Local]]`, broken heading and broken block.
- Embeds `![[pic.png]]`, `![[Plan.excalidraw]]`, `![[img.png|100]]`, and a missing attachment.
- Links inside fenced code and inline code (ignored), and escaped \[[x]].
- Frontmatter `tags:` as a list and as a scalar, inline `#tags`, `#nested/tag`, `#1984` (not a tag), and `aliases:`.
- CRLF line endings, a UTF-8 BOM, a non-UTF-8 file (skipped).
- A locked note whose body starts with `MUNINN-NOTE-LOCK v2`.
- A Markdown internal link `[x](Target.md)` (recorded only if that mode is approved).
- Orphans: isolated, no-backlinks and dead-end notes.

Also vendor Muninn's `vault/` sample (MIT) for parity with `muninn --list-links`. Its expected output is the muninn-vault-lint `list_links` output.

## 10. Milestones (stacked PRs, one cloud agent each)

**Decision gate before M5:** pick the MCP route (see Risks). M1-M4 do not depend on it.

- **M1 Repo scaffold and CI.** Workspace with `vault_core`, `vault_cli` and `vault_mcp` stubs; pinned Blood; dependencies on wikilink, frontmatter and muninn-vault-lint by tag; fixture vault; LICENSE; README stub; AGENTS.md.
  - Accept: CI runs `blood check`, `blood test .`, `blood lint` for each package, and builds both binaries. The fixture is committed.
- **M2 Scan and note records.** Muninn scan rules (dot-skip, symlink skip, depth 12, `.md` case-insensitive, skipped count), note records, frontmatter, locked detection, attachment listing.
  - Accept: tests on MemFs and TempDir fixtures assert the note list, skipped count, locked flags and deterministic order.
- **M3 Link resolution and graph.** Port Muninn resolve, self links, attachments, embeds flag, heading and block fragment checks, outlinks, backlinks, broken links.
  - Accept: `list_links` output equals muninn-vault-lint `list_links` byte for byte on both fixtures. Backlinks are the exact inverse of outlinks (property test).
- **M4 Tags, search, orphans, lint adapter, CLI read commands.**
  - Accept: tag results match Muninn `note_tags` cases. Search ranking matches `Vault::search` on fixtures. `vault lint --json` equals muninn-vault-lint `--json`. `vault links` equals `muninn --list-links`. CLI snapshot tests.
- **M5 MCP server core.** Tool catalog with the v1 tools and read-only annotations, input validation, structured results, path-escape rejection, size caps.
  - Accept: protocol tests drive the server with scripted stdin lines for initialize, tools/list and each tools/call. Every tool has a golden JSON output on the fixture. Traversal attempts (`../`, absolute paths, symlinks) are refused.
- **M6 Freshness and hardening.** Stat-based refresh between calls, large-note truncation, cancellation handling if the chosen MCP layer surfaces it, stderr-only logging.
  - Accept: editing, adding or deleting a fixture note between calls changes results on the next call. A fuzz/property test feeds malformed JSON-RPC without crashing.
- **M7 Docs and client smoke test.** README with install, CLI and MCP client config examples (Claude Code, Codex or opencode style), Muninn compatibility notes, CHANGELOG.
  - Accept: a real MCP client lists the tools and calls `search_notes` and `get_backlinks` against the fixture. Record the client and its version.

## 11. Repo setup

- **Visibility:** private, as Raymond asked [via pt380u]. Agents must not make it public.
- **License:** keep a LICENSE file anyway. Recommend **MIT**, matching Muninn, blood-wikilink, blood-frontmatter and muninn-vault-lint, in case it is opened later. Keep the "Muninn contributors" notice on ported code.
- **Blood pin:** core, CLI and tests on **v0.0.22** (latest release) [J]. Raymond's older packages pin 0.0.19, so M1 should confirm his three packages build on 0.0.22. If they don't, either stay on 0.0.19 for the core or fix forward.
- **CI:** copy the pattern from muninn-vault-lint's workflow: pinned tarball plus `sha256sum -c SHA256SUMS.txt --ignore-missing`, `blood pkg fetch`, `blood check`, `blood test .`, `blood lint <pkg>`, build, CLI smoke. Add an MCP smoke step that pipes a scripted session into `vault-mcp`.
- **Dependencies:** Git tags for Raymond's packages. `mcp`/`jsonrpc` as needed by the chosen MCP route.

## 12. Risks and open questions for Raymond

1. **MCP library availability (blocker for M5).** `pkg/mcp` is only on `dev`, not in release v0.0.22. Options:
   - (a) Build the compiler from a pinned `dev` commit (for example `1aff768794c2` or later). Needs a source build.
   - (b) Stay on v0.0.22 and vendor `pkg/mcp` plus its `jsonrpc` dependency from `dev` into the repo. It is untested whether dev `pkg/mcp` compiles on the v0.0.22 compiler.
   - (c) Stay on v0.0.22 and write a small stdio MCP layer on `pkg/jsonrpc` and `std.io.StdinLineReader`, supporting the handshake-era 2025-06-18 and 2025-11-25 protocol versions.
   - (d) Wait for the next Blood release that includes `pkg/mcp`.
   - My suggestion [J]: (c) or (b), keeping the released compiler. Decide before M5.
2. **Toolchain version for the core:** v0.0.22 or stay on 0.0.19 like his other packages?
3. **Obsidian extras:** should v1 resolve frontmatter `aliases`, include Markdown internal links `[x](Note.md)`, and honor `.obsidian` excluded files? Muninn does none of these. Default proposal: Muninn mode only, with Obsidian extras behind a flag later.
4. **Repo name:** `blood-vault` collides in name with an unrelated public repo. Is that acceptable?
5. **Dependency direction:** depending on muninn-vault-lint makes the toolkit inherit its lint output exactly, but ties releases together. The alternative is vendoring its lint code.
6. **Locked notes:** confirm the policy of exposing title and path but never content.
7. **Blood is pre-alpha** and changes often [V: README warning]. Expect upgrade work when the toolchain moves.

## 13. Sources

- blood-wikilink: https://github.com/raythurman2386/blood-wikilink (README, `wikilink.blood`, `anchors.blood`, `package.blood`, CI)
- blood-frontmatter: https://github.com/raythurman2386/blood-frontmatter
- muninn-vault-lint: https://github.com/raythurman2386/muninn-vault-lint (`vault.blood`, `main.blood`, CHANGELOG)
- Muninn: https://github.com/raythurman2386/muninn (`crates/muninn-core/src/vault.rs`, `tags.rs`, `search.rs`, `note.rs`, `note_lock.rs`, `preview.rs`, `kanban/text.rs`, `docs/vault-lint.md`, `vault/`)
- Blood: https://github.com/anomalyco/blood
  - Releases: https://github.com/anomalyco/blood/releases
  - Packages guide: https://github.com/anomalyco/blood/blob/dev/docs/guide/packages.md
  - Testing guide: https://github.com/anomalyco/blood/blob/dev/docs/guide/testing.md
  - MCP (dev only): https://github.com/anomalyco/blood/tree/dev/pkg/mcp
  - jsonrpc: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/jsonrpc
  - watch: https://github.com/anomalyco/blood/tree/v0.0.22/pkg/watch
- Prior art:
  - https://github.com/Epistates/turbovault
  - https://github.com/BatterWorks/Hatchdoor and its MCP tools reference: https://docs-hatchdoor.battercloud.cc/v/bef3df28-8c2e-4722-89ad-bd4d0bcb3def/n/mcp-tools-reference
  - https://github.com/MarkusPfundstein/mcp-obsidian
  - https://github.com/cyanheads/obsidian-mcp-server
  - https://github.com/0xZKnw/blood-markdown
- Obsidian help: https://help.obsidian.md/links, https://help.obsidian.md/tags, https://help.obsidian.md/properties, https://help.obsidian.md/aliases, https://help.obsidian.md/embeds, https://help.obsidian.md/settings
