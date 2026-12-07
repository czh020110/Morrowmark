# Morrowmark: Vibe Coding 项目持久化与记忆管理

<p align="center">
  <img src="assets/morrowmark-logo.png" alt="Morrowmark 项目图标" width="520">
</p>

**面向 Codex、Cursor、GitHub Copilot、Antigravity、ZCode、Claude Code、CodeBuddy、WorkBuddy 和 OpenCode 的项目记忆与编码 Agent 工作流。**

<p align="center">
  <a href="README.md">English</a> | <strong>简体中文</strong>
</p>

<p align="center">
  <a href="https://github.com/czh020110/Morrowmark"><img alt="platforms" src="https://img.shields.io/badge/platforms-Codex%20%7C%20Cursor%20%7C%20GitHub%20Copilot%20%7C%20Antigravity%20%7C%20ZCode%20%7C%20Claude%20Code%20%7C%20CodeBuddy%20%7C%20WorkBuddy%20%7C%20OpenCode-blue"></a>
</p>

**让项目记得住，也让 Agent 接得上。**

Morrowmark 为每个仓库维护长期的项目上下文：把已确认的当前事实与已确定的预期设计分开，并让 Agent 按任务读取相关主题。配套的 skills 和 subagents 将计划、文档查询、验证和记忆更新等工作流程带到九种编码客户端。记忆保存在项目仓库中，不写入客户端的全局记忆。

<p align="center">
  <img src="assets/morrowmark-cross-platform-banner.png" alt="Morrowmark 跨平台项目记忆与智能体工作流横幅海报" width="100%">
</p>

## 记忆记录什么

- **项目事实：** 项目目的与范围（`Target`）、当前实现（`Design`）、必须遵守的边界与项目偏好（`Boundary`、`Preferences`）。
- **工作知识：** 命令、环境、项目文档、可复用工具和反复出现的问题经验（`Commands`、`Environment`、`Documents`、`Tools`、`Pitfalls`）。
- **未来设计与任务跟踪：** 已确定但尚未实现的设计保留在本地 `Plan/`；任务执行与用户待办通过 Linear MCP 管理（`Backlog` / `In Progress` / `Done`）。

## 任务流程

1. 先读各主题索引，再按需读取相关记忆正文；需要查看待办或跟踪修改任务时查询 Linear Issues。
2. 项目级偏好或边界明确后即可记录；反复出现且一致的信号也可标为推断后记录。
3. 修改类任务复用或新建 Linear Issue（设为 `In Progress`），完成改动后运行 `post-verify`（自动回写验收结果并标记 `Done`）；需要交接会话时使用 `handoff` 追加 `Comment`。
4. `post-verify` 通过后，统一进行一次最终记忆整理：记录实现事实、处理与现有记忆的冲突，并写入已确认具有复用价值和复发风险的执行经验。不记录未验证说法或临时进度。

## 在已有代码仓库中开始使用

1. 先运行 `sync-morrowmark`，将模板配置同步到目标仓库。
2. 然后明确要求 Agent 使用 `collect-update-memory`，根据仓库中已有的代码进行首次记忆初始化和整理。
3. 完成首次整理后，Agent 会在日常会话中按工作流程自动记录符合条件、已确认的项目事实；无需每个任务都手动运行完整记忆同步。

### 何时运行全量记忆同步

拉取远端更新后、积累了多次提交或代码改动、新增文档/材料、需要调整记忆主题结构，或希望全面检查记忆时，可以要求 `collect-update-memory` 运行全量同步。它会先审查记忆结构，再根据已保存基准之后的提交和本地工作区同步符合条件的事实。它不会自行拉取远端数据：代码更新需先拉取；独立的团队记忆仓库则先使用 `sync-project-memory pull`。

事实更新严格按证据来源划分：`Design/`、`Commands/`、`Environment/` 和 `Tools/` 只依据当前代码、脚本和配置；`Target/` 和 `Boundary/` 只依据 `Documents/` 索引的非代码材料正文。如果允许使用的来源不支持真实且相关的变化，Agent 会保持事实不变。全量同步 subagent 不更新 `Preferences/`、`Plan/` 和 `Pitfalls/` 的事实正文。

Agent 仍可整理主题结构和索引，但遵守以下边界：

- `Plan/` 中的设计正文保持原样，只能整理结构和索引。
- `Documents/` 正文只读；必要时可以更新索引。
- `Preferences/` 和 `Pitfalls/` 可以调整结构，但不会同步或改写其中的事实内容。

## 快速开始

