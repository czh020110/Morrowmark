#!/usr/bin/env python3
"""Deterministic validator for .project-memory/ structure, links, budgets, secrets, and staleness.

Checks:
1. Index-only rule for MEMORY.md (no body prose paragraphs).
2. 1:1 correspondence between MEMORY.md index links and body files (no broken links or orphans).
3. Sub-topic naming granularity (flags parent-name repeats and catch-all names).
4. Index line-length budget and total L1 index byte budget.
5. Body line count (300-line split threshold) and standardized ## section headings.
6. Plan archive reminder: flags active Plan bodies whose design units are all marked [x].
7. High-confidence credential/secret leak detection.
8. Optional frontmatter validation + --check-stale (including read-only Pitfalls audit).

Cross-platform: Python 3 standard library only. Strictly read-only.
Exit code: 0 if no errors (warnings allowed unless --strict); 1 if errors found.
"""

from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIR_NAMES = {".git", ".cache", "__pycache__"}
CODE_DERIVED_TOPICS = {"Design", "Commands", "Environment", "Tools"}
INDEX_LINK_RE = re.compile(r"^\s*[-*]\s+\[([^\]]+)\]\(([^)]+)\)(.*)$")
ARCHIVE_HEADING_RE = re.compile(
    r"^#{1,6}\s+(?:implemented\s+archive|archive|archived(?:\s+plans?)?)\b",
    re.IGNORECASE,
)
PLAN_STATUS_RE = re.compile(r"^#{1,6}\s+.*\[( |\-|x|X)\]")
HEADING_RE = re.compile(r"^(#{1,6})\s+\S")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
GLOB_META_RE = re.compile(r"[*?\[\]]")

CATCH_ALL_STEMS = {
    "misc",
    "other",
    "others",
    "general",
    "basic",
    "basics",
    "notes",
    "note",
    "common",
    "summary",
    "overview",
}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private key block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("API key (sk-...)", re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{20,}\b")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{12,}\b")),
    ("Bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{24,}\b")),
]

PLACEHOLDER_RE = re.compile(r"(example|placeholder|dummy|fake|your[_-]|xxx+|0000+|<[^>]+>)", re.IGNORECASE)


