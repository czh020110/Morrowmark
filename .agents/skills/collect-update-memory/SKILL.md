---
name: collect-update-memory
description: Use only when the user asks for a staged or full project memory sync; delegates to the collect_update_memory agent.
---

# collect-update-memory

This is the orchestration entry for a "full memory sync"; use `update-memory` for everyday local facts.

## Execution Order

1. If the user also asks for a commit, defer `git-commit` until the memory agent's two phases complete. Otherwise create no commit.
2. Read the shared base-commit cache at `.project-memory/.cache/collect-update-memory-base-commit` (shared across coding clients and ignored by `.project-memory/.gitignore`). For backward compatibility, if that file does not exist yet, check the legacy `.cache/collect-update-memory-base-commit` under the current platform's `collect-update-memory` Skill directory and migrate its value to `.project-memory/.cache/collect-update-memory-base-commit`. If neither exists, initialize `.project-memory/.cache/collect-update-memory-base-commit` with the current HEAD and mark it "first run, no base", then compare against the current HEAD.
3. Read `git status --short` and pass only the base commit, current HEAD, and whether incremental commits or local uncommitted/untracked changes exist to the single `collect_update_memory` agent. Do not pass changed-file lists, facts, diffs or source-derived background. The agent must complete its memory-only structural phase before inspecting any code or diff.
4. The agent first audits and brings all memory topics into compliance with the shared format spec without changing body facts (organizing `#`–`######` index/body headings, keeping one `MEMORY.md` per topic, moving fully `[x]` `Plan/` entries under `## Implemented Archive`, and validating structure with `validate_memory.py --structure-only`). Only after that phase succeeds may it initialize empty topics (on `"first run, no base"`), reconcile `[STALE]` / `[STALE-RENAME]` / `[STALE-SOURCE]` / `[METADATA]` code-derived memories against current source code, sync incremental commits first, then local uncommitted/untracked changes, and evaluate any `[PITFALL-AUDIT]` signals (surfacing a pitfall to the user only when the code change genuinely appears to invalidate or obsolete it — skipping minor non-impacting edits). Even with no new commits, initialization (when empty), stale/metadata checks, and local-change checks cannot be skipped. Once the incremental or local stage succeeds, refresh `.project-memory/.cache/collect-update-memory-base-commit` to the current HEAD; do not refresh on failure. If a commit was requested, run `git-commit` after the agent succeeds and refresh the cache again to the new HEAD.
5. After the agent returns, relay to the user the actual modifications, index sync, incremental/local sync, validation results, and only those read-only `Pitfalls/` audit items assessed as genuinely obsolete or invalidated.

## Agent Boundaries

- Delegate only to `collect_update_memory`; do not switch to another agent; the skill itself does not scan or modify memory bodies.
- The agent may restructure memory topics and normalize formatting when the shared spec supports it (organizing `#`–`######` headings in `MEMORY.md` and bodies, keeping one `MEMORY.md` per topic, adding missing code-derived frontmatter metadata in phase two, and archiving fully `[x]` `Plan/` index entries under `## Implemented Archive`). Keep fact and design statements verbatim during phase one; file paths, index descriptions and structural headings may be adjusted to match their contents. Do not alter or delete `Plan/` designs, touch `TODO/`, `.project-script/`, code or configuration, create commits, or edit `Pitfalls/` facts (Phase 2 may only report read-only `Pitfalls/` staleness warnings assessed as genuinely obsolete).
- When there is no fact that needs persisting, the agent may return "no changes needed".
