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
from fa_engine.model import is_knowledge_vault_repo, iter_repo_files  # noqa: E402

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
    "USER_INTENT_MISSING",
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


def _load_plan_conflict_guard():
    """Mevcut `plan_conflict_guard` motorunu yeniden icat etmeden yükler."""
    musgoku_dir = SKILLS_ROOT / "musgoku" / "scripts"
    if str(musgoku_dir) not in sys.path:
        sys.path.insert(0, str(musgoku_dir))
    import plan_conflict_guard  # noqa: E402

    return plan_conflict_guard


_TR_FOLD = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")
_INLINE_FILE_RE = re.compile(
    r"`([A-Za-z0-9_./\\-]+\.(?:ts|tsx|js|jsx|mjs|cjs|py|java|kt|sql|prisma|vue|svelte|go|rs))`"
)
_TODO_CHECKLIST_RE = re.compile(r"^\s*[-*]\s+\[\s\]\s+(.+)$")

DOMAIN_READINESS_PROFILES: dict[str, dict[str, Any]] = {
    "auth": {
        "trigger": re.compile(
            r"\b(?:login|giris|kayit|register|signup|auth|authentication|kimlik|oturum|sifre|parola)\b"
        ),
        "checks": {
            "password_policy": re.compile(
                r"(?:sifre\s+politika|parola\s+politika|password\s+polic|karmasiklik|min(?:imum)?\s+uzunluk|bcrypt|argon2|scrypt|hash)"
            ),
            "forgot_password_reset": re.compile(
                r"(?:sifremi\s+unuttum|parolami\s+unuttum|forgot\s+password|reset\s+password|sifre\s+sifirla|reset\s+token)"
            ),
            "email_and_username_login": re.compile(
                r"(?:(?:email|e-posta|mail).{0,35}(?:username|kullanici\s+adi)|"
                r"(?:username|kullanici\s+adi).{0,35}(?:email|e-posta|mail)|identifier)"
            ),
            "smtp_or_mail_provider": re.compile(
                r"(?:\bsmtp\b|e-posta\s+saglayici|mail\s+servis|resend|sendgrid|postmark|\bses\b|nodemailer|mailgun|mailpit)"
            ),
            "rate_limiting": re.compile(
                r"(?:rate[\s_-]?limit|brute[\s_-]?force|kilitleme|lockout|\b429\b|throttle)"
            ),
            "session_or_token_lifecycle": re.compile(
                r"(?:\bsession\b|\bjwt\b|refresh\s+token|httponly|samesite|\blogout\b|cikis\s+yap|\bttl\b|revok)"
            ),
            "auth_ui_states_and_errors": re.compile(
                r"(?:skeleton|loading|empty|bos\s+durum|hata\s+mesaj|error\s+state|validasyon|validation|a11y|erisilebilir)"
            ),
        },
    },
    "payment": {
        "trigger": re.compile(
            r"\b(?:odeme|payment|checkout|fatura|invoice|abonelik|subscription|stripe|iyzico)\b"
        ),
        "checks": {
            "idempotency": re.compile(r"(?:idempotency|cift\s+tahsilat|duplicate\s+charge)"),
            "webhook_verification": re.compile(r"(?:webhook|imza\s+dogrula|signature|replay)"),
            "refund_cancel_flow": re.compile(r"(?:iade|refund|iptal|cancel|pending|beklemede)"),
            "receipt_invoice": re.compile(r"(?:makbuz|receipt|fatura|invoice|gecmis)"),
            "error_recovery_ui": re.compile(r"(?:kart\s+red|zaman\s+asimi|timeout|tekrar\s+dene|retry|error\s+state)"),
        },
    },
    "upload": {
        "trigger": re.compile(
            r"\b(?:yukle|upload|dosya\s+yukle|gorsel\s+yukle|avatar|attachment|ek\s+dosya)\b"
        ),
        "checks": {
            "mime_size_validation": re.compile(r"(?:\bmime\b|uzanti|boyut|max\s*size|file\s+size)"),
            "storage_and_access_control": re.compile(r"(?:\bs3\b|storage|imzali\s+url|signed\s+url|rbac|sahiplik|yetki)"),
            "progress_and_error_ui": re.compile(r"(?:progress|ilerleme|onizleme|preview|hata\s+mesaj|error\s+state)"),
            "orphan_cleanup": re.compile(r"(?:orphan|yetim|temizlik|cleanup|guvenli\s+dosya)"),
        },
    },
    "notification": {
        "trigger": re.compile(
            r"\b(?:bildirim|notification|sms|push|mail\s+gonder|e-posta\s+gonder|newsletter)\b"
        ),
        "checks": {
            "provider_smtp_config": re.compile(r"(?:\bsmtp\b|resend|sendgrid|postmark|\bses\b|\bfcm\b|twilio|saglayici|provider)"),
            "user_preferences": re.compile(r"(?:tercih|preference|opt[\s_-]?out|abonelikten\s+cik)"),
            "retry_queue": re.compile(r"(?:retry|backoff|outbox|kuyruk|queue|dead[\s_-]?letter)"),
            "template_i18n": re.compile(r"(?:sablon|template|\bi18n\b|coklu\s+dil)"),
        },
    },
}


