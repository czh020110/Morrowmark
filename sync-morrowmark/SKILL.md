---
name: sync-morrowmark
description: Use when the user asks to sync base project config or config is found missing; initializes and updates project agents, skills and templates.
---

# sync-morrowmark

Template source: [Morrowmark/sync-morrowmark](https://github.com/czh020110/Morrowmark/tree/main/sync-morrowmark).

Morrowmark is a cross-platform configuration template that helps coding agents use shared project instructions, Skills, Agents, and durable project memory.

`sync-morrowmark` is installed in the current client's global Skill directory. Before a project sync, update this registered Skill with the Skills CLI; then use its script to fetch and apply the selected platform's project configuration, including memory-loading instructions. The script adds shared project-memory templates while preserving existing memory content.

## Conditional Project Onboarding

The full Morrowmark user guide is `references/PROJECT_USAGE.md`. Read it only in either of these cases:

- This is the first successful installation of `sync-morrowmark` for the current user/client. If you are performing the installation, check the destination first; after installing into a location where the skill was absent, read the guide and briefly explain what Morrowmark does and how to initialize a project. If the installation happened outside this conversation, treat it as first-time only when the user says it is; when prior installation state is unknown, do not infer a first install.
- The user asks how to use Morrowmark, or asks which skills or agents it provides.

An existing installation being updated, repaired, or synchronized is not a first installation. A project configuration sync is never a first installation. Do not read or summarize the guide during routine syncs.

When a follow-up asks for details beyond the guide, inspect the latest configured Morrowmark template source and answer from the relevant prompt and code. Start with `AGENTS.md`, `.codex/agents/*.toml`, `.agents/skills/<skill>/SKILL.md` and its referenced files, then inspect only the relevant scripts under `sync-morrowmark/scripts/`. Do not treat this guide as a substitute for the current implementation.

## Routine Sync Execution

When the user directly requests a sync or explicitly invokes this Skill to sync, that authorizes the current project sync. If the Skill is used only because missing configuration was discovered during another task, ask before initializing or updating the project.

Before every requested project sync:

1. Run `npx skills update --global sync-morrowmark`. This Skill is already registered with the CLI; do not perform a separate registration check. If it reports that the Skill is current, continue. If the update fails, stop before changing project configuration.
2. Resolve the current client and its Skills CLI agent ID. Use `codex`, `zcode`, `codebuddy`, `opencode`, `cursor`, `github-copilot`, `antigravity`, or `antigravity-cli`; map Morrowmark's `claude` argument to `claude-code`. Check support and the installed path with `npx skills list --global --agent <agent-id> --json`. A successful response that includes `sync-morrowmark` for the current agent means the CLI manages that location. An `Invalid agents` result means the client is not supported by this CLI; a valid agent with no `sync-morrowmark` entry also needs a platform link. Note that Skills CLI currently installs `--agent antigravity` into `~/.gemini/antigravity/skills/` (the IDE/legacy path), whereas **Antigravity App (2.0)** discovers global skills in `~/.gemini/config/skills/` (or directories listed in `~/.gemini/config/skills.json`, such as `~/.agents/skills/`).
3. For an unsupported or unlinked client — including **Antigravity App (2.0)** when `~/.gemini/config/skills/sync-morrowmark/` is not present and `~/.gemini/config/skills.json` does not already include the CLI-managed parent directory — run `npx skills list --global --json` and use the `path` for `sync-morrowmark` as the CLI-managed source. Link the current client's global Skill path to that source. WorkBuddy and WorkBuddy CN currently use the IDs `workbuddy` and `workbuddy-cn`, which the CLI does not recognize; their global paths are `~/.workbuddy-ai/skills/sync-morrowmark/` and `~/.workbuddy/skills/sync-morrowmark/`. For Antigravity App (2.0), that target path is `~/.gemini/config/skills/sync-morrowmark/`. Create a symlink when the destination is missing or already a symlink. Never replace a real directory; report that conflict and stop if one is present.
4. Re-read `SKILL.md` from the CLI-managed source after updating. Keep the target repository as the working directory and run `scripts/sync.sh` from that updated source with the matching project platform argument.

Do not invoke `read-index-memory`, inspect project-memory files, or pre-read the sync script for a routine project sync. Do not invoke `post-verify` or `update-memory` after a successful run; the script's exit status and output are the completion check. If it fails or reports an unsafe overwrite conflict, inspect only the affected path. This exception does not apply when editing or debugging this Skill or its script.

## Single Source

- Agent source: `.codex/agents/*.toml` in the template repo, where `developer_instructions` is the only prompt body.
- Skill source: `.agents/skills/<skill>/SKILL.md` in the template repo, plus its `scripts/`, `references/` and other resources.
- Target platform directories are generated by this Skill. Agent prompts are shared from the Codex source; the generator adapts configuration formats, file names, supported permissions and platform tool names. Skills stay in the shared source format, with the known planning, question and generated subagent names translated where a target platform uses different names.
- Model IDs are not copied between different provider namespaces. When no safe native mapping exists, generated agents use the platform default or inherit the parent model; any existing target-side model and reasoning settings are kept independently on later syncs.

## Usage

1. Install and register the global entry Skill with `npx skills add czh020110/morrowmark@sync-morrowmark --global`. Select a supported client if the CLI prompts. The client directories below are the CLI destinations or compatibility-link targets for platforms or surfaces it does not directly target:
   - Codex/ZCode: `~/.agents/skills/sync-morrowmark/`
   - Cursor: `~/.cursor/skills/sync-morrowmark/`
   - GitHub Copilot: `~/.copilot/skills/sync-morrowmark/`
   - Antigravity App (2.0): `~/.gemini/config/skills/sync-morrowmark/` (or registered via `~/.gemini/config/skills.json`; Skills CLI currently writes `--agent antigravity` to `~/.gemini/antigravity/skills/`)
   - Antigravity IDE: `~/.gemini/antigravity/skills/sync-morrowmark/` (also supports `~/.gemini/config/skills/`)
   - Antigravity CLI: `~/.gemini/antigravity-cli/skills/sync-morrowmark/`
   - Claude Code: `~/.claude/skills/sync-morrowmark/`
   - CodeBuddy (domestic build): `~/.codebuddy/skills/sync-morrowmark/`
   - WorkBuddy international: `~/.workbuddy-ai/skills/sync-morrowmark/`
   - WorkBuddy domestic: `~/.workbuddy/skills/sync-morrowmark/`
   - OpenCode: `~/.agents/skills/sync-morrowmark/` (OpenCode reads that directory natively, no symlink needed)

   The Skills CLI owns the global source and its update lock. Do not manually copy an independent source.
2. After installation, ask whether to initialize or update the open target repository and wait for confirmation before syncing.
3. Determine the client and pass the platform argument: `codex`, `zcode`, `claude`, `codebuddy`, `workbuddy`, `workbuddy-cn`, `opencode`, `cursor`, `github-copilot`, `antigravity`, or `antigravity-cli`. Use `antigravity` for Antigravity App (2.0) and `antigravity-cli` for Antigravity CLI (`agy`) so generated subagent tool names match that surface. Capitalized and `--`-prefixed spellings are also accepted, as are `copilot`, `workbuddy-ai` (international), and `workbuddy-domestic` (domestic).
4. **Run the requested project sync, then report.** First complete the update and platform-link steps in "Routine Sync Execution". Keep the target repository as the working directory and invoke `scripts/sync.sh` from the updated CLI-managed Skill source with the selected platform argument.
   1. Run the sync. The script handles the prompt file by itself — `AGENTS.md` on every platform, plus `CLAUDE.md` on `claude`:
      - no such file yet → the template is written whole;
      - a file that already carries `<!-- sync-morrowmark:custom-prompts -->` → everything strictly above the marker is replaced from the source, and the marker with everything below it is kept;
      - a file with **no** marker → the whole file is taken to be the project's own prompts and is moved below the marker, under the template's custom-prompt note, so none of it is overwritten. The script reports this as `adopted`.
   2. A successful sync is routine: do not re-read the custom prompt region, offer memory migration, or ask for another decision. A marker-less file is adopted automatically because the script preserves its full content.
   3. If the script fails or a target presents an overwrite risk outside these deterministic rules, inspect only the affected path and stop before any unsafe write. Ask the user only when no safe automatic handling is available.
   4. Report the sync scope, changed files and any adoption or failure result. Move project facts into `.project-memory/` only in a separate task when the user explicitly requests it.
   5. After the first successful project initialization, remind the user to run `collect-update-memory` for a full initial memory sync. Do not invoke it automatically.

**Global source and platform links**: `npx skills update --global sync-morrowmark` updates the registered source. For a client the Skills CLI does not recognize, use the path reported by `npx skills list --global --json` as the source and link the client's global Skill path to it. Keep the source managed by the CLI so future updates continue to use the registered repository.

`codebuddy`, `workbuddy` and `workbuddy-cn` are three separate targets with different **user-level** skill directories (see the table in step 1). At the **project** level, `workbuddy` and `workbuddy-cn` share CodeBuddy's `.codebuddy/` layout with `codebuddy`. Cursor and GitHub Copilot use `.agents/skills/` for Skills and their own agent directories; Antigravity App and Antigravity CLI share `.agents/skills/` and `.agents/agents/` while emitting surface-specific native tool allowlists in `agent.md`. Picking the wrong WorkBuddy target fails silently rather than erroring.

The global Skill update and project configuration sync are separate operations. The Skills CLI updates the global entry Skill; `scripts/sync.sh` fetches the configured project template into a temporary directory and applies project configuration. If a network issue prevents cloning the GitHub template, retry the download using a mirror or acceleration source. The project script does not replace or re-execute the global Skill.

## Context7 MCP

Context7 is not written into project-level configuration files. When configuring a project with this Skill, first check the current client's global MCP configuration: reuse an existing `context7` server; if there is none, prefer configuring it in the current client's global config and do not change project config. The configuration definition is below, converted equivalently into each client's native format:

```json
{
  "mcp": {
    "servers": {
      "context7": {
        "type": "stdio",
        "command": "npx",
        "args": ["-y", "@upstash/context7-mcp"]
      }
    }
  }
}
```

If the global configuration is not writable or the current client does not support automatic configuration, explain the reason and ask the user to handle it; do not fall back to project-level MCP configuration. On Antigravity, `~/.gemini/config/mcp_config.json` uses `"mcpServers"` as its root object (for example `"context7": { "command": "npx", "args": ["-y", "@upstash/context7-mcp"] }` or `"serverUrl": "https://mcp.context7.com/mcp"`), or the Context7 Marketplace plugin can be enabled directly.

## Generation Scope

- `codex`: syncs the Codex source directory itself and preserves existing `model` and `model_reasoning_effort` values in same-named agent TOML files.
- `zcode`: generates `.zcode/agents/` from the Codex agent source and maps `model` / `thoughtLevel`; current ZCode docs describe these settings for user-level agents only, so project-level agent loading remains unconfirmed. Skills use the shared `.agents/skills/` source.
- `claude`: generates `.claude/agents/` (with `disallowedTools: Edit, Write, Bash, NotebookEdit` on `docs-research` so it stays read-only while inheriting `WebSearch`, `WebFetch`, `ToolSearch`, and `context7` MCP tools) and `.claude/skills/` from the Codex source, and generates `CLAUDE.md` per the rules using `TaskCreate/TaskUpdate` and `AskUserQuestion`.
- `codebuddy`: generates `.codebuddy/agents/` (mapping `effort` from `minimal`/`low`/`medium`/`high`/`xhigh`/`max`, and using `disallowedTools: Edit, Write, Bash` on `docs-research` so it inherits `WebSearch`, `WebFetch`, and `context7` MCP tools) and `.codebuddy/skills/` from the Codex source, copying only resources usable by CodeBuddy. It leaves project-agent model selection to CodeBuddy unless the target agent already has a model setting.
- `workbuddy`: generates `.codebuddy/agents/` (using `disallowedTools: Edit, Write, Bash` on `docs-research`) and `.codebuddy/skills/`. WorkBuddy reuses CodeBuddy Code's workspace layout, so **project-level** config always lives in `.codebuddy/`, while its **user-level** directory is `~/.workbuddy-ai/` (international) or `~/.workbuddy/` (domestic) — do not put project config under either of those. It does not synthesize undocumented model or effort fields.
- `workbuddy-cn`: same as `workbuddy`, for the domestic build.
- `opencode`: generates `.opencode/agents/` (adding V2 `permissions` to deny `edit` and `shell` on `docs-research`) and `.opencode/skills/` from the Codex source, adapts `AGENTS.md` to task-checklist wording and `question`, and preserves target `model` (`#variant`) / `request` settings rather than emitting `request.body.reasoningEffort` (which OpenCode V2 does not send to the model). The global skill uses the canonical directory directly (OpenCode reads `~/.agents/skills/` natively) and no symlink is created — OpenCode requires skill names to be unique across locations, and duplicates cause conflicts.
- `cursor`: keeps Skills in the shared `.agents/skills/` directory, adapts prompts to `TodoWrite` and `AskQuestion`, and generates project subagents in `.cursor/agents/`.
- `github-copilot`: keeps Skills in the shared `.agents/skills/` directory and generates repository agent profiles in `.github/agents/` using `disable-model-invocation: false` / `user-invocable: true` (replacing retired `infer: true`) and `tools: ["web", "context7/*"]` on `docs-research`.
- `antigravity`: keeps Skills in `.agents/skills/`, generates project subagents in `.agents/agents/<agent>/agent.md` using Antigravity App 2.0 native tool names (`read_file`, `edit_file`, `write_file`, `run_command`, `manage_task`, `call_mcp_tool`, `list_resources`, `read_resource`, `search_web`) with `inheritCustomizations: true`, and adapts `AGENTS.md` to `ask_question` and task-checklist wording (avoiding the user-only `/plan` slash command).
- `antigravity-cli`: keeps the same `.agents/skills/` and `.agents/agents/<agent>/agent.md` layout and `AGENTS.md` adaptations, while emitting Antigravity CLI (`agy`) native tool names (`view_file`, `list_dir`, `find_by_name`, `grep_search`, `run_command`, `manage_task`, `write_to_file`, `replace_file_content`, `multi_replace_file_content`, `call_mcp_tool`, `list_resources`, `read_resource`, `search_web`, `read_url_content`) with `inheritCustomizations: true`.

Cursor has no separate subagent effort field; any effort option belongs in its model ID. Copilot's `reasoningEffort` field is documented for Copilot CLI, while the shared IDE/cloud-agent schema only confirms a model field. Antigravity custom subagents support model tiers but no per-agent effort setting. Source model IDs are not copied across provider namespaces; when no safe native model mapping exists, generated agents use the platform's default or inherited model.

All platforms add missing `.project-memory/` and `.project-script/` templates and never overwrite content a project has accumulated. For `.project-memory/`, the first-line title of each file is refreshed from the template on every sync while everything below that title is left untouched. The sync script does not generate or copy project-level MCP configuration files.

## Boundaries

- Preserve existing target-side model and reasoning settings independently for same-named agents where the platform supports them; do not overwrite either parameter during a sync.
- Never hand-edit a generated platform directory, and never sync back from `.claude/`, `.zcode/`, `.codebuddy/`, `.opencode/`, `.cursor/agents/`, `.github/agents/` or `.agents/agents/` into `.codex/` / `.agents/skills/`.
- Never copy credentials, local caches, `settings.local.json`, `CODEBUDDY.local.md` or the Codex-UI-only `agents/openai.yaml` to another platform.
