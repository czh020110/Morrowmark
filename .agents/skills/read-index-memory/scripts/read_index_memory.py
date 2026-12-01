#!/usr/bin/env python3
"""Progressive reader and router for .project-memory/ indexes and bodies.

Unified Markdown-outline architecture:
- Each topic has one MEMORY.md organized with #–###### Markdown headings (no nested
  sub-directory MEMORY.md files). Bodies likewise use #–###### headings.
- Never inlines body content: Boundary/, Preferences/, and always_read: true entries
  are explicitly flagged [MUST-READ] so the model reads them via the same progressive
  workflow (--outline -> --section or read_file).
- Auto-discovers the project root upward from cwd (including git worktree fallback).
- Adaptive L1 / L0 loading: prints full active MEMORY.md indexes when within --max-bytes;
  exceeding --max-bytes switches automatically to L0, printing the complete #–######
  heading outline (with line ranges and entry/stale counts) of every populated MEMORY.md
  — never truncating headings.
- Supports --outline <file> and --section <file> <heading-or-range> uniformly on both
  MEMORY.md index files and body .md files, plus --topics, --query, --path, --changed,
  and --search.
- Cold/hot separation: hides Plan "Implemented Archive" and completed TODO items by
  default (--include-archived / --include-completed-todo to show).
- Glob-safe, git-rename-aware staleness detection via optional frontmatter
  (sources + verified_commit).

Cross-platform: Python 3 standard library only. Strictly read-only.
"""

from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

PREFERRED_TOPICS = (
    "Documents",
    "Boundary",
    "Preferences",
    "Target",
    "Plan",
    "Design",
    "Environment",
    "Commands",
    "Tools",
    "Pitfalls",
)

MUST_READ_TOPICS = {"Boundary", "Preferences"}
SKIP_DIR_NAMES = {".git", ".cache", "__pycache__"}
ARCHIVE_HEADING_RE = re.compile(
    r"^#{1,6}\s+(?:implemented\s+archive|archive|archived(?:\s+plans?)?)\b",
    re.IGNORECASE,
)
INDEX_LINK_RE = re.compile(r"^\s*[-*]\s+\[([^\]]+)\]\(([^)]+)\)(.*)$")
COMPLETED_TODO_RE = re.compile(r"^\s*[-*]\s+\[[xX]\]\s+")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
GLOB_META_RE = re.compile(r"[*?\[\]]")


@dataclass
class Section:
    level: int
    title: str
    start_line: int  # 1-based inclusive
    end_line: int    # 1-based inclusive
    archived: bool = False


@dataclass
class IndexEntry:
    topic: str
    index_rel: str
    lineno: int
    heading_chain: tuple[tuple[int, str], ...]
    label: str
    target: str
    resolved_path: Path | None
    raw_line: str
    archived: bool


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


def resolve_project_root(explicit_dir: str | None) -> tuple[Path, Path | None, str | None]:
    """Return (project_root, memory_root, worktree_note)."""
    if explicit_dir:
        root = Path(explicit_dir).resolve()
        mem = root / ".project-memory"
        return root, (mem if mem.is_dir() else None), None

    start = Path.cwd().resolve()

    for candidate in (start, *start.parents):
        mem = candidate / ".project-memory"
        if mem.is_dir():
            return candidate, mem, None

    rc, top = run_git(start, ["rev-parse", "--show-toplevel"])
    if rc == 0 and top:
        top_path = Path(top).resolve()
        mem = top_path / ".project-memory"
        if mem.is_dir():
            return top_path, mem, None

        rc_common, common_dir = run_git(top_path, ["rev-parse", "--git-common-dir"])
        if rc_common == 0 and common_dir:
            common_path = Path(common_dir)
            if not common_path.is_absolute():
                common_path = (top_path / common_path).resolve()
            primary_root = common_path.parent
            primary_mem = primary_root / ".project-memory"
            if primary_root != top_path and primary_mem.is_dir():
                note = (
                    f"[worktree] .project-memory/ not found in this worktree ({top_path}); "
                    f"reading primary checkout memory at {primary_mem}"
                )
                return top_path, primary_mem, note
        return top_path, None, None

    return start, None, None


def parse_frontmatter(text: str) -> tuple[dict[str, object], int]:
    """Parse lightweight YAML frontmatter at top of markdown text.

    Returns (metadata_dict, body_start_line_index_0based).
    """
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


def find_index_files(memory_root: Path) -> list[tuple[str, Path]]:
    """Return ordered list of (topic_name, <topic>/MEMORY.md) — one MEMORY.md per topic."""
    results: list[tuple[str, Path]] = []
    if not memory_root.is_dir():
        return results

    seen: set[Path] = set()
    for name in PREFERRED_TOPICS:
        p = memory_root / name
        idx = p / "MEMORY.md"
        if p.is_dir() and idx.is_file():
            results.append((name, idx))
            seen.add(p)

    for child in sorted(memory_root.iterdir(), key=lambda p: p.name.lower()):
        if not child.is_dir() or child in seen:
            continue
        if child.name in SKIP_DIR_NAMES or child.name.startswith(".") or child.name == "TODO":
            continue
        idx = child / "MEMORY.md"
        if idx.is_file():
            results.append((child.name, idx))

    return results


