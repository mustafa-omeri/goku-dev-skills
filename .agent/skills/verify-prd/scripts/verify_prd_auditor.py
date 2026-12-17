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

TEST_REF_IN_LINE_RE = re.compile(r"`([^`]+\.(?:test|spec)\.[A-Za-z0-9]+|[^`]+\.feature|[^`]*test_[^/`]+\.py)`")
FLOW_REF_IN_LINE_RE = re.compile(r"\bFlow:\s*`?([A-Z0-9]+-\d+)`?")

DIMENSION_ORDER = (
    "technology",
    "optimization",
    "architecture",
    "usability",
    "real_outcomes",
)

DIMENSION_LABELS = {
    "technology": "Teknoloji & Stack Sağlığı",
    "optimization": "Optimizasyon & Performans",
    "architecture": "Mimari & Kod Sağlığı",
    "usability": "Kullanım Pratiği & Operasyon",
    "real_outcomes": "Gerçek Sonuç Dönmesi (Anti-Phantom)",
}

SUPER_PROMPT_TEXT = (
    "Projeyi dikkatlice inceleyip teknoloji, optimizasyon, mimari, kullanım pratiği "
    "ve gerçek sonuç dönmesi açısından dosya:satır kanıtlarıyla detaylıca incele."
)

_TECH_CODES = {
    "SCHEMA_SOURCE_CONFLICT",
    "BUILD_COMMAND_FAILED",
    "TYPECHECK_FAILED",
    "BUILD_FAILURE",
    "TYPECHECK_FAILURE",
}
_OPT_CODES = {
    "STATIC_N_PLUS_ONE_CANDIDATE",
    "BUNDLE_BUDGET_RISK",
    "EAGER_SUBROUTER_BUNDLE",
}
_ARCH_CODES = {
    "CIRCULAR_MODULE_DEPENDENCY",
    "CIRCULAR_DEPENDENCY",
    "LAYER_DRIFT",
    "DTO_CONTRACT_MISMATCH",
    "BACKEND_AUTHORIZATION_GAP",
    "RESOURCE_OWNERSHIP_GAP",
    "ROLE_MAPPER_DRIFT",
    "TRIGGER_REGRESSION_RISK",
    "ORPHAN_EVENT_PRODUCER",
}
_USABILITY_CODES = {
    "STUB_PAGE",
    "BROKEN_ROUTE",
    "UNMOUNTED_COMPONENT",
    "UNWIRED_ACTION_PROP",
    "MISSING_USER_TEST_GUIDE",
}
_REAL_OUTCOME_CODES = {
    "LOCALSTORAGE_PHANTOM_PERSISTENCE",
    "UI_WITHOUT_BACKEND",
    "STALE_VIEW_REFERENCE",
    "VIEW_COLUMN_MISMATCH",
    "RPC_AUTH_OWNERSHIP_GAP",
    "RPC_FLAG_GUARD_MISSING",
    "RLS_SUPERUSER_TEST_ILLUSION",
    "BROKEN_DATA_PIPELINE",
    "UNCOVERED_PRD_REQUIREMENT",
}


def _classify_dimension(code: str, category: str = "", *, blocking: bool = False) -> str:
    """Bulguyu Süper Prompt'un 5 boyutundan birine deterministik olarak atar."""
    up_code = code.upper()
    up_cat = category.upper()
    if up_code in _TECH_CODES or up_code.startswith("BUILD_") or up_cat in {"BUILD", "TOOLCHAIN", "TECHNOLOGY"}:
        return "technology"
    if up_code in _OPT_CODES or up_code.startswith(("PERF_", "BUNDLE_")) or up_cat in {"PERFORMANCE", "OPTIMIZATION"}:
        return "optimization"
    if up_code in _USABILITY_CODES or up_cat in {"UX", "USABILITY", "OPERATIONS", "OBSERVABILITY"}:
        return "usability"
    if up_code in _REAL_OUTCOME_CODES:
        return "real_outcomes"
    if up_code in _ARCH_CODES or up_code.startswith(("ADR_", "API_CONTRACT")) or up_cat in {
        "ARCHITECTURE",
        "CONTRACT",
        "SECURITY",
        "AUTHZ",
        "DATA_GOVERNANCE",
    }:
        return "architecture"
    return "real_outcomes" if blocking else "architecture"