def _fold_tr(text: str) -> str:
    return text.translate(_TR_FOLD).lower()


def _detect_second_brain_context(root_p: Path) -> dict[str, Any]:
    """`.mcp.json` ve `.agent/plans/sb-consult-plan.json` üzerinden Second Brain MCP bağlamını okur."""
    mcp_p = root_p / ".mcp.json"
    mcp_configured = False
    if mcp_p.is_file():
        mcp_configured = "second-brain-vault" in _read_text(mcp_p).lower()

    consult_p = root_p / ".agent" / "plans" / "sb-consult-plan.json"
    consult_plan_found = consult_p.is_file()
    charter_status = "unknown"
    deferred_phases: list[str] = []
    explicit_approvals: list[dict[str, Any]] = []
    if consult_plan_found:
        try:
            data = json.loads(_read_text(consult_p))
            charter_status = str(data.get("charter_status") or "unknown").strip().lower()
            deferred_phases = [str(p).strip() for p in (data.get("deferred_prd_phases") or []) if str(p).strip()]
            explicit_approvals = list(data.get("explicit_approval_required") or [])
        except Exception:
            charter_status = "invalid_json"

    sync_hint = ""
    if mcp_configured and not consult_plan_found:
        sync_hint = (
            ".mcp.json içinde `second-brain-vault` tanımlı; denetim öncesi "
            "`bootstrap` / `get_project_state` / `get_project_prd` / `consult_plan` çalıştırın."
        )
    elif mcp_configured and consult_plan_found:
        sync_hint = "Second Brain bağlamı `.agent/plans/sb-consult-plan.json` üzerinden yüklendi."

    return {
        "mcp_configured": mcp_configured,
        "consult_plan_found": consult_plan_found,
        "charter_status": charter_status,
        "deferred_phases": deferred_phases,
        "explicit_approval_count": len(explicit_approvals),
        "sync_hint": sync_hint,
    }


def _match_deferred_phase(rid: str, def_line: str, deferred_phases: list[str]) -> str | None:
    """PRD gereksiniminin Second Brain `deferred_prd_phases` listesinde ertelenmiş olup olmadığını kontrol eder."""
    if not deferred_phases:
        return None
    rid_low = rid.lower()
    line_folded = _fold_tr(def_line)
    for phase in deferred_phases:
        phase_low = phase.lower()
        if rid_low in phase_low:
            return phase
        cleaned = re.sub(r"^(?:faz|phase)\s*\d+\s*[:\-–]?\s*", "", phase, flags=re.IGNORECASE).strip()
        cleaned_folded = _fold_tr(cleaned)
        if len(cleaned_folded) >= 5 and cleaned_folded in line_folded:
            return phase
    return None