def parse_sections(text: str, detect_archive: bool = False) -> list[Section]:
    """Parse #–###### headings with 1-based inclusive line ranges, skipping fenced code blocks."""
    lines = text.splitlines()
    _, body_start_0 = parse_frontmatter(text)
    in_fence = False
    fence_char = ""
    raw_headings: list[tuple[int, str, int, bool]] = []
    archive_level: int | None = None

    for idx in range(body_start_0, len(lines)):
        line = lines[idx]
        fm = FENCE_RE.match(line)
        if fm:
            marker = fm.group(1)[0]
            if not in_fence:
                in_fence = True
                fence_char = marker
            elif marker == fence_char:
                in_fence = False
                fence_char = ""
            continue
        if in_fence:
            continue
        hm = HEADING_RE.match(line)
        if hm:
            level = len(hm.group(1))
            title = hm.group(2).strip()
            is_arch = False
            if detect_archive:
                if archive_level is not None and level <= archive_level:
                    archive_level = None
                if ARCHIVE_HEADING_RE.match(line.strip()):
                    archive_level = level
                is_arch = archive_level is not None
            raw_headings.append((level, title, idx + 1, is_arch))

    sections: list[Section] = []
    total_lines = len(lines)
    for i, (level, title, start_line, is_arch) in enumerate(raw_headings):
        end_line = total_lines
        for j in range(i + 1, len(raw_headings)):
            next_level, _, next_line, _ = raw_headings[j]
            if next_level <= level:
                end_line = next_line - 1
                break
        sections.append(
            Section(level=level, title=title, start_line=start_line, end_line=end_line, archived=is_arch)
        )
    return sections


def parse_index_file(
    topic: str,
    index_path: Path,
    memory_root: Path,
    project_root: Path,
) -> tuple[str, list[Section], list[IndexEntry], int, int]:
    """Parse a topic's MEMORY.md preserving full #–###### heading structure.

    Returns (first_title, sections, entries, archived_count, total_lines).
    """
    text = index_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    sections = parse_sections(text, detect_archive=True)
    first_title = sections[0].title if sections else topic

    try:
        index_rel = ".project-memory/" + index_path.relative_to(memory_root).as_posix()
    except ValueError:
        index_rel = index_path.as_posix()

    entries: list[IndexEntry] = []
    heading_stack: list[tuple[int, str]] = []
    archive_level: int | None = None
    archived_count = 0

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            continue
        hm = HEADING_RE.match(stripped)
        if hm:
            level = len(hm.group(1))
            title = hm.group(2).strip()
            if archive_level is not None and level <= archive_level:
                archive_level = None
            if ARCHIVE_HEADING_RE.match(stripped):
                archive_level = level
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()
            heading_stack.append((level, title))
            continue

        m = INDEX_LINK_RE.match(line)
        if m:
            label, target = m.group(1).strip(), m.group(2).strip()
            target_clean = target.split("#", 1)[0].strip()
            resolved: Path | None = None
            if target_clean and not re.match(r"^[a-zA-Z]+://", target_clean):
                if topic == "Documents":
                    cand = (project_root / target_clean).resolve()
                    if not cand.exists():
                        cand = (index_path.parent / target_clean).resolve()
                else:
                    cand = (index_path.parent / target_clean).resolve()
                if cand.is_file():
                    resolved = cand
            is_arch = archive_level is not None
            if is_arch:
                archived_count += 1
            entries.append(
                IndexEntry(
                    topic=topic,
                    index_rel=index_rel,
                    lineno=lineno,
                    heading_chain=tuple(heading_stack),
                    label=label,
                    target=target,
                    resolved_path=resolved,
                    raw_line=line.rstrip(),
                    archived=is_arch,
                )
            )

    return first_title, sections, entries, archived_count, len(lines)


def is_empty_index(index_path: Path) -> bool:
    for line in index_path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("<!--"):
            continue
        return False
    return True


