#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministik PRD & 5 Katman Bütünlük Denetçisi (verify_prd_auditor.py).

`/verify-prd` yeteneğinin mekanik çekirdeği:
1. Projedeki tüm PRD dokümanlarını (`PRODUCT.md`, `docs/**/*prd*.md`, `docs/plans/user-added/**/*.md`,
   `docs/*spec*.md`) tarayarak `FR-*`, `AC-*`, `US-*` gereksinimlerini ve fazlı inşa (`G0..G4`,
   "şema geniş, inşa dar", `feature flag`) kısıtlarını çıkarır.
2. `fa_scan.run_scan_with_graph()` (Supabase BaaS, Frontend, Backend, Data, Authz) çalıştırarak
   tüm `CRITICAL`/`HIGH` Phantom Done ve sessiz canlı kopuklukları (`STALE_VIEW_REFERENCE`,
   `VIEW_COLUMN_MISMATCH`, `RPC_AUTH_OWNERSHIP_GAP`, `RPC_FLAG_GUARD_MISSING`, `ORPHAN_EVENT_PRODUCER`,
   `ROLE_MAPPER_DRIFT`, `TRIGGER_REGRESSION_RISK`, `RLS_SUPERUSER_TEST_ILLUSION`, `UNMOUNTED_COMPONENT`,
   `STUB_PAGE`, `BROKEN_ROUTE`, `UI_WITHOUT_BACKEND`, `LOCALSTORAGE_PHANTOM_PERSISTENCE`,
   `BROKEN_DATA_PIPELINE`, `UNWIRED_ACTION_PROP`) toplar.
3. PRD gereksinim izlenebilirliği: PRD'deki her `AC-*` / `FR-*` kimliğinin `HANDOFF.md`,
   `ACCEPTANCE_TEST_SPEC.md`, `docs/specs/*.feature` veya test dosyalarında kapsandığını doğrular.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

THIS_DIR = Path(__file__).resolve().parent
SKILLS_ROOT = THIS_DIR.parents[1]
FA_SCRIPTS_DIR = SKILLS_ROOT / "feature-architect" / "scripts"
if str(FA_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(FA_SCRIPTS_DIR))

import fa_scan  # noqa: E402
from fa_engine.model import iter_repo_files  # noqa: E402

REQ_ID_RE = re.compile(r"\b((?:FR|AC|US|NFR|REQ)-[A-Z0-9-]*\d+)\b")
PHASED_GATE_RE = re.compile(
    r"(?:şema\s+geniş[\s,]+inşa\s+dar|schema\s+wide[\s,]+build\s+narrow|"
    r"\bG0\b[\s\S]{0,120}\bG1\b|\bfeature\s+flag\b|\bözellik\s+bayrağı\b|\bfn_flag\b)",
    re.IGNORECASE,
)

BLOCKING_FACT_CODES = {
    "STALE_VIEW_REFERENCE",
    "VIEW_COLUMN_MISMATCH",
    "RPC_AUTH_OWNERSHIP_GAP",
    "RPC_FLAG_GUARD_MISSING",
    "ORPHAN_EVENT_PRODUCER",
    "ROLE_MAPPER_DRIFT",
    "TRIGGER_REGRESSION_RISK",
    "RLS_SUPERUSER_TEST_ILLUSION",
    "UNMOUNTED_COMPONENT",
    "STUB_PAGE",
    "BROKEN_ROUTE",
    "UI_WITHOUT_BACKEND",
    "LOCALSTORAGE_PHANTOM_PERSISTENCE",
    "BROKEN_DATA_PIPELINE",
    "UNWIRED_ACTION_PROP",
    "DTO_CONTRACT_MISMATCH",
    "BACKEND_AUTHORIZATION_GAP",
    "RESOURCE_OWNERSHIP_GAP",
}


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1", errors="replace")


def discover_prd_files(root: Path) -> list[Path]:
    """Projedeki tüm PRD ve kullanıcı ek şartname dosyalarını bulur."""
    found: list[Path] = []
    seen: set[Path] = set()

    def _add(p: Path) -> None:
        rp = p.resolve()
        if p.is_file() and rp not in seen:
            seen.add(rp)
            found.append(p)

    prod = root / "PRODUCT.md"
    if prod.is_file():
        _add(prod)

    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root).as_posix()
        low = rel.lower()
        if any(seg in low.split("/") for seg in (".git", "node_modules", ".agent", "yedekler", "dist", "build")):
            continue
        if low.startswith("docs/testing/") or "walkthrough" in low:
            continue
        if low.startswith("docs/plans/user-added/") or "prd" in p.name.lower():
            _add(p)

    return found


