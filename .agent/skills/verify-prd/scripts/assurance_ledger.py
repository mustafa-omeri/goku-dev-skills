#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Yakınsayan Güvence Defteri & Kapsama Matrisi (`assurance_ledger.py`).

Pure Python stdlib CLI. Parmak izi, baseline diff ve V12 anti-AI-self-waiver
mantığı için `.agent/skills/feature-architect/scripts/fa_engine/sarif.py` yeniden kullanılır.

Alt komutlar:
  init          --root .
  plan          --root . [--lens L1,L3] [--json]
  ingest        --root . --findings f.json [--lens L3] [--reviewer r1] [--cells c.json]
  diff          --root . [--json]
  resolve       --root . --fp <fp> [--lock-type test|gate|na] [--lock-ref <ref>] [--variants N] [--note ...]
  waive         --root . --fp <fp> --status WAIVED|HOLD --reason ... --until YYYY-MM-DD --by <human>
  lesson        --root . --fp <fp> [--problem ...] [--root-cause ...] [--solution ...] [--kb <path>]
  record-sweep  --root . --reviewed X --cached Y --new Z --changed-files W [--n1 A --n2 B --overlap M]
  gate          --root . [--json]
  render        --root .
  compact       --root . [--days 90]
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

_FA_SCRIPTS = Path(__file__).resolve().parents[2] / "feature-architect" / "scripts"
if str(_FA_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_FA_SCRIPTS))

from fa_engine import sarif  # noqa: E402

SCHEMA_ID = "assurance-ledger/1"
DEFAULT_LEDGER_REL = "docs/assurance/ledger.json"
DEFAULT_REGISTRY_PATH = Path(__file__).resolve().parents[1] / "references" / "lens-registry.md"

_REGISTRY_VERSION_RE = re.compile(r"lens-registry-version:\s*([0-9-]+)")
_LENS_ITEM_RE = re.compile(
    r"^\s*-\s*\*\*(L\d+\.\d{2})\*\*(?:\s*\[domain:([a-z0-9-]+)\])?\s*(.+?)\s*$"
)
_USER_INTENT_TIER_ROW_RE = re.compile(r"^\|\s*([A-Za-z0-9_.-]+)\s*\|\s*([123])\s*\|\s*([^|]+)\|\s*([^|]+)\|")
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_IGNORE_PARTS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
    ".pytest_cache", ".coverage", "htmlcov", "yedekler", ".next", "target",
}
_SEV_RANK = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
_HIGH_PLUS = {"CRITICAL", "HIGH"}


def _today_iso() -> str:
    return dt.date.today().isoformat()


def _parse_iso(val: str | None) -> dt.date | None:
    if not val:
        return None
    try:
        return dt.date.fromisoformat(str(val).strip()[:10])
    except ValueError:
        return None


def _ledger_path(root: Path, ledger_rel: str = DEFAULT_LEDGER_REL) -> Path:
    p = Path(ledger_rel)
    return p if p.is_absolute() else root / p


def load_lens_registry(registry_path: Path | None = None) -> tuple[str, list[dict[str, str]]]:
    """Parse lens items directly from `lens-registry.md` (single source of truth)."""
    path = registry_path or DEFAULT_REGISTRY_PATH
    if not path.is_file():
        return "missing", []
    text = path.read_text(encoding="utf-8", errors="replace")
    vm = _REGISTRY_VERSION_RE.search(text)
    version = vm.group(1) if vm else "unversioned"
    items: list[dict[str, str]] = []
    for line in text.splitlines():
        m = _LENS_ITEM_RE.match(line)
        if not m:
            continue
        item_id, domain, desc = m.group(1), m.group(2) or "general", m.group(3)
        items.append({
            "id": item_id,
            "lens": item_id.split(".", 1)[0],
            "domain": domain,
            "description": desc,
        })
    return version, items


def _normalize_bytes(data: bytes) -> bytes:
    if b"\x00" not in data:
        return data.replace(b"\r\n", b"\n")
    return data


def _expand_surface_files(root: Path, globs: list[str]) -> list[Path]:
    """Expand surface globs while pruning `_IGNORE_PARTS` (node_modules, .git, dist...) BEFORE descent."""
    matched: dict[str, Path] = {}
    root_res = root.resolve()
    for pat in globs:
        clean = pat.strip().strip("`").replace("\\", "/")
        if not clean:
            continue
        if clean.endswith("/"):
            clean = clean + "**/*"
        elif clean.endswith("/**"):
            clean = clean + "/*"

        # Literal exact file/glob without recursive '**': direct fast path
        if "**" not in clean:
            for p in root_res.glob(clean):
                if not p.is_file():
                    continue
                try:
                    rel_parts = p.resolve().relative_to(root_res).parts
                except ValueError:
                    continue
                if any(part in _IGNORE_PARTS for part in rel_parts):
                    continue
                if p.name == "ledger.json" and "assurance" in rel_parts:
                    continue
                matched["/".join(rel_parts)] = p
            continue

        # Recursive glob: walk from static prefix and prune ignored dirs immediately
        prefix_parts: list[str] = []
        for seg in clean.split("/"):
            if any(ch in seg for ch in ("*", "?", "[")):
                break
            prefix_parts.append(seg)
        base_dir = root_res.joinpath(*prefix_parts) if prefix_parts else root_res
        if not base_dir.is_dir():
            continue
        match_pat = clean.rstrip("/")
        alt_pat = match_pat[:-3] + "/*" if match_pat.endswith("/**") else match_pat
        for dirpath, dirnames, filenames in os.walk(base_dir):
            dirnames[:] = [d for d in dirnames if d not in _IGNORE_PARTS]
            dp = Path(dirpath)
            for fname in filenames:
                if fname == "ledger.json" and "assurance" in dp.parts:
                    continue
                fp = dp / fname
                try:
                    rel = fp.relative_to(root_res).as_posix()
                except ValueError:
                    continue
                if (
                    fnmatch.fnmatch(rel, match_pat)
                    or fnmatch.fnmatch(rel, alt_pat)
                    or (match_pat.endswith("/**/*") and fnmatch.fnmatch(rel, match_pat[:-5] + "/*"))
                ):
                    matched[rel] = fp
    return [matched[k] for k in sorted(matched)]