class StalenessChecker:
    def __init__(self, project_root: Path, enabled: bool) -> None:
        self.project_root = project_root
        self.enabled = enabled
        self._is_git = False
        self._dirty_files: set[str] = set()
        self._working_renames: dict[str, str] = {}
        self._working_deleted: set[str] = set()
        self._commit_diff_cache: dict[str, tuple[dict[str, str], set[str], set[str]]] = {}
        self._meta_cache: dict[Path, dict[str, object]] = {}

        if enabled:
            rc, out = run_git(project_root, ["rev-parse", "--is-inside-work-tree"])
            if rc == 0 and out == "true":
                self._is_git = True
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
                                self._working_renames[old_clean] = new_clean
                            self._dirty_files.add(new_clean)
                        else:
                            clean = unquote_git_path(payload)
                            if "D" in xy:
                                self._working_deleted.add(clean)
                            else:
                                self._dirty_files.add(clean)

    def _get_commit_diff(self, commit_str: str) -> tuple[dict[str, str], set[str], set[str]]:
        if commit_str in self._commit_diff_cache:
            return self._commit_diff_cache[commit_str]

        renames: dict[str, str] = {}
        deleted: set[str] = set()
        modified: set[str] = set()
        rc, out = run_git(self.project_root, ["diff", "--name-status", "-M", f"{commit_str}..HEAD"])
        if rc == 0 and out:
            for line in out.splitlines():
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

        result = (renames, deleted, modified)
        self._commit_diff_cache[commit_str] = result
        return result

    def get_meta(self, path: Path) -> dict[str, object]:
        if path not in self._meta_cache:
            try:
                head = path.read_text(encoding="utf-8", errors="replace")[:4096]
                meta, _ = parse_frontmatter(head)
            except OSError:
                meta = {}
            self._meta_cache[path] = meta
        return self._meta_cache[path]

    def is_always_read(self, path: Path | None) -> bool:
        if path is None or not path.is_file():
            return False
        return self.get_meta(path).get("always_read") is True

    def check(self, path: Path | None) -> str | None:
        if not self.enabled or not self._is_git or path is None or not path.is_file():
            return None
        meta = self.get_meta(path)
        sources = meta.get("sources")
        commit = meta.get("verified_commit")
        if not isinstance(sources, list) or not sources:
            return None

        str_sources = [str(s).strip() for s in sources if str(s).strip()]
        if not str_sources:
            return None

        commit_str = str(commit).strip() if isinstance(commit, str) else ""
        commit_renames, commit_deleted, commit_modified = (
            self._get_commit_diff(commit_str) if commit_str else ({}, set(), set())
        )

        combined_renames: dict[str, str] = {}
        for old_p, mid_p in commit_renames.items():
            combined_renames[old_p] = self._working_renames.get(mid_p, mid_p)
        for old_p, new_p in self._working_renames.items():
            if old_p not in combined_renames:
                combined_renames[old_p] = new_p

        renamed: list[tuple[str, str]] = []
        removed: list[str] = []
        modified: set[str] = set()
        handled_sources: set[str] = set()

        for src in str_sources:
            src_norm = src.lstrip("./").rstrip("/")
            if (
                not GLOB_META_RE.search(src_norm)
                and src_norm in combined_renames
                and source_exists(self.project_root, combined_renames[src_norm])
            ):
                renamed.append((src_norm, combined_renames[src_norm]))
                handled_sources.add(src_norm)
                continue
            if not source_exists(self.project_root, src):
                removed.append(src)
                handled_sources.add(src_norm)
                continue

        for candidate in self._dirty_files | commit_modified:
            for src in str_sources:
                src_norm = src.lstrip("./").rstrip("/")
                if src_norm in handled_sources:
                    continue
                if path_matches_source(candidate, src):
                    modified.add(candidate)

        for candidate in self._working_deleted | commit_deleted:
            if candidate in combined_renames:
                continue
            for src in str_sources:
                src_norm = src.lstrip("./").rstrip("/")
                if src_norm in handled_sources:
                    continue
                if path_matches_source(candidate, src) and candidate not in removed:
                    removed.append(candidate)

        if not renamed and not removed and not modified:
            return None

        parts: list[str] = []
        if renamed:
            if len(renamed) == 1:
                old_p, new_p = renamed[0]
                parts.append(f"renamed {old_p} -> {new_p}")
            else:
                preview = ", ".join(f"{o} -> {n}" for o, n in renamed[:2])
                extra = f", +{len(renamed) - 2} more" if len(renamed) > 2 else ""
                parts.append(f"{len(renamed)} renamed ({preview}{extra})")
        if removed:
            parts.append(f"{len(removed)} removed")
        if modified:
            parts.append(f"{len(modified)} modified")

        suffix = f" since {commit_str[:7]}" if commit_str else ""
        return f"[STALE: {', '.join(parts)}{suffix}]"


def matches_paths(entry: IndexEntry, paths: list[str], checker: StalenessChecker) -> bool:
    if not paths:
        return True
    meta = checker.get_meta(entry.resolved_path) if entry.resolved_path else {}
    patterns: list[str] = []
    for key in ("sources", "scope"):
        val = meta.get(key)
        if isinstance(val, list):
            patterns.extend(str(x).strip() for x in val if str(x).strip())
        elif isinstance(val, str) and val.strip():
            patterns.append(val.strip())

    raw_lower = entry.raw_line.lower()
    for p in paths:
        p_norm = p.strip().lstrip("./")
        if not p_norm:
            continue
        if p_norm.lower() in raw_lower:
            return True
        for pat in patterns:
            pat_norm = pat.lstrip("./").rstrip("/")
            if (
                p_norm == pat_norm
                or p_norm.startswith(pat_norm + "/")
                or pat_norm.startswith(p_norm + "/")
                or fnmatch.fnmatch(p_norm, pat)
            ):
                return True
    return False


