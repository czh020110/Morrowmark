---
name: read-index-memory
description: Read `.project-memory/` topic indexes, `[MUST-READ]` declarations, and `#`–`######` outlines to load only relevant index groups and body sections on demand.
---

# Purpose

`.project-memory/` uses a unified **Markdown outline (`#`–`######`)** progressive disclosure model across both `MEMORY.md` indexes and body `.md` files:

1. **L0 Index Outline (automatic when large):** When active L1 indexes exceed `--max-bytes` (default 12 KB), `read_index_memory.py` outputs the **complete `#`–`######` heading outline** (with line ranges and entry/stale counts, never truncating headings) of every populated `MEMORY.md`, plus `[MUST-READ]` declarations and open `TODO/TODO.md` items.
2. **L1 Topic Indexes (`MEMORY.md`):** File-level routing grouped under `#`–`######` headings (one `MEMORY.md` per topic), with `[MUST-READ]` flags on `Boundary/`, `Preferences/`, and `always_read: true` entries. Body content is **never inlined** into index output, preventing context truncation as rules grow.
3. **L2 In-File Outline (`--outline <file>`):** Extracts a file's full `#`–`######` heading tree with exact line ranges (`Lstart-Lend`) as an in-file directory (works on both `MEMORY.md` and body `.md` files).
4. **L2 Targeted Section (`--section <file> <heading-or-range>`):** Loads only the specific heading group or line range needed from either a `MEMORY.md` or a body `.md` file.

# Session Reuse Rule

- Run `read_index_memory.py` once at the start of a new session.
- Within the same session, reuse the already-loaded index/outline for follow-up tasks instead of dumping all indexes repeatedly. Re-run only when `.project-memory/` was updated or pulled, when context compaction dropped earlier index output, or when drilling down with filter/outline/section flags.

# Execution

Run `scripts/read_index_memory.py` under the current `read-index-memory` Skill directory (cross-platform Python 3 stdlib only, strictly read-only; auto-discovers `.project-memory/` upward from `cwd`, including git worktree fallback to the primary checkout):

- **Session start (adaptive L1 indexes or L0 `MEMORY.md` outlines + `[MUST-READ]` notices + open TODO):**
  - `python3 <skill-dir>/scripts/read_index_memory.py`
- **Drill down from L0 `MEMORY.md` outline (or narrow a large index):**
  - Read one heading group from a `MEMORY.md`: `--section .project-memory/Design/MEMORY.md "Core Runtime"`
  - By topic: `--topics Design,Commands`
  - By keyword: `--query auth,token`
  - By code path or current git changes: `--path src/auth` or `--changed`
- **Inspect a long body's `#`–`######` heading outline first (in-file index):**
  - `python3 <skill-dir>/scripts/read_index_memory.py --outline .project-memory/Design/jwt-lifecycle.md`
- **Load only the needed section (or line range):**
  - `python3 <skill-dir>/scripts/read_index_memory.py --section .project-memory/Design/jwt-lifecycle.md "Refresh Flow"`
  - `python3 <skill-dir>/scripts/read_index_memory.py --section .project-memory/Design/jwt-lifecycle.md L15-L58`
- **Search across bodies to find the exact enclosing heading section:**
  - `python3 <skill-dir>/scripts/read_index_memory.py --search "refresh token"`
- **View hidden historical items when explicitly needed:**
  - `--include-archived` (shows `Plan/` entries under `## Implemented Archive`)
  - `--include-completed-todo` (shows `- [x]` completed lines in `TODO/TODO.md`)

Do not read the script's source during normal tasks; just run it and use its output.

# Output and Next Actions

1. Check the **`[MUST-READ]` Global Constraints** list first (`Boundary/`, `Preferences/`, and any `always_read: true` bodies) and read applicable bodies using the same progressive workflow (`read_file` for short files; `--outline` → `--section` for long files) before modifying code.
2. Empty topics are grouped into one compact list with their path and purpose; non-empty topics keep explicit `===== .project-memory/<Topic>/MEMORY.md =====` headers (or `===== Outline: ... =====` in L0 mode).
3. Based on the active indexes or L0 outlines, pick only the sections and bodies relevant to the current task; read no bodies when no topic matches.
4. For short bodies (≤ ~80 lines), read directly. For longer or multi-section bodies, run `--outline <file>` first to inspect its `#`–`######` directory, then load only the matching section(s) via `--section` (or `read_file` with `StartLine`/`EndLine`).
5. If an index entry is annotated with `[STALE: ...]` (including `renamed old -> new`, `removed`, or `modified` details), verify against the current code before treating that memory as current fact; during `update-memory` or `collect-update-memory`, update the body's `sources` (following any rename) and `verified_commit` once re-verified.
