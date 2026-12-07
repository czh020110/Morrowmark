# Morrowmark Project Usage Guide

This guide explains Morrowmark, how to install and sync it, and which Skills and Agents the repository provides. Read it only after a first-time installation of `sync-morrowmark` or when the user asks how to use the project. Do not read it during routine project syncs.

## 1. What Is Morrowmark?

Morrowmark is a configuration template for coding agents. It brings reusable Skills, Agents, project prompts, and project-memory workflows into target repositories. It supports Codex, Cursor, GitHub Copilot, Antigravity, ZCode, Claude Code, CodeBuddy, WorkBuddy, and OpenCode.

`sync-morrowmark` is the user-level entry Skill. Installing it does not initialize the current project. Install or update project configuration by running the sync script from the target repository root.

## 2. Install the Skill and Initialize a Project

### Install the global entry Skill

Install it from GitHub with Vercel's Skills CLI:

```bash
npx skills add czh020110/morrowmark@sync-morrowmark --global
```

The `@sync-morrowmark` suffix selects this entry Skill directly. `--global` installs it into the current client's global Skill directory.

Use the Skills CLI for installation so the global source is registered for updates. Manually copied Skill directories are not covered by the CLI update lock. Before every project sync, the Skill updates its registered source with `npx skills update --global sync-morrowmark`.

Installing the Skill for the first time is separate from initializing a project. After confirming a first-time installation, the Agent may briefly explain this guide and ask whether the user wants to initialize the current project. Do not sync a project without the user's request.

### Initialize or update a target repository

Invoke the globally installed Skill while the target repository is open. It updates its registered global source first, then runs the bundled script with the target repository as its working directory. If Skills CLI does not recognize the current client, the Skill links that client's global Skill path to the CLI-managed source.

For a manual project sync, first update the global Skill, keep the target repository as the working directory, then run the script from the global Skill path. On the first sync (or when switching editions), pass `main` (local memory) or `linear` (Linear sync); `sync.sh` saves the choice in `.project-memory/.cache/sync-morrowmark-branch`, so later syncs can omit the branch argument. For Codex:

```bash
bash "$HOME/.agents/skills/sync-morrowmark/scripts/sync.sh" codex main
```

Replace `codex` with the target client:

| Argument | Client |
| --- | --- |
| `codex` | Codex |
| `zcode` | ZCode |
| `claude` | Claude Code |
| `codebuddy` | CodeBuddy |
| `workbuddy` | WorkBuddy international edition |
| `workbuddy-cn` | WorkBuddy domestic edition |
| `opencode` | OpenCode |
| `cursor` | Cursor |
| `github-copilot` | GitHub Copilot |
| `antigravity` | Google Antigravity App (2.0) / IDE |
| `antigravity-cli` | Google Antigravity CLI (`agy`; shares `.agents/` layout with CLI-native agent tool names) |

The script fetches project configuration from the configured template remote into a temporary directory and generates the client-specific configuration. It does not update or replace the global entry Skill. The Skill CLI update and project configuration sync are separate operations.

## 3. What the Sync Changes

- The source files are in `.codex/agents/` and `.agents/skills/`. Do not edit generated client directories directly; edit the template sources and sync again.
- Codex uses the source directories. Other clients receive native project agent files where required. Cursor and GitHub Copilot share project Skills in `.agents/skills/`, with agents in `.cursor/agents/` and `.github/agents/`; Antigravity App and Antigravity CLI use `.agents/skills/` and `.agents/agents/` (emitting surface-matched tool names in `agent.md`). WorkBuddy project-level configuration is written to `.codebuddy/`. Globally, Antigravity App (2.0) reads `~/.gemini/config/skills/` (or `~/.gemini/config/skills.json`), Antigravity IDE reads `~/.gemini/antigravity/skills/` and `~/.gemini/config/skills/`, and Antigravity CLI reads `~/.gemini/antigravity-cli/skills/`.
- Model IDs are not copied between different provider namespaces. Each generated agent uses a native platform default or inheritance where no safe model mapping exists; a later sync preserves existing target-side model and reasoning settings independently.
- Sync adds missing project-memory and verification-script templates and refreshes titles on untouched empty memory templates while preserving customized or non-English titles and existing memory bodies.
- `AGENTS.md` and Claude Code's `CLAUDE.md` preserve user-authored prompts. When a file has the `sync-morrowmark:custom-prompts` marker, content at and below the marker is kept. If an existing file has no marker, its content is adopted below the marker.
- Project configuration directories are added to `.gitignore`. To share project memory across clones, use `sync-project-memory` instead of committing generated directories.

## 4. Project-Memory Directories

`.project-memory/` uses a unified Markdown `#`–`######` outline and section-loading layout across both topic indexes and bodies. Each topic keeps one `MEMORY.md` grouped with `#`–`######` headings (higher-level than body headings). At session start, `read_index_memory.py` declares `[MUST-READ]` constraints (`Boundary/`, `Preferences/`, and `always_read: true` entries — without inlining body text), shows active topic indexes (or automatically switches to L0, printing the complete `#`–`######` heading outline of every populated `MEMORY.md` with `--section`/`--topics`/`--query`/`--path`/`--changed` drill-down when indexes exceed `--max-bytes`), and hides archived implemented `Plan/` entries by default. For long bodies, use `--outline <file>` to inspect `#`–`######` sections with line ranges, then `--section <file> <heading>` to read only the needed section. After writes or structural edits, run `validate_memory.py` to check 1:1 index mapping, links, heading grouping, metadata completeness, budgets, secret leaks, and `[PLAN-ARCHIVE]` / rename-aware staleness notices.