def matches_query(entry: IndexEntry, terms: list[str], checker: StalenessChecker) -> bool:
    if not terms:
        return True
    heading_text = " ".join(t for _, t in entry.heading_chain)
    haystack_parts = [entry.topic, heading_text, entry.label, entry.target, entry.raw_line]
    if entry.resolved_path:
        meta = checker.get_meta(entry.resolved_path)
        for key in ("sources", "scope"):
            val = meta.get(key)
            if isinstance(val, list):
                haystack_parts.extend(str(x) for x in val)
            elif isinstance(val, str):
                haystack_parts.append(val)
    haystack = " ".join(haystack_parts).lower()
    return any(term in haystack for term in terms)


def annotate_index_line(entry: IndexEntry, checker: StalenessChecker) -> str:
    tags: list[str] = []
    if entry.topic not in MUST_READ_TOPICS and checker.is_always_read(entry.resolved_path):
        tags.append("[MUST-READ]")
    stale = checker.check(entry.resolved_path)
    if stale:
        tags.append(stale)
    return f"{entry.raw_line} {' '.join(tags)}" if tags else entry.raw_line


def render_must_read_notice(
    populated: list[tuple[str, str, str, list[Section], list[IndexEntry], int, int]],
    memory_root: Path,
    checker: StalenessChecker,
) -> list[str]:
    """Declare [MUST-READ] topics and always_read entries without inlining body text."""
    notice_items: list[str] = []
    seen_bodies: set[Path] = set()

    for topic, rel, _title, _secs, visible, _arch, _total in populated:
        if topic in MUST_READ_TOPICS and visible:
            notice_items.append(f"- {rel} ({len(visible)} active entry/entries) — read applicable bodies before modifying")
            for e in visible:
                if e.resolved_path:
                    seen_bodies.add(e.resolved_path)

    for topic, _rel, _title, _secs, visible, _arch, _total in populated:
        if topic in MUST_READ_TOPICS:
            continue
        for e in visible:
            if e.resolved_path and e.resolved_path not in seen_bodies and checker.is_always_read(e.resolved_path):
                seen_bodies.add(e.resolved_path)
                try:
                    body_rel = ".project-memory/" + e.resolved_path.relative_to(memory_root).as_posix()
                except ValueError:
                    body_rel = e.resolved_path.as_posix()
                notice_items.append(f"- {body_rel} (marked always_read: true)")

    if not notice_items:
        return []

    return [
        "===== [MUST-READ] Global Constraints (inspect via --outline / --section or read_file) =====",
        *notice_items,
        "",
    ]


def render_index_outline_lines(
    topic: str,
    rel: str,
    sections: list[Section],
    visible_entries: list[IndexEntry],
    archived_count: int,
    total_lines: int,
    include_archived: bool,
    checker: StalenessChecker,
) -> list[str]:
    """Render complete #–###### heading outline for a MEMORY.md file (no truncation)."""
    stale_total = sum(1 for e in visible_entries if checker.check(e.resolved_path))
    stats = [f"{len(visible_entries)} active"]
    if archived_count and not include_archived:
        stats.append(f"{archived_count} archived")
    if stale_total:
        stats.append(f"{stale_total} STALE")
    stats.append(f"{total_lines} lines")

    must_tag = " [MUST-READ]" if topic in MUST_READ_TOPICS else ""
    out = [f"===== Outline: {rel}{must_tag} ({', '.join(stats)}) ====="]

    shown_sections = [s for s in sections if include_archived or not s.archived]
    if not shown_sections:
        out.append(f"(no Markdown headings; {len(visible_entries)} entries)")
    else:
        for sec in shown_sections:
            sec_entries = [e for e in visible_entries if sec.start_line <= e.lineno <= sec.end_line]
            sec_stale = sum(1 for e in sec_entries if checker.check(e.resolved_path))
            counts = [f"{len(sec_entries)} entries" if len(sec_entries) != 1 else "1 entry"]
            if sec_stale:
                counts.append(f"{sec_stale} STALE")
            indent = "  " * max(0, sec.level - 1)
            prefix = "#" * sec.level
            out.append(
                f"{indent}- L{sec.start_line}-L{sec.end_line} ({', '.join(counts)}) {prefix} {sec.title}"
            )

    if archived_count and not include_archived:
        noun = "archived implemented plan entry/entries" if topic == "Plan" else "archived entry/entries"
        out.append(
            f"... ({archived_count} {noun} omitted; rerun with --include-archived to view)"
        )
    out.append("")
    return out