def compute_surface_hash(root: Path, globs: list[str]) -> tuple[str, int]:
    """Deterministic SHA-256 over normalized contents of all files matching surface globs."""
    files = _expand_surface_files(root, globs)
    h = hashlib.sha256()
    root_res = root.resolve()
    for fp in files:
        rel = fp.resolve().relative_to(root_res).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        try:
            h.update(_normalize_bytes(fp.read_bytes()))
        except OSError:
            h.update(b"<unreadable>")
        h.update(b"\0")
    return f"sha256:{h.hexdigest()[:24]}", len(files)


def _discover_surfaces(root: Path) -> list[dict[str, Any]]:
    """Discover surfaces and tiers from `docs/USER_INTENT.md` §6, `FEATURE_MAP.md`, or repo layout."""
    surfaces: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    intent_candidates = [
        root / "docs" / "USER_INTENT.md",
        root / "USER_INTENT.md",
        root / "OWNER_INTENT.md",
        root / "docs" / "OWNER_INTENT.md",
    ]
    intent_path = next((c for c in intent_candidates if c.is_file()), None)
    if intent_path is not None:
        in_sec6 = False
        for line in intent_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if re.match(r"^##\s+6\.", line.strip()):
                in_sec6 = True
                continue
            if in_sec6 and line.strip().startswith("## "):
                break
            if not in_sec6:
                continue
            m = _USER_INTENT_TIER_ROW_RE.match(line.strip())
            if not m:
                continue
            sid = m.group(1).strip().upper()
            if sid in {"AKIS", "FLOW", "ID"} or sid in seen_ids:
                continue
            tier = int(m.group(2))
            reason = m.group(3).strip()
            raw_globs = _BACKTICK_RE.findall(m.group(4))
            if not raw_globs:
                raw_globs = [g.strip() for g in m.group(4).split(",") if g.strip()]
            c_hash, fcount = compute_surface_hash(root, raw_globs)
            surfaces.append({
                "id": sid,
                "tier": tier,
                "reason": reason,
                "globs": raw_globs,
                "content_hash": c_hash,
                "file_count": fcount,
            })
            seen_ids.add(sid)

    if not surfaces:
        pkg_dir = root / "packages"
        if pkg_dir.is_dir():
            for child in sorted(p for p in pkg_dir.iterdir() if p.is_dir() and p.name not in _IGNORE_PARTS):
                globs = [f"packages/{child.name}/**"]
                c_hash, fcount = compute_surface_hash(root, globs)
                if fcount > 0:
                    tier = 1 if child.name in {"server", "security", "auth", "mcp", "runner", "core"} else 2
                    surfaces.append({
                        "id": f"PKG-{child.name.upper()}",
                        "tier": tier,
                        "reason": f"Monorepo paketi: packages/{child.name}",
                        "globs": globs,
                        "content_hash": c_hash,
                        "file_count": fcount,
                    })
        candidates = [
            ("FLOW-SRC", 1, "Uygulama kaynak kodu", ["src/**"]),
            ("FLOW-API", 1, "Backend/API katmanı", ["api/**", "server/**"]),
            ("FLOW-DB", 1, "Veritabanı/migration", ["supabase/**", "migrations/**", "prisma/**"]),
            ("FLOW-DOCS", 3, "Dokümantasyon ve şartname", ["PRODUCT.md", "docs/*.md"]),
        ]
        if not pkg_dir.is_dir():
            candidates.insert(2, ("FLOW-PACKAGES", 2, "Paketler", ["packages/**"]))
        for sid, tier, reason, globs in candidates:
            c_hash, fcount = compute_surface_hash(root, globs)
            if fcount > 0:
                surfaces.append({
                    "id": sid,
                    "tier": tier,
                    "reason": reason,
                    "globs": globs,
                    "content_hash": c_hash,
                    "file_count": fcount,
                })

    if not surfaces:
        c_hash, fcount = compute_surface_hash(root, ["*"])
        surfaces.append({
            "id": "FLOW-ROOT",
            "tier": 2,
            "reason": "Varsayılan proje kökü",
            "globs": ["*"],
            "content_hash": c_hash,
            "file_count": fcount,
        })

    return surfaces


def _refresh_surface_hashes(root: Path, ledger: dict[str, Any]) -> list[str]:
    """Recompute content hashes and return IDs of surfaces that changed."""
    changed: list[str] = []
    for surf in ledger.get("surfaces", []):
        new_hash, fcount = compute_surface_hash(root, surf.get("globs", []))
        if surf.get("content_hash") != new_hash:
            changed.append(str(surf["id"]))
        surf["content_hash"] = new_hash
        surf["file_count"] = fcount
    return changed


