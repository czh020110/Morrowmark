---
name: update-memory
description: Write eligible current-task memory entries according to the shared evidence and topic rules.
---

# update-memory

## Boundaries

- Executed by the main model directly; do not delegate to a subagent and do not create a git commit.
- Perform local updates only (assess current-task findings without scanning unrelated topics, repo history, or maintaining a pending list).
- Do not maintain `.project-memory/Plan/`, `.project-memory/Documents/`, `.project-memory/TODO/`, or `.project-script/`.
- Record only current facts and reusable execution lessons — never credentials, candidate options, one-off errors, transient failures, or change logs.

## Update Process

1. Check the finding against the evidence and exclusion rules in [project-memory-format.md](references/project-memory-format.md); if ineligible, stop without modifying files.
2. Pick the target topic (`Commands`, `Environment`, `Target`, `Design`, `Boundary`, `Preferences`, `Tools`, or `Pitfalls`), read its `MEMORY.md`, and inspect only relevant bodies (prefer `--outline` + `--section` for long bodies).
3. **Before the first write or any structural change**, read [project-memory-format.md](references/project-memory-format.md) and follow all topic ownership, `#`–`######` index/body grouping, frontmatter (`sources`, `verified_commit`, `verified_at`), naming, and split/merge rules. (If temporarily unreadable, at minimum keep one index-only `MEMORY.md` per topic, 1:1 index/body mapping, `#`–`######` headings, and single authoritative fact locations, and report the risk.)
4. Apply the update: prefer updating an existing body; create a new body only for a genuinely independent read scenario, updating `MEMORY.md` in the same change for any structural edit (create, move, split, merge, delete).
5. Run `python3 <skill-dir>/scripts/validate_memory.py` (under the current `update-memory` Skill directory) and fix all `ERROR`s before finishing. If `--check-stale` emits `[PITFALL-AUDIT]`, evaluate whether the code change affects the pitfall's root cause: skip alerting the user for minor/non-impacting edits (you may refresh its `verified_commit` or renamed `sources` if still valid), and notify the user only if the pitfall appears genuinely obsolete or invalidated.