def render_todo(memory_root: Path, include_completed: bool) -> list[str]:
    todo_path = memory_root / "TODO" / "TODO.md"
    if not todo_path.is_file():
        return []
    lines = todo_path.read_text(encoding="utf-8", errors="replace").splitlines()
    kept: list[str] = []
    omitted = 0
    for line in lines:
        if not include_completed and COMPLETED_TODO_RE.match(line):
            omitted += 1
            continue
        kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()
    out = ["===== .project-memory/TODO/TODO.md =====", *kept]
    if omitted:
        out.append(f"... ({omitted} completed item(s) omitted; rerun with --include-completed-todo to view)")
    out.append("")
    return out


def resolve_memory_file(arg: str, project_root: Path, memory_root: Path) -> Path | None:
    raw = Path(arg)
    candidates = [raw] if raw.is_absolute() else [project_root / raw, memory_root / raw]
    for cand in candidates:
        resolved = cand.resolve()
        if resolved.is_file() and (
            resolved.is_relative_to(project_root) or resolved.is_relative_to(memory_root)
        ):
            return resolved
    return None


def cmd_outline(
    file_args: list[str],
    project_root: Path,
    memory_root: Path,
    include_archived: bool,
    checker: StalenessChecker,
) -> int:
    had_error = False
    out: list[str] = []
    for arg in file_args:
        path = resolve_memory_file(arg, project_root, memory_root)
        if path is None:
            print(f"Error: memory file not found: {arg}", file=sys.stderr)
            had_error = True
            continue
        try:
            rel_to_mem = path.relative_to(memory_root)
            display = ".project-memory/" + rel_to_mem.as_posix()
            topic = rel_to_mem.parts[0] if rel_to_mem.parts else ""
        except ValueError:
            display = path.relative_to(project_root).as_posix()
            topic = ""

        if path.name == "MEMORY.md" and topic:
            _title, sections, entries, archived_count, total_lines = parse_index_file(
                topic, path, memory_root, project_root
            )
            visible = [e for e in entries if include_archived or not e.archived]
            out.extend(
                render_index_outline_lines(
                    topic, display, sections, visible, archived_count, total_lines, include_archived, checker
                )
            )
            continue

        text = path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        meta, _ = parse_frontmatter(text)
        stale = checker.check(path)

        out.append(f"===== Outline: {display} ({len(lines)} lines) =====")
        meta_bits: list[str] = []
        if meta.get("sources"):
            meta_bits.append(f"sources={meta['sources']}")
        if meta.get("verified_commit"):
            meta_bits.append(f"verified_commit={meta['verified_commit']}")
        if meta.get("verified_at"):
            meta_bits.append(f"verified_at={meta['verified_at']}")
        if meta.get("always_read") is True:
            meta_bits.append("always_read=true [MUST-READ]")
        if stale:
            meta_bits.append(stale)
        if meta_bits:
            out.append("Metadata: " + ", ".join(meta_bits))

        sections = parse_sections(text)
        if not sections:
            out.append("(no Markdown headings found; read the file directly)")
        else:
            for sec in sections:
                indent = "  " * max(0, sec.level - 1)
                prefix = "#" * sec.level
                span = sec.end_line - sec.start_line + 1
                out.append(f"{indent}- L{sec.start_line}-L{sec.end_line} ({span}L) {prefix} {sec.title}")
        out.append("")

    if out:
        print("\n".join(out).rstrip())
    return 1 if had_error else 0