def _has_user_test_guide(root: Path) -> bool:
    return (root / "docs" / "KULLANICI_TEST_REHBERI.md").is_file() or (root / "KULLANICI_TEST_REHBERI.md").is_file()


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1", errors="replace")


def discover_prd_files(root: Path) -> list[Path]:
    """Projedeki tüm PRD ve kullanıcı ek şartname dosyalarını `check_prd_sync` tek otoritesiyle bulur."""
    musgoku_dir = SKILLS_ROOT / "musgoku" / "scripts"
    if str(musgoku_dir) not in sys.path:
        sys.path.insert(0, str(musgoku_dir))
    import check_prd_sync  # noqa: E402

    return check_prd_sync.discover_prd_files(root)


def _collect_traceability_corpus(root: Path, prd_files: set[Path]) -> str:
    """PRD dışı test spec, feature, HANDOFF ve test dosyalarının birleşik metnini toplar."""
    chunks: list[str] = []
    for name in ("HANDOFF.md", "SPRINT_PLAN.md", "KANBAN.md", "RELEASE_PLAN.md", "docs/CAPABILITY_MAP.md"):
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


def ensure_and_sync_prd(root: Path | str) -> dict[str, Any]:
    """Aşama 0: PRD yoksa projeyi tarayıp PRODUCT.md üretir, varsa kod/Graph IR ile günceller."""
    root_p = Path(root).resolve()
    ps_dir = SKILLS_ROOT / "project-summary" / "scripts"
    if str(ps_dir) not in sys.path:
        sys.path.insert(0, str(ps_dir))
    import summarize_project  # noqa: E402

    return summarize_project.synthesize_product_prd(root_p, sync_existing=True)


