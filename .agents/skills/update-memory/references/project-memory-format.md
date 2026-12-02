# Project Memory Format and Maintenance Spec

Shared on-demand reference for `update-memory`, `collect_update_memory`, and `draft-long-term-plan`. Read only when writing to or restructuring `.project-memory/`.

## Directory and Fact Ownership

Fact memory consists of nine topics, each with one index-only `MEMORY.md` and scoped sub-topic `.md` bodies (never create catch-all bodies like `other`/`misc`/`basic`). `.project-memory/Plan/` uses the same layout for settled expected designs (see "Plan vs. Fact Split and Archiving" below).

- `Commands`: install, run, build, test, evaluate, deploy, and failure-recovery workflows.
- `Environment`: tools/versions, hardware, paths, environment variables, external services, and platform limits.
- `Documents`: index of user-owned non-code project documents stored anywhere in the repo; source bodies are read-only. Maintained by `collect-update-memory` only.
- `Target`: currently effective project purpose, scope, and acceptance criteria (intent, not implementation).
- `Design`: architecture, module responsibilities, collaboration model, and rationale of the code as it exists now.
- `Boundary`: behaviors to preserve, excluded scope, limits, quality floor, user-rejected designs, and confirmed "must not do" rules.
- `Preferences`: project-scoped agent working/writing/naming/commit preferences (cross-project preferences belong in user-level memory, never here).
- `Tools`: reusable helper scripts, visualizations, statistics, or data conversion tools.
- `Pitfalls`: reusable execution lessons confirmed during execution to carry recurrence risk (applicable scenarios, detection signals, root cause, avoidance steps).

Each fact keeps a single authoritative home and other topics cross-link it. Never store unsettled plans, open decisions, unimplemented designs, unapproved modification requests, tutorials, candidate options, temporary progress, change history, or usable credentials (passwords, tokens, private keys, cookies — record only variable names and secure setup methods).

## Evidence Rules

- **Declared facts (`Target`, `Boundary`, `Preferences`):** May be recorded immediately from explicit user statements/approval (no technical verification required).
- **Inferred `Preferences`/`Boundary`:** May be recorded as **inferred** (with brief conversational basis) when the same signal recurs consistently across separate task contexts without contrary correction; never infer from a single task, silence, or an unresolved option.
- **Implementation facts (`Design`, `Commands`, `Environment`, `Tools`):** Require evidence from current code, configuration, diffs, or verification; for modifications, wait for `post-verify`.
- **Intended designs (`Plan/`):** Require explicit user agreement (may be recorded before implementation).
- **Execution lessons (`Pitfalls/`):** Require a confirmed recurrence basis. Exclude one-off tool errors, transient network/env failures, non-transferable debugging logs, and pure change history. If a lesson also touches design or constraints, record those separately in their matching fact topics and cross-link.

## Index Rules and `#`–`######` Grouping

- Keep **one** `MEMORY.md` per topic directory (no nested sub-directory `MEMORY.md`). `MEMORY.md` may contain only Markdown headings (`#`–`######`), comments, and index bullets (`- [label](target) - ...`), with 1:1 correspondence to existing bodies and no broken/duplicate links.
- Keep each index line concise (target ≤ 150 chars; `validate_memory.py` warns above 200): state coverage, key objects, and read scenarios; omit volatile implementation details.
- **Required heading grouping:** Organize entries under clear `#`–`######` headings representing a **higher-level abstraction** than body headings (e.g. domains, subsystems, workflows), so L0 `MEMORY.md` outlines route every group accurately without truncation. Choose heading levels naturally (e.g. `# Project <Topic> (<Domain>): ...` or `## <Domain>`) and add deeper sub-levels only when genuinely necessary.

```md
# Project Design: current architecture

## Core Runtime

- [DB pooling](db-pooling.md) - Connection pool lifecycle; read when touching src/db/.

# Project Design (Auth): authentication module

- [JWT lifecycle](jwt-lifecycle.md) - Token issuance and verification; read when editing src/auth/.
```

- **Title & language preservation:** Never change the language existing memory files are written in; `sync-morrowmark` refreshes titles only on untouched empty/untitled templates.
- Land structural changes (create, delete, rename, move, split, merge) in the same change as `MEMORY.md`. If only body content changed and responsibilities did not, skip updating `MEMORY.md`.

## Body Structure, Frontmatter, and `[MUST-READ]` Constraints