All supported clients share this same `.project-memory/` directory and `.project-memory/.cache/` (for sync config and incremental baselines, excluded via `.project-memory/.gitignore`). Existing memory does not need to be migrated when switching clients. Run `sync-morrowmark` for the target client to generate or update its memory-loading instructions; the memory files remain shared, while the client-specific configuration changes.

| Directory | Purpose |
| --- | --- |
| `Target/` | Project purpose, scope, and acceptance criteria. |
| `Design/` | Current implementation, architecture, and design rationale. |
| `Plan/` | Settled future designs; mark an item complete only after implementation and verification. |
| `Boundary/` | Behaviors to preserve, exclusions, and constraints. |
| `Preferences/` | Project-specific working and communication preferences. |
| `Commands/` | Install, run, build, test, deploy, and recovery commands. |
| `Environment/` | Tool versions, paths, external services, and platform limits. |
| `Documents/` | Index of user-maintained project documents; referenced document bodies are read-only. |
| `Tools/` | Reusable scripts, visualizations, and data-conversion tools. |
| `Pitfalls/` | Reusable lessons, detection signals, and ways to avoid recurring issues. |

User backlog and task tracking live in Linear via Linear MCP (`Backlog` for user-maintained items, `In Progress` for active tasks, `Done` via `post-verify`; `handoff` posts timeline comments to linked Issues). `.project-memory/` (`Documents/` and `Plan/` included) stays local.

`.project-script/` holds reusable verification scripts. Its index is `.project-script/MEMORY.md`. Run `post-verify` after project modifications.

## 5. Skills in This Repository

### Skills users can request

| Skill | Purpose |
| --- | --- |
| `sync-morrowmark` | Install or update project Agents, Skills, and templates. |
| `draft-long-term-plan` | Create or extend settled project designs when the user explicitly asks. |
| `collect-update-memory` | Reconcile project memory with a range of commits or local changes when the user asks. |
| `sync-project-memory` | Check, pull, or push project memory through a separate remote repository. |
| `git-commit` | Group, verify, and commit changes when the user asks for a commit. |
| `handoff` | Prepare a continuation prompt for another session. |

### Skills used by the Agent as needed

| Skill | Purpose |
| --- | --- |
| `read-index-memory` | Read memory indexes at task start and locate relevant bodies. |
| `design-alignment` | Settle new designs or conflicts with existing designs with the user. |
| `docs-research` | Research multiple or complex external technical-documentation questions. |
| `post-verify` | Run final checks after modifications. |
| `update-memory` | Record eligible, confirmed current facts. |

Users can request a Skill by name. The Agent may also invoke a Skill when its purpose matches the task. Linear `Backlog` issues, user-maintained documents, and unsettled designs each have their own boundaries; memory sync does not mean rewriting all project materials.

## 6. Agents in This Repository

These subagents are delegated work by the main Agent and normally do not need to be named by the user (generated non-Codex platforms use hyphenated names `collect-update-memory` and `docs-research`):

| Agent | Purpose |
| --- | --- |
| `collect_update_memory` | When the user requests a full or staged memory sync, audit memory structure and sync eligible implemented facts while protecting designs in `Plan/`. |
| `docs_research` | Look up external technical documentation and return sourced findings without inspecting local project code. |

## 7. Common Workflows

- **Initialize or update project configuration:** Invoke the globally installed `sync-morrowmark` Skill while the target repository is open; it updates the global Skill first and then runs the project sync script.
- **Finish a code change:** Follow the project's workflow, then run `post-verify` after modifications.
- **Plan an unimplemented design:** Use `draft-long-term-plan` when the user explicitly asks. Use `design-alignment` to settle a new design or a conflict with an existing one. `Plan/` stores only agreed designs.
- **Run a full memory sync:** Request `collect-update-memory` after pulling remote updates, when several commits or code changes have accumulated, when you add new documents/materials, when the memory-topic structure needs reorganization, or when you want a comprehensive review. It audits and restructures the layout first, then syncs eligible facts from commits since its saved base and the local working tree. It does not fetch remote data: pull code changes first, and use `sync-project-memory pull` for a separate team-memory repository.
- **Share project memory with a team:** First configure the separate memory repository with `sync-project-memory config <memory-repository-url>` and use the same URL across clones. Then use `info` to check status, `pull` to fetch, or `push` to publish. With no direction, the Skill checks status and recommends an action before asking to make changes. Conflicts stop for manual resolution.
- **Commit changes:** Commit only when the user explicitly asks, using `git-commit`.

The full-sync agent updates fact content only when the allowed evidence supports a real, relevant change. `Design/`, `Commands/`, `Environment/`, and `Tools/` use current code, scripts, and configuration as evidence. `Target/` and `Boundary/` use only the bodies of non-code materials indexed in `Documents/`. The agent does not update fact content in `Preferences/`, `Plan/`, or `Pitfalls/`. It may restructure topic layout and indexes while preserving all fact bodies during that phase; `Plan/` designs remain verbatim and `Documents/` source bodies remain read-only.

## 8. Questions That Need More Detail

This guide is an introduction, not a substitute for the implementation. If the user asks about a specific rule, file-replacement behavior, or client difference, inspect the latest configured Morrowmark template source. Read the relevant `AGENTS.md`, `.codex/agents/*.toml`, `.agents/skills/<skill>/SKILL.md`, Skill resources, or scripts under `sync-morrowmark/scripts/`. Use the current source as the authority. If the remote is unavailable, say so and inspect the available local copy.