def audit_prd(
    root: Path | str,
    *,
    peers: list[Path | str] | None = None,
    run_build: bool = False,
    sync_prd: bool = False,
) -> dict[str, Any]:
    """Tüm PRD şartnameleri ve kod tabanı üzerinde deterministik 5-katman ve 5-boyut denetimi yürütür."""
    root_p = Path(root).resolve()
    prd_preflight: dict[str, Any] | None = None
    if sync_prd:
        prd_preflight = ensure_and_sync_prd(root_p)

    prd_files = discover_prd_files(root_p)

    prd_requirements: dict[str, str] = {}
    prd_req_lines: dict[str, str] = {}
    phased_rollout_detected = False
    for pf in prd_files:
        txt = _read_text(pf)
        rel = pf.relative_to(root_p).as_posix()
        if PHASED_GATE_RE.search(txt):
            phased_rollout_detected = True
        for line in txt.splitlines():
            for m in REQ_ID_RE.finditer(line):
                rid = m.group(1)
                prd_requirements.setdefault(rid, rel)
                prd_req_lines.setdefault(rid, line)

    findings: list[dict[str, Any]] = []
    advisory_findings: list[dict[str, Any]] = []
    dim_buckets: dict[str, dict[str, Any]] = {
        dim: {"label": DIMENSION_LABELS[dim], "blocking": [], "advisory": []}
        for dim in DIMENSION_ORDER
    }

    # 1. Code & Architecture full-stack scan via fa_scan
    snapshot, _kg = fa_scan.run_scan_with_graph(root_p, peers=peers, run_build=run_build)
    for fact in snapshot.get("facts", []):
        code = str(fact.get("code", ""))
        sev = str(fact.get("severity", "MEDIUM")).upper()
        cat = str(fact.get("category", ""))
        if code == "BROKEN_DATA_PIPELINE" and _is_external_http_url(str((fact.get("attrs") or {}).get("path", ""))):
            continue
        is_blocking = code in BLOCKING_FACT_CODES or sev == "CRITICAL"
        dim = _classify_dimension(code, cat, blocking=is_blocking)
        item = {
            "code": code,
            "severity": sev,
            "category": cat,
            "dimension": dim,
            "location": fact.get("location", ""),
            "summary": fact.get("summary", ""),
            "source": "fa_scan",
        }
        if is_blocking:
            findings.append(item)
            dim_buckets[dim]["blocking"].append(item)
        else:
            advisory_findings.append(item)
            dim_buckets[dim]["advisory"].append(item)

    # 1.5. Testunex Runtime Evidence Bridge (Anti-Phantom-Done)
    report_candidates = [
        root_p / ".testunex" / "testunex-report.json",
        root_p / "testunex-report.json",
    ]
    findings_dir = root_p / "testunex-tests" / "findings"
    if findings_dir.is_dir():
        report_candidates.extend(sorted(findings_dir.rglob("testunex-report.json")))
    loaded_testunex_report: dict[str, Any] | None = None
    for rc in report_candidates:
        if rc.is_file():
            try:
                loaded_testunex_report = json.loads(_read_text(rc))
                break
            except Exception:
                pass
    if loaded_testunex_report:
        for cv in loaded_testunex_report.get("prd_bridge", {}).get("capabilityVerdicts", []):
            st = str(cv.get("status", ""))
            if st in {"FAILED_FUNCTIONAL", "FAILED_SECURITY"}:
                fid = str(cv.get("flowId", "FLOW"))
                defects = ", ".join(cv.get("blockingDefectIds") or [])
                dim = "architecture" if st == "FAILED_SECURITY" else "real_outcomes"
                item = {
                    "code": "TESTUNEX_CAPABILITY_FAILED",
                    "severity": "CRITICAL",
                    "category": "SECURITY" if st == "FAILED_SECURITY" else "FUNCTIONAL",
                    "dimension": dim,
                    "location": f"testunex-report.json#{fid}",
                    "summary": f"Testunex runtime doğrulaması `{fid}` akışında `{st}` verdi ({defects or 'bloklayıcı hata'}); Phantom Done yasaktır.",
                    "source": "testunex_runtime",
                }
                findings.append(item)
                dim_buckets[dim]["blocking"].append(item)
        for ue in loaded_testunex_report.get("coverage_and_drift", {}).get("uncoveredEdges", []):
            eid = str(ue.get("edgeId", ""))
            item = {
                "code": "TESTUNEX_UNCOVERED_EDGE",
                "severity": "HIGH",
                "category": "TRACEABILITY",
                "dimension": "real_outcomes",
                "location": f"docs/app-map.graph.json#{eid}",
                "summary": f"Testunex graf kapsamasında test edilmemiş kenar: `{eid}` ({ue.get('from', '')} -> {ue.get('to', '')}).",
                "source": "testunex_runtime",
            }
            findings.append(item)
            dim_buckets["real_outcomes"]["blocking"].append(item)
        for ux in loaded_testunex_report.get("ui_ux_advisory", []):
            adv = {
                "code": str(ux.get("category", "UX_ADVISORY")),
                "severity": str(ux.get("severity", "MEDIUM")).upper(),
                "category": "USABILITY",
                "dimension": "usability",
                "location": str(ux.get("route", "/")),
                "summary": str(ux.get("title", "Testunex UI/UX bulgusu")),
                "source": "testunex_runtime",
            }
            advisory_findings.append(adv)
            dim_buckets["usability"]["advisory"].append(adv)

    # 2. PRD Requirement Traceability check
    covered_count = len(prd_requirements)
    passed_flows: set[str] = set()
    if loaded_testunex_report:
        for cv in loaded_testunex_report.get("prd_bridge", {}).get("capabilityVerdicts", []):
            if str(cv.get("status", "")).upper() == "PASSED" and cv.get("flowId"):
                passed_flows.add(str(cv["flowId"]))

    if prd_requirements:
        corpus = _collect_traceability_corpus(root_p, {p.resolve() for p in prd_files})

        def _is_req_covered(rid: str) -> bool:
            if rid in corpus:
                return True
            def_line = prd_req_lines.get(rid, "")
            for tm in TEST_REF_IN_LINE_RE.finditer(def_line):
                if (root_p / tm.group(1)).is_file():
                    return True
            for fm in FLOW_REF_IN_LINE_RE.finditer(def_line):
                if fm.group(1) in passed_flows:
                    return True
            return False

        uncovered = [
            (rid, src) for rid, src in sorted(prd_requirements.items()) if not _is_req_covered(rid)
        ]
        covered_count = len(prd_requirements) - len(uncovered)
        if uncovered:
            sample = ", ".join(rid for rid, _ in uncovered[:10])
            req_item = {
                "code": "UNCOVERED_PRD_REQUIREMENT",
                "severity": "HIGH",
                "category": "TRACEABILITY",
                "dimension": "real_outcomes",
                "location": uncovered[0][1],
                "summary": (
                    f"{len(uncovered)}/{len(prd_requirements)} PRD gereksinimi "
                    f"(`{sample}`{'...' if len(uncovered) > 10 else ''}) "
                    f"HANDOFF/test-spec/feature veya test dosyalarında izlenmiyor."
                ),
                "source": "prd_traceability",
                "uncovered_ids": [rid for rid, _ in uncovered],
            }
            findings.append(req_item)
            dim_buckets["real_outcomes"]["blocking"].append(req_item)

    traceability_pct = (
        round((covered_count / len(prd_requirements)) * 100.0, 1) if prd_requirements else 100.0
    )
    has_test_guide = _has_user_test_guide(root_p)
    if not has_test_guide and (prd_files or (root_p / "src").is_dir()):
        guide_item = {
            "code": "MISSING_USER_TEST_GUIDE",
            "severity": "MEDIUM",
            "category": "USABILITY",
            "dimension": "usability",
            "location": "docs/KULLANICI_TEST_REHBERI.md:1",
            "summary": "Kullanıcının tarayıcı/CLI üzerinden adım adım doğrulama yapabileceği `KULLANICI_TEST_REHBERI.md` bulunamadı.",
            "source": "prd_usability",
        }
        advisory_findings.append(guide_item)
        dim_buckets["usability"]["advisory"].append(guide_item)

    dimensions: dict[str, dict[str, Any]] = {}
    priority_focus: list[str] = []
    for dim in DIMENSION_ORDER:
        b_list = dim_buckets[dim]["blocking"]
        a_list = dim_buckets[dim]["advisory"]
        if b_list:
            dim_status = "BROKEN"
            priority_focus.append(f"{DIMENSION_LABELS[dim]} ({len(b_list)} bloklayıcı)")
        elif a_list:
            dim_status = "AT_RISK"
            priority_focus.append(f"{DIMENSION_LABELS[dim]} ({len(a_list)} danışma bulgusu)")
        else:
            dim_status = "HEALTHY"
        dimensions[dim] = {
            "label": DIMENSION_LABELS[dim],
            "status": dim_status,
            "blocking_count": len(b_list),
            "advisory_count": len(a_list),
            "findings": (b_list + a_list)[:10],
        }

    v1_stack = (snapshot.get("v1_projection") or {}).get("stack") or {}
    radar = snapshot.get("readiness_radar") or {}
    entities = snapshot.get("entities_summary") or {}
    stack_profile = {
        "frontend": v1_stack.get("frontend", []),
        "backend": v1_stack.get("backend", []),
        "i18n_files": len(v1_stack.get("i18n", [])),
        "scanned_files": radar.get("analysis_coverage_files", 0),
        "pipeline_integrity_pct": radar.get("pipeline_integrity_pct", 100.0),
        "entities": entities,
    }
    metrics = {
        "traceability_coverage_pct": traceability_pct,
        "has_user_test_guide": has_test_guide,
        "blocking_count": len(findings),
        "advisory_count": len(advisory_findings),
        "run_build_enabled": run_build,
    }
    super_prompt_context = {
        "prompt": SUPER_PROMPT_TEXT,
        "stack_profile": stack_profile,
        "metrics": metrics,
        "dimension_summary": {
            dim: {
                "label": dimensions[dim]["label"],
                "status": dimensions[dim]["status"],
                "blocking_count": dimensions[dim]["blocking_count"],
                "advisory_count": dimensions[dim]["advisory_count"],
            }
            for dim in DIMENSION_ORDER
        },
        "priority_focus": priority_focus or ["Bloklayıcı veya danışma sinyali yok; kod derinliği ve runtime kanıtı doğrulanmalı."],
    }

    status = "FAILED" if findings else ("SKIPPED" if not prd_files and not (root_p / "src").is_dir() else "PASSED")
    return {
        "status": status,
        "root": root_p.as_posix(),
        "prd_preflight": prd_preflight,
        "prd_files": [p.relative_to(root_p).as_posix() for p in prd_files],
        "prd_requirements": sorted(prd_requirements.keys()),
        "phased_rollout_detected": phased_rollout_detected,
        "findings_count": len(findings),
        "findings": findings,
        "advisory_findings": advisory_findings,
        "stack_profile": stack_profile,
        "metrics": metrics,
        "dimensions": dimensions,
        "super_prompt_context": super_prompt_context,
        "summary": (
            f"{len(prd_files)} PRD dosyası · {len(prd_requirements)} gereksinim "
            f"(%{traceability_pct} izlenebilir) · {len(findings)} bloklayıcı · "
            f"{len(advisory_findings)} danışma bulgusu"
        ),
    }