- **`#`–`######` section headings:** Any non-trivial body (> ~40 lines) must organize content under clear `#`–`######` headings (adding sub-levels only when needed) so `read_index_memory.py --outline` and `--section` can navigate inside it without full-file loads.
- **`[MUST-READ]` constraints (no body inlining):** `Boundary/`, `Preferences/`, and bodies with `always_read: true` are flagged `[MUST-READ]` by `read_index_memory.py` rather than inlined, so agents read them progressively without overflowing context.
- **YAML frontmatter:** Required on code-derived facts (`Design`, `Commands`, `Environment`, `Tools`) whenever backed by repository files; optional on `Target`, `Boundary`, `Preferences`, and `Pitfalls`:

```yaml
---
sources: [src/auth/jwt.ts, src/auth/middleware.ts]
verified_commit: a1b2c3d
verified_at: 2026-11-26
always_read: false
---
```

  - `sources`: repo-relative file, directory, or glob paths backing the body (enables `--path`/`--changed` recall and `[STALE]` / rename / removal detection).
  - `verified_commit` / `verified_at`: commit SHA and date last verified against code.
  - `always_read`: optional boolean (`true` marks a body `[MUST-READ]` outside `Boundary/` and `Preferences/`).
  - For `Pitfalls/`, recording `sources` enables `[PITFALL-AUDIT]` as an **internal audit signal**: inspect whether the code change actually affects the pitfall's root cause, skip user alerts for minor/non-impacting edits, and notify the user **only** when the pitfall appears genuinely obsolete or invalidated.

## Sub-topic Naming Granularity

- Each child body must name a strictly narrower, independently retrievable subject than its parent topic (invalid: `Target/project-goals.md`, `Design/project-design.md`, `Commands/commands.md`; valid: `Design/sync-orchestration-and-agent-boundaries.md`).
- Never invent artificial narrow scopes just to satisfy naming; split only when the split criteria below support genuine subtopics, otherwise report that no narrower division is evident.
- File names, index labels, and purely structural headings may be narrowed to match actual content; never rewrite facts or settled designs to fit a title (report a conflict instead).

## Plan vs. Fact Split and Archiving

- `.project-memory/Plan/` holds only user-agreed expected designs (same single `MEMORY.md` + body layout, `#`–`######` headings, and topic-similarity rules). It is not a source of facts.
- Every design unit carries a heading status marker: `[ ]` not implemented, `[-]` in progress, `[x]` implemented and verified. Never delete an implemented entry; write the resulting verified fact into the matching fact topic (`Design/` for code design) via `update-memory`. Remove rejected/cancelled designs without writing facts.
- **When to archive a completed `Plan/` document (MUST):** Once **every** design unit in a `Plan/` body is `[x]` **and** its resulting facts are recorded in matching fact topics, move its `Plan/MEMORY.md` entry under `## Implemented Archive` while keeping the body file intact (hidden from routine reads unless `--include-archived`). Keep any document with `[ ]` or `[-]` units in the active section.
- `TODO/TODO.md` is user-maintained (main model edits only on explicit user request; `read_index_memory.py` hides `- [x]` lines unless `--include-completed-todo`).
- `update-memory` never edits `Plan/`, `Documents/`, `TODO/`, or `.project-script/`. `collect-update-memory` may repair `Plan/`'s structure/headings/archive index only, never its design content.

## Write, Split/Merge, and Initialization Decisions

1. Read the target topic's `MEMORY.md` and only relevant bodies (prefer `--outline` + `--section` for long bodies); never scan unrelated topics.
2. Prefer updating an existing body for the same object/workflow; create a new body only for a genuinely independent read scenario, workflow, or code path.
3. **Split/merge criteria:** Compare two candidates across 6 dimensions: main problem, core objects, inputs/outputs, execution stage/state, verification method, and triggering code changes.
   - **5–6 identical:** must merge.
   - **3–4 identical:** default to merge; split only if distinct read scenarios, entry/output/verification, independent evolution, or excessive length (~250–300+ lines) also hold.
   - **0–2 identical:** may be separate. Split bodies must be self-contained (never "shared flow + diff patch").
4. Fix any non-compliant format or ownership encountered while touching a topic and update its index.
5. **Initialization & Update:** When memory topics are empty templates, initialize code-derived topics (`Design`, `Commands`, `Environment`, `Tools` — `Tools` only if reusable scripts exist) from current code/config/scripts, and `Target`/`Boundary` only from explicit user statements or readable `Documents/` materials (never initialize `Plan/` from code; never create empty files). On updates, replace outdated facts from current evidence and refresh `verified_commit` / `verified_at`; never guess from filenames or stale docs.

## Deterministic Validation (MUST)

After any write or structural change to `.project-memory/`, run `scripts/validate_memory.py` under the current platform's `update-memory` Skill directory. Fix all `ERROR`s before finishing, and address actionable warnings such as `[PLAN-ARCHIVE]`, `[INDEX-GROUP]`, or `[METADATA]` when applicable.