def load_ledger(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {
            "$schema": SCHEMA_ID,
            "lens_registry_version": "unversioned",
            "updated_at": _today_iso(),
            "surfaces": [],
            "cells": [],
            "findings": [],
            "kb_lessons": {},
            "sweeps": [],
            "runtime_evidence": {},
        }
    return json.loads(path.read_text(encoding="utf-8", errors="replace"))


def save_ledger(path: Path, ledger: dict[str, Any]) -> None:
    ledger["$schema"] = SCHEMA_ID
    ledger["updated_at"] = _today_iso()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _cell_index(ledger: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    idx: dict[tuple[str, str], dict[str, Any]] = {}
    for c in ledger.get("cells", []):
        key = (str(c.get("surface")), str(c.get("item")))
        idx[key] = c
    return idx


def _finding_fp(raw: dict[str, Any]) -> str:
    if raw.get("fp"):
        return str(raw["fp"]).strip()
    code = str(raw.get("class") or raw.get("code") or raw.get("category") or "FINDING")
    loc = str(raw.get("location") or "")
    excerpt = str(raw.get("excerpt") or "")
    fps = sarif.compute_partial_fingerprints(code, loc, excerpt)
    return fps["faRuleLocationHash"]


def _split_loc(location: str) -> tuple[str, int]:
    raw = str(location or "").strip().replace("\\", "/")
    m = re.search(r":(\d+)(?:-\d+)?$", raw)
    line_no = int(m.group(1)) if m else 0
    uri = sarif.normalize_repo_uri(raw)
    return uri, line_no


def _find_by_location_proximity(
    findings: list[dict[str, Any]],
    uri: str,
    line_no: int,
    *,
    tolerance: int = 5,
) -> dict[str, Any] | None:
    """Match findings from independent reviewers that name the same bug differently."""
    if not uri or line_no <= 0:
        return None
    best: dict[str, Any] | None = None
    best_dist = tolerance + 1
    for rec in findings:
        r_uri, r_line = _split_loc(str(rec.get("location") or ""))
        if r_uri == uri and r_line > 0:
            dist = abs(r_line - line_no)
            if dist <= tolerance and dist < best_dist:
                best = rec
                best_dist = dist
    return best


def _is_locked(finding: dict[str, Any]) -> bool:
    lock = finding.get("lock")
    if not isinstance(lock, dict):
        return False
    ltype = str(lock.get("type") or "").strip().lower()
    lref = str(lock.get("ref") or "").strip()
    return ltype in {"test", "gate"} and bool(lref)


def _is_active_waiver(finding: dict[str, Any], today: dt.date | None = None) -> bool:
    if finding.get("status") not in {"WAIVED", "HOLD"}:
        return False
    exp = _parse_iso(finding.get("expires_at"))
    if exp is not None and exp < (today or dt.date.today()):
        return False
    return True


def _chapman_estimate(n1: int, n2: int, m: int) -> float:
    """Chapman unbiased capture-recapture estimator for remaining unseen items."""
    if n1 == 0 and n2 == 0:
        return 0.0
    total = ((n1 + 1) * (n2 + 1)) / (m + 1) - 1.0
    seen_unique = n1 + n2 - m
    return round(max(0.0, total - seen_unique), 2)


def _check_runtime_evidence(root: Path, ledger: dict[str, Any]) -> tuple[bool, str]:
    has_tier1 = any(int(s.get("tier", 2)) == 1 for s in ledger.get("surfaces", []))
    if not has_tier1:
        return True, "no_tier1_surfaces"
    ev = ledger.get("runtime_evidence") or {}
    if str(ev.get("status", "")).upper() == "PASS":
        return True, str(ev.get("ref") or "ledger.runtime_evidence")
    for cand in (
        root / ".testunex" / "testunex-report.json",
        root / "testunex-report.json",
        root / "docs" / "assurance" / "smoke-report.json",
    ):
        if cand.is_file():
            try:
                doc = json.loads(cand.read_text(encoding="utf-8", errors="replace"))
                st = str(doc.get("status") or "").upper()
                if st in {"PASS", "PASSED"}:
                    return True, cand.relative_to(root).as_posix()
                verdicts = (doc.get("prd_bridge") or {}).get("capabilityVerdicts") or []
                if verdicts and all(str(v.get("status", "")).upper() == "PASSED" for v in verdicts):
                    return True, cand.relative_to(root).as_posix()
                return False, f"{cand.relative_to(root).as_posix()}:{st or 'FAILED'}"
            except ValueError:
                return False, f"{cand.relative_to(root).as_posix()}:INVALID_JSON"
    return False, "missing_tier1_runtime_evidence"


def init_ledger(
    root: Path,
    *,
    ledger_rel: str = DEFAULT_LEDGER_REL,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    path = _ledger_path(root, ledger_rel)
    ledger = load_ledger(path)
    reg_ver, _items = load_lens_registry(registry_path)
    ledger["lens_registry_version"] = reg_ver
    discovered = _discover_surfaces(root)
    existing_by_id = {str(s["id"]): s for s in ledger.get("surfaces", [])}
    merged: list[dict[str, Any]] = []
    for d in discovered:
        prev = existing_by_id.get(str(d["id"]))
        if prev:
            merged.append({**prev, **d})
        else:
            merged.append(d)
    ledger["surfaces"] = merged
    save_ledger(path, ledger)
    return {
        "ledger": path.as_posix(),
        "lens_registry_version": reg_ver,
        "surfaces": len(merged),
        "tier1_surfaces": sum(1 for s in merged if int(s.get("tier", 2)) == 1),
    }


def plan_work(
    root: Path,
    *,
    ledger_rel: str = DEFAULT_LEDGER_REL,
    registry_path: Path | None = None,
    lens_filter: set[str] | None = None,
    persist_refresh: bool = False,
) -> dict[str, Any]:
    """Compute exact cells requiring review vs cells cached at identical content_hash."""
    path = _ledger_path(root, ledger_rel)
    ledger = load_ledger(path)
    if not ledger.get("surfaces"):
        init_ledger(root, ledger_rel=ledger_rel, registry_path=registry_path)
        ledger = load_ledger(path)

    changed_surfaces = _refresh_surface_hashes(root, ledger)
    reg_ver, reg_items = load_lens_registry(registry_path)
    ledger["lens_registry_version"] = reg_ver
    if lens_filter:
        reg_items = [it for it in reg_items if it["lens"] in lens_filter]

    cell_map = _cell_index(ledger)
    to_review: list[dict[str, Any]] = []
    cached: list[dict[str, Any]] = []

    for surf in sorted(ledger.get("surfaces", []), key=lambda s: (int(s.get("tier", 2)), str(s["id"]))):
        sid = str(surf["id"])
        cur_hash = str(surf.get("content_hash", ""))
        tier = int(surf.get("tier", 2))
        for item in reg_items:
            iid = item["id"]
            prev = cell_map.get((sid, iid))
            if (
                prev
                and str(prev.get("content_hash")) == cur_hash
                and str(prev.get("result", "")) in {"clean", "finding", "na"}
            ):
                cached.append({"surface": sid, "item": iid, "tier": tier, "content_hash": cur_hash})
            else:
                reason = "new_cell" if not prev else "stale_content_hash"
                to_review.append({
                    "surface": sid,
                    "item": iid,
                    "lens": item["lens"],
                    "domain": item["domain"],
                    "tier": tier,
                    "content_hash": cur_hash,
                    "reason": reason,
                    "description": item["description"],
                })

    if persist_refresh:
        save_ledger(path, ledger)

    total = len(to_review) + len(cached)
    cov_pct = round((len(cached) / total) * 100.0, 1) if total else 100.0
    return {
        "lens_registry_version": reg_ver,
        "changed_surfaces": changed_surfaces,
        "total_cells": total,
        "cached_count": len(cached),
        "to_review_count": len(to_review),
        "coverage_pct": cov_pct,
        "to_review": to_review,
        "cached": cached,
    }


def ingest_findings(
    root: Path,
    raw_findings: list[dict[str, Any]],
    *,
    ledger_rel: str = DEFAULT_LEDGER_REL,
    lens: str = "",
    reviewer: str = "reviewer",
    cells: list[dict[str, Any]] | None = None,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    path = _ledger_path(root, ledger_rel)
    ledger = load_ledger(path)
    if not ledger.get("surfaces"):
        init_ledger(root, ledger_rel=ledger_rel, registry_path=registry_path)
        ledger = load_ledger(path)
    _refresh_surface_hashes(root, ledger)
    surf_hash = {str(s["id"]): str(s["content_hash"]) for s in ledger.get("surfaces", [])}

    by_fp = {str(f["fp"]): f for f in ledger.get("findings", []) if f.get("fp")}
    counts = {"new": 0, "known": 0, "regressed": 0, "waived_kept": 0, "deduped_in_batch": 0}
    seen_in_batch: set[str] = set()
    today = dt.date.today()

    for rf in raw_findings:
        if not isinstance(rf, dict):
            continue
        fp = _finding_fp(rf)
        item_id = str(rf.get("item") or lens or "").strip()
        lens_tag = item_id.split(".", 1)[0] if item_id.startswith("L") else (lens or str(rf.get("lens") or ""))
        sev = str(rf.get("severity") or "MEDIUM").upper()
        if sev not in _SEV_RANK:
            sev = "MEDIUM"
        cls = str(rf.get("class") or rf.get("code") or "general/finding")
        loc_uri, loc_line = _split_loc(str(rf.get("location") or ""))
        loc = f"{loc_uri}:{loc_line}" if loc_line > 0 else loc_uri

        if fp in seen_in_batch:
            counts["deduped_in_batch"] += 1
        seen_in_batch.add(fp)

        existing = by_fp.get(fp)
        if existing is None:
            # Cross-reviewer dedup when two reviewers use different `class` slugs for the same file:line ± 5
            prox = _find_by_location_proximity(ledger.get("findings", []), loc_uri, loc_line, tolerance=5)
            if prox is not None:
                # Only treat as same bug if it came from a different reviewer or different class slug
                if (reviewer and reviewer not in prox.get("reviewers", [])) or prox.get("class") != cls:
                    existing = prox
                    counts["proximity_merged"] = counts.get("proximity_merged", 0) + 1
        if existing is None:
            rec: dict[str, Any] = {
                "fp": fp,
                "class": cls,
                "severity": sev,
                "location": loc,
                "summary": str(rf.get("summary") or cls),
                "excerpt": str(rf.get("excerpt") or "")[:240],
                "status": "OPEN",
                "lenses": sorted({x for x in (lens_tag,) if x}),
                "items": sorted({x for x in (item_id,) if x}),
                "reviewers": sorted({x for x in (reviewer,) if x}),
                "seen": 1,
                "first_seen": today.isoformat(),
                "last_seen": today.isoformat(),
                "lock": None,
                "variants_closed": 0,
                "kb_class": cls,
                "_batch_counted": True,
            }
            ledger.setdefault("findings", []).append(rec)
            by_fp[fp] = rec
            counts["new"] += 1
            continue

        # Merge metadata across lenses/reviewers
        if _SEV_RANK[sev] > _SEV_RANK.get(str(existing.get("severity", "LOW")).upper(), 0):
            existing["severity"] = sev
        if lens_tag:
            existing["lenses"] = sorted(set(existing.get("lenses", [])) | {lens_tag})
        if item_id:
            existing["items"] = sorted(set(existing.get("items", [])) | {item_id})
        if reviewer:
            existing["reviewers"] = sorted(set(existing.get("reviewers", [])) | {reviewer})
        existing["last_seen"] = today.isoformat()
        if not existing.get("_batch_counted"):
            existing["seen"] = int(existing.get("seen", 1)) + 1
        existing["_batch_counted"] = True

        st = str(existing.get("status", "OPEN"))
        if st == "FIXED":
            existing["status"] = "REGRESSED"
            counts["regressed"] += 1
        elif st in {"WAIVED", "HOLD"}:
            if _is_active_waiver(existing, today):
                counts["waived_kept"] += 1
            else:
                existing["status"] = "OPEN"
                counts["regressed"] += 1
        else:
            counts["known"] += 1

    # Strip temporary marker
    for f in ledger.get("findings", []):
        f.pop("_batch_counted", None)

    # Record reviewed cells
    cell_map = _cell_index(ledger)
    recorded_cells = 0
    for c in cells or []:
        if not isinstance(c, dict):
            continue
        sid = str(c.get("surface") or "").strip()
        iid = str(c.get("item") or "").strip()
        res = str(c.get("result") or "clean").strip().lower()
        if not sid or not iid or res not in {"clean", "finding", "na"}:
            continue
        c_hash = str(c.get("content_hash") or surf_hash.get(sid, ""))
        entry = {
            "surface": sid,
            "item": iid,
            "content_hash": c_hash,
            "reviewer": str(c.get("reviewer") or reviewer),
            "result": res,
            "at": today.isoformat(),
        }
        key = (sid, iid)
        if key in cell_map:
            cell_map[key].update(entry)
        else:
            ledger.setdefault("cells", []).append(entry)
            cell_map[key] = entry
        recorded_cells += 1

    save_ledger(path, ledger)
    return {**counts, "recorded_cells": recorded_cells, "total_findings": len(ledger.get("findings", []))}


def compute_diff(root: Path, *, ledger_rel: str = DEFAULT_LEDGER_REL) -> dict[str, Any]:
    path = _ledger_path(root, ledger_rel)
    ledger = load_ledger(path)
    today = dt.date.today()
    counts = {"OPEN": 0, "REGRESSED": 0, "FIXED": 0, "WAIVED": 0, "HOLD": 0}
    unlocked_high: list[str] = []
    expired_waivers: list[str] = []

    for f in ledger.get("findings", []):
        st = str(f.get("status", "OPEN"))
        if st in {"WAIVED", "HOLD"} and not _is_active_waiver(f, today):
            expired_waivers.append(str(f["fp"]))
            counts["OPEN"] += 1
            continue
        counts[st] = counts.get(st, 0) + 1
        sev = str(f.get("severity", "LOW")).upper()
        if st == "FIXED" and sev in _HIGH_PLUS and not _is_locked(f):
            unlocked_high.append(str(f["fp"]))

    return {
        "counts": counts,
        "unlocked_high": unlocked_high,
        "unlocked_high_count": len(unlocked_high),
        "expired_waivers": expired_waivers,
        "total": len(ledger.get("findings", [])),
    }


def resolve_finding(
    root: Path,
    fp: str,
    *,
    lock_type: str = "na",
    lock_ref: str = "",
    variants: int = 0,
    note: str = "",
    ledger_rel: str = DEFAULT_LEDGER_REL,
) -> dict[str, Any]:
    path = _ledger_path(root, ledger_rel)
    ledger = load_ledger(path)
    for f in ledger.get("findings", []):
        if str(f.get("fp")) == fp:
            sev = str(f.get("severity", "LOW")).upper()
            lt = lock_type.strip().lower()
            if sev in _HIGH_PLUS and (lt not in {"test", "gate"} or not lock_ref.strip()):
                raise ValueError(
                    f"HIGH/CRITICAL bulgu ({fp}) kilit olmadan kapatılamaz; `--lock-type test|gate --lock-ref <yol>` zorunlu."
                )
            f["status"] = "FIXED"
            f["fixed_at"] = _today_iso()
            f["lock"] = {"type": lt, "ref": lock_ref.strip()}
            if variants:
                f["variants_closed"] = int(variants)
            if note:
                f["resolution_note"] = note.strip()
            save_ledger(path, ledger)
            return {"ok": True, "fp": fp, "status": "FIXED", "lock": f["lock"]}
    raise KeyError(f"Bulgu bulunamadı: {fp}")


def waive_finding(
    root: Path,
    fp: str,
    *,
    status: str = "WAIVED",
    reason: str,
    until: str,
    approved_by: str,
    mitigation_plan: str = "",
    allow_critical_breakglass: bool = False,
    ledger_rel: str = DEFAULT_LEDGER_REL,
) -> dict[str, Any]:
    """Apply V12 waiver/hold governance reusing `sarif.apply_waivers`."""
    path = _ledger_path(root, ledger_rel)
    ledger = load_ledger(path)
    st = status.upper().strip()
    if st not in {"WAIVED", "HOLD"}:
        raise ValueError("Status yalnız WAIVED veya HOLD olabilir.")

    target = next((f for f in ledger.get("findings", []) if str(f.get("fp")) == fp), None)
    if target is None:
        raise KeyError(f"Bulgu bulunamadı: {fp}")

    aud_proxy = {
        "id": fp,
        "code": target.get("class", "FINDING"),
        "severity": target.get("severity", "MEDIUM"),
        "category": "SECURITY" if "auth" in str(target.get("class", "")).lower() or "rbac" in str(target.get("class", "")).lower() else "ARCHITECTURE",
        "location": target.get("location", ""),
        "partial_fingerprints": {"faRuleLocationHash": fp},
    }
    waivers_doc = {
        "waivers": [{
            "fingerprint": fp,
            "finding_id": fp,
            "status": "accepted",
            "approved_by": approved_by,
            "justification": reason,
            "expires_at": until,
            "mitigation_plan": mitigation_plan,
            "kind": "external",
        }]
    }
    res = sarif.apply_waivers(
        [aud_proxy],
        waivers_doc,
        allow_critical_breakglass=allow_critical_breakglass,
    )
    if not res["waived_findings"]:
        detail = res["warnings"][0]["detail"] if res["warnings"] else "Waiver reddedildi."
        raise ValueError(detail)

    target["status"] = st
    target["approved_by"] = approved_by.strip()
    target["justification"] = reason.strip()
    target["expires_at"] = until.strip()
    save_ledger(path, ledger)
    return {"ok": True, "fp": fp, "status": st, "approved_by": approved_by, "expires_at": until}


def record_lesson(
    root: Path,
    fp: str,
    *,
    problem: str = "",
    root_cause: str = "",
    solution: str = "",
    kb_path: Path | None = None,
    ledger_rel: str = DEFAULT_LEDGER_REL,
) -> dict[str, Any]:
    """Write at most ONE lesson entry per bug class to `knowledge-base.md` (SecondBrain compatible)."""
    path = _ledger_path(root, ledger_rel)
    ledger = load_ledger(path)
    target = next((f for f in ledger.get("findings", []) if str(f.get("fp")) == fp), None)
    if target is None:
        raise KeyError(f"Bulgu bulunamadı: {fp}")

    cls = str(target.get("kb_class") or target.get("class") or "general/finding")
    kb_lessons = ledger.setdefault("kb_lessons", {})
    kb_file = kb_path or (root / "knowledge-base.md")
    existing_text = kb_file.read_text(encoding="utf-8", errors="replace") if kb_file.is_file() else ""
    heading_marker = f"## [ASSURE-CLASS] {cls} —"

    if cls in kb_lessons or heading_marker in existing_text:
        info = kb_lessons.setdefault(cls, {"count": 1, "first_fp": fp, "created_at": _today_iso()})
        info["count"] = int(info.get("count", 1)) + 1
        info["last_fp"] = fp
        info["last_seen"] = _today_iso()
        save_ledger(path, ledger)
        return {"written": False, "class": cls, "count": info["count"], "kb": kb_file.as_posix()}

    prob_txt = problem.strip() or str(target.get("summary") or cls)
    rc_txt = root_cause.strip() or f"Sınıf: `{cls}` ({target.get('location', '')}) — defterde kilit/kontrol eksikti."
    lock_info = target.get("lock") or {}
    lock_ref = f"{lock_info.get('type', 'none')}:{lock_info.get('ref', '-')}" if isinstance(lock_info, dict) else "none"
    variants = int(target.get("variants_closed") or 0)
    sol_txt = solution.strip() or f"Cerrahi onarım uygulandı ({variants} varyant kapatıldı)."
    items_str = ", ".join(target.get("items") or target.get("lenses") or ["-"])

    entry = (
        f"\n\n## [ASSURE-CLASS] {cls} — {_today_iso()}\n"
        f"- **Meta:** type=finding-fix · source=audit · scope=project · lock={lock_ref.split(':', 1)[0]}\n"
        f"- **Kaynak:** /verify-prd (`assurance_ledger.py`)\n"
        f"### Problem\n"
        f"{prob_txt} (ledger fp: `{fp}`, varyant: {variants}).\n"
        f"### Root Cause\n"
        f"{rc_txt}\n"
        f"### Çözüm\n"
        f"{sol_txt}\n"
        f"### QA Beklenti / Bulgu\n"
        f"Lock: `{lock_ref}` · Mercek: `{items_str}`\n"
    )
    kb_file.parent.mkdir(parents=True, exist_ok=True)
    with kb_file.open("a", encoding="utf-8") as fh:
        fh.write(entry)

    kb_lessons[cls] = {"count": 1, "first_fp": fp, "last_fp": fp, "created_at": _today_iso(), "last_seen": _today_iso()}
    save_ledger(path, ledger)
    return {"written": True, "class": cls, "count": 1, "kb": kb_file.as_posix()}


def record_sweep(
    root: Path,
    *,
    reviewed: int,
    cached: int,
    new_findings: int,
    changed_files: int,
    n1: int | None = None,
    n2: int | None = None,
    overlap: int | None = None,
    ledger_rel: str = DEFAULT_LEDGER_REL,
) -> dict[str, Any]:
    path = _ledger_path(root, ledger_rel)
    ledger = load_ledger(path)
    sweep: dict[str, Any] = {
        "at": _today_iso(),
        "reviewed": int(reviewed),
        "cached": int(cached),
        "new": int(new_findings),
        "changed_files": int(changed_files),
    }
    if n1 is not None and n2 is not None and overlap is not None:
        sweep["t1_capture"] = {
            "n1": int(n1),
            "n2": int(n2),
            "m": int(overlap),
            "chapman_remaining_high": _chapman_estimate(int(n1), int(n2), int(overlap)),
            "zero_overlap_risk": bool((n1 > 0 or n2 > 0) and overlap == 0),
        }
    sweeps = ledger.setdefault("sweeps", [])
    sweeps.append(sweep)
    if len(sweeps) > 10:
        ledger["sweeps"] = sweeps[-10:]
    save_ledger(path, ledger)
    return sweep


def evaluate_gate(
    root: Path,
    *,
    ledger_rel: str = DEFAULT_LEDGER_REL,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    """Objective 7-part convergence gate (exit 0 iff all conditions satisfied)."""
    path = _ledger_path(root, ledger_rel)
    if not path.is_file():
        return {"status": "FAILED", "passed": False, "blockers": ["LEDGER_MISSING"], "summary": "Defter yok."}

    ledger = load_ledger(path)
    p = plan_work(root, ledger_rel=ledger_rel, registry_path=registry_path, persist_refresh=False)
    diff = compute_diff(root, ledger_rel=ledger_rel)
    counts = diff["counts"]
    blockers: list[str] = []

    # 1. Coverage 100%
    if p["to_review_count"] > 0:
        blockers.append(f"INCOMPLETE_COVERAGE ({p['to_review_count']} hücre bayat/incelenmedi)")

    # 2. Fixed point
    sweeps = ledger.get("sweeps", [])
    last_sweep = sweeps[-1] if sweeps else None
    fixed_point = bool(
        last_sweep
        and int(last_sweep.get("new", 1)) == 0
        and int(last_sweep.get("changed_files", 1)) == 0
    )
    if not fixed_point:
        blockers.append("NOT_AT_FIXED_POINT (son tur yeni bulgu/değişiklik içermemeli)")

    # 3. Zero OPEN (all severities)
    if counts["OPEN"] > 0:
        blockers.append(f"OPEN_FINDINGS ({counts['OPEN']} açık bulgu)")

    # 4. Zero REGRESSED and all HIGH+ FIXED locked
    if counts["REGRESSED"] > 0:
        blockers.append(f"REGRESSED_FINDINGS ({counts['REGRESSED']} regresyon)")
    if diff["unlocked_high_count"] > 0:
        blockers.append(f"UNLOCKED_HIGH_FIXED ({diff['unlocked_high_count']} kilitsiz HIGH+ düzeltme)")

    # 5. Chapman remaining HIGH+ < 1.0 for Tier-1
    has_tier1 = any(int(s.get("tier", 2)) == 1 for s in ledger.get("surfaces", []))
    chapman_rem = 0.0
    if has_tier1:
        cap = (last_sweep or {}).get("t1_capture")
        if not isinstance(cap, dict):
            # Look back at latest sweep with capture stats
            cap = next(
                (s.get("t1_capture") for s in reversed(sweeps) if isinstance(s.get("t1_capture"), dict)),
                None,
            )
        if not isinstance(cap, dict):
            blockers.append("MISSING_TIER1_DUAL_REVIEW (Tier-1 Chapman tahmini yok)")
            chapman_rem = -1.0
        else:
            chapman_rem = float(cap.get("chapman_remaining_high", 0.0))
            if cap.get("zero_overlap_risk"):
                blockers.append("CAPTURE_ZERO_OVERLAP (bağımsız gözden geçirenlerde örtüşme 0)")
            elif chapman_rem >= 1.0:
                blockers.append(f"CHAPMAN_REMAINING_HIGH ({chapman_rem} >= 1.0)")

    # 6. Runtime evidence for Tier-1
    rt_ok, rt_ref = _check_runtime_evidence(root, ledger)
    if not rt_ok:
        blockers.append(f"RUNTIME_EVIDENCE_MISSING ({rt_ref})")

    # 7. KB class lesson coverage for HIGH+ FIXED findings
    kb_lessons = ledger.get("kb_lessons") if isinstance(ledger.get("kb_lessons"), dict) else {}
    fixed_high_classes = sorted(
        {
            str(f.get("kb_class") or f.get("class") or "").strip()
            for f in ledger.get("findings", [])
            if f.get("status") == "FIXED"
            and str(f.get("severity") or "").upper() in {"CRITICAL", "HIGH"}
        }
        - {""}
    )
    missing_kb_lesson_classes = [cls for cls in fixed_high_classes if cls not in kb_lessons]
    if missing_kb_lesson_classes:
        preview = ", ".join(missing_kb_lesson_classes[:5])
        suffix = f" +{len(missing_kb_lesson_classes) - 5}" if len(missing_kb_lesson_classes) > 5 else ""
        blockers.append(f"MISSING_KB_LESSONS ({len(missing_kb_lesson_classes)} HIGH+ sınıf eksik: {preview}{suffix})")

    passed = len(blockers) == 0
    return {
        "status": "PASSED" if passed else "FAILED",
        "passed": passed,
        "coverage_pct": p["coverage_pct"],
        "open_count": counts["OPEN"],
        "regressed_count": counts["REGRESSED"],
        "unlocked_high_count": diff["unlocked_high_count"],
        "missing_kb_lesson_classes": missing_kb_lesson_classes,
        "fixed_point": fixed_point,
        "chapman_remaining_high": chapman_rem,
        "runtime_evidence": {"ok": rt_ok, "ref": rt_ref},
        "blockers": blockers,
        "summary": (
            f"Kapsama %{p['coverage_pct']} · Açık {counts['OPEN']} · "
            f"Regresyon {counts['REGRESSED']} · "
            f"Tahmini kalan HIGH+ {chapman_rem if chapman_rem >= 0 else 'bilinmiyor'} · "
            f"Sabit nokta: {'evet' if fixed_point else 'hayır'}"
        ),
    }


def compact_ledger(root: Path, *, days: int = 90, ledger_rel: str = DEFAULT_LEDGER_REL) -> dict[str, Any]:
    path = _ledger_path(root, ledger_rel)
    ledger = load_ledger(path)
    cutoff = dt.date.today() - dt.timedelta(days=days)
    compacted = 0
    out_findings: list[dict[str, Any]] = []
    for f in ledger.get("findings", []):
        fixed_d = _parse_iso(f.get("fixed_at") or f.get("last_seen"))
        if f.get("status") == "FIXED" and _is_locked(f) and fixed_d and fixed_d < cutoff:
            out_findings.append({
                "fp": f["fp"],
                "class": f.get("class", ""),
                "severity": f.get("severity", "LOW"),
                "status": "FIXED",
                "lock": f.get("lock"),
                "kb_class": f.get("kb_class", f.get("class", "")),
                "seen": int(f.get("seen", 1)),
                "compacted_at": _today_iso(),
            })
            compacted += 1
        else:
            out_findings.append(f)
    ledger["findings"] = out_findings
    if len(ledger.get("sweeps", [])) > 10:
        ledger["sweeps"] = ledger["sweeps"][-10:]
    save_ledger(path, ledger)
    return {"compacted": compacted, "total_findings": len(out_findings), "sweeps_kept": len(ledger.get("sweeps", []))}


def render_markdown(root: Path, *, ledger_rel: str = DEFAULT_LEDGER_REL, registry_path: Path | None = None) -> str:
    """Render coverage & convergence report to stdout (never saved to disk)."""
    g = evaluate_gate(root, ledger_rel=ledger_rel, registry_path=registry_path)
    p = plan_work(root, ledger_rel=ledger_rel, registry_path=registry_path)
    d = compute_diff(root, ledger_rel=ledger_rel)
    lines = [
        f"### Assurance Ledger Raporu — [{g['status']}]",
        f"- {g['summary']}",
        (
            f"- Toplam Hücre: {p['total_cells']} · Önbellek: {p['cached_count']} · "
            f"İncelenecek: {p['to_review_count']}"
        ),
        (
            f"- Bulgular: OPEN={d['counts']['OPEN']} · REGRESSED={d['counts']['REGRESSED']} · "
            f"FIXED={d['counts']['FIXED']} · WAIVED={d['counts']['WAIVED']} · HOLD={d['counts']['HOLD']}"
        ),
    ]
    if g["blockers"]:
        lines.append("- Bloklayıcılar:")
        for b in g["blockers"]:
            lines.append(f"  - {b}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convergent Assurance Ledger CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    def _common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--root", default=".")
        sp.add_argument("--ledger", default=DEFAULT_LEDGER_REL)
        sp.add_argument("--registry", default="")
        sp.add_argument("--json", action="store_true")

    _common(sub.add_parser("init"))

    sp_plan = sub.add_parser("plan")
    _common(sp_plan)
    sp_plan.add_argument("--lens", default="", help="Virgülle ayrılmış mercekler (ör. L1,L3)")

    sp_ing = sub.add_parser("ingest")
    _common(sp_ing)
    sp_ing.add_argument("--findings", required=True, help="JSON dosya yolu")
    sp_ing.add_argument("--lens", default="")
    sp_ing.add_argument("--reviewer", default="reviewer")
    sp_ing.add_argument("--cells", default="")

    _common(sub.add_parser("diff"))

    sp_res = sub.add_parser("resolve")
    _common(sp_res)
    sp_res.add_argument("--fp", required=True)
    sp_res.add_argument("--lock-type", default="na", choices=["test", "gate", "na"])
    sp_res.add_argument("--lock-ref", default="")
    sp_res.add_argument("--variants", type=int, default=0)
    sp_res.add_argument("--note", default="")

    sp_w = sub.add_parser("waive")
    _common(sp_w)
    sp_w.add_argument("--fp", required=True)
    sp_w.add_argument("--status", default="WAIVED", choices=["WAIVED", "HOLD"])
    sp_w.add_argument("--reason", required=True)
    sp_w.add_argument("--until", required=True)
    sp_w.add_argument("--by", required=True)
    sp_w.add_argument("--mitigation", default="")
    sp_w.add_argument("--allow-critical-breakglass", action="store_true")

    sp_l = sub.add_parser("lesson")
    _common(sp_l)
    sp_l.add_argument("--fp", required=True)
    sp_l.add_argument("--problem", default="")
    sp_l.add_argument("--root-cause", default="")
    sp_l.add_argument("--solution", default="")
    sp_l.add_argument("--kb", default="")

    sp_sw = sub.add_parser("record-sweep")
    _common(sp_sw)
    sp_sw.add_argument("--reviewed", type=int, required=True)
    sp_sw.add_argument("--cached", type=int, required=True)
    sp_sw.add_argument("--new", type=int, required=True)
    sp_sw.add_argument("--changed-files", type=int, required=True)
    sp_sw.add_argument("--n1", type=int, default=None)
    sp_sw.add_argument("--n2", type=int, default=None)
    sp_sw.add_argument("--overlap", type=int, default=None)

    _common(sub.add_parser("gate"))
    _common(sub.add_parser("render"))

    sp_cmp = sub.add_parser("compact")
    _common(sp_cmp)
    sp_cmp.add_argument("--days", type=int, default=90)

    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    reg = Path(args.registry) if args.registry else None

    if args.cmd == "init":
        out = init_ledger(root, ledger_rel=args.ledger, registry_path=reg)
    elif args.cmd == "plan":
        lf = {x.strip().upper() for x in args.lens.split(",") if x.strip()} or None
        out = plan_work(root, ledger_rel=args.ledger, registry_path=reg, lens_filter=lf)
    elif args.cmd == "ingest":
        raw = json.loads(Path(args.findings).read_text(encoding="utf-8"))
        f_list = raw.get("findings", []) if isinstance(raw, dict) else raw
        c_list = raw.get("cells") if isinstance(raw, dict) else None
        if args.cells:
            c_raw = json.loads(Path(args.cells).read_text(encoding="utf-8"))
            c_list = c_raw.get("cells", c_raw) if isinstance(c_raw, dict) else c_raw
        out = ingest_findings(
            root, f_list, ledger_rel=args.ledger, lens=args.lens,
            reviewer=args.reviewer, cells=c_list, registry_path=reg,
        )
    elif args.cmd == "diff":
        out = compute_diff(root, ledger_rel=args.ledger)
    elif args.cmd == "resolve":
        out = resolve_finding(
            root, args.fp, lock_type=args.lock_type, lock_ref=args.lock_ref,
            variants=args.variants, note=args.note, ledger_rel=args.ledger,
        )
    elif args.cmd == "waive":
        out = waive_finding(
            root, args.fp, status=args.status, reason=args.reason, until=args.until,
            approved_by=args.by, mitigation_plan=args.mitigation,
            allow_critical_breakglass=args.allow_critical_breakglass, ledger_rel=args.ledger,
        )
    elif args.cmd == "lesson":
        kb_p = Path(args.kb) if args.kb else None
        out = record_lesson(
            root, args.fp, problem=args.problem, root_cause=args.root_cause,
            solution=args.solution, kb_path=kb_p, ledger_rel=args.ledger,
        )
    elif args.cmd == "record-sweep":
        out = record_sweep(
            root, reviewed=args.reviewed, cached=args.cached,
            new_findings=args.new, changed_files=args.changed_files,
            n1=args.n1, n2=args.n2, overlap=args.overlap, ledger_rel=args.ledger,
        )
    elif args.cmd == "gate":
        out = evaluate_gate(root, ledger_rel=args.ledger, registry_path=reg)
        print(json.dumps(out, ensure_ascii=False, indent=2) if args.json else out["summary"])
        return 0 if out["passed"] else 1
    elif args.cmd == "render":
        print(render_markdown(root, ledger_rel=args.ledger, registry_path=reg))
        return 0
    elif args.cmd == "compact":
        out = compact_ledger(root, days=args.days, ledger_rel=args.ledger)
    else:
        return 2

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
