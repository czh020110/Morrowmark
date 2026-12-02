---
name: collect-update-memory
description: Use only when the user asks for a staged or full project memory sync; delegates to the collect_update_memory agent.
---

# collect-update-memory

Orchestration entry for a staged or full project memory sync; use `update-memory` for everyday local facts.

## Execution Order

1. If the user also requests a commit, defer `git-commit` until `collect_update_memory` succeeds; otherwise create no commit.
2. Read `.project-memory/.cache/collect-update-memory-base-commit` (shared across clients and ignored by `.project-memory/.gitignore`). If absent, check the legacy `.cache/collect-update-memory-base-commit` under the current platform's `collect-update-memory` Skill directory and migrate it; if neither exists, initialize `.project-memory/.cache/collect-update-memory-base-commit` to current `HEAD` and mark `"first run, no base"`.
3. Run `git status --short` and pass **only** the base commit, current `HEAD`, whether it is `"first run, no base"`, and whether incremental commits or local uncommitted/untracked changes exist to `collect_update_memory`. Do not pass changed-file lists, diffs, facts, or source background — the agent must finish its memory-only Phase 1 before inspecting code or diffs.
4. Wait for `collect_update_memory` to complete both phases (Phase 1 structure/format audit, then Phase 2 initialization/stale/incremental/local fact sync). Refresh `.project-memory/.cache/collect-update-memory-base-commit` to current `HEAD` only after Phase 2 succeeds (never on failure). If a commit was requested, run `git-commit` next and refresh the cache again to the new `HEAD`.
5. Relay the agent's modifications, index/validation results, incremental/local sync status, and any `Pitfalls/` items assessed as genuinely obsolete to the user.

## Boundaries

- Delegate only to `collect_update_memory`; this Skill does not scan or edit memory bodies itself.
- The agent may restructure memory and sync allowed facts per its spec, but never alters `Plan/` designs, edits `Pitfalls/`/`Preferences/` facts, touches `TODO/`, `.project-script/`, code, or config, or creates commits. When nothing needs persisting, it may return `"no changes needed"`.
