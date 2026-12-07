---
name: sync-morrowmark
description: Use when the user asks to sync base project config or config is found missing; initializes and updates project agents, skills and templates.
---

# sync-morrowmark

Template source: [Morrowmark/sync-morrowmark](https://github.com/czh020110/Morrowmark/tree/main/sync-morrowmark) (syncs from `main` for local memory or `linear` for Linear sync).

Global entry Skill that updates itself via the Skills CLI and runs `scripts/sync.sh <platform> [main|linear]` to install or update shared project instructions, Skills, Agents, and `.project-memory/` / `.project-script/` templates while preserving existing memory and custom prompts.

## Conditional Project Onboarding

Read `references/PROJECT_USAGE.md` **only** when:
- This is the first successful installation of `sync-morrowmark` for the current user/client (verify destination was absent first; if installed outside this chat, treat as first-time only if the user says so). Briefly explain Morrowmark, then ask whether to initialize or update the open repository and wait for confirmation before syncing.
- The user asks how to use Morrowmark or what Skills/Agents it provides.

An update, repair, or project sync is never a first installation — do not read or summarize the guide during routine syncs. For implementation details beyond the guide, inspect `AGENTS.md`, `.codex/agents/*.toml`, `.agents/skills/<skill>/SKILL.md`, and `sync-morrowmark/scripts/` in the template source.

## Installation & Supported Clients

Install and register globally with Vercel's Skills CLI (do not manually copy an independent source, so `npx skills update` stays tracked):

```bash
npx skills add czh020110/morrowmark@sync-morrowmark --global
```

| Platform Argument (aliases) | Global Skill Directory | Project Output & Key Notes |
| --- | --- | --- |
| `codex` | `~/.agents/skills/sync-morrowmark/` | Syncs `.codex/` + `.agents/`; preserves target `model` & `model_reasoning_effort`. |
| `zcode` | `~/.agents/skills/sync-morrowmark/` | `.zcode/agents/` + `.agents/skills/` (project-level ZCode agent loading unconfirmed in docs). |
| `claude` | `~/.claude/skills/sync-morrowmark/` | `.claude/agents/` + `.claude/skills/` + `CLAUDE.md` (maps CLI agent ID to `claude-code`). |
| `codebuddy` | `~/.codebuddy/skills/sync-morrowmark/` | `.codebuddy/agents/` + `.codebuddy/skills/`. |
| `workbuddy` (`workbuddy-ai`) | `~/.workbuddy-ai/skills/sync-morrowmark/` | Project config lives in `.codebuddy/` (not `~/.workbuddy-ai/`). Not in Skills CLI list → symlink required. |
| `workbuddy-cn` (`workbuddy-domestic`) | `~/.workbuddy/skills/sync-morrowmark/` | Same `.codebuddy/` project layout as `workbuddy` for domestic build; symlink required. Picking the wrong WorkBuddy target fails silently. |
| `opencode` | `~/.agents/skills/sync-morrowmark/` | `.opencode/agents/` + `.opencode/skills/`. Reads `~/.agents/skills/` natively — create no duplicate symlink. |
| `cursor` | `~/.cursor/skills/sync-morrowmark/` | `.cursor/agents/` + shared `.agents/skills/`. |
| `github-copilot` (`copilot`) | `~/.copilot/skills/sync-morrowmark/` | `.github/agents/` + shared `.agents/skills/`. |
| `antigravity` | `~/.gemini/config/skills/sync-morrowmark/` (or `~/.gemini/config/skills.json`; CLI writes `--agent antigravity` to `~/.gemini/antigravity/skills/`) | `.agents/agents/<agent>/agent.md` + `.agents/skills/` with Antigravity App (2.0) / IDE native tool names. |
| `antigravity-cli` | `~/.gemini/antigravity-cli/skills/sync-morrowmark/` | Same `.agents/` layout with Antigravity CLI (`agy`) native tool names. |

Capitalized and `--`-prefixed platform arguments are also accepted.

## Routine Sync Execution

A direct sync request authorizes running the sync; if missing config was only discovered during another task, ask before syncing.

1. **Update global Skill:** Run `npx skills update --global sync-morrowmark` (skip separate registration checks). If the update fails, stop before changing project configuration.
2. **Verify or link global client path:** Run `npx skills list --global --agent <agent-id> --json` (map `claude` → `claude-code`). If the client is unsupported (`Invalid agents`, e.g. `workbuddy`/`workbuddy-cn`), unlinked, or **Antigravity App (2.0)** where `~/.gemini/config/skills/sync-morrowmark/` is absent and `~/.gemini/config/skills.json` does not include the CLI-managed parent directory:
   - Run `npx skills list --global --json` to get the CLI-managed `path` for `sync-morrowmark`.
   - Symlink the client's global Skill directory to that source when missing or already a symlink. **Never replace a real directory** — report the conflict and stop.
3. **Select edition & run project sync:** Re-read `SKILL.md` from the updated CLI-managed source. Resolve the sync branch before running `sync.sh` with the target repository as `cwd`:
   - If the user specified an edition, pass `main` (local memory) or `linear` (Linear sync) as the second argument: `scripts/sync.sh <platform> <main|linear>`.
   - Otherwise, check `.project-memory/.cache/sync-morrowmark-branch`: if it contains `main` or `linear`, run `scripts/sync.sh <platform>` to reuse it.
   - If the cache file is missing or invalid, ask the user whether to use the **local memory edition (`main`)** or the **Linear sync edition (`linear`, requires global Linear MCP `https://mcp.linear.app/mcp`)**, wait for their choice, and run `scripts/sync.sh <platform> <main|linear>` (`sync.sh` writes the chosen branch to `.project-memory/.cache/sync-morrowmark-branch` after a successful sync).
   (Global update and project sync are separate: `sync.sh` clones the template repo to a temp dir and never modifies the global Skill; on GitHub network failure, retry via a mirror/accelerator.)
4. **Prompt file handling (`AGENTS.md` on all platforms + `CLAUDE.md` on `claude`):**
   - Missing → written whole from template.
   - Contains `<!-- sync-morrowmark:custom-prompts -->` → replaces strictly above the marker; preserves marker and everything below.
   - No marker → moves the whole existing file below the marker automatically (`adopted`), preserving all content.
5. **Report:** Summarize sync scope, changed files, and any adoption/failure. Move project facts into `.project-memory/` only in a separate task when explicitly requested. After a **first** project initialization, remind the user to run `collect-update-memory` for an initial memory sync (do not invoke it automatically).

**Fast-path exception (routine sync only):** Do not invoke `read-index-memory`, inspect `.project-memory/` (other than `.project-memory/.cache/sync-morrowmark-branch`), pre-read `sync.sh`, re-read custom prompt regions, or run `post-verify`/`update-memory` after a clean run — the script's exit status and output are the completion check. If the script fails or hits an unsafe overwrite conflict, inspect only the affected path and ask the user if no safe automatic handling exists. (This exception does not apply when editing or debugging this Skill or `sync.sh`.)

## Context7 MCP

Never write `context7` into project-level MCP config files. Check the current client's **global** MCP config first; reuse an existing `context7` server, or configure it globally in the client's native format:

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

On Antigravity, `~/.gemini/config/mcp_config.json` uses `"mcpServers"` as root (or enable the Context7 Marketplace plugin). If global config is not writable or unsupported, explain why and ask the user; never fall back to project-level MCP config.

## Single Source & Boundaries

- Sources live in `.codex/agents/*.toml` (`developer_instructions` is the sole prompt body) and `.agents/skills/<skill>/`. `sync.sh` generates target platform configs, translates known planning/question/subagent names, adds missing `.project-memory/` and `.project-script/` templates, and refreshes `.project-memory/` first-line titles **only on untouched empty or untitled templates** (preserving customized/non-English titles and all accumulated bodies).
- Subagent templates omit model and reasoning/effort settings so users configure them locally; preserve existing target-side model and reasoning settings on every sync.
- Never hand-edit generated platform directories or sync back from them into `.codex/` / `.agents/skills/`.
- Never copy credentials, local caches, `settings.local.json`, `CODEBUDDY.local.md`, or Codex-UI-only `agents/openai.yaml` to other platforms.
