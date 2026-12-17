# -*- coding: utf-8 -*-
"""Path-sandboxed source snippet reader (`snippets.py`) for `feature-architect` (`SSW-FA-001`).

Enforces strict `realpath` root containment, binary rejection, and a 2 MB file-size cap.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

MAX_SNIPPET_FILE_BYTES = 2 * 1024 * 1024
MAX_SNIPPET_LINES = 80
BINARY_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".pdf",
        ".zip",
        ".gz",
        ".tar",
        ".wasm",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".bin",
        ".class",
        ".jar",
    }
)


def read_sandboxed_snippet(
    project_root: Path,
    rel_path: str,
    *,
    start_line: int = 1,
    end_line: int | None = None,
    max_bytes: int = MAX_SNIPPET_FILE_BYTES,
) -> dict[str, Any]:
    """Read a bounded line slice from `rel_path` inside `project_root` safely."""
    if not rel_path or not rel_path.strip():
        raise ValueError("Empty snippet path is rejected.")

    candidate_input = Path(rel_path.strip())
    if candidate_input.is_absolute():
        raise ValueError(f"Absolute path outside project sandbox rejected: {rel_path}")

    root_resolved = project_root.resolve()
    target_resolved = (root_resolved / candidate_input).resolve()

    if not target_resolved.is_relative_to(root_resolved):
        raise ValueError(f"Path traversal escapes project root sandbox: {rel_path}")

    if not target_resolved.is_file():
        raise FileNotFoundError(f"Snippet target file not found: {rel_path}")

    if target_resolved.suffix.lower() in BINARY_EXTENSIONS:
        raise ValueError(f"Binary extension rejected by snippet sandbox: {rel_path}")

    size = target_resolved.stat().st_size
    if size > max_bytes:
        raise ValueError(f"File exceeds {max_bytes} byte snippet limit ({size} bytes): {rel_path}")

    raw_bytes = target_resolved.read_bytes()
    if b"\x00" in raw_bytes[:8192]:
        raise ValueError(f"Binary file (NUL bytes) rejected by snippet sandbox: {rel_path}")

    text = raw_bytes.decode("utf-8", errors="replace")
    lines = text.splitlines()
    total_lines = len(lines)

    s_line = max(1, int(start_line))
    requested_end = int(end_line) if end_line is not None else min(total_lines, s_line + MAX_SNIPPET_LINES - 1)
    capped_end = min(total_lines, max(s_line, requested_end), s_line + MAX_SNIPPET_LINES - 1)
    excerpt_lines = lines[s_line - 1 : capped_end] if total_lines else []

    return {
        "ok": True,
        "path": target_resolved.relative_to(root_resolved).as_posix(),
        "start_line": s_line,
        "end_line": capped_end if total_lines else 0,
        "total_lines": total_lines,
        "size_bytes": size,
        "content": "\n".join(excerpt_lines),
    }
