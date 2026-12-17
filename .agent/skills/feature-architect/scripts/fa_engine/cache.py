#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Feature Architect v2 — Incremental Content-Hash Cache, Classifier & Symbol-Loss Guard (`cache.py`).

Capabilities:
  - Per-file SHA-256 digests (`compute_incremental_diff` — backward-compatible)
  - 3-tier change classification (`NONE` / `CONTENT` / `STRUCTURAL`) via `classify_incremental_changes`
  - `(content_sha256 + analyzer_version)` parse result cache (`get_cached_parse` / `put_cached_parse`)
  - Fail-closed symbol preservation gate (`validate_symbol_preservation`)
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_LINE_COMMENT_RE = re.compile(r"(?<!:)//[^\n]*")
_HASH_COMMENT_RE = re.compile(r"(?m)^\s*#[^\n]*")
_WS_RE = re.compile(r"\s+")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_file(path: Path) -> str:
    """Public helper returning hex SHA-256 digest of `path`."""
    return _sha256_file(path)


def compute_structural_fingerprint(text: str) -> str:
    """Compute SHA-256 over comment-stripped, whitespace-normalized source text."""
    stripped = _BLOCK_COMMENT_RE.sub(" ", text)
    stripped = _LINE_COMMENT_RE.sub(" ", stripped)
    stripped = _HASH_COMMENT_RE.sub(" ", stripped)
    normalized = _WS_RE.sub(" ", stripped).strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def compute_incremental_diff(
    project_root: Path,
    files: list[Path],
    *,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """Compare current file SHA-256 digests against cached manifest and update the manifest."""
    resolved_cache_dir = cache_dir or (project_root / ".fa" / "cache")
    resolved_cache_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = resolved_cache_dir / "file-hashes.json"

    previous: dict[str, str] = {}
    if manifest_path.is_file():
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                previous = {str(k): str(v) for k, v in data.items()}
        except (OSError, ValueError):
            previous = {}

    current: dict[str, str] = {}
    changed: list[str] = []
    unchanged: list[str] = []
    root_resolved = project_root.resolve()

    for fp in sorted(files):
        if not fp.is_file():
            continue
        rel = fp.resolve().relative_to(root_resolved).as_posix()
        digest = _sha256_file(fp)
        current[rel] = digest
        if previous.get(rel) == digest:
            unchanged.append(rel)
        else:
            changed.append(rel)

    manifest_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "changed_files": changed,
        "unchanged_files": unchanged,
        "total_tracked": len(current),
    }


def classify_incremental_changes(
    project_root: Path,
    files: list[Path],
    *,
    cache_dir: Path | None = None,
    analyzer_version: str = "2.0.0",
) -> dict[str, Any]:
    """Classify each file change as `NONE`, `CONTENT`, or `STRUCTURAL` and persist fingerprints."""
    resolved_cache_dir = cache_dir or (project_root / ".fa" / "cache")
    resolved_cache_dir.mkdir(parents=True, exist_ok=True)
    fp_path = resolved_cache_dir / "fingerprints.json"

    previous: dict[str, dict[str, str]] = {}
    if fp_path.is_file():
        try:
            raw = json.loads(fp_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                previous = {
                    str(k): dict(v)
                    for k, v in raw.items()
                    if isinstance(v, dict)
                }
        except (OSError, ValueError):
            previous = {}

    root_resolved = project_root.resolve()
    current: dict[str, dict[str, str]] = {}
    classifications: dict[str, str] = {}
    none_files: list[str] = []
    content_only_files: list[str] = []
    structural_files: list[str] = []

    for fp in sorted(files):
        if not fp.is_file():
            continue
        rel = fp.resolve().relative_to(root_resolved).as_posix()
        content_hash = _sha256_file(fp)
        try:
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        struct_hash = compute_structural_fingerprint(text)

        prev_rec = previous.get(rel)
        if prev_rec is None or prev_rec.get("analyzer_version") != analyzer_version:
            kind = "STRUCTURAL"
        elif prev_rec.get("content_sha256") == content_hash:
            kind = "NONE"
        elif prev_rec.get("structural_sha256") == struct_hash:
            kind = "CONTENT"
        else:
            kind = "STRUCTURAL"

        classifications[rel] = kind
        if kind == "NONE":
            none_files.append(rel)
        elif kind == "CONTENT":
            content_only_files.append(rel)
        else:
            structural_files.append(rel)

        current[rel] = {
            "content_sha256": content_hash,
            "structural_sha256": struct_hash,
            "analyzer_version": analyzer_version,
        }

    deleted_files = sorted(k for k in previous if k not in current)
    fp_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "classifications": classifications,
        "none_files": none_files,
        "content_only_files": content_only_files,
        "structural_files": structural_files,
        "deleted_files": deleted_files,
        "total_tracked": len(current),
    }