def _collect_open_items(root_p: Path, queue_data: dict[str, Any], prd_files: list[Path], pcg: Any) -> list[dict[str, Any]]:
    """KANBAN.md, HANDOFF.md §3 ve PRD checkbox'larından açık iş maddelerini çıkarır."""
    items: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()

    for card in queue_data.get("open_kanban_cards", []):
        cid = str(card.get("id", "")).strip()
        title = str(card.get("title", "")).strip()
        key = ("KANBAN.md", cid or title)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        items.append({
            "id": cid or title[:40],
            "source": "KANBAN.md",
            "status": str(card.get("column", "Bekliyor")),
            "text": title,
            "files": sorted(card.get("files") or []),
            "endpoints": sorted(
                pcg._normalize_endpoint(m.group(1), m.group(2)) for m in pcg.ENDPOINT_RE.finditer(title)
            ),
            "db_tables": sorted({m.group(1).lower() for m in pcg.DB_TABLE_RE.finditer(title)}),
        })

    for row in queue_data.get("open_handoff_rows", []):
        rid = str(row.get("id", "")).strip()
        raw = str(row.get("raw", "")).strip()
        if not rid or set(rid) <= {"-", ":", " "} or rid.lower() in {"sıra", "sira", "öncelik", "oncelik"}:
            continue
        key = ("HANDOFF.md", rid)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        inline_files = sorted({pcg.normalize_path(m.group(1)) for m in _INLINE_FILE_RE.finditer(raw)})
        endpoints = sorted(
            pcg._normalize_endpoint(m.group(1), m.group(2)) for m in pcg.ENDPOINT_RE.finditer(raw)
        )
        db_tables = sorted({m.group(1).lower() for m in pcg.DB_TABLE_RE.finditer(raw)})
        items.append({
            "id": rid,
            "source": "HANDOFF.md §3",
            "status": "open",
            "text": raw,
            "files": inline_files,
            "endpoints": endpoints,
            "db_tables": db_tables,
        })

    for pf in prd_files:
        rel = pf.relative_to(root_p).as_posix()
        for idx, line in enumerate(_read_text(pf).splitlines(), start=1):
            m = _TODO_CHECKLIST_RE.match(line)
            if not m:
                continue
            body = m.group(1).strip()
            id_m = REQ_ID_RE.search(body)
            iid = id_m.group(1) if id_m else f"{rel}:{idx}"
            key = (rel, iid)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            items.append({
                "id": iid,
                "source": f"{rel}:{idx}",
                "status": "planned",
                "text": body,
                "files": sorted({pcg.normalize_path(fm.group(1)) for fm in _INLINE_FILE_RE.finditer(body)}),
                "endpoints": sorted(
                    pcg._normalize_endpoint(em.group(1), em.group(2)) for em in pcg.ENDPOINT_RE.finditer(body)
                ),
                "db_tables": sorted({tm.group(1).lower() for tm in pcg.DB_TABLE_RE.finditer(body)}),
            })

    return items