def cmd_section(
    file_arg: str,
    target: str,
    project_root: Path,
    memory_root: Path,
    checker: StalenessChecker,
) -> int:
    path = resolve_memory_file(file_arg, project_root, memory_root)
    if path is None:
        print(f"Error: memory file not found: {file_arg}", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    try:
        rel_to_mem = path.relative_to(memory_root)
        display = ".project-memory/" + rel_to_mem.as_posix()
        topic = rel_to_mem.parts[0] if rel_to_mem.parts else ""
    except ValueError:
        display = path.relative_to(project_root).as_posix()
        topic = ""

    # If reading a MEMORY.md section, precompute line annotations ([STALE] / [MUST-READ])
    annotated_by_line: dict[int, str] = {}
    if path.name == "MEMORY.md" and topic:
        _, _, entries, _, _ = parse_index_file(topic, path, memory_root, project_root)
        for e in entries:
            annotated_by_line[e.lineno] = annotate_index_line(e, checker)

    def format_line(lineno: int) -> str:
        content = annotated_by_line.get(lineno, lines[lineno - 1])
        return f"{lineno}: {content}"

    range_match = re.match(r"^L?(\d+)(?:-L?(\d+))?$", target.strip(), re.IGNORECASE)
    if range_match:
        start = max(1, int(range_match.group(1)))
        end = int(range_match.group(2)) if range_match.group(2) else min(len(lines), start + 60)
        end = min(len(lines), max(start, end))
        print(f"===== Section: {display} (L{start}-L{end}) =====")
        for lineno in range(start, end + 1):
            print(format_line(lineno))
        return 0

    sections = parse_sections(text, detect_archive=(path.name == "MEMORY.md"))
    needle = target.strip().lower()
    matched = [s for s in sections if needle in s.title.lower()]
    if not matched:
        print(f"Error: no heading matching '{target}' in {display}", file=sys.stderr)
        if sections:
            print("Available headings:", file=sys.stderr)
            for s in sections:
                print(f"  L{s.start_line}-L{s.end_line}: {'#' * s.level} {s.title}", file=sys.stderr)
        return 1

    exact = [s for s in matched if s.title.lower() == needle]
    chosen = exact if exact else matched
    for sec in chosen:
        print(f"===== Section: {display} :: {'#' * sec.level} {sec.title} (L{sec.start_line}-L{sec.end_line}) =====")
        for lineno in range(sec.start_line, sec.end_line + 1):
            print(format_line(lineno))
        print("")
    return 0


def collect_archived_body_paths(memory_root: Path, project_root: Path) -> set[Path]:
    """Return resolved body paths currently listed under an Archive heading in any topic MEMORY.md."""
    archived: set[Path] = set()
    for topic, idx_path in find_index_files(memory_root):
        if topic == "Documents":
            continue
        _, _, entries, _, _ = parse_index_file(topic, idx_path, memory_root, project_root)
        for e in entries:
            if e.archived and e.resolved_path is not None:
                archived.add(e.resolved_path)
    return archived


def cmd_search(
    query: str,
    project_root: Path,
    memory_root: Path,
    include_archived: bool,
    topics_filter: set[str] | None,
) -> int:
    terms = [t.lower() for t in re.split(r"[\s,]+", query.strip()) if t]
    if not terms:
        print("Error: --search requires at least one keyword", file=sys.stderr)
        return 1

    archived_bodies = set() if include_archived else collect_archived_body_paths(memory_root, project_root)

    hits: list[str] = []
    for md in sorted(memory_root.rglob("*.md"), key=lambda p: p.as_posix().lower()):
        rel_parts = md.relative_to(memory_root).parts
        if any(part in SKIP_DIR_NAMES or part.startswith(".") for part in rel_parts):
            continue
        if md.name == "MEMORY.md" or rel_parts[0] == "TODO":
            continue
        if topics_filter and rel_parts[0].lower() not in topics_filter:
            continue
        if not include_archived and md.resolve() in archived_bodies:
            continue

        text = md.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        sections = parse_sections(text)
        rel_display = ".project-memory/" + md.relative_to(memory_root).as_posix()

        matched_lines: list[tuple[int, str]] = []
        for idx, line in enumerate(lines, start=1):
            low = line.lower()
            if all(t in low for t in terms) or (len(terms) > 1 and any(t in low for t in terms)):
                matched_lines.append((idx, line.strip()))
        all_match = [(i, l) for i, l in matched_lines if all(t in l.lower() for t in terms)]
        chosen_lines = all_match if all_match else matched_lines
        if not chosen_lines:
            continue

        shown_sections: dict[tuple[int, int, str], list[tuple[int, str]]] = {}
        for lineno, snippet in chosen_lines[:10]:
            enclosing = None
            for sec in sections:
                if sec.start_line <= lineno <= sec.end_line:
                    enclosing = sec
            sec_key = (
                (enclosing.start_line, enclosing.end_line, f"{'#' * enclosing.level} {enclosing.title}")
                if enclosing
                else (1, len(lines), "(top-level)")
            )
            shown_sections.setdefault(sec_key, []).append((lineno, snippet))

        hits.append(f"===== Match: {rel_display} =====")
        for (s_start, s_end, s_title), snippets in shown_sections.items():
            hits.append(f"- L{s_start}-L{s_end} {s_title}")
            for lineno, snippet in snippets[:3]:
                trimmed = snippet if len(snippet) <= 140 else snippet[:137] + "..."
                hits.append(f"    L{lineno}: {trimmed}")
        hits.append("")

    if not hits:
        print(f"read-index-memory: no body matches found for '{query}'.")
        return 0
    print("\n".join(hits).rstrip())
    return 0


def render_l1_index(
    topic: str,
    rel: str,
    idx_path: Path,
    entries: list[IndexEntry],
    visible: list[IndexEntry],
    archived_count: int,
    include_archived: bool,
    filtering_active: bool,
    checker: StalenessChecker,
) -> list[str]:
    """Render a topic's MEMORY.md in L1 mode preserving full #–###### heading structure."""
    must_tag = " [MUST-READ]" if topic in MUST_READ_TOPICS else ""
    out = [f"===== {rel}{must_tag} ====="]

    if not filtering_active:
        annotated_by_line = {e.lineno: annotate_index_line(e, checker) for e in visible}
        raw_lines = idx_path.read_text(encoding="utf-8", errors="replace").splitlines()
        archive_level: int | None = None
        for lineno, raw in enumerate(raw_lines, start=1):
            stripped = raw.strip()
            hm = HEADING_RE.match(stripped)
            if hm:
                level = len(hm.group(1))
                if archive_level is not None and level <= archive_level:
                    archive_level = None
                if ARCHIVE_HEADING_RE.match(stripped):
                    archive_level = level
                if archive_level is not None and not include_archived:
                    continue
                out.append(raw.rstrip())
                continue
            if archive_level is not None and not include_archived:
                continue
            if lineno in annotated_by_line:
                out.append(annotated_by_line[lineno])
            elif stripped:
                out.append(raw.rstrip())
    else:
        # Filtered view: emit only ancestor headings needed for the matched entries
        emitted_chain: tuple[tuple[int, str], ...] = ()
        for entry in visible:
            common = 0
            while (
                common < len(emitted_chain)
                and common < len(entry.heading_chain)
                and emitted_chain[common] == entry.heading_chain[common]
            ):
                common += 1
            for level, title in entry.heading_chain[common:]:
                out.append(f"{'#' * level} {title}")
            emitted_chain = entry.heading_chain
            out.append(annotate_index_line(entry, checker))

    if archived_count and not include_archived and not filtering_active:
        noun = "archived implemented plan entry/entries" if topic == "Plan" else "archived entry/entries"
        out.append(
            f"... ({archived_count} {noun} omitted; rerun with --include-archived to view)"
        )
    out.append("")
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Read .project-memory/ topic indexes, outlines, and sections progressively."
    )
    p.add_argument(
        "project_dir",
        nargs="?",
        default=None,
        help="Optional project root directory (auto-discovers upward from cwd if omitted).",
    )
    p.add_argument("--topics", default="", help="Comma-separated topic names to include (e.g. Design,Commands).")
    p.add_argument("--query", default="", help="Filter index entries by keyword(s) (space or comma separated).")
    p.add_argument("--path", nargs="*", default=[], help="Filter index entries related to repo-relative path(s).")
    p.add_argument("--changed", action="store_true", help="Filter index entries related to current git changes.")
    p.add_argument("--outline", nargs="+", default=[], help="Print #–###### heading outline + line ranges for MEMORY.md or body file(s).")
    p.add_argument("--section", nargs=2, metavar=("FILE", "TARGET"), default=None, help="Read a specific heading or line range (e.g. L15-L58) from a MEMORY.md or body file.")
    p.add_argument("--search", default="", help="Search body content and return matching files + enclosing headings.")
    p.add_argument("--mode", choices=("auto", "full", "overview"), default="auto", help="Index rendering mode (default: auto).")
    p.add_argument("--max-bytes", type=int, default=12000, help="Byte budget before auto mode switches to L0 MEMORY.md outline overview (default: 12000).")
    p.add_argument("--include-archived", action="store_true", help="Include archived Plan entries under Implemented Archive.")
    p.add_argument("--include-completed-todo", action="store_true", help="Include completed - [x] items from TODO/TODO.md.")
    p.add_argument("--no-stale-check", action="store_true", help="Skip git staleness checks on frontmatter sources.")
    return p


