# -*- coding: utf-8 -*-
"""Kanonik Proje Artefakt Manifesti (`skillsetworks/artifact-manifest@1`) motoru.

Pure Python 3.11+ stdlib; harici bağımlılık, ağ çağrısı ve LLM kullanmaz.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

MANIFEST_SCHEMA_VERSION = "skillsetworks/artifact-manifest@1"
MANIFEST_REL_PATH = "docs/architecture/artifact-manifest.json"
CANONICAL_ROLES: frozenset[str] = frozenset(
    {
        "canonical_graph",
        "canonical_capability_map",
        "context_snapshot",
    }
)
REQUIRED_ENTRY_FIELDS: tuple[str, ...] = (
    "role",
    "schema",
    "path",
    "structure_hash",
    "producer",
)
OPTIONAL_ENTRY_FIELDS: tuple[str, ...] = ("graph_path",)

_HEX16_RE = re.compile(r"^[a-f0-9]{16}$")
_WIN_DRIVE_RE = re.compile(r"^[A-Za-z]:")
_CAP_HASH_RE = re.compile(r"<!--\s*GRAPH-HASH:\s*([a-f0-9]+)\s*-->")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_hex16(canonical_obj: Any) -> str:
    raw = json.dumps(canonical_obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def compute_kg_structure_hash(kg_dict: dict[str, Any]) -> str:
    """`knowledge-graph.json` için zaman damgasından/makine yolundan bağımsız çıplak 16-hex SHA-256."""
    nodes = sorted(
        [
            {
                "id": str(n.get("id", "")),
                "kind": str(n.get("kind", "")),
                "file": str(n.get("file", "")).replace("\\", "/"),
                "line": int(n.get("line", 0) or 0),
                "attrs": n.get("attrs") or {},
            }
            for n in (kg_dict.get("nodes") or [])
            if isinstance(n, dict)
        ],
        key=lambda x: (x["id"], x["kind"], x["file"], x["line"]),
    )
    edges = sorted(
        [
            {
                "source": str(e.get("source", "")),
                "target": str(e.get("target", "")),
                "kind": str(e.get("kind", "")),
                "unresolved": bool(e.get("unresolved", False)),
            }
            for e in (kg_dict.get("edges") or [])
            if isinstance(e, dict)
        ],
        key=lambda x: (x["source"], x["kind"], x["target"], x["unresolved"]),
    )
    canonical = {
        "schema_version": str(kg_dict.get("schema_version", "feature-architect/knowledge-graph@2")),
        "nodes": nodes,
        "edges": edges,
    }
    return _sha256_hex16(canonical)


def compute_snapshot_structure_hash(snapshot_dict: dict[str, Any]) -> str:
    """`context-snapshot.json` için mutlak kök yolları dışlayan deterministik çıplak 16-hex SHA-256."""
    facts = sorted(
        [
            {
                "id": str(f.get("id", "")),
                "code": str(f.get("code", "")),
                "severity": str(f.get("severity", "")),
                "status": str(f.get("status", "")),
                "location": str(f.get("location", "")).replace("\\", "/"),
            }
            for f in (snapshot_dict.get("facts") or [])
            if isinstance(f, dict)
        ],
        key=lambda x: (x["id"], x["code"], x["location"]),
    )
    canonical = {
        "schema_version": str(snapshot_dict.get("schema_version", "feature-architect/snapshot@2")),
        "engine_version": str(snapshot_dict.get("engine_version", "")),
        "input_hash": str(snapshot_dict.get("input_hash", "")),
        "entities_summary": snapshot_dict.get("entities_summary") or {},
        "graph_summary": snapshot_dict.get("graph_summary") or {},
        "unresolved_dependencies": sorted(
            [
                {
                    "source": str(u.get("source", "")),
                    "target": str(u.get("target", "")),
                    "kind": str(u.get("kind", "")),
                }
                for u in (snapshot_dict.get("unresolved_dependencies") or [])
                if isinstance(u, dict)
            ],
            key=lambda x: (x["kind"], x["source"], x["target"]),
        ),
        "facts": facts,
    }
    return _sha256_hex16(canonical)


def compute_app_map_structure_hash(graph: dict[str, Any]) -> str:
    """`app-map.graph.json` için `test_spec_scanner.compute_graph_structure_hash` ile birebir 16-hex."""
    canonical = {
        "schemaVersion": str(graph.get("schemaVersion", "app-map/graph@1")),
        "nodes": sorted(
            [
                {
                    "id": str(n.get("id", "")),
                    "type": str(n.get("type", "")),
                    "domain": str(n.get("domain", "")),
                    "path": str(n.get("path", "")),
                    "flowId": str(n.get("flowId", "")),
                    "title": str(n.get("title", "")),
                    "allowedRoles": sorted(str(r) for r in (n.get("allowedRoles") or [])),
                }
                for n in (graph.get("nodes") or [])
                if isinstance(n, dict)
            ],
            key=lambda x: (x["id"], x["type"], x["path"], x["flowId"]),
        ),
        "edges": sorted(
            [
                {
                    "id": str(e.get("id", "")),
                    "flowId": str(e.get("flowId", "")),
                    "from": str(e.get("from", "")),
                    "to": str(e.get("to", "")),
                    "edgeType": str(e.get("edgeType", "")),
                    "api": {
                        "method": str((e.get("api") or {}).get("method", "")),
                        "path": str((e.get("api") or {}).get("path", "")),
                    }
                    if e.get("api")
                    else None,
                }
                for e in (graph.get("edges") or [])
                if isinstance(e, dict)
            ],
            key=lambda x: (x["flowId"], x["from"], x["to"], x["id"]),
        ),
        "orphans": sorted(
            [
                {"type": str(o.get("type", "")), "target": str(o.get("target", ""))}
                for o in (graph.get("orphans") or [])
                if isinstance(o, dict)
            ],
            key=lambda x: (x["type"], x["target"]),
        ),
    }
    return _sha256_hex16(canonical)


def resolve_safe_rel_path(root: Path | str, target_path: Path | str) -> str | None:
    """`target_path` proje kökü içindeyse normalized relative POSIX path döner; dışındaysa `None`."""
    root_resolved = Path(root).resolve()
    raw = str(target_path)
    if not raw or raw.strip() != raw:
        return None

    candidate = Path(target_path)
    if not candidate.is_absolute():
        if "\\" in raw or _WIN_DRIVE_RE.match(raw):
            return None
        pure = PurePosixPath(raw)
        if pure.is_absolute() or ".." in pure.parts:
            return None
        abs_cand = (root_resolved / raw).resolve()
    else:
        abs_cand = candidate.resolve()

    try:
        rel = abs_cand.relative_to(root_resolved)
    except ValueError:
        return None

    if not rel.parts or ".." in rel.parts:
        return None
    return rel.as_posix()


def _validate_manifest_rel_path(root_resolved: Path, rel_str: Any) -> tuple[bool, Path | None]:
    """Manifest içindeki `path` / `graph_path` değerinin güvenli relative POSIX olduğunu doğrular."""
    if not isinstance(rel_str, str) or not rel_str:
        return False, None
    if "\\" in rel_str or rel_str.startswith("/") or _WIN_DRIVE_RE.match(rel_str):
        return False, None
    pure = PurePosixPath(rel_str)
    if pure.is_absolute() or ".." in pure.parts or not pure.parts:
        return False, None
    resolved = (root_resolved / rel_str).resolve()
    try:
        resolved.relative_to(root_resolved)
    except ValueError:
        return False, None
    return True, resolved


def _normalize_entry(entry: dict[str, Any]) -> dict[str, str]:
    normalized: dict[str, str] = {}
    for key in REQUIRED_ENTRY_FIELDS:
        normalized[key] = str(entry.get(key, "")).strip()
    for key in OPTIONAL_ENTRY_FIELDS:
        if entry.get(key):
            normalized[key] = str(entry[key]).strip()
    return normalized


def _atomic_write_json(dest: Path, data: dict[str, Any]) -> None:
    """CPython `NamedTemporaryFile(dir=parent, delete=False) + os.replace` atomik yazım."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    temp_path: str | None = None
    replaced = False
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=str(dest.parent),
            prefix=".artifact-manifest.",
            suffix=".tmp",
            delete=False,
            encoding="utf-8",
            newline="\n",
        ) as fh:
            temp_path = fh.name
            fh.write(payload)
        os.replace(temp_path, dest)
        replaced = True
    finally:
        if temp_path is not None and not replaced:
            try:
                os.unlink(temp_path)
            except OSError:
                pass


