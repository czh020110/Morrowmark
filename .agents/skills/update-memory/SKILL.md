---
name: update-memory
description: Write eligible current-task memory entries according to the shared evidence and topic rules.
---

# update-memory

## Write Scope

- When invoked under an `AGENTS.md` memory rule, assess the relevant information in the current task and write it in the same pass if eligible. Do not maintain a pending list or search unrelated history. Use the shared format reference for evidence, exclusions, topic ownership and placement.

## Boundaries

- Executed by the main model personally; do not call a subagent, and do not create a git commit.
- Do local updates only; do not scan the whole project or read unrelated topics.
- Do not maintain `.project-memory/Plan/`, `.project-script/` or `.project-memory/Documents/`; the design the project is meant to have belongs to `draft-long-term-plan` and `design-alignment`, verification scripts to `post-verify`, and user document indexes to `collect-update-memory`.
- Write only current facts and reusable execution lessons; do not write passwords, tokens, private keys, cookies, candidate options, one-off tool errors, transient failures or change logs.

## `.project-memory/` File Responsibilities

- Each topic directory has **one** `MEMORY.md` that only indexes and routes reads; it never holds fact bodies; index links must point to existing sub-topic files and stay concise (target ≤ 150 chars per line).
- **Group index entries with `#`–`######` headings:** Always place entries in `MEMORY.md` under clear `#`–`######` grouping headings representing a higher-level abstraction than body headings (so L0 `MEMORY.md` outlines route accurately). Add deeper heading sub-levels only when genuinely necessary; do not create nested sub-directory `MEMORY.md` files.
- Sub-topic `.md` files in each topic directory record only current facts or reusable execution lessons within that topic's scope, and each fact keeps a single authoritative location.
- Non-trivial bodies (> ~40 lines) organize content under clear `#`–`######` Markdown headings (adding deeper sub-levels only when necessary) so `read_index_memory.py --outline` can index inside the file and `--section` can load sections on demand.

## Update Process

1. Check the relevant statement or completed-work finding against the shared memory format's evidence and exclusion rules; if it does not qualify, stop without writing.
2. Decide which topic the fact belongs to: `Commands`, `Environment`, `Target`, `Design`, `Boundary`, `Preferences`, `Tools` or `Pitfalls`.
3. Read that topic's `MEMORY.md` index and inspect only the relevant bodies (prefer `--outline` + `--section` for long bodies); do not read unrelated topics.
4. **Before the first write or any structural change**, read [project-memory-format.md](references/project-memory-format.md) and follow its fact ownership, heading grouping, frontmatter, indexing and split rules.
   If the reference file is temporarily not visible, at minimum keep this: one `MEMORY.md` per topic containing only headings and index links, bodies and indexes one-to-one, bodies organized with `#`–`######` headings, and each fact in a single authoritative location; continue with the existing format and state the risk in the result.
5. Follow the shared format spec's evidence, placement and naming rules:
   - Prefer updating an existing body; create a new one only when a reader would fetch it on its own rather than as part of an existing body, and place its index entry under an appropriate `#`–`######` group heading in `MEMORY.md` in the same change.
   - For code-derived facts (`Design`, `Commands`, `Environment`, `Tools`), record lightweight YAML frontmatter (`sources`, `verified_commit`, `verified_at`) so staleness, rename tracking, and path-based recall work automatically.
   - Keep `Boundary` and `Preferences` entries well-organized (`[MUST-READ]` topics); set `always_read: true` in frontmatter only for critical cross-task constraints outside those two topics.
6. If a body is moved, split, merged or deleted, update its `MEMORY.md` (and regroup headings if needed) in the same change. When only the content changed and responsibilities did not, the index does not need updating.
7. After modifying any file under `.project-memory/`, run `python3 <skill-dir>/scripts/validate_memory.py` (under the current `update-memory` Skill directory) to deterministically verify 1:1 index correspondence, links, heading grouping, index/body budgets, frontmatter metadata, `#`–`######` outlines, and secret scanning. Fix all reported `ERROR`s before finishing. If `--check-stale` emits a `[PITFALL-AUDIT]` warning, evaluate whether the code change actually affects that pitfall's root cause: do **not** alert the user for minor or non-impacting edits (you may refresh its `verified_commit` or renamed `sources` if verified still valid); notify the user only when the pitfall appears genuinely obsolete or invalidated. If there is no fact to write, do not modify files.

## Memory Topic Routing

Topic ownership, per-topic content rules, the detailed format, split/merge conditions, frontmatter fields and initialization rules are all defined in `references/project-memory-format.md` — read it and follow it; do not restate those rules here.