def format_super_prompt_markdown(res: dict[str, Any]) -> str:
    """Faz 6 Zenginleştirilmiş Süper Prompt için T0 deterministik kanıt özetini Markdown olarak üretir."""
    ctx = res["super_prompt_context"]
    sp = ctx["stack_profile"]
    m = ctx["metrics"]
    lines = [
        "### 🔎 SÜPER PROMPT T0 KANIT ÖZETİ (`/verify-prd` Faz 6)",
        f"- **Temel Soru:** {ctx['prompt']}",
        f"- **Stack:** Frontend={sp['frontend'] or ['yok']} · Backend={sp['backend'] or ['yok']} · Taranan Dosya={sp['scanned_files']}",
        (
            f"- **Metrikler:** PRD İzlenebilirlik=%{m['traceability_coverage_pct']} · "
            f"Pipeline Bütünlüğü=%{sp['pipeline_integrity_pct']} · "
            f"Kullanıcı Test Rehberi={'Var' if m['has_user_test_guide'] else 'Yok'} · "
            f"Bloklayıcı={m['blocking_count']} · Danışma={m['advisory_count']}"
        ),
        "",
        "| Boyut | T0 Durumu | Bloklayıcı | Danışma |",
        "|---|---|---:|---:|",
    ]
    for dim in DIMENSION_ORDER:
        ds = ctx["dimension_summary"][dim]
        lines.append(
            f"| {ds['label']} | {ds['status']} | {ds['blocking_count']} | {ds['advisory_count']} |"
        )
    lines.append("")
    lines.append("**Öncelikli İnceleme Odakları:** " + "; ".join(ctx["priority_focus"]))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic /verify-prd Auditor (5-Layer + 5-Dimension + PRD Traceability)")
    parser.add_argument("--root", default=".", help="Proje kök dizini")
    parser.add_argument("--peer", action="append", default=[], help="Opsiyonel kardeş repo yolu")
    parser.add_argument("--run-build", action="store_true", help="Opsiyonel derleme/tip sağlığı analizörünü çalıştır")
    parser.add_argument("--sync-prd", action="store_true", help="Aşama 0: PRD yoksa oluşturur, varsa Graph IR ile günceller")
    parser.add_argument("--super-prompt", action="store_true", help="Faz 6 Süper Prompt T0 kanıt özetini Markdown bas")
    parser.add_argument("--json", action="store_true", help="JSON çıktı formatı")
    args = parser.parse_args(argv)

    res = audit_prd(args.root, peers=args.peer or None, run_build=args.run_build, sync_prd=args.sync_prd)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.super_prompt:
        print(format_super_prompt_markdown(res))
    else:
        print(f"[{res['status']}] {res['summary']}")
        for f in res["findings"]:
            print(f"  - [{f['severity']}] {f['code']} ({f['location']}): {f['summary']}")

    return 1 if res["status"] == "FAILED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
