# Project Memory and Workflow Constraints

This repository's long-term project memory lives in `.project-memory/`. Memory uses an "index + chunked body" layout: each topic's `MEMORY.md` only routes, and fact bodies are read on demand. Task tracking and the user backlog live in Linear via Linear MCP.

## Task Routing

- At the start of a new session, use `read-index-memory` to load `[MUST-READ]` global constraint declarations (`Boundary`/`Preferences`) and active topic indexes (or L0 `MEMORY.md` outlines when large). Query Linear Issues via Linear MCP when checking backlog items or tracking a modification task. Within the same session, reuse the loaded index/outline for follow-up tasks unless `.project-memory/` changed, was synced, or context compaction dropped it.
- Read applicable `[MUST-READ]` bodies and task-relevant bodies on demand; for long bodies (> ~80 lines), inspect their `#`–`######` outline first and load only the needed section. When touching an area designed but not built yet, also read that `.project-memory/Plan/` body.
- Pure consultation, code review, or external research skips the modification loop; the memory-reading, documentation-lookup, and output constraints still apply.
- Adding, fixing, refactoring, configuration, tests, docs, or prompt syncs are "modification tasks" and follow the loop below.

## Staged Skill Loading

Determine the next concrete action and load only the skill required for that action; never preload a skill merely because it is named here:

- `read-index-memory`: at new-session start (or after memory change/sync/compaction).
- `design-alignment`: only when a new/changed design needs user agreement or a design conflict must be resolved before coding.
- `docs-research` / `collect-update-memory` / `draft-long-term-plan` / `git-commit`: only when their specific trigger condition is met.
- `post-verify`: only after all edits of a modification task are complete.
- `update-memory`: immediately when a durable preference/boundary becomes clear, and once after `post-verify` passes for the final memory review.

## Memory Capture

- **Immediate capture (all tasks):** Trigger `update-memory` as soon as a durable project goal, scope, preference, or boundary is explicitly stated — or when a consistent implicit project preference/boundary recurs across separate task contexts without contrary correction (`update-memory` handles its inference label). Do not wait for task completion or technical verification.
- **Post-verification review:** Immediately after `post-verify` passes, perform one final memory review before delivery for implementation-derived facts, conflicts with existing memory, and execution lessons with confirmed recurrence risk and reusable conditions; record eligible findings with `update-memory`.
- Never record temporary progress, unresolved proposals, or unsupported technical claims.

## Modification Task Loop (MUST)

1. **Before modifying:** Read the relevant `.project-memory/` bodies to confirm boundaries, target, design, and constraints; identify the entry point, callers/callees, affected data/state flow, and verification methods. Reuse or create a Linear Issue for the task and set its state to `In Progress`.
2. **Execution:**
   - Use `update_plan` only when a task has more than three interdependent steps, multiple independent decisions, or complex decomposition; update it as steps complete.
   - Follow the Documentation Lookup Boundary for external docs and version-sensitive changes.
   - Reuse existing implementations and conventions; make the smallest change that works; prefer the standard library or existing dependencies; do not refactor unrelated code, drop requirements, or alter unrequested behavior.
   - Keep working on complex tasks until implemented, checked, fixed, and verified; do not stop at a first draft unless a safety boundary needs a user decision.
3. **Verification:** Run `post-verify` after every completed modification task (including config, templates, docs, and prompts).
4. **Memory consolidation:** Complete the post-verification review under `Memory Capture` before delivery.

## Linear Workflow