def main() -> int:
    args = build_parser().parse_args()

    if args.project_dir:
        explicit_path = Path(args.project_dir).resolve()
        if not explicit_path.is_dir():
            print(f"Error: project directory does not exist: {explicit_path}", file=sys.stderr)
            return 1

    project_root, memory_root, worktree_note = resolve_project_root(args.project_dir)
    if memory_root is None or not memory_root.is_dir():
        print(
            "read-index-memory: project has no .project-memory/ yet, no memory index to read.",
            file=sys.stderr,
        )
        return 0

    topics_filter = (
        {t.strip().lower() for t in args.topics.split(",") if t.strip()}
        if args.topics
        else None
    )
    checker = StalenessChecker(project_root, enabled=not args.no_stale_check)

    if worktree_note:
        print(worktree_note)
        print("")

    if args.outline:
        return cmd_outline(args.outline, project_root, memory_root, args.include_archived, checker)
    if args.section:
        return cmd_section(args.section[0], args.section[1], project_root, memory_root, checker)
    if args.search:
        return cmd_search(args.search, project_root, memory_root, args.include_archived, topics_filter)

    filter_paths = list(args.path or [])
    if args.changed:
        rc, st_out = run_git(project_root, ["status", "--porcelain"])
        if rc == 0 and st_out:
            for raw in st_out.splitlines():
                if len(raw) >= 4:
                    payload = raw[3:]
                    if " -> " in payload:
                        payload = payload.split(" -> ", 1)[1]
                    changed_path = unquote_git_path(payload)
                    if changed_path == ".project-memory" or changed_path.startswith(".project-memory/"):
                        continue
                    filter_paths.append(changed_path)

    query_terms = [t.lower() for t in re.split(r"[\s,]+", args.query.strip()) if t] if args.query else []
    if args.changed and not filter_paths and not topics_filter and not query_terms:
        print("read-index-memory: working tree has no changed files to match.")
        return 0
    filtering_active = bool(topics_filter or query_terms or filter_paths or args.changed)

    index_files = find_index_files(memory_root)

    empty_topics: list[tuple[str, str]] = []
    populated_meta: list[tuple[str, str, Path, str, list[Section], list[IndexEntry], list[IndexEntry], int, int]] = []

    for topic, idx_path in index_files:
        if topics_filter and topic.lower() not in topics_filter:
            continue
        title, sections, entries, archived_count, total_lines = parse_index_file(
            topic, idx_path, memory_root, project_root
        )
        try:
            rel = ".project-memory/" + idx_path.relative_to(memory_root).as_posix()
        except ValueError:
            rel = idx_path.as_posix()

        if is_empty_index(idx_path):
            empty_topics.append((rel, title))
            continue

        visible = [e for e in entries if args.include_archived or not e.archived]
        if query_terms:
            visible = [e for e in visible if matches_query(e, query_terms, checker)]
        if filter_paths:
            visible = [e for e in visible if matches_paths(e, filter_paths, checker)]

        populated_meta.append(
            (topic, rel, idx_path, title, sections, entries, visible, archived_count, total_lines)
        )

    must_read_lines = (
        render_must_read_notice(
            [(t, rel, ti, secs, vis, arch, tot) for t, rel, _, ti, secs, _, vis, arch, tot in populated_meta],
            memory_root,
            checker,
        )
        if not filtering_active
        else []
    )
    todo_lines = render_todo(memory_root, args.include_completed_todo) if not filtering_active else []

    l1_lines: list[str] = []
    for topic, rel, idx_path, _title, _secs, entries, visible, archived_count, _total in populated_meta:
        if filtering_active and not visible:
            continue
        l1_lines.extend(
            render_l1_index(
                topic, rel, idx_path, entries, visible, archived_count, args.include_archived, filtering_active, checker
            )
        )

    empty_lines: list[str] = []
    if empty_topics and not filtering_active:
        empty_lines.append(f"===== Empty topics ({len(empty_topics)}, no indexed bodies yet) =====")
        for rel, clean_title in empty_topics:
            empty_lines.append(f"- {rel} — {clean_title}")
        empty_lines.append("")

    full_output = "\n".join([*must_read_lines, *l1_lines, *empty_lines, *todo_lines]).rstrip()
    full_bytes = len(full_output.encode("utf-8"))

    use_overview = args.mode == "overview" or (
        args.mode == "auto" and not filtering_active and full_bytes > args.max_bytes
    )

    if not use_overview:
        if not full_output:
            if filtering_active:
                print("read-index-memory: no index entries matched the given filter.")
            else:
                print(
                    "read-index-memory: no MEMORY.md index or TODO file found under .project-memory/.",
                    file=sys.stderr,
                )
            return 0
        print(full_output)
        return 0

    # Scale Path: L0 Overview — full #–###### heading outline of every populated MEMORY.md
    l0_lines: list[str] = []
    l0_lines.extend(must_read_lines)
    l0_lines.append(
        f"===== L0 Memory Overview (L1 index is {full_bytes} bytes > --max-bytes {args.max_bytes}) ====="
    )
    l0_lines.append(
        "Showing complete #–###### heading outlines for all populated MEMORY.md files "
        "(drill down with --section <MEMORY.md> <heading>, --topics, --query, --path, or --changed):"
    )
    l0_lines.append("")
    for topic, rel, _idx_path, _title, sections, _entries, visible, archived_count, total_lines in populated_meta:
        l0_lines.extend(
            render_index_outline_lines(
                topic, rel, sections, visible, archived_count, total_lines, args.include_archived, checker
            )
        )
    l0_lines.extend(empty_lines)
    l0_lines.extend(todo_lines)
    l0_lines.append("Drill-down commands:")
    l0_lines.append("  --section <MEMORY.md> <heading> Read one heading group from a topic MEMORY.md")
    l0_lines.append("  --topics Design,Commands        Read full L1 indexes for selected topics")
    l0_lines.append("  --query <keywords>              Filter index entries by keyword")
    l0_lines.append("  --path <repo/path>              Filter index entries matching source paths")
    l0_lines.append("  --changed                       Filter index entries matching current git changes")
    l0_lines.append("  --outline <body.md>             Read #–###### heading outline + line ranges of a body")
    l0_lines.append("  --section <body.md> <heading>   Read one section from a body file")
    l0_lines.append("  --search <keywords>             Search across bodies and return matching sections")
    print("\n".join(l0_lines).rstrip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