def manifest_path(root: Path | str) -> Path:
    return Path(root).resolve() / MANIFEST_REL_PATH


def load_artifact_manifest(root: Path | str) -> dict[str, Any]:
    path = manifest_path(root)
    return json.loads(path.read_text(encoding="utf-8"))


def upsert_artifacts(
    root: Path | str,
    entries: list[dict[str, Any]],
    *,
    project_root_name: str | None = None,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """`(role, path)` anahtarına göre manifest `artifacts` dizisine merge/upsert yapar (idempotent)."""
    root_resolved = Path(root).resolve()
    dest = root_resolved / MANIFEST_REL_PATH
    repo_name = project_root_name or root_resolved.name

    existing_doc: dict[str, Any] | None = None
    existing_artifacts: list[dict[str, Any]] = []
    if dest.is_file():
        existing_doc = json.loads(dest.read_text(encoding="utf-8"))
        if isinstance(existing_doc, dict) and isinstance(existing_doc.get("artifacts"), list):
            existing_artifacts = [
                _normalize_entry(item)
                for item in existing_doc["artifacts"]
                if isinstance(item, dict)
            ]

    merged: list[dict[str, str]] = list(existing_artifacts)
    index_by_key = {(item["role"], item["path"]): idx for idx, item in enumerate(merged)}
    changed = existing_doc is None

    for raw_entry in entries:
        norm = _normalize_entry(raw_entry)
        for req in REQUIRED_ENTRY_FIELDS:
            if not norm.get(req):
                raise ValueError(f"Manifest artefakt kaydında zorunlu alan eksik: {req}")
        if not _HEX16_RE.match(norm["structure_hash"]):
            raise ValueError(
                f"structure_hash çıplak 16-hex olmalı (sha256: öneki yok): {norm['structure_hash']}"
            )
        ok_path, _ = _validate_manifest_rel_path(root_resolved, norm["path"])
        if not ok_path:
            raise ValueError(f"Güvensiz artefakt yolu reddedildi: {norm['path']}")
        if "graph_path" in norm:
            ok_gp, _ = _validate_manifest_rel_path(root_resolved, norm["graph_path"])
            if not ok_gp:
                raise ValueError(f"Güvensiz graph_path reddedildi: {norm['graph_path']}")

        key = (norm["role"], norm["path"])
        if key in index_by_key:
            idx = index_by_key[key]
            if merged[idx] != norm:
                merged[idx] = norm
                changed = True
        else:
            index_by_key[key] = len(merged)
            merged.append(norm)
            changed = True

    merged.sort(key=lambda x: (x["role"], x["path"]))

    if not changed and existing_doc is not None:
        return {
            "path": dest.as_posix(),
            "written": False,
            "artifact_count": len(merged),
            "generated_at": existing_doc.get("generated_at", ""),
        }

    ts = generated_at or _utc_now_iso()
    doc = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "project_root_name": repo_name,
        "generated_at": ts,
        "artifacts": merged,
    }
    _atomic_write_json(dest, doc)
    return {
        "path": dest.as_posix(),
        "written": True,
        "artifact_count": len(merged),
        "generated_at": ts,
    }