def _audit_open_backlog_and_conflicts(
    root_p: Path, prd_files: list[Path]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """`plan_conflict_guard` motorunu yeniden kullanarak açık iş, çakışma, tekrar ve `LIKELY_ALREADY_DONE` taraması yapar."""
    pcg = _load_plan_conflict_guard()
    q_report = pcg.analyze_queue(root_p)
    k_dups = pcg.analyze_kanban_duplicates(root_p)
    queue_data = pcg._collect_queued_plans_and_backlog(root_p)
    live = pcg.scan_live_codebase(root_p)

    open_items = _collect_open_items(root_p, queue_data, prd_files, pcg)
    live_files = live.get("files", {})
    live_endpoints = live.get("endpoints", {})
    live_tables = live.get("db_tables", {})

    likely_done: list[dict[str, Any]] = []
    for item in open_items:
        evidence: list[str] = []
        for fpath in item["files"]:
            if fpath in live_files:
                evidence.append(f"file:{fpath}")
            else:
                norm_suffix = f"/{fpath}"
                matched = next((lf for lf in live_files if lf.endswith(norm_suffix)), None)
                if matched:
                    evidence.append(f"file:{matched}")
        for ep in item["endpoints"]:
            ep_any = pcg._normalize_endpoint("ANY", ep.split(" ", 1)[1])
            refs = live_endpoints.get(ep) or live_endpoints.get(ep_any)
            if refs:
                evidence.append(f"endpoint:{ep} ({refs[0]})")
        for tbl in item["db_tables"]:
            refs = live_tables.get(tbl)
            if refs:
                evidence.append(f"table:{tbl} ({refs[0]})")
        if evidence:
            likely_done.append({
                "id": item["id"],
                "source": item["source"],
                "status": item["status"],
                "text": item["text"][:160],
                "evidence": evidence,
                "recommendation": (
                    "Otomatik kapatma yapılmaz; kanıtları doğrulayıp kullanıcı onayıyla "
                    "HANDOFF.md/KANBAN.md içinde `Yapıldı` olarak revize edin."
                ),
            })

    collisions = list(q_report.get("findings", []))
    duplicates = list(k_dups)

    backlog_audit = {
        "open_items_count": len(open_items),
        "checked_plans": q_report.get("checked_plans", []),
        "likely_done": likely_done,
        "collisions": collisions,
        "duplicates": duplicates,
    }
    return backlog_audit, open_items


def _audit_shallow_open_items(
    root_p: Path, open_items: list[dict[str, Any]], prd_files: list[Path]
) -> list[dict[str, Any]]:
    """Açık işlerde domain bazlı eksik UI/UX, feature ve altyapı (SMTP vb.) boyutlarını tespit eder."""
    companion_chunks: list[str] = []
    for pdir in (root_p / "docs" / "plans", root_p / ".agent" / "plans"):
        if pdir.is_dir():
            for fp in sorted(pdir.rglob("*.md")):
                companion_chunks.append(_read_text(fp))
    for pf in prd_files:
        companion_chunks.append(_read_text(pf))
    companion_lines_folded = [_fold_tr(line) for chunk in companion_chunks for line in chunk.splitlines()]

    shallow: list[dict[str, Any]] = []
    for item in open_items:
        item_folded = _fold_tr(item["text"])
        # İlgili ID'yi veya plan satırlarını da bağlama ekle (detaylı plan zaten varsa yanlış alarm verme)
        extra_context_parts = [item_folded]
        item_id_low = item["id"].lower()
        if item_id_low and len(item_id_low) >= 4 and ":" not in item_id_low:
            for cl in companion_lines_folded:
                if item_id_low in cl:
                    extra_context_parts.append(cl)
        combined = " ".join(extra_context_parts)

        matched_domains = [
            dom for dom, cfg in DOMAIN_READINESS_PROFILES.items() if cfg["trigger"].search(item_folded)
        ]
        # `login`/`auth` maddesi yalnız e-posta içerdi diye `notification` tetiklenmesin; üstte dar trigger var.
        for dom in matched_domains:
            checks: dict[str, re.Pattern[str]] = DOMAIN_READINESS_PROFILES[dom]["checks"]
            present = [name for name, pat in checks.items() if pat.search(combined)]
            missing = [name for name, pat in checks.items() if not pat.search(combined)]
            if len(missing) >= 2:
                shallow.append({
                    "id": item["id"],
                    "source": item["source"],
                    "domain": dom,
                    "text": item["text"][:160],
                    "present_checks": present,
                    "missing_checks": missing,
                    "recommendation": (
                        f"`references/domain-readiness-checklists.md` ({dom}) listesine göre eksik boyutları "
                        "proje vizyonuna uygun alt-maddeler olarak öner (derin ürün konseyi için `/feature-architect`)."
                    ),
                })
    return shallow


def _load_user_intent(root_p: Path) -> dict[str, Any]:
    """Load `docs/USER_INTENT.md` (or `OWNER_INTENT.md` / root fallback) goals and Hold/Ignore entries."""
    candidates = [
        root_p / "docs" / "USER_INTENT.md",
        root_p / "USER_INTENT.md",
        root_p / "OWNER_INTENT.md",
        root_p / "docs" / "OWNER_INTENT.md",
    ]
    p = next((c for c in candidates if c.is_file()), None)
    if p is None:
        return {"found": False, "path": "docs/USER_INTENT.md", "goals": [], "holds": []}
    goals: list[str] = []
    holds: list[str] = []
    section = ""
    for line in _read_text(p).splitlines():
        s = line.strip()
        if s.startswith("## "):
            if s.startswith("## 1."):
                section = "goals"
            elif s.startswith("## 5."):
                section = "holds"
            else:
                section = ""
            continue
        if section == "goals" and s.startswith("- "):
            goals.append(s[2:].strip())
        elif section == "holds" and s.startswith("| HOLD-"):
            holds.append(s.split("|")[1].strip())
    return {"found": True, "path": p.relative_to(root_p).as_posix(), "goals": goals, "holds": holds}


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
    if is_knowledge_vault_repo(root_p) and not (root_p / "src").is_dir():
        return {
            "status": "SKIPPED",
            "root": root_p.as_posix(),
            "prd_preflight": {"status": "SKIPPED", "reason": "knowledge_vault_repo"},
            "prd_files": [p.relative_to(root_p).as_posix() for p in discover_prd_files(root_p)],
            "prd_requirements": [],
            "phased_rollout_detected": False,
            "findings_count": 0,
            "findings": [],
            "advisory_findings": [
                {
                    "code": "KNOWLEDGE_VAULT_REPO_DETECTED",
                    "severity": "LOW",
                    "category": "SCOPE",
                    "dimension": "technology",
                    "location": ".",
                    "summary": "Bilgi kasası (Obsidian/SecondBrain vault) tespit edildi; raw/, archive/, staging/, _OZEL/, _GIZLI/ ve .cache/ taramadan dışlandı. Vault sağlığı için `tools/denetim.py` kullanılmalıdır.",
                    "source": "verify_prd_auditor",
                }
            ],
            "stack_profile": {"frontend": [], "backend": [], "scanned_files": 0, "pipeline_integrity_pct": 100.0, "entities": []},
            "metrics": {
                "traceability_coverage_pct": 100.0,
                "has_user_test_guide": _has_user_test_guide(root_p),
                "blocking_count": 0,
                "advisory_count": 1,
                "run_build_enabled": run_build,
                "open_items_count": 0,
                "likely_done_count": 0,
                "collision_count": 0,
                "duplicate_count": 0,
                "shallow_spec_count": 0,
            },
            "dimensions": {
                dim: {"label": DIMENSION_LABELS[dim], "status": "SKIPPED", "blocking_count": 0, "advisory_count": 0}
                for dim in DIMENSION_ORDER
            },
            "second_brain": {"mcp_configured": False, "consult_plan_found": False, "deferred_phases": []},
            "backlog_audit": {"open_items_count": 0, "likely_done": [], "collisions": [], "duplicates": []},
            "shallow_specs": [],
            "super_prompt_context": {
                "prompt": SUPER_PROMPT_TEXT,
                "stack_profile": {"frontend": [], "backend": [], "scanned_files": 0, "pipeline_integrity_pct": 100.0, "entities": []},
                "metrics": {"traceability_coverage_pct": 100.0, "has_user_test_guide": _has_user_test_guide(root_p), "blocking_count": 0, "advisory_count": 1},
                "dimension_summary": {
                    dim: {"label": DIMENSION_LABELS[dim], "status": "SKIPPED", "blocking_count": 0, "advisory_count": 0}
                    for dim in DIMENSION_ORDER
                },
                "priority_focus": ["Bilgi kasası için `tools/denetim.py`, `tools/satir-sonu-dogrula.py` ve `tools/test_runner.py` çalıştırın."],
            },
            "summary": "Bilgi kasası (vault) tespit edildi — raw/archive/staging/_OZEL/_GIZLI dışlandı, uygulama kodu denetimi atlandı (SKIPPED).",
        }
    prd_preflight: dict[str, Any] | None = None
    if sync_prd:
        prd_preflight = ensure_and_sync_prd(root_p)

    prd_files = discover_prd_files(root_p)
    second_brain = _detect_second_brain_context(root_p)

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

    if second_brain["mcp_configured"] and not second_brain["consult_plan_found"]:
        sb_adv = {
            "code": "SECOND_BRAIN_CONTEXT_MISSING",
            "severity": "MEDIUM",
            "category": "ARCHITECTURE",
            "dimension": "architecture",
            "location": ".mcp.json:1",
            "summary": second_brain["sync_hint"],
            "source": "second_brain",
        }
        advisory_findings.append(sb_adv)
        dim_buckets["architecture"]["advisory"].append(sb_adv)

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

        uncovered_all = [
            (rid, src) for rid, src in sorted(prd_requirements.items()) if not _is_req_covered(rid)
        ]
        deferred_uncovered: list[tuple[str, str, str]] = []
        uncovered: list[tuple[str, str]] = []
        for rid, src in uncovered_all:
            matched_phase = _match_deferred_phase(rid, prd_req_lines.get(rid, ""), second_brain["deferred_phases"])
            if matched_phase:
                deferred_uncovered.append((rid, src, matched_phase))
            else:
                uncovered.append((rid, src))

        covered_count = len(prd_requirements) - len(uncovered)
        if deferred_uncovered:
            def_sample = ", ".join(rid for rid, _, _ in deferred_uncovered[:10])
            def_item = {
                "code": "DEFERRED_PRD_REQUIREMENT",
                "severity": "LOW",
                "category": "TRACEABILITY",
                "dimension": "real_outcomes",
                "location": deferred_uncovered[0][1],
                "summary": (
                    f"{len(deferred_uncovered)} gereksinim (`{def_sample}`) Second Brain "
                    "`deferred_prd_phases` nedeniyle bilinçli ertelenmiş sayıldı (false-positive önlendi)."
                ),
                "source": "second_brain",
                "deferred_ids": [rid for rid, _, _ in deferred_uncovered],
                "deferred_by_second_brain": True,
            }
            advisory_findings.append(def_item)
            dim_buckets["real_outcomes"]["advisory"].append(def_item)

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

    # 2.5. Açık İş Mutabakatı, Çakışma Kalkanı (`plan_conflict_guard`) ve Sığ Madde Kontrolü
    backlog_audit, open_items = _audit_open_backlog_and_conflicts(root_p, prd_files)
    shallow_specs = _audit_shallow_open_items(root_p, open_items, prd_files)

    for ld in backlog_audit["likely_done"]:
        ld_item = {
            "code": "OPEN_ITEM_LIKELY_DONE",
            "severity": "MEDIUM",
            "category": "TRACEABILITY",
            "dimension": "real_outcomes",
            "location": ld["source"],
            "summary": (
                f"Açık görünen `{ld['id']}` maddesinin kanıtı canlı kodda bulundu "
                f"({', '.join(ld['evidence'][:4])}); onay sonrası `Yapıldı` olarak güncellenebilir."
            ),
            "source": "backlog_reconciliation",
        }
        advisory_findings.append(ld_item)
        dim_buckets["real_outcomes"]["advisory"].append(ld_item)

    for col in backlog_audit["collisions"]:
        col_item = {
            "code": "BACKLOG_PLAN_COLLISION",
            "severity": str(col.get("severity", "WARNING")).upper(),
            "category": "ARCHITECTURE",
            "dimension": "architecture",
            "location": str(col.get("related_ref") or col.get("target") or "docs/plans"),
            "summary": f"[{col.get('type', 'COLLISION')}] {col.get('message', '')}",
            "source": "plan_conflict_guard",
        }
        advisory_findings.append(col_item)
        dim_buckets["architecture"]["advisory"].append(col_item)

    for dup in backlog_audit["duplicates"]:
        dup_item = {
            "code": "BACKLOG_SEMANTIC_DUPLICATE",
            "severity": "MEDIUM",
            "category": "ARCHITECTURE",
            "dimension": "architecture",
            "location": "KANBAN.md",
            "summary": str(dup.get("message", "")),
            "source": "plan_conflict_guard",
        }
        advisory_findings.append(dup_item)
        dim_buckets["architecture"]["advisory"].append(dup_item)

    for sh in shallow_specs:
        sh_item = {
            "code": "SHALLOW_SPEC_NEEDS_ENRICHMENT",
            "severity": "MEDIUM",
            "category": "USABILITY",
            "dimension": "usability",
            "location": sh["source"],
            "summary": (
                f"Açık `{sh['id']}` ({sh['domain']}) maddesi sığ görünüyor; eksik boyutlar: "
                f"{', '.join(sh['missing_checks'])}."
            ),
            "source": "domain_readiness",
        }
        advisory_findings.append(sh_item)
        dim_buckets["usability"]["advisory"].append(sh_item)

    traceability_pct = (
        round((covered_count / len(prd_requirements)) * 100.0, 1) if prd_requirements else 100.0
    )
    user_intent = _load_user_intent(root_p)

    # 2.6. Yakınsayan Güvence Defteri (`docs/assurance/ledger.json`) — varsa regresyon/kilit kapısı
    ledger_info: dict[str, Any] = {"present": False}
    ledger_path = root_p / "docs" / "assurance" / "ledger.json"
    if ledger_path.is_file():
        try:
            _script_dir = str(Path(__file__).resolve().parent)
            if _script_dir not in sys.path:
                sys.path.insert(0, _script_dir)
            import assurance_ledger  # noqa: E402

            ldiff = assurance_ledger.compute_diff(root_p)
            lplan = assurance_ledger.plan_work(root_p)
            lgate = assurance_ledger.evaluate_gate(root_p)
            ledger_info = {
                "present": True,
                "path": "docs/assurance/ledger.json",
                "counts": ldiff["counts"],
                "unlocked_high_count": ldiff["unlocked_high_count"],
                "coverage_pct": lplan["coverage_pct"],
                "to_review_count": lplan["to_review_count"],
                "gate_passed": lgate["passed"],
                "gate_summary": lgate["summary"],
                "assure_hint": (
                    f"Defterde açık {ldiff['counts'].get('OPEN', 0)} bulgu / "
                    f"bayat {lplan['to_review_count']} hücre var → `/assure` önerilir."
                    if (ldiff["counts"].get("OPEN", 0) > 0 or lplan["to_review_count"] > 0)
                    else ""
                ),
            }
            if ldiff["counts"].get("REGRESSED", 0) > 0:
                reg_item = {
                    "code": "LEDGER_REGRESSED",
                    "severity": "CRITICAL",
                    "category": "REGRESSION",
                    "dimension": "real_outcomes",
                    "location": "docs/assurance/ledger.json",
                    "summary": f"Defterde {ldiff['counts']['REGRESSED']} regresyon (FIXED -> REGRESSED) tespit edildi.",
                    "source": "assurance_ledger",
                }
                findings.append(reg_item)
                dim_buckets["real_outcomes"]["blocking"].append(reg_item)
            if ldiff["unlocked_high_count"] > 0:
                ul_item = {
                    "code": "LEDGER_UNLOCKED_HIGH",
                    "severity": "HIGH",
                    "category": "TRACEABILITY",
                    "dimension": "architecture",
                    "location": "docs/assurance/ledger.json",
                    "summary": f"Defterde kilitsiz {ldiff['unlocked_high_count']} HIGH/CRITICAL FIXED kayıt var (test/gate kilidi gerekli).",
                    "source": "assurance_ledger",
                }
                findings.append(ul_item)
                dim_buckets["architecture"]["blocking"].append(ul_item)
        except Exception as exc:
            ledger_info = {"present": True, "error": str(exc)}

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
    if not user_intent["found"] and (prd_files or (root_p / "src").is_dir()):
        ui_adv = {
            "code": "USER_INTENT_MISSING",
            "severity": "MEDIUM",
            "category": "USABILITY",
            "dimension": "usability",
            "location": "docs/USER_INTENT.md:1",
            "summary": "Kullanıcı hedef ve Hold/Ignore sözleşmesi (`docs/USER_INTENT.md`) yok; şablon: `.agent/templates/USER_INTENT.template.md`.",
            "source": "user_intent",
        }
        advisory_findings.append(ui_adv)
        dim_buckets["usability"]["advisory"].append(ui_adv)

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
        "open_items_count": backlog_audit["open_items_count"],
        "likely_done_count": len(backlog_audit["likely_done"]),
        "collision_count": len(backlog_audit["collisions"]),
        "duplicate_count": len(backlog_audit["duplicates"]),
        "shallow_spec_count": len(shallow_specs),
    }
    super_prompt_context = {
        "prompt": SUPER_PROMPT_TEXT,
        "intent": user_intent,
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
        "second_brain": second_brain,
        "user_intent": user_intent,
        "ledger": ledger_info,
        "backlog_audit": backlog_audit,
        "shallow_specs": shallow_specs,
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
    sb = res.get("second_brain") or {}
    ba = res.get("backlog_audit") or {}
    sh_list = res.get("shallow_specs") or []
    lines.append(
        f"**Second Brain MCP:** configured=`{sb.get('mcp_configured', False)}` · "
        f"consult_plan=`{sb.get('consult_plan_found', False)}` · "
        f"ertelenen_faz={len(sb.get('deferred_phases') or [])}"
    )
    lines.append(
        f"**Açık İş Mutabakatı:** açık={ba.get('open_items_count', 0)} · "
        f"bitmiş_olabilir={len(ba.get('likely_done') or [])} · "
        f"çakışma={len(ba.get('collisions') or [])} · "
        f"mükerrer={len(ba.get('duplicates') or [])} · "
        f"sığ_madde={len(sh_list)}"
    )
    lines.append("**Öncelikli İnceleme Odakları:** " + "; ".join(ctx["priority_focus"]))
    li = res.get("ledger") or {}
    if li.get("assure_hint"):
        lines.append(f"**Güvence Defteri:** {li['assure_hint']}")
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
        li = res.get("ledger") or {}
        if li.get("assure_hint"):
            print(f"  [INFO] {li['assure_hint']}")

    return 1 if res["status"] == "FAILED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