def _load_parse_cache(cache_dir: Path) -> dict[str, Any]:
    path = cache_dir / "parse-cache.json"
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def get_cached_parse(
    cache_dir: Path,
    rel_path: str,
    content_sha256: str,
    analyzer_version: str,
) -> dict[str, Any] | None:
    """Return cached parse payload only when both `content_sha256` and `analyzer_version` match."""
    norm = rel_path.replace("\\", "/").lstrip("./")
    data = _load_parse_cache(cache_dir)
    entry = data.get(norm)
    if not isinstance(entry, dict):
        return None
    if entry.get("content_sha256") != content_sha256 or entry.get("analyzer_version") != analyzer_version:
        return None
    payload = entry.get("payload")
    return dict(payload) if isinstance(payload, dict) else None


def put_cached_parse(
    cache_dir: Path,
    rel_path: str,
    content_sha256: str,
    analyzer_version: str,
    payload: dict[str, Any],
) -> None:
    """Store parsed artifact keyed by normalized path, `content_sha256`, and `analyzer_version`."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    norm = rel_path.replace("\\", "/").lstrip("./")
    data = _load_parse_cache(cache_dir)
    data[norm] = {
        "content_sha256": content_sha256,
        "analyzer_version": analyzer_version,
        "payload": payload,
    }
    (cache_dir / "parse-cache.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _symbol_key(sym: dict[str, Any]) -> tuple[str, str, str, str]:
    rel = str(sym.get("file", "")).replace("\\", "/").lstrip("./")
    kind = str(sym.get("kind", "")).strip()
    owner = str(sym.get("owner", "")).strip()
    name = str(sym.get("name", "")).strip()
    return (rel, kind, owner, name)


def _symbol_declared_in_source(source_text: str, name: str) -> bool:
    if not name:
        return False
    escaped = re.escape(name)
    decl_re = re.compile(
        rf"(?:^|\s)(?:export\s+(?:default\s+)?|async\s+|public\s+|private\s+|protected\s+|static\s+)*"
        rf"(?:def|class|function|interface|type|const|let|var|fn|func|enum|struct|record)\s+{escaped}\b"
        rf"|^\s*(?:async\s+|public\s+|private\s+|protected\s+|static\s+)*{escaped}\s*(?:<[^>]+>)?\s*\(",
        re.MULTILINE,
    )
    return bool(decl_re.search(source_text))


def validate_symbol_preservation(
    project_root: Path,
    previous_symbols: list[dict[str, Any]],
    current_symbols: list[dict[str, Any]],
    *,
    parse_errors: set[str] | None = None,
) -> dict[str, Any]:
    """Fail-closed symbol-loss gate preventing silent omission of surviving source symbols."""
    curr_keys = {_symbol_key(s) for s in current_symbols}
    err_files = {p.replace("\\", "/").lstrip("./") for p in (parse_errors or set())}
    root_resolved = project_root.resolve()

    preserved_count = 0
    deleted: list[dict[str, str]] = []
    still_present_omitted: list[dict[str, str]] = []
    unknown: list[dict[str, str]] = []

    file_text_cache: dict[str, str | None] = {}

    for sym in previous_symbols:
        key = _symbol_key(sym)
        rel, kind, owner, name = key
        record = {"file": rel, "kind": kind, "owner": owner, "name": name}
        if key in curr_keys:
            preserved_count += 1
            continue

        target = (root_resolved / rel).resolve()
        if not target.is_relative_to(root_resolved):
            unknown.append({**record, "reason": "outside_sandbox"})
            continue

        if not target.is_file():
            deleted.append({**record, "reason": "file_deleted"})
            continue

        if rel in err_files:
            unknown.append({**record, "reason": "parse_error"})
            continue

        if rel not in file_text_cache:
            try:
                file_text_cache[rel] = target.read_text(encoding="utf-8", errors="replace")
            except OSError:
                file_text_cache[rel] = None

        src = file_text_cache[rel]
        if src is None:
            unknown.append({**record, "reason": "unreadable_source"})
            continue

        if _symbol_declared_in_source(src, name):
            still_present_omitted.append({**record, "reason": "declaration_still_present_in_source"})
        else:
            deleted.append({**record, "reason": "verified_absent_in_source"})

    return {
        "blocked": bool(still_present_omitted or unknown),
        "preserved_count": preserved_count,
        "deleted": deleted,
        "still_present_omitted": still_present_omitted,
        "unknown": unknown,
    }