def verify_artifact_manifest(
    root: Path | str,
    *,
    require_manifest: bool = False,
) -> dict[str, Any]:
    """`docs/architecture/artifact-manifest.json` şema, güvenlik ve tazelik doğrulaması."""
    root_resolved = Path(root).resolve()
    dest = root_resolved / MANIFEST_REL_PATH

    if not dest.is_file():
        if require_manifest:
            return {
                "status": "FAIL",
                "root": root_resolved.as_posix(),
                "manifest_path": MANIFEST_REL_PATH,
                "artifact_count": 0,
                "errors": [
                    {
                        "code": "E_MISSING_MANIFEST",
                        "message": f"{MANIFEST_REL_PATH} bulunamadı (--require-manifest aktif).",
                    }
                ],
            }
        return {
            "status": "SKIPPED",
            "root": root_resolved.as_posix(),
            "manifest_path": MANIFEST_REL_PATH,
            "artifact_count": 0,
            "reason": f"{MANIFEST_REL_PATH} yok (opsiyonel — --require-manifest ile zorlanır)",
            "errors": [],
        }

    try:
        doc = json.loads(dest.read_text(encoding="utf-8"))
    except Exception as exc:
        return {
            "status": "FAIL",
            "root": root_resolved.as_posix(),
            "manifest_path": MANIFEST_REL_PATH,
            "artifact_count": 0,
            "errors": [{"code": "E_INVALID_JSON", "message": f"Manifest JSON okunamadı: {exc}"}],
        }

    errors: list[dict[str, str]] = []
    if not isinstance(doc, dict):
        return {
            "status": "FAIL",
            "root": root_resolved.as_posix(),
            "manifest_path": MANIFEST_REL_PATH,
            "artifact_count": 0,
            "errors": [{"code": "E_BAD_SCHEMA", "message": "Manifest kökü JSON nesnesi (object) olmalı."}],
        }

    if doc.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        errors.append(
            {
                "code": "E_BAD_SCHEMA",
                "message": f"Beklenen schema_version='{MANIFEST_SCHEMA_VERSION}', gelen='{doc.get('schema_version')}'",
            }
        )
    if not isinstance(doc.get("project_root_name"), str) or not doc["project_root_name"].strip():
        errors.append({"code": "E_BAD_SCHEMA", "message": "project_root_name boş olmayan string olmalı."})
    if not isinstance(doc.get("generated_at"), str) or not doc["generated_at"].strip():
        errors.append({"code": "E_BAD_SCHEMA", "message": "generated_at boş olmayan ISO string olmalı."})

    artifacts = doc.get("artifacts")
    if not isinstance(artifacts, list):
        errors.append({"code": "E_BAD_SCHEMA", "message": "artifacts alanı JSON dizisi (list) olmalı."})
        return {
            "status": "FAIL",
            "root": root_resolved.as_posix(),
            "manifest_path": MANIFEST_REL_PATH,
            "artifact_count": 0,
            "errors": errors,
        }

    for idx, item in enumerate(artifacts):
        if not isinstance(item, dict):
            errors.append({"code": "E_BAD_SCHEMA", "message": f"artifacts[{idx}] nesne olmalı."})
            continue
        missing = [k for k in REQUIRED_ENTRY_FIELDS if not isinstance(item.get(k), str) or not item[k].strip()]
        if missing:
            errors.append({"code": "E_BAD_SCHEMA", "message": f"artifacts[{idx}] eksik alanlar: {', '.join(missing)}"})
            continue

        role = item["role"]
        rel_path = item["path"]
        declared_hash = item["structure_hash"]

        if not _HEX16_RE.match(declared_hash):
            errors.append(
                {
                    "code": "E_BAD_SCHEMA",
                    "message": f"artifacts[{idx}] ({role}) structure_hash çıplak 16-hex olmalı: '{declared_hash}'",
                }
            )
            continue

        ok_path, abs_path = _validate_manifest_rel_path(root_resolved, rel_path)
        if not ok_path or abs_path is None:
            errors.append(
                {
                    "code": "E_PATH_ESCAPE",
                    "message": f"artifacts[{idx}] ({role}) güvensiz veya kök dışı yol: '{rel_path}'",
                }
            )
            continue

        if not abs_path.is_file():
            errors.append(
                {
                    "code": "E_MISSING_ARTIFACT",
                    "message": f"artifacts[{idx}] ({role}) dosyası bulunamadı: '{rel_path}'",
                }
            )
            continue

        graph_abs: Path | None = None
        if item.get("graph_path"):
            ok_gp, graph_abs = _validate_manifest_rel_path(root_resolved, item["graph_path"])
            if not ok_gp or graph_abs is None:
                errors.append(
                    {
                        "code": "E_PATH_ESCAPE",
                        "message": f"artifacts[{idx}] ({role}) güvensiz graph_path: '{item['graph_path']}'",
                    }
                )
                continue
            if not graph_abs.is_file():
                errors.append(
                    {
                        "code": "E_MISSING_ARTIFACT",
                        "message": f"artifacts[{idx}] ({role}) graph_path bulunamadı: '{item['graph_path']}'",
                    }
                )
                continue

        # Canlı yapısal hash doğrulaması
        try:
            if role == "canonical_graph":
                live_hash = compute_kg_structure_hash(json.loads(abs_path.read_text(encoding="utf-8")))
                if live_hash != declared_hash:
                    errors.append(
                        {
                            "code": "E_HASH_MISMATCH",
                            "message": f"'{rel_path}' canlı hash ({live_hash}) ≠ manifest ({declared_hash}).",
                        }
                    )
            elif role == "context_snapshot":
                live_hash = compute_snapshot_structure_hash(json.loads(abs_path.read_text(encoding="utf-8")))
                if live_hash != declared_hash:
                    errors.append(
                        {
                            "code": "E_HASH_MISMATCH",
                            "message": f"'{rel_path}' canlı hash ({live_hash}) ≠ manifest ({declared_hash}).",
                        }
                    )
            elif role == "canonical_capability_map":
                cap_txt = abs_path.read_text(encoding="utf-8")
                m = _CAP_HASH_RE.search(cap_txt)
                md_hash = m.group(1) if m else ""
                if md_hash != declared_hash:
                    errors.append(
                        {
                            "code": "E_HASH_MISMATCH",
                            "message": f"'{rel_path}' GRAPH-HASH ({md_hash or 'yok'}) ≠ manifest ({declared_hash}).",
                        }
                    )
                if graph_abs is not None:
                    live_graph_hash = compute_app_map_structure_hash(json.loads(graph_abs.read_text(encoding="utf-8")))
                    if live_graph_hash != declared_hash:
                        errors.append(
                            {
                                "code": "E_HASH_MISMATCH",
                                "message": f"'{item['graph_path']}' canlı hash ({live_graph_hash}) ≠ manifest ({declared_hash}).",
                            }
                        )
        except Exception as exc:
            errors.append(
                {
                    "code": "E_INVALID_JSON",
                    "message": f"artifacts[{idx}] ({role}) doğrulanırken okuma hatası: {exc}",
                }
            )

    return {
        "status": "FAIL" if errors else "PASS",
        "root": root_resolved.as_posix(),
        "manifest_path": MANIFEST_REL_PATH,
        "artifact_count": len(artifacts),
        "errors": errors,
    }