def run_git(cwd: Path, args: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-c", "core.quotepath=false", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return proc.returncode, proc.stdout.rstrip("\r\n")
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def source_exists(project_root: Path, src: str) -> bool:
    if GLOB_META_RE.search(src):
        return any(project_root.glob(src))
    return (project_root / src).exists()


def unquote_git_path(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        s = s[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return s


def path_matches_source(repo_path: str, src: str) -> bool:
    p = repo_path.lstrip("./")
    s = src.lstrip("./").rstrip("/")
    if not p or not s:
        return False
    if GLOB_META_RE.search(s):
        return fnmatch.fnmatch(p, s)
    return p == s or p.startswith(s + "/")


def resolve_project_root(explicit_dir: str | None) -> tuple[Path, Path | None]:
    if explicit_dir:
        root = Path(explicit_dir).resolve()
        mem = root / ".project-memory"
        return root, (mem if mem.is_dir() else None)
    start = Path.cwd().resolve()
    for cand in (start, *start.parents):
        mem = cand / ".project-memory"
        if mem.is_dir():
            return cand, mem
    rc, top = run_git(start, ["rev-parse", "--show-toplevel"])
    if rc == 0 and top:
        root = Path(top).resolve()
        mem = root / ".project-memory"
        return root, (mem if mem.is_dir() else None)
    return start, None


def parse_frontmatter(text: str) -> tuple[dict[str, object], int]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, 0
    end_idx = None
    for idx in range(1, min(len(lines), 80)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, 0

    meta: dict[str, object] = {}
    current_list_key: str | None = None
    for raw in lines[1:end_idx]:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if current_list_key and re.match(r"^-\s+", stripped):
            item = stripped[1:].strip().strip("\"'")
            lst = meta.setdefault(current_list_key, [])
            if isinstance(lst, list):
                lst.append(item)
            continue
        current_list_key = None
        if ":" not in raw:
            continue
        key, _, val = raw.partition(":")
        key, val = key.strip(), val.strip()
        if not key:
            continue
        if not val:
            meta[key] = []
            current_list_key = key
        elif val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            meta[key] = [p.strip().strip("\"'") for p in inner.split(",") if p.strip()] if inner else []
        elif val.lower() in ("true", "false"):
            meta[key] = val.lower() == "true"
        else:
            meta[key] = val.strip("\"'")
    return meta, end_idx + 1


def scan_body_structure(text: str) -> tuple[int, bool, list[str]]:
    """Return (total_lines, has_section_headings, plan_status_markers)."""
    lines = text.splitlines()
    _, body_start = parse_frontmatter(text)
    in_fence = False
    fence_char = ""
    h1_count = 0
    sub_heading_count = 0
    markers: list[str] = []

    for line in lines[body_start:]:
        fm = FENCE_RE.match(line)
        if fm:
            ch = fm.group(1)[0]
            if not in_fence:
                in_fence = True
                fence_char = ch
            elif ch == fence_char:
                in_fence = False
                fence_char = ""
            continue
        if in_fence:
            continue
        hm = HEADING_RE.match(line)
        if hm:
            if len(hm.group(1)) == 1:
                h1_count += 1
            else:
                sub_heading_count += 1
        pm = PLAN_STATUS_RE.match(line)
        if pm:
            markers.append(pm.group(1).lower())
    has_section_headings = sub_heading_count > 0 or h1_count >= 2
    return len(lines), has_section_headings, markers


def is_redundant_child_name(topic: str, body_path: Path) -> bool:
    stem = re.sub(r"[^a-z0-9]+", "-", body_path.stem.lower()).strip("-")
    t = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")
    if stem in CATCH_ALL_STEMS:
        return True
    redundant = {t, f"project-{t}", f"{t}-index", f"{t}-memory"}
    if t.endswith("s"):
        redundant.add(t[:-1])
        redundant.add(f"project-{t[:-1]}")
    return stem in redundant


def check_secrets(rel_path: str, text: str, errors: list[str]) -> None:
    for lineno, line in enumerate(text.splitlines(), start=1):
        for label, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(line):
                snippet = match.group(0)
                if PLACEHOLDER_RE.search(snippet) or PLACEHOLDER_RE.search(line):
                    continue
                errors.append(f"[SECRET] {rel_path}:{lineno} matches {label}; never store usable credentials in memory.")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Validate .project-memory/ structure, links, budgets, secrets, and staleness.")
    p.add_argument("project_dir", nargs="?", default=None, help="Optional project root directory.")
    p.add_argument("--max-index-line-chars", type=int, default=200, help="Warn when an index bullet exceeds this length (default: 200).")
    p.add_argument("--max-index-bytes", type=int, default=12000, help="Warn when total active L1 index bytes exceed this budget (default: 12000).")
    p.add_argument("--max-body-lines", type=int, default=300, help="Warn when a body exceeds this line count (default: 300).")
    p.add_argument("--structure-only", action="store_true", help="Validate only .project-memory/ internal structure, links, headings, Plan archive, and secrets (skip git, source-path, and metadata checks).")
    p.add_argument("--check-stale", action="store_true", help="Check frontmatter sources against git history/working tree (includes read-only Pitfalls audit).")
    p.add_argument("--strict", action="store_true", help="Treat warnings as errors (exit code 1).")
    return p


def main() -> int:
    args = build_parser().parse_args()
    project_root, memory_root = resolve_project_root(args.project_dir)
    if memory_root is None or not memory_root.is_dir():
        print("validate-memory: no .project-memory/ directory found; nothing to validate.")
        return 0

    errors: list[str] = []
    warnings: list[str] = []

    indexed_bodies: dict[str, set[Path]] = {}
    archived_plan_bodies: set[Path] = set()
    total_active_index_bytes = 0
    total_index_entries = 0

    # Git state for rename / staleness checks (skipped in --structure-only mode)
    is_git = False
    dirty_files: set[str] = set()
    working_renames: dict[str, str] = {}
    working_deleted: set[str] = set()
    commit_diff_cache: dict[str, tuple[dict[str, str], set[str], set[str]]] = {}

    if not args.structure_only:
        rc_git, out_git = run_git(project_root, ["rev-parse", "--is-inside-work-tree"])
        if rc_git == 0 and out_git == "true":
            is_git = True
            rc_st, st_out = run_git(project_root, ["status", "--porcelain"])
            if rc_st == 0 and st_out:
                for raw in st_out.splitlines():
                    if len(raw) < 4:
                        continue
                    xy = raw[:2]
                    payload = raw[3:]
                    if " -> " in payload and ("R" in xy or "C" in xy):
                        old_p, new_p = payload.split(" -> ", 1)
                        old_clean, new_clean = unquote_git_path(old_p), unquote_git_path(new_p)
                        if "R" in xy:
                            working_renames[old_clean] = new_clean
                        dirty_files.add(new_clean)
                    else:
                        clean = unquote_git_path(payload)
                        if "D" in xy:
                            working_deleted.add(clean)
                        else:
                            dirty_files.add(clean)

    def get_commit_diff(commit_str: str) -> tuple[dict[str, str], set[str], set[str]]:
        if commit_str in commit_diff_cache:
            return commit_diff_cache[commit_str]
        renames: dict[str, str] = {}
        deleted: set[str] = set()
        modified: set[str] = set()
        rc_d, out_d = run_git(project_root, ["diff", "--name-status", "-M", f"{commit_str}..HEAD"])
        if rc_d == 0 and out_d:
            for line in out_d.splitlines():
                parts = line.split("\t")
                if len(parts) < 2:
                    continue
                status = parts[0].strip()
                if status.startswith("R") and len(parts) >= 3:
                    renames[unquote_git_path(parts[1])] = unquote_git_path(parts[2])
                elif status.startswith("C") and len(parts) >= 3:
                    modified.add(unquote_git_path(parts[2]))
                elif status == "D":
                    deleted.add(unquote_git_path(parts[1]))
                else:
                    modified.add(unquote_git_path(parts[1]))
        commit_diff_cache[commit_str] = (renames, deleted, modified)
        return commit_diff_cache[commit_str]

    # 1. Inspect every MEMORY.md under .project-memory/
    for idx_path in sorted(memory_root.rglob("MEMORY.md"), key=lambda p: p.as_posix().lower()):
        rel_parts = idx_path.relative_to(memory_root).parts
        if any(part in SKIP_DIR_NAMES or part.startswith(".") for part in rel_parts):
            continue
        if len(rel_parts) < 2:
            warnings.append(f"[INDEX] Unexpected root-level MEMORY.md at .project-memory/{idx_path.name}")
            continue
        topic = rel_parts[0]
        if topic == "TODO":
            continue
        if len(rel_parts) > 2:
            warnings.append(
                f"[NESTED-INDEX] {'.project-memory/' + idx_path.relative_to(memory_root).as_posix()} is a nested MEMORY.md; "
                f"keep one {topic}/MEMORY.md and organize domains/groups with #–###### Markdown headings instead."
            )
        idx_rel = ".project-memory/" + idx_path.relative_to(memory_root).as_posix()
        text = idx_path.read_text(encoding="utf-8", errors="replace")
        if topic != "Documents":
            check_secrets(idx_rel, text, errors)

        seen_targets: set[str] = set()
        archive_level: int | None = None
        active_lines: list[str] = []
        active_entries_count = 0
        h1_count = 0
        sub_heading_count = 0

        for lineno, raw_line in enumerate(text.splitlines(), start=1):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("<!--"):
                continue
            hm = HEADING_RE.match(stripped)
            if hm:
                level = len(hm.group(1))
                if archive_level is not None and level <= archive_level:
                    archive_level = None
                if ARCHIVE_HEADING_RE.match(stripped):
                    archive_level = level
                if archive_level is None:
                    active_lines.append(raw_line)
                    if level == 1:
                        h1_count += 1
                    else:
                        sub_heading_count += 1
                continue

            m = INDEX_LINK_RE.match(raw_line)
            if not m:
                errors.append(
                    f"[INDEX-ONLY] {idx_rel}:{lineno} contains non-index content; MEMORY.md must contain only headings and markdown index links."
                )
                continue

            total_index_entries += 1
            in_archive = archive_level is not None
            if not in_archive:
                active_lines.append(raw_line)
                active_entries_count += 1

            if len(raw_line) > args.max_index_line_chars:
                warnings.append(
                    f"[INDEX-BUDGET] {idx_rel}:{lineno} is {len(raw_line)} chars (> {args.max_index_line_chars}); keep index lines concise."
                )

            target = m.group(2).strip()
            target_clean = target.split("#", 1)[0].strip()
            if not target_clean:
                errors.append(f"[BROKEN-LINK] {idx_rel}:{lineno} has empty link target.")
                continue
            if re.match(r"^[a-zA-Z]+://", target_clean):
                if topic != "Documents":
                    errors.append(f"[BAD-LINK] {idx_rel}:{lineno} uses external URL '{target_clean}'; topic indexes must point to local files.")
                continue

            norm_key = target_clean.lower()
            if norm_key in seen_targets:
                errors.append(f"[DUPLICATE-LINK] {idx_rel}:{lineno} duplicates target '{target_clean}'.")
            seen_targets.add(norm_key)

            if topic == "Documents":
                cand = (project_root / target_clean).resolve()
                if not cand.exists():
                    cand = (idx_path.parent / target_clean).resolve()
                if not cand.is_file():
                    errors.append(f"[BROKEN-LINK] {idx_rel}:{lineno} -> '{target_clean}' does not exist.")
                elif not cand.is_relative_to(project_root):
                    errors.append(f"[SCOPE] {idx_rel}:{lineno} -> '{target_clean}' resolves outside repository root.")
            else:
                cand = (idx_path.parent / target_clean).resolve()
                topic_root = idx_path.parent.resolve()
                if not cand.is_file():
                    errors.append(f"[BROKEN-LINK] {idx_rel}:{lineno} -> '{target_clean}' does not exist.")
                elif not cand.is_relative_to(topic_root):
                    errors.append(
                        f"[SCOPE] {idx_rel}:{lineno} -> '{target_clean}' resolves outside {topic}/; "
                        "each topic MEMORY.md may only index bodies inside its own topic directory."
                    )
                else:
                    indexed_bodies.setdefault(topic, set()).add(cand)
                    if topic == "Plan" and in_archive:
                        archived_plan_bodies.add(cand)

        if active_entries_count >= 2 and sub_heading_count == 0 and h1_count <= 1:
            warnings.append(
                f"[INDEX-GROUP] {idx_rel} has {active_entries_count} active entries without grouping headings; "
                "organize entries under clear #–###### Markdown headings (higher-level than body headings) so L0 outline can route cleanly."
            )

        if active_lines:
            total_active_index_bytes += len("\n".join(active_lines).encode("utf-8"))

    if total_active_index_bytes > args.max_index_bytes:
        warnings.append(
            f"[INDEX-BUDGET] Active L1 indexes total {total_active_index_bytes} bytes (> {args.max_index_bytes}); "
            "read_index_memory.py will auto-switch to L0 MEMORY.md outline overview. Ensure MEMORY.md headings are well-grouped and archive completed Plan entries."
        )

    # 2. Inspect every body .md file under topic directories
    for md_path in sorted(memory_root.rglob("*.md"), key=lambda p: p.as_posix().lower()):
        rel_parts = md_path.relative_to(memory_root).parts
        if any(part in SKIP_DIR_NAMES or part.startswith(".") for part in rel_parts):
            continue
        if len(rel_parts) < 2 or md_path.name == "MEMORY.md":
            continue
        topic = rel_parts[0]
        if topic in ("TODO", "Documents"):
            continue

        resolved = md_path.resolve()
        rel_display = ".project-memory/" + md_path.relative_to(memory_root).as_posix()
        topic_indexed = indexed_bodies.get(topic, set())

        # Orphan body check
        if resolved not in topic_indexed:
            errors.append(f"[ORPHAN] {rel_display} is not indexed by any MEMORY.md under {topic}/.")

        # Naming granularity check
        if is_redundant_child_name(topic, md_path):
            warnings.append(
                f"[NAMING] {rel_display} repeats parent topic granularity or uses a catch-all name; narrow the filename to the actual subject."
            )

        text = md_path.read_text(encoding="utf-8", errors="replace")
        check_secrets(rel_display, text, errors)

        line_count, has_sections, plan_markers = scan_body_structure(text)
        if line_count > args.max_body_lines:
            warnings.append(
                f"[LENGTH] {rel_display} is {line_count} lines (> {args.max_body_lines}); consider splitting by semantic boundary."
            )
        if line_count > 60 and not has_sections:
            warnings.append(
                f"[OUTLINE] {rel_display} ({line_count} lines) has no multi-section #–###### headings; "
                "organize sections under clear Markdown headings so --outline/--section can route within it."
            )

        # Plan archive reminder check
        if topic == "Plan" and resolved not in archived_plan_bodies:
            if plan_markers and all(m == "x" for m in plan_markers):
                warnings.append(
                    f"[PLAN-ARCHIVE] {rel_display} has all {len(plan_markers)} design unit(s) marked [x]; "
                    'move its Plan/MEMORY.md entry under "## Implemented Archive" without deleting the design.'
                )

        # Frontmatter sources + metadata completeness + staleness / Pitfalls audit
        meta, _ = parse_frontmatter(text)
        sources = meta.get("sources")
        commit = meta.get("verified_commit")
        if sources is not None and not isinstance(sources, list):
            errors.append(f"[FRONTMATTER] {rel_display} has non-list 'sources' field.")
            sources = None

        if args.structure_only:
            continue

        if topic in CODE_DERIVED_TOPICS:
            missing_meta: list[str] = []
            if not isinstance(sources, list) or not [str(s).strip() for s in sources if str(s).strip()]:
                missing_meta.append("sources")
            if not (isinstance(commit, str) and commit.strip()):
                missing_meta.append("verified_commit")
            if missing_meta:
                warnings.append(
                    f"[METADATA] {rel_display} is missing frontmatter field(s): {', '.join(missing_meta)} "
                    "(verify against current source code and record them)."
                )

        if isinstance(sources, list) and sources:
            str_sources = [str(s).strip() for s in sources if str(s).strip()]
            commit_str = str(commit).strip() if isinstance(commit, str) else ""
            commit_renames, commit_deleted, commit_modified = (
                get_commit_diff(commit_str) if (is_git and commit_str) else ({}, set(), set())
            )
            combined_renames: dict[str, str] = {}
            for old_p, mid_p in commit_renames.items():
                combined_renames[old_p] = working_renames.get(mid_p, mid_p)
            for old_p, new_p in working_renames.items():
                if old_p not in combined_renames:
                    combined_renames[old_p] = new_p

            renamed: list[tuple[str, str]] = []
            missing: list[str] = []
            handled_sources: set[str] = set()
            for src in str_sources:
                src_norm = src.lstrip("./").rstrip("/")
                if (
                    not GLOB_META_RE.search(src_norm)
                    and src_norm in combined_renames
                    and source_exists(project_root, combined_renames[src_norm])
                ):
                    renamed.append((src_norm, combined_renames[src_norm]))
                    handled_sources.add(src_norm)
                    continue
                if not source_exists(project_root, src):
                    missing.append(src)
                    handled_sources.add(src_norm)

            if renamed:
                rename_desc = ", ".join(f"{o} -> {n}" for o, n in renamed)
                if topic == "Pitfalls":
                    warnings.append(
                        f"[PITFALL-AUDIT] {rel_display} source renamed ({rename_desc}); "
                        "check whether the pitfall still applies (update sources if still valid; notify user only if obsolete)."
                    )
                else:
                    warnings.append(
                        f"[STALE-RENAME] {rel_display} source renamed: {rename_desc} (verify content and update frontmatter sources)."
                    )

            if missing:
                if topic == "Pitfalls":
                    warnings.append(
                        f"[PITFALL-AUDIT] {rel_display} references removed source path(s): {', '.join(missing)} "
                        "(check if mechanism was removed; notify user only if the pitfall is now obsolete)."
                    )
                else:
                    warnings.append(
                        f"[STALE-SOURCE] {rel_display} references missing source path(s): {', '.join(missing)}"
                    )

            if args.check_stale and is_git:
                modified_set: set[str] = set()
                for candidate in dirty_files | commit_modified:
                    for src in str_sources:
                        src_norm = src.lstrip("./").rstrip("/")
                        if src_norm in handled_sources:
                            continue
                        if path_matches_source(candidate, src):
                            modified_set.add(candidate)

                removed_inside: set[str] = set()
                for candidate in working_deleted | commit_deleted:
                    if candidate in combined_renames:
                        continue
                    for src in str_sources:
                        src_norm = src.lstrip("./").rstrip("/")
                        if src_norm in handled_sources:
                            continue
                        if path_matches_source(candidate, src):
                            removed_inside.add(candidate)

                if removed_inside:
                    rem_list = ", ".join(sorted(removed_inside)[:5])
                    if topic == "Pitfalls":
                        warnings.append(
                            f"[PITFALL-AUDIT] {rel_display} matched removed file(s) ({rem_list}); "
                            "inspect diff and notify user only if the pitfall is now obsolete."
                        )
                    else:
                        warnings.append(
                            f"[STALE-SOURCE] {rel_display} matched removed file(s) since "
                            f"{commit_str[:7] if commit_str else 'recording'}: {rem_list}"
                        )

                if modified_set:
                    mod_list = ", ".join(sorted(modified_set)[:5])
                    more = f" (+{len(modified_set) - 5} more)" if len(modified_set) > 5 else ""
                    if topic == "Pitfalls":
                        warnings.append(
                            f"[PITFALL-AUDIT] {rel_display} sources modified ({mod_list}{more}); "
                            "internal audit signal: inspect diff first and notify user ONLY if the change invalidates this pitfall."
                        )
                    else:
                        warnings.append(
                            f"[STALE] {rel_display} sources modified since {commit_str[:7] if commit_str else 'recording'}: {mod_list}{more}"
                        )

    print(
        f"validate-memory: scanned {total_index_entries} index entries "
        f"({total_active_index_bytes} active index bytes) -> "
        f"{len(errors)} error(s), {len(warnings)} warning(s)."
    )
    for err in errors:
        print(f"ERROR: {err}")
    for warn in warnings:
        print(f"WARN:  {warn}")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