def _collect_traceability_corpus(root: Path, prd_files: set[Path]) -> str:
    """PRD dışı test spec, feature, HANDOFF ve test dosyalarının birleşik metnini toplar."""
    chunks: list[str] = []
    for name in ("HANDOFF.md", "SPRINT_PLAN.md", "KANBAN.md", "RELEASE_PLAN.md"):
        cand = root / name
        if cand.is_file():
            chunks.append(_read_text(cand))

    for sub in ("docs/testing", "docs/specs", "specs"):
        sdir = root / sub
        if sdir.is_dir():
            for fp in sorted(sdir.rglob("*")):
                if fp.is_file() and fp.suffix.lower() in {".md", ".feature", ".json"} and fp.resolve() not in prd_files:
                    chunks.append(_read_text(fp))

    for fp in iter_repo_files(root, {".ts", ".tsx", ".js", ".jsx", ".mjs", ".py", ".java", ".kt"}):
        rel = fp.relative_to(root).as_posix().lower()
        if any(tok in rel for tok in (".test.", ".spec.", "/tests/", "/__tests__/", "test_")):
            chunks.append(_read_text(fp))

    return "\n".join(chunks)


def _is_external_http_url(raw_path: str) -> bool:
    low = raw_path.strip().lower()
    if not low.startswith(("http://", "https://")):
        return False
    return not low.startswith(("http://localhost", "https://localhost", "http://127.0.0.1", "https://127.0.0.1"))


def audit_prd(root: Path | str, *, peers: list[Path | str] | None = None) -> dict[str, Any]:
    """Tüm PRD şartnameleri ve kod tabanı üzerinde deterministik 5-katman denetimi yürütür."""
    root_p = Path(root).resolve()
    prd_files = discover_prd_files(root_p)

    prd_requirements: dict[str, str] = {}
    phased_rollout_detected = False
    for pf in prd_files:
        txt = _read_text(pf)
        rel = pf.relative_to(root_p).as_posix()
        if PHASED_GATE_RE.search(txt):
            phased_rollout_detected = True
        for m in REQ_ID_RE.finditer(txt):
            prd_requirements.setdefault(m.group(1), rel)

    findings: list[dict[str, Any]] = []

    # 1. Code & Architecture full-stack scan via fa_scan
    snapshot, _kg = fa_scan.run_scan_with_graph(root_p, peers=peers)
    for fact in snapshot.get("facts", []):
        code = str(fact.get("code", ""))
        sev = str(fact.get("severity", "MEDIUM")).upper()
        if code == "BROKEN_DATA_PIPELINE" and _is_external_http_url(str((fact.get("attrs") or {}).get("path", ""))):
            continue
        if code in BLOCKING_FACT_CODES or sev == "CRITICAL":
            findings.append(
                {
                    "code": code,
                    "severity": sev,
                    "location": fact.get("location", ""),
                    "summary": fact.get("summary", ""),
                    "source": "fa_scan",
                }
            )

    # 2. PRD Requirement Traceability check
    if prd_requirements:
        corpus = _collect_traceability_corpus(root_p, {p.resolve() for p in prd_files})
        uncovered = [
            (rid, src) for rid, src in sorted(prd_requirements.items()) if rid not in corpus
        ]
        if uncovered:
            sample = ", ".join(rid for rid, _ in uncovered[:10])
            findings.append(
                {
                    "code": "UNCOVERED_PRD_REQUIREMENT",
                    "severity": "HIGH",
                    "location": uncovered[0][1],
                    "summary": (
                        f"{len(uncovered)}/{len(prd_requirements)} PRD gereksinimi "
                        f"(`{sample}`{'...' if len(uncovered) > 10 else ''}) "
                        f"HANDOFF/test-spec/feature veya test dosyalarında izlenmiyor."
                    ),
                    "source": "prd_traceability",
                    "uncovered_ids": [rid for rid, _ in uncovered],
                }
            )

    status = "FAILED" if findings else ("SKIPPED" if not prd_files and not (root_p / "src").is_dir() else "PASSED")
    return {
        "status": status,
        "root": root_p.as_posix(),
        "prd_files": [p.relative_to(root_p).as_posix() for p in prd_files],
        "prd_requirements": sorted(prd_requirements.keys()),
        "phased_rollout_detected": phased_rollout_detected,
        "findings_count": len(findings),
        "findings": findings,
        "summary": (
            f"{len(prd_files)} PRD dosyası · {len(prd_requirements)} gereksinim · "
            f"{len(findings)} bloklayıcı bulgu"
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic /verify-prd Auditor (5-Layer + PRD Traceability)")
    parser.add_argument("--root", default=".", help="Proje kök dizini")
    parser.add_argument("--peer", action="append", default=[], help="Opsiyonel kardeş repo yolu")
    parser.add_argument("--json", action="store_true", help="JSON çıktı formatı")
    args = parser.parse_args(argv)

    res = audit_prd(args.root, peers=args.peer or None)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"[{res['status']}] {res['summary']}")
        for f in res["findings"]:
            print(f"  - [{f['severity']}] {f['code']} ({f['location']}): {f['summary']}")

    return 1 if res["status"] == "FAILED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