- **Team & Project scope:** Teams may be shared across people and repositories using the same workflow. When this repository's Linear `Project` (and `Team`) is not yet recorded below `<!-- sync-morrowmark:custom-prompts -->` in `AGENTS.md`, record the confirmed binding there once resolved so later sessions reuse it without searching. Create a `Project` only when a group of issues shares a concrete deliverable (e.g., a release); standalone fixes live directly as Team Issues.
- **Project overview vs. delivery scope:** Keep a Project's `summary` and `description` concise to introduce the project itself. Record individual delivery scope in Issues (and multi-issue phase deliverables in Milestones). Long-term project goals, scope, and acceptance criteria stay in `.project-memory/Target/`.
- **Issue granularity & states:** Track each independently deliverable or verifiable modification task as one Issue; put fine-grained steps in a description checklist, and split into Sub-issues only when a separate owner, schedule, or dependency is needed. States: `Backlog` (user-maintained default), `In Progress` (active task), `Done` (closed via `post-verify`).
- **Milestones:** Create a `Milestone` only when multiple Issues jointly support a phase deliverable; state stage deliverables and acceptance criteria, link the supporting Issues, and set `targetDate` only once confirmed.
- **Status Updates:** Post a Project `Status Update` (`save_status_update`) only when others need overall progress visibility (stage outcomes, risks, next steps); use Issue states and comments for routine progress.

## Code and Configuration Update Rules

- Locate the root cause first; reuse rather than add abstractions. Logic with branches or side effects must have a runnable check.
- Never omit error handling, security, accessibility, data-loss protection, or needed docs; UI must not sacrifice completeness for "conciseness".
- Before changing a public interface, data model, configuration, or state flow, check every reference and caller; fix a shared function once at its common route.
- State the source, consumer, and default behavior of new fields; confirm nothing uses an item before deleting or renaming it.
- Comments explain why, not what; after a migration, removal, or refactor, keep only final-state explanations with no old-version narrative or names like `*_no_foo`.
- Remove unused code, exports, and branches completely unless the user asks to keep them.
- Add a new dependency only when the standard library and existing dependencies are insufficient.
- Confirm first for permissions, payments, deletion, publishing, external service writes (routine Linear Issue updates required by `Linear Workflow`, `post-verify`, and `handoff` are pre-authorized; still confirm before deleting Linear items, posting stakeholder-facing Status Updates, or writing to an unconfirmed Team), or other high-risk actions; never include keys, tokens, accounts, or cookies in examples.
- Do not implement unrequested long-term goals in one change; every step must produce a verifiable stage result.

## Documentation Lookup Boundary (MUST)

For external libraries, frameworks, SDKs, CLIs, APIs, cloud services, or version behavior, never implement from memory when details are uncertain or possibly outdated, an upgrade/migration/deprecation or initialization/tool-invocation change is involved, or the user asks to search or verify. Check official documentation first; look up one or two interfaces directly, and use `docs-research` for three or more or a complex migration.

## Git Commits

Commit only when the user explicitly asks to commit/save changes, using `git-commit`.

## Backlog, Plan, and Completion Boundaries

- The user's request sets the completion standard; the default delivery is "result implemented, critical path checked, verification evidence recorded, remaining risks stated".
- `update_plan` tracks only current-task steps and does not write or replace memory or Linear Issues. Always write `.project-memory/Plan/` in full, never a bare `Plan`.
- Modify Linear `Backlog` issues only on explicit request. If asked to continue backlog/TODOs without naming an item, inspect Linear `Backlog` issues and `.project-memory/Plan/`, recommend one, and ask.
- Trigger `design-alignment` before implementation when a design is new/changed and needs user agreement, conflicts with current code/design/constraints/`.project-memory/Plan/`, or looks wrong, risky, or infeasible. Recording a boundary/preference alone, mechanical choices, or implementing a settled design do not trigger it.
- `.project-memory/Plan/` records only settled designs (including unbuilt parts), never candidates or open decisions. Use `draft-long-term-plan` or `collect-update-memory` only on explicit request. `update-memory` does not edit `.project-memory/Plan/`; `collect-update-memory` repairs structure only, never designs.
- Mark each Plan unit `[ ]` (not implemented), `[-]` (in progress), or `[x]` (implemented and verified). Keep implemented entries and record resulting facts in the matching topic (`Design` for code design) after verification. Once **every** design unit in a `Plan/` body is `[x]` and its facts are recorded, move its `Plan/MEMORY.md` entry under `## Implemented Archive` without deleting the body. Remove rejected or cancelled designs without writing a fact.

---

<!-- sync-morrowmark:custom-prompts -->

**Add custom prompts below this note.** Everything above it is managed and replaced on every sync — do not edit or delete it.

---