1. 使用 Vercel Skills CLI 安装并登记全局入口 Skill。以下是 CLI 使用或兼容链接使用的客户端 Skill 目录：

   | 客户端 | 全局 Skill 目录 |
   | --- | --- |
   | Codex、ZCode、OpenCode | `~/.agents/skills/` |
   | Cursor | `~/.cursor/skills/` |
   | GitHub Copilot | `~/.copilot/skills/` |
   | Google Antigravity App (2.0) | `~/.gemini/config/skills/`（或 `~/.gemini/config/skills.json`） |
   | Google Antigravity IDE | `~/.gemini/antigravity/skills/`（同时支持 `~/.gemini/config/skills/`） |
   | Antigravity CLI | `~/.gemini/antigravity-cli/skills/` |
   | Claude Code | `~/.claude/skills/` |
   | CodeBuddy | `~/.codebuddy/skills/` |
   | WorkBuddy 国际版 | `~/.workbuddy-ai/skills/` |
   | WorkBuddy 国内版 | `~/.workbuddy/skills/` |

   也可以使用 Vercel Skills CLI 安装这个 Skill：

   ```bash
   npx skills add czh020110/morrowmark@sync-morrowmark --global
   ```

   `@sync-morrowmark` 后缀会直接选择这个入口 Skill。如果 CLI 提示选择客户端，请选择受支持的客户端。目前 CLI 的 Agent 列表不包含 WorkBuddy；项目初始化时会将 WorkBuddy 的客户端目录链接到登记后的 Skill 源。Skills CLI 目前会把 `--agent antigravity` 安装到 `~/.gemini/antigravity/skills/`（IDE 路径）；如果在 Antigravity App (2.0) 中使用，且 `~/.gemini/config/skills.json` 未包含该目录，Skill 会补充链接到 `~/.gemini/config/skills/`。全局登记后，Skill 可使用 `npx skills update --global sync-morrowmark` 更新自身；项目配置仍需执行第 2 步。更多客户端和参数见 [Skills CLI 文档](https://github.com/vercel-labs/skills)。

首次同步前，请用这个新名称替换之前安装的全局版本。

   也可以把下面这段提示词复制给 Agent：

   ```text
   请使用 `npx skills add czh020110/morrowmark@sync-morrowmark --global` 安装全局 `sync-morrowmark` Skill。如果 CLI 提示选择客户端，请选择它支持的客户端；如果当前客户端是 WorkBuddy，请选择 Codex 作为登记来源，之后由 Skill 将 WorkBuddy 客户端目录链接到该来源。当前会话打开的仓库是目标项目。如果这是首次安装，请读取安装后的 Skill 中的 `references/PROJECT_USAGE.md` 并简要说明 Morrowmark 的使用方式；更新已有安装不算首次安装。然后询问我是否要初始化或更新当前仓库；得到确认前不要执行项目同步。
   ```

2. 在目标仓库中调用全局安装的 `sync-morrowmark` Skill。它会先通过 `npx skills update --global sync-morrowmark` 更新登记的全局 Skill，再运行脚本同步当前仓库的平台配置。若当前平台不受 Skills CLI 识别，Skill 会先将平台全局目录链接到 CLI 管理的 Skill 源，再运行脚本。

同步会生成对应平台的 Agent、Skill 配置并补齐项目记忆模板。Cursor 和 GitHub Copilot 共用 `.agents/skills/`，Agent 分别写入 `.cursor/agents/` 和 `.github/agents/`；Antigravity App（`antigravity`）与 Antigravity CLI（`antigravity-cli`）共用 `.agents/skills/` 与 `.agents/agents/`，并按各自端生成匹配的原生工具名。同步会保留现有自定义提示词、累积的记忆正文，以及平台支持的同名 Agent 模型或思考程度设置。

## 项目记忆

记忆保存在 `.project-memory/`，索引页与正文统一采用 **Markdown 多级标题（`#`–`######`）大纲 + 按节加载** 的渐进式结构：

- **`[MUST-READ]` 全局约束不截断：** `Boundary/`、`Preferences/` 及标记 `always_read: true` 的规则在索引输出中声明为 `[MUST-READ]`，不直接内联正文，由 Agent 按同一套大纲/按节流程主动读取，避免随规则增长发生截断。
- **自适应 L1 / L0 索引大纲路由：** 每个主题只保留一个 `MEMORY.md`，用 `#`–`######` 标题对条目分组（层级高于正文标题）。中小仓库直接输出完整活跃索引；当活跃索引超过字节预算（`--max-bytes`）时自动切换为 L0，完整输出每个非空 `MEMORY.md` 的 `#`–`######` 标题大纲及行号，并通过 `--section`、`--topics`、`--query`、`--path`、`--changed` 定向展开。
- **正文内 `#`–`######` 大纲与按节读取：** 较长正文同样用 `#`–`######` 标题划分小节，可通过 `--outline <file>` 先看带行号的文内目录，再通过 `--section <file> <heading>` 只加载所需小节。
- **冷热分离与确定性校验：** 全部设计单元均已 `[x]` 的 `Plan/` 文档移入 `Plan/MEMORY.md` 的 `## Implemented Archive`（默认隐藏，`--include-archived` 可查看）；`sources` / `verified_commit` frontmatter 配合 `validate_memory.py` 提供支持重命名追踪的 `[STALE]` 预警、1:1 结构与格式校验及凭据扫描。

所有支持的客户端都共用目标仓库中的同一个 `.project-memory/` 目录（以及由 `.project-memory/.gitignore` 忽略的 `.project-memory/.cache/` 共享同步配置与增量基准）。切换客户端时，无需迁移已有记忆；只需运行 `sync-morrowmark` 为目标客户端生成或更新记忆加载提示和配置。记忆文件保持共享，变化的是客户端适配配置。

| 目录 | 用途 |
| --- | --- |
| `Target/` | 项目目的、范围和验收标准。 |
| `Design/` | 当前实现、架构和设计理由。 |
| `Plan/` | 已确定的未来设计；实现并验证后再标记完成。 |
| `Boundary/` | 必须保留的行为、排除项、约束和质量要求。 |
| `Preferences/` | 项目专属的工作与沟通偏好。 |
| `Commands/` | 安装、运行、构建、测试、部署和故障恢复命令。 |
| `Environment/` | 工具版本、平台限制、路径和外部服务。 |
| `Documents/` | 用户维护的项目文档索引；所引用的文档正文只读。 |
| `Tools/` | 可复用的脚本、可视化和数据转换工具。 |
| `Pitfalls/` | 反复出现的问题、识别方式和规避办法。 |

**如何维护记忆与 Linear（`linear` 分支）：** 先读取所有主题索引，再按任务读取相关正文；所有文档与记忆均保留在本地 `.project-memory/`。Linear 侧按同一批人/同一工作流共用 Team，仅在一组任务有共同交付成果时建 Project（`summary` / `description` 简洁介绍项目本身），单次交付范围记录在 Issue 中，多条 Issue 支撑阶段成果时再用 Milestone，需要对外同步整体进展时再发 Status Update；完整规则见 `AGENTS.md`。

## 验证脚本（`.project-script/`）

可复用的验证脚本按类型放在子目录中，并在 `.project-script/MEMORY.md` 登记脚本路径、用途、适用场景、运行命令和前置条件。一次性检查无需保存为脚本。每次修改项目后运行 `post-verify`。当前仓库尚未登记可复用的验证脚本。

## 团队项目记忆协作

`sync-project-memory` 通过独立的远程 Git 仓库共享 `.project-memory/`。脚本根据主代码仓库的 `origin` URL 生成 `docs/<slug>` 分支；使用相同 `origin` 的克隆会对应到同一记忆分支。所有克隆应保持相同的 `origin`；代码仓库 URL 改变时，对应的记忆分支名也会改变。团队成员需在各自设备上使用 Skill 的 `config <URL>` 操作，配置同一个记忆仓库地址。

不指定方向运行 Skill 时，它会检查本地与远端状态，建议拉取、推送或先拉取再推送，并在执行更改前询问。也可直接指定 `pull`、`push` 或 `info`。`pull` 会将远端更新合并到本地记忆，`push` 会发布本地更新。发生冲突时会停止并交由人工处理；脚本不会丢弃本地或远端内容，也不会强制推送。

## Skills

### 用户主动调用

| Skill | 用途 |
| --- | --- |
| `sync-morrowmark` | 安装或更新项目 Agent、Skill 和模板。 |
| `draft-long-term-plan` | 创建或扩展 `Plan/` 中的项目预期设计。 |
| `collect-update-memory` | 根据一段提交和本地改动整理项目记忆。 |
| `sync-project-memory` | 通过独立远程仓库推送或拉取项目记忆。 |
| `git-commit` | 按修改目的分组并创建提交；需用户提出。 |
| `handoff` | 生成可复制到新会话的精简任务交接提示词。 |

### Agent 按流程使用

| Skill | 用途 |
| --- | --- |
| `read-index-memory` | 在任务开始时读取记忆索引，并定位相关正文。 |
| `design-alignment` | 与用户确定设计变更或冲突，并记录确认后的设计。 |
| `docs-research` | 查询多个或较复杂的外部技术文档问题。 |
| `post-verify` | 改动完成后执行最终检查。 |
| `update-memory` | 验证通过后记录已确认的事实。 |

## Subagents

- `collect_update_memory`（生成平台中为 `collect-update-memory`）：检查记忆主题结构并执行完整记忆同步。
- `docs_research`（生成平台中为 `docs-research`）：查询外部技术文档，不检查本地项目代码。
