---
name: read-index-memory
description: Read `.project-memory/` topic indexes, `[MUST-READ]` declarations, and `#`–`######` outlines to load only relevant index groups and body sections on demand.
---

# Purpose

Progressive Markdown-outline (`#`–`######`) reader for `.project-memory/`:
- **L1 / L0 adaptive indexes:** Outputs full active `MEMORY.md` indexes within `--max-bytes` (default 12 KB), or automatically switches to L0 — printing the complete `#`–`######` heading outline (with line ranges and entry/stale counts, never truncating headings) of every populated `MEMORY.md` — plus open `TODO/TODO.md` items.
- **`[MUST-READ]` without body inlining:** Flags `Boundary/`, `Preferences/`, and `always_read: true` entries without dumping body text, preventing truncation as rules grow.
- **In-file outline & section loading:** `--outline` and `--section` work uniformly on both `MEMORY.md` indexes and body `.md` files.

# Session Reuse Rule

Run `read_index_memory.py` once at the start of a new session. Within the same session, reuse the loaded index/outline for follow-up tasks; re-run only after `.project-memory/` changes or syncs, after context compaction, or when drilling down with filter/outline/section flags.

# Execution

Run `scripts/read_index_memory.py` under the current `read-index-memory` Skill directory (read-only Python 3 stdlib; auto-discovers `.project-memory/` upward from `cwd`, with git worktree fallback). Do not read the script's source during normal tasks.

- **Session start (L1 or L0 + `[MUST-READ]` notices + open TODO):** `python3 <skill-dir>/scripts/read_index_memory.py`
- **Drill down from L0 or narrow a large index:**
  - One `MEMORY.md` heading group: `--section .project-memory/Design/MEMORY.md "Core Runtime"`
  - Filter by topic / keyword / path / git changes: `--topics Design,Commands` | `--query auth,token` | `--path src/auth` | `--changed`
- **Read long bodies progressively (outline → section):**
  - Outline (`#`–`######` tree + line ranges): `--outline .project-memory/Design/jwt-lifecycle.md`
  - Specific heading or line range: `--section .project-memory/Design/jwt-lifecycle.md "Refresh Flow"` or `L15-L58`
- **Search across bodies (returns matching enclosing headings):** `--search "refresh token"`
- **Include hidden historical items when needed:** `--include-archived` (`Plan/` Implemented Archive) | `--include-completed-todo` (`- [x]` TODOs)

# Next Actions

1. Inspect applicable **`[MUST-READ]`** bodies (`Boundary/`, `Preferences/`, `always_read: true`) via `read_file` (short) or `--outline` → `--section` (long) before modifying code.
2. Pick only task-relevant bodies from active indexes or L0 outlines (read none if no topic matches); prefer `--outline` → `--section` for bodies > ~80 lines.
3. For any `[STALE: ...]` entry (`renamed old -> new`, `removed`, `modified`), verify against current source code before trusting it, and update `sources`/`verified_commit` when writing back.
