#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Onaylanan /plan veya mimari plan dosyalarını docs/plans/ altına tarih-saat damgasıyla arşivler.

Kural: .agent/rules/development-workflow.md Adım 2.2 (Faz 0) & sprint-delivery-workflow.md §2.1.1

Kullanım:
  python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan-yolu> --slug <slug>
  python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan-yolu> --slug ocai-pg --root .
  python .agent/skills/musgoku/scripts/archive_plan.py --plan .agent/plans/my_plan.md --slug auth --move
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path
from typing import List, Optional

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import check_handoff  # noqa: E402
import plan_conflict_guard  # noqa: E402


class PlanConflictError(RuntimeError):
    """Ön-mühürleme sırasında CRITICAL çakışma/ezme veya regresyon tespit edildiğinde fırlatılır."""

    def __init__(self, message: str, report: dict):
        super().__init__(message)
        self.report = report


class PlanSecondBrainGateError(RuntimeError):
    """Second Brain /plan bütünlük kapısı (P-SB) CRITICAL ihlal bulduğunda fırlatılır."""

    def __init__(self, message: str, report: dict):
        super().__init__(message)
        self.report = report


class PlanE2EStrategyGateError(RuntimeError):
    """E2E Stratejik Planlama kapısı (§1.4) strict modda ihlal bulduğunda fırlatılır."""

    def __init__(self, message: str, report: dict):
        super().__init__(message)
        self.report = report


class PlanGherkinGateError(RuntimeError):
    """Gherkin kabul kriteri kapısı strict modda ihlal bulduğunda fırlatılır."""

    def __init__(self, message: str, report: dict):
        super().__init__(message)
        self.report = report


_ARTIFACT_BRAIN_RE = re.compile(
    r"(?:[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s\"'`<>|]+|/Users/[^/\s\"'`<>|]+|/home/[^/\s\"'`<>|]+)"
    r"[\\/]+\.gemini[\\/]+antigravity(?:-cli)?[\\/]+brain[\\/]+[^\\/\s\"'`<>|]+[\\/]*",
    re.IGNORECASE,
)
_USER_GEMINI_RE = re.compile(
    r"(?:[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s\"'`<>|]+|/Users/[^/\s\"'`<>|]+|/home/[^/\s\"'`<>|]+)"
    r"[\\/]+\.gemini[\\/]*",
    re.IGNORECASE,
)


def sanitize_local_paths(text: str) -> str:
    """Mutlak kullanıcı artifact/gemini yollarını taşınabilir placeholder'a dönüştürür."""
    text = _ARTIFACT_BRAIN_RE.sub("<ARTIFACT_DIR>/", text)
    text = _USER_GEMINI_RE.sub("<USER_HOME>/.gemini/", text)
    return text


_GHERKIN_BYPASS_RE = re.compile(
    r"(?:Gherkin\s+kapsam\s+dışı|Tier\s*0\s*[:\-–].*(?:kapsam\s+dışı|bypass|atlandı|gerekmiyor))",
    re.IGNORECASE,
)
_GHERKIN_PARTS = {
    "Feature": re.compile(r"^\s*Feature\s*:", re.IGNORECASE | re.MULTILINE),
    "Scenario": re.compile(r"^\s*Scenario(?:\s+Outline)?\s*:", re.IGNORECASE | re.MULTILINE),
    "Given": re.compile(r"^\s*(?:Given|Diyelim(?:\s+ki)?)\b", re.IGNORECASE | re.MULTILINE),
    "When": re.compile(r"^\s*(?:When|Eğer|Ne\s+zaman)\b", re.IGNORECASE | re.MULTILINE),
    "Then": re.compile(r"^\s*(?:Then|O\s+halde|İse)\b", re.IGNORECASE | re.MULTILINE),
}


def check_gherkin_plan_gate(
    plan_content: str,
    strict: bool = False,
    allow_warnings: bool = False,
) -> dict:
    """Planda geçerli ve doldurulmuş Gherkin (Feature/Scenario/Given-When-Then) bloğunu doğrular."""
    if allow_warnings:
        return {"checked": False, "skipped": True, "missing_parts": [], "has_placeholders": False, "warnings": [], "errors": []}
    if _GHERKIN_BYPASS_RE.search(plan_content):
        return {"checked": True, "skipped": True, "missing_parts": [], "has_placeholders": False, "warnings": [], "errors": []}

    missing_parts = [name for name, pat in _GHERKIN_PARTS.items() if not pat.search(plan_content)]
    gherkin_lines = [
        ln for ln in plan_content.splitlines()
        if any(pat.search(ln) for pat in _GHERKIN_PARTS.values())
    ]
    has_placeholders = any("<doldur" in ln.lower() for ln in gherkin_lines)

    warnings: List[dict] = []
    errors: List[dict] = []
    if missing_parts or has_placeholders:
        details = []
        if missing_parts:
            details.append(f"eksik: {', '.join(missing_parts)}")
        if has_placeholders:
            details.append("doldurulmamış '<doldur' yer tutucusu")
        finding = {
            "code": "GHERKIN-MISSING",
            "severity": "CRITICAL" if strict else "WARN",
            "message": (
                f"Planda Gherkin kabul kriteri eksik/taslak ({'; '.join(details)}). "
                "Mühürlemeden önce Feature/Scenario/Given-When-Then ekleyin, "
                "'Gherkin kapsam dışı' yazın veya --allow-no-gherkin kullanın."
            ),
        }
        (errors if strict else warnings).append(finding)

    return {
        "checked": True,
        "skipped": False,
        "missing_parts": missing_parts,
        "has_placeholders": has_placeholders,
        "warnings": warnings,
        "errors": errors,
    }


_E2E_TIER0_BYPASS_RE = re.compile(
    r"(?:Tier\s*0\s*[:\-–].*(?:kapsam\s+dışı|bypass|atlandı|gerekmiyor)|Stratejik\s+değerlendirme\s+kapsam\s+dışı)",
    re.IGNORECASE,
)
_E2E_SECTION_HEADING_RE = re.compile(
    r"^#{2,4}\s+.*?(?:1\.4|E2E\s+Stratejik\s+Değerlendirme)",
    re.IGNORECASE | re.MULTILINE,
)
_E2E_AXES_PATTERNS = {
    "next_state": re.compile(
        r"(?:next[\s\-]?state|hedef\s+kullanım|bundan\s+sonra\s+kullanım|target\s+operating\s+model|to[\-\s]be)",
        re.IGNORECASE,
    ),
    "best_practice_gaps": re.compile(
        r"(?:best[\s\-]?practice|eksik\s+tespit|gap\s+discovery|must[\-\s]have)",
        re.IGNORECASE,
    ),
    "vision_theme": re.compile(
        r"(?:vizyon|vision|tema\s+uyumu|design\.md|product\.md)",
        re.IGNORECASE,
    ),
    "cost_impact": re.compile(
        r"(?:maliyet|finops|cost\s+impact|bütçe|cost\s+trigger|free[\-\s]tier)",
        re.IGNORECASE,
    ),
}


_EXPLICIT_APPROVAL_HEADING_RE = re.compile(
    r"^#{2,4}\s+.*?(?:Açık Onay|Tek Yönlü Kapı|User Review Required|needs_explicit_approval)",
    re.IGNORECASE | re.MULTILINE,
)
_DEFERRED_GUARD_RE = re.compile(
    r"(?:fn_flag|feature[\s_-]?flag|ertelen|deferred|kapsam\s+dışı|404|out\s+of\s+scope)",
    re.IGNORECASE,
)


def _strip_deferred_sections(plan_text: str) -> str:
    """Kapsam Dışı / Ertelenenler / Seam bölümlerini ayıklayıp aktif uygulama gövdesini döndürür."""
    out_lines: List[str] = []
    in_deferred = False
    for line in plan_text.splitlines():
        if re.match(r"^#{2,4}\s+", line):
            in_deferred = bool(
                re.search(r"(?:Kapsam\s+Dışı|Ertelenen|Deferred|Out\s+of\s+Scope)", line, re.IGNORECASE)
            )
        if not in_deferred:
            out_lines.append(line)
    return "\n".join(out_lines)


def check_sb_consult_plan_gate(
    plan_content: str,
    project_root: Path,
    sb_consult_plan: Optional[Path | str] = None,
    allow_warnings: bool = False,
) -> dict:
    """Second Brain `consult_plan` çıktı sözleşmesine karşı P-SB kapısını doğrular."""
    warnings: List[dict] = []
    errors: List[dict] = []

    consult_p = (
        Path(sb_consult_plan).resolve()
        if sb_consult_plan
        else (project_root / ".agent" / "plans" / "sb-consult-plan.json")
    )
    mcp_p = project_root / ".mcp.json"
    has_sb_mcp = False
    if mcp_p.is_file():
        has_sb_mcp = "second-brain-vault" in mcp_p.read_text(encoding="utf-8", errors="replace").lower()

    if not consult_p.is_file():
        if has_sb_mcp and not allow_warnings:
            warnings.append(
                {
                    "code": "W_SB_CONSULT_MISSING",
                    "severity": "WARN",
                    "message": (
                        ".mcp.json içinde second-brain-vault tanımlı ancak .agent/plans/sb-consult-plan.json "
                        "bulunamadı (Tier 0 önemsiz iş değilse consult_plan çalıştırın)."
                    ),
                }
            )
        return {"checked": False, "warnings": warnings, "errors": errors}

    data = json.loads(consult_p.read_text(encoding="utf-8", errors="replace"))
    charter_status = str(data.get("charter_status") or "").strip().lower()
    if charter_status in ("missing", "partial") and not allow_warnings:
        warnings.append(
            {
                "code": "W_CHARTER_MISSING",
                "severity": "WARN",
                "message": (
                    f"Proje Anayasası (Charter) durumu '{charter_status}'. Plan onayında `stage` / `default_tier` / "
                    "`budget_ceiling` kararını <repo>/knowledge-base.md (`### Proje Anayasası (Charter) [scope: project]`) "
                    "veya `init_project({ ensureCharter: true })` ile mühürleyin."
                ),
            }
        )

    explicit_items = data.get("explicit_approval_required") or []
    if explicit_items:
        has_heading = bool(_EXPLICIT_APPROVAL_HEADING_RE.search(plan_content))
        has_unfilled_only = (
            "<Etki, alternatif ve geri dönüş maliyeti" in plan_content and len(explicit_items) > 0
        )
        if not has_heading or has_unfilled_only:
            finding = {
                "code": "MISSING_EXPLICIT_APPROVAL_BLOCK",
                "severity": "WARN" if allow_warnings else "CRITICAL",
                "message": (
                    f"consult_plan çıktısında {len(explicit_items)} adet Tek Yönlü Kapı / düşük güvenli karar var "
                    "ancak planda doldurulmuş `### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar` bölümü yok."
                ),
            }
            (warnings if allow_warnings else errors).append(finding)

    deferred_phases = data.get("deferred_prd_phases") or []
    if deferred_phases:
        active_body = _strip_deferred_sections(plan_content)
        for phase in deferred_phases:
            phase_str = str(phase).strip()
            if not phase_str:
                continue
            # Extract meaningful phrase after "Faz N:" or full normalized phrase (>= 5 chars)
            cleaned = re.sub(r"^(?:Faz|Phase)\s*\d+\s*[:\-–]?\s*", "", phase_str, flags=re.IGNORECASE).strip()
            candidates = [c for c in (phase_str, cleaned) if len(c) >= 5]
            for line in active_body.splitlines():
                low_line = line.lower()
                if any(cand.lower() in low_line for cand in candidates) and not _DEFERRED_GUARD_RE.search(line):
                    finding = {
                        "code": "DEFERRED_PHASE_BREACH",
                        "severity": "WARN" if allow_warnings else "CRITICAL",
                        "message": (
                            f"Ertelenmiş PRD fazı (`{phase_str}`) `fn_flag` / feature flag veya `Kapsam Dışı` kilidi "
                            "olmadan aktif uygulama bölümüne yazılmış."
                        ),
                    }
                    (warnings if allow_warnings else errors).append(finding)
                    break

    return {"checked": True, "warnings": warnings, "errors": errors}


def _extract_e2e_strategy_section(plan_text: str) -> str:
    """§1.4 E2E Stratejik Değerlendirme bölümünün gövdesini ayıklar."""
    lines = plan_text.splitlines()
    in_section = False
    section_level = 3
    collected: List[str] = []
    for line in lines:
        heading_match = re.match(r"^(#{2,4})\s+", line)
        if heading_match:
            level = len(heading_match.group(1))
            if not in_section and _E2E_SECTION_HEADING_RE.match(line):
                in_section = True
                section_level = level
                collected.append(line)
                continue
            if in_section and level <= section_level:
                break
        if in_section:
            collected.append(line)
    return "\n".join(collected)


def check_e2e_strategic_plan_gate(
    plan_content: str,
    strict: bool = False,
    allow_warnings: bool = False,
) -> dict:
    """Tier 1+ planlarda §1.4 E2E Stratejik Değerlendirme (4 eksen) bütünlüğünü doğrular."""
    if allow_warnings:
        return {
            "checked": False,
            "skipped": True,
            "missing_axes": [],
            "has_placeholders": False,
            "warnings": [],
            "errors": [],
        }

    section = _extract_e2e_strategy_section(plan_content)
    if _E2E_TIER0_BYPASS_RE.search(section or plan_content):
        return {
            "checked": True,
            "skipped": True,
            "missing_axes": [],
            "has_placeholders": False,
            "warnings": [],
            "errors": [],
        }

    warnings: List[dict] = []
    errors: List[dict] = []

    if not section:
        missing_axes = list(_E2E_AXES_PATTERNS.keys())
        has_placeholders = False
    else:
        missing_axes = [
            axis for axis, pattern in _E2E_AXES_PATTERNS.items() if not pattern.search(section)
        ]
        has_placeholders = "<doldur" in section.lower()

    if missing_axes or has_placeholders:
        details = []
        if missing_axes:
            details.append(f"eksik eksenler: {', '.join(missing_axes)}")
        if has_placeholders:
            details.append("doldurulmamış '<doldur' yer tutucusu mevcut")
        finding = {
            "code": "E2E-STRATEGY-MISSING",
            "severity": "CRITICAL" if strict else "WARN",
            "message": (
                "Tier 1+ planda §1.4 E2E Stratejik Değerlendirme eksik veya taslak kaldı "
                f"({'; '.join(details)}). Küçük/bugfix işlerde 'Tier 0: Stratejik değerlendirme kapsam dışı' "
                "yazın veya --allow-no-e2e-strategy kullanın."
            ),
        }
        (errors if strict else warnings).append(finding)

    return {
        "checked": True,
        "skipped": False,
        "missing_axes": missing_axes,
        "has_placeholders": has_placeholders,
        "warnings": warnings,
        "errors": errors,
    }


def _sanitize_token(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_\-]+", "_", value.strip().lower())
    return cleaned.strip("_-")


def _extract_task_ids(plan_text: str) -> List[str]:
    seen = set()
    ordered: List[str] = []
    for tid in check_handoff.PLAN_TASK_ID_RE.findall(plan_text):
        if tid not in seen:
            seen.add(tid)
            ordered.append(tid)
    return ordered


def seal_plan_to_handoff(
    archived_plan_path: Path | str,
    project_root: Path | str,
    sprint_label: str = "Planlı Backlog",
) -> Path:
    """Arşivlenen plandaki görevleri HANDOFF.md §3 Gelecek Fazlar panosuna ⬜ Bekliyor olarak idempotent mühürler."""
    root_p = Path(project_root).resolve()
    plan_p = Path(archived_plan_path).resolve()
    handoff_p = root_p / "HANDOFF.md"

    if not plan_p.is_file():
        raise FileNotFoundError(f"Plan dosyası bulunamadı: {plan_p}")
    if not handoff_p.is_file():
        raise FileNotFoundError(f"HANDOFF.md bulunamadı: {handoff_p}")

    try:
        plan_rel = str(plan_p.relative_to(root_p)).replace("\\", "/")
    except ValueError:
        plan_rel = str(plan_p).replace("\\", "/")

    plan_text = plan_p.read_text(encoding="utf-8", errors="replace")
    handoff_text = handoff_p.read_text(encoding="utf-8", errors="replace")
    safe_sprint = sprint_label.replace("|", "/").strip() or "Planlı Backlog"

    task_ids = _extract_task_ids(plan_text)
    rows_to_add: List[str] = []
    if task_ids:
        for tid in task_ids:
            if not re.search(rf"^\|\s*{re.escape(tid)}\s*\|", handoff_text, re.MULTILINE):
                rows_to_add.append(
                    f"| {tid} | Plan mühürlendi — tetikleme bekliyor ({plan_rel}) | {safe_sprint} | Planlı | `{plan_rel}` | ⬜ Bekliyor |"
                )
    elif plan_p.name not in handoff_text:
        rows_to_add.append(
            f"| PLAN-REF | Plan mühürlendi — tetikleme bekliyor ({plan_rel}) | {safe_sprint} | Planlı | `{plan_rel}` | ⬜ Bekliyor |"
        )

    if not rows_to_add:
        return handoff_p

    lines = handoff_text.splitlines()
    future_idx = None
    for idx, ln in enumerate(lines):
        if re.match(r"^#{3,4}\s+(?:📌\s*)?Gelecek\s+Fazlar", ln.strip(), re.IGNORECASE):
            future_idx = idx
            break

    if future_idx is not None:
        last_row_idx = None
        for idx in range(future_idx + 1, len(lines)):
            stripped = lines[idx].strip()
            if re.match(r"^#{2,4}\s+", stripped):
                break
            if stripped.startswith("|"):
                last_row_idx = idx
        insert_pos = (last_row_idx + 1) if last_row_idx is not None else (future_idx + 1)
        if last_row_idx is None:
            rows_to_add = [
                "| Gereksinim ID | Açıklama | Hedef Faz | Hedef Sürüm | PRD / Kaynak Ref | Durum |",
                "|---|---|---|---|---|---|",
            ] + rows_to_add
        for offset, row in enumerate(rows_to_add):
            lines.insert(insert_pos + offset, row)
        handoff_p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return handoff_p

    # Gelecek Fazlar başlığı yoksa §3 sonuna (veya ## 4. / ### Sağlık durumu öncesine) ekle
    section_block = [
        "",
        "#### 📌 Gelecek Fazlar & Parking Lot Yol Haritası (Product Roadmap Backlog)",
        "| Gereksinim ID | Açıklama | Hedef Faz | Hedef Sürüm | PRD / Kaynak Ref | Durum |",
        "|---|---|---|---|---|---|",
    ] + rows_to_add

    anchor_idx = None
    for idx, ln in enumerate(lines):
        if re.match(r"^(?:###\s+Sağlık\s+durumu|##\s+4\.)", ln.strip(), re.IGNORECASE):
            anchor_idx = idx
            break

    if anchor_idx is not None:
        for offset, block_ln in enumerate(section_block + [""]):
            lines.insert(anchor_idx + offset, block_ln)
        handoff_p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        handoff_p.write_text(handoff_text.rstrip() + "\n" + "\n".join(section_block) + "\n", encoding="utf-8")
    return handoff_p


UI_TARGET_RE = re.compile(
    r"(?:src/(?:pages|components|views|screens|layouts|app|ui)/[^\s`'\"]+|\.(?:tsx|jsx|vue|svelte|astro|css|scss)\b)",
    re.IGNORECASE,
)
UI_EXPLICIT_BYPASS_RE = re.compile(
    r"(?:Salt\s+Backend|UI\s+Kapsam\s+Dışı|UI\s+Etkisi\s*:\s*Yok|Tier\s+0\s*[:\-—]\s*Bypass)",
    re.IGNORECASE,
)
UI_WIREFRAME_PRESENT_RE = re.compile(
    r"(?:\[\s*BEFORE\b.*?\[\s*AFTER\b|Before\s*->\s*After|Tel\s*Kafes|UI-PREVIEW-LOCK|ui_preview_|<div|\+---+|┌───)",
    re.IGNORECASE | re.DOTALL,
)
UI_PREVIEW_LOCK_RE = re.compile(r"\bUI-PREVIEW-LOCK\b", re.IGNORECASE)
UI_PREVIEW_FLAG_RE = re.compile(r"(?:--ui-preview\b|--ui-ux\b|--UI&UX\b)", re.IGNORECASE)


def check_ui_predesign_plan(plan_text: str) -> dict:
    """Planın UI etkileyip etkilemediğini ve Before->After Wireframe / UI-PREVIEW-LOCK durumunu denetler."""
    text = plan_text or ""
    explicit_bypass = bool(UI_EXPLICIT_BYPASS_RE.search(text))
    ui_targets = UI_TARGET_RE.findall(text)
    ui_flag = bool(UI_PREVIEW_FLAG_RE.search(text))
    ui_detected = (bool(ui_targets) or ui_flag) and not explicit_bypass

    has_preview_lock = bool(UI_PREVIEW_LOCK_RE.search(text))
    has_wireframe = bool(UI_WIREFRAME_PRESENT_RE.search(text))

    warnings: List[dict] = []
    if ui_detected and not has_wireframe:
        warnings.append(
            {
                "code": "UI-WIREFRAME-MISSING",
                "message": (
                    "Plan UI dosyası etkiliyor ancak §7.1 Before -> After Wireframe (veya --ui-preview "
                    "UI-PREVIEW-LOCK) bölümü bulunamadı. Uyarıyı susturmak için --allow-no-wireframe kullanın."
                ),
            }
        )
    elif ui_detected and ui_flag and has_preview_lock:
        # Kilit bloğunda doldurulmamış <doldur placeholder kontrolü
        lock_pos = text.upper().find("UI-PREVIEW-LOCK")
        lock_snippet = text[lock_pos : lock_pos + 600]
        if "<doldur" in lock_snippet:
            warnings.append(
                {
                    "code": "UI-PREVIEW-LOCK-INCOMPLETE",
                    "message": "--ui-preview kilidi açık ancak UI-PREVIEW-LOCK alanlarında '<doldur' yer tutucusu kaldı.",
                }
            )

    return {
        "ui_detected": ui_detected,
        "has_wireframe": has_wireframe,
        "has_preview_lock": has_preview_lock,
        "warnings": warnings,
    }


def derive_verification_contract(plan_text: str) -> dict:
    """Plandaki Proposed Changes yollarından katman bazlı Ön-Uçuş Kapanış Sözleşmesi türetir."""
    touched_layers: List[str] = []
    required_syncs: List[str] = []

    raw_paths: List[str] = []
    for _action, path_str in plan_conflict_guard.FILE_ACTION_HEADING_RE.findall(plan_text):
        cleaned = path_str.strip().strip("`")
        if cleaned and not any(ph in cleaned for ph in plan_conflict_guard.TEMPLATE_PLACEHOLDERS):
            raw_paths.append(cleaned.replace("\\", "/"))

    has_db = False
    has_api = False
    has_ui = False
    has_ts = False
    has_java = False
    has_app_code = False

    for p in raw_paths:
        low = p.lower()
        if low.startswith(".agent/") or low.startswith("docs/") or low.endswith(".md"):
            continue
        has_app_code = True
        if low.endswith((".sql", ".prisma")) or "migration" in low or low.endswith("entity.java"):
            has_db = True
        if any(
            tok in low for tok in ("/api/", "pages/api/", "supabase/functions/", "controller", ".controller.", "router", "routes", "endpoint", "handler", "service")
        ):
            has_api = True
        if low.endswith((".tsx", ".jsx", ".vue", ".svelte", ".css", ".scss")) or "components/" in low or "pages/" in low:
            has_ui = True
        if low.endswith((".ts", ".tsx", ".mts", ".cts")):
            has_ts = True
        if low.endswith((".java", ".kt")):
            has_java = True

    if has_db:
        touched_layers.append("DB")
        for s in ("DB_MIGRATIONS.md", "PROJECT_BRIEF.md"):
            if s not in required_syncs:
                required_syncs.append(s)
    if has_api:
        touched_layers.append("API")
        for s in ("docs/APIs/", "PROJECT_BRIEF.md"):
            if s not in required_syncs:
                required_syncs.append(s)
    if has_ui:
        touched_layers.append("UI")
        for s in ("DESIGN.md", "docs/kullanici-rehberi.html"):
            if s not in required_syncs:
                required_syncs.append(s)
    if has_app_code:
        for s in ("HANDOFF.md", "PRODUCT.md (veya docs/*-prd.md)", "docs/KULLANICI_TEST_REHBERI.md"):
            if s not in required_syncs:
                required_syncs.append(s)
    else:
        touched_layers.append("DOCS_RULES")
        for s in ("HANDOFF.md", "rules_gates.py --strict"):
            if s not in required_syncs:
                required_syncs.append(s)

    extra_checks: List[str] = ["diff_triage"]
    if has_ts:
        extra_checks.append("npx tsc --noEmit")
    if has_java:
        extra_checks.append("mvn -B clean test-compile")
    if has_api or has_ui:
        extra_checks.append("smoke_runner --scope last")

    return {
        "touched_layers": touched_layers,
        "required_syncs": required_syncs,
        "extra_checks": extra_checks,
        "closing_command": "python .agent/skills/musgoku/scripts/run_all_gates.py --self-check",
        "max_internal_repair_rounds": 2,
        "doubt_isolation_threshold": 8,
    }


def format_verification_contract_markdown(contract: dict) -> str:
    layers = ", ".join(contract.get("touched_layers") or ["DOCS_RULES"])
    syncs = ", ".join(f"`{s}`" for s in (contract.get("required_syncs") or ["HANDOFF.md"]))
    checks = ", ".join(f"`{c}`" for c in (contract.get("extra_checks") or []))
    cmd = contract.get("closing_command", "python .agent/skills/musgoku/scripts/run_all_gates.py --self-check")
    return (
        "<!-- PRE-FLIGHT-CONTRACT:BEGIN -->\n"
        "### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract — Otomatik Türetildi)\n"
        f"- **Dokunulan Katmanlar:** `{layers}`\n"
        f"- **Zorunlu Senkron Hedefleri:** {syncs}\n"
        f"- **Kapsam İçi Otomatik Kontroller:** {checks}\n"
        f"- **Kapanış Öz-Doğrulama Komutu:** `{cmd}` *(Bitti demeden önce sessiz koş; bulgu varsa içeride maks 2 tur onar)*\n"
        "<!-- PRE-FLIGHT-CONTRACT:END -->"
    )


def _inject_verification_contract(content: str, contract: dict) -> str:
    """Ön-Uçuş Kapanış Sözleşmesini arşivlenen plana idempotent enjekte eder."""
    section = format_verification_contract_markdown(contract)
    cleaned = re.sub(
        r"<!--\s*PRE-FLIGHT-CONTRACT:BEGIN\s*-->.*?<!--\s*PRE-FLIGHT-CONTRACT:END\s*-->\s*",
        "",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )
    anchor = re.search(r"^##\s+11\.\s+🚨", cleaned, re.MULTILINE)
    if anchor:
        idx = anchor.start()
        return cleaned[:idx].rstrip() + "\n\n" + section + "\n\n" + cleaned[idx:]
    return cleaned.rstrip() + "\n\n---\n\n" + section + "\n"


def _inject_conflict_audit(content: str, report: dict) -> str:
    """Çakışma/tekrar/sıralama bulguları varsa arşivlenen plan içine audit bloğunu gömer."""
    if not report.get("findings"):
        return content
    section = plan_conflict_guard.format_markdown_audit_section(report)
    cleaned = re.sub(
        r"<!--\s*PRE-SEAL-CONFLICT-AUDIT:BEGIN\s*-->.*?<!--\s*PRE-SEAL-CONFLICT-AUDIT:END\s*-->\s*",
        "",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )
    anchor = re.search(r"^##\s+11\.\s+🚨", cleaned, re.MULTILINE)
    if anchor:
        idx = anchor.start()
        return cleaned[:idx].rstrip() + "\n\n" + section + "\n\n" + cleaned[idx:]
    return cleaned.rstrip() + "\n\n---\n\n" + section + "\n"


def archive_plan(
    plan_path: Path | str,
    project_root: Path | str,
    slug: Optional[str] = None,
    prefix: str = "plan",
    move: bool = False,
    seal_handoff: bool = False,
    sprint_label: str = "Planlı Backlog",
    allow_conflicts: bool = False,
    skip_conflict_check: bool = False,
    allow_no_wireframe: bool = False,
    sb_consult_plan: Optional[Path | str] = None,
    allow_sb_plan_warnings: bool = False,
    allow_no_e2e_strategy: bool = False,
    strict_e2e: bool = False,
    allow_no_gherkin: bool = False,
    strict_gherkin: bool = False,
) -> Path:
    """Onaylanan plan dosyasını <project_root>/docs/plans/<prefix>_<slug>_<YYYYMMDD_HHMMSS>.md olarak arşivler.

    Varsayılan olarak (move=False) kaynak dosyayı korur; böylece Antigravity IDE/CLI
    `<artifact-dir>` içindeki artifact bağlantısı bozulmaz.
    seal_handoff=True verildiğinde görevleri HANDOFF.md Gelecek Fazlar panosuna ⬜ Bekliyor olarak mühürler.
    Mühürleme öncesi plan_conflict_guard ile canlı kod ve bekleyen plan çakışmaları denetlenir;
    CRITICAL ezme varsa allow_conflicts=True verilmedikçe PlanConflictError fırlatılır.
    UI etkileyen planlarda Before->After Wireframe yoksa uyarı basar (allow_no_wireframe=True ile susturulur).
    """
    src_p = Path(plan_path).resolve()
    if not src_p.is_file():
        raise FileNotFoundError(f"Plan dosyası bulunamadı: {src_p}")

    raw_content = src_p.read_text(encoding="utf-8", errors="replace")
    if not allow_no_wireframe:
        ui_check = check_ui_predesign_plan(raw_content)
        for warn in ui_check["warnings"]:
            print(f"[WARN] [{warn['code']}] {warn['message']}", file=sys.stderr)

    root_p = Path(project_root).resolve()
    sb_gate = check_sb_consult_plan_gate(
        raw_content,
        root_p,
        sb_consult_plan=sb_consult_plan,
        allow_warnings=allow_sb_plan_warnings,
    )
    for warn in sb_gate["warnings"]:
        print(f"[WARN] [{warn['code']}] {warn['message']}", file=sys.stderr)
    if sb_gate["errors"]:
        raise PlanSecondBrainGateError(
            f"Second Brain plan bütünlük kapısı (P-SB) {len(sb_gate['errors'])} kritik bulgu tespit etti. "
            "Kasıtlı istisna için --allow-sb-plan-warnings kullanın.",
            sb_gate,
        )

    e2e_gate = check_e2e_strategic_plan_gate(
        raw_content,
        strict=strict_e2e,
        allow_warnings=allow_no_e2e_strategy,
    )
    for warn in e2e_gate["warnings"]:
        print(f"[WARN] [{warn['code']}] {warn['message']}", file=sys.stderr)
    if e2e_gate["errors"]:
        raise PlanE2EStrategyGateError(
            "E2E Stratejik Planlama kapısı (§1.4) strict modda eksik/taslak stratejik değerlendirme tespit etti.",
            e2e_gate,
        )

    gherkin_gate = check_gherkin_plan_gate(
        raw_content,
        strict=strict_gherkin,
        allow_warnings=allow_no_gherkin,
    )
    for warn in gherkin_gate["warnings"]:
        print(f"[WARN] [{warn['code']}] {warn['message']}", file=sys.stderr)
    if gherkin_gate["errors"]:
        raise PlanGherkinGateError(
            "Gherkin kabul kriteri kapısı strict modda eksik/taslak senaryo tespit etti.",
            gherkin_gate,
        )

    conflict_report = None
    if not skip_conflict_check:
        conflict_report = plan_conflict_guard.analyze_plan_conflicts(root_p, src_p)
        if conflict_report["critical_count"] > 0 and not allow_conflicts:
            raise PlanConflictError(
                f"Ön-mühürleme sırasında {conflict_report['critical_count']} CRITICAL çakışma/ezme "
                f"tespit edildi ({conflict_report['overall_classification']}). "
                f"Bilinçli olarak devam etmek için --allow-conflicts kullanın.",
                conflict_report,
            )

    plans_dir = root_p / "docs" / "plans"
    plans_dir.mkdir(parents=True, exist_ok=True)

    clean_prefix = _sanitize_token(prefix) or "plan"
    clean_slug = _sanitize_token(slug) if slug else ""
    slug_part = f"_{clean_slug}" if clean_slug else ""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    dest_p = plans_dir / f"{clean_prefix}{slug_part}_{timestamp}.md"
    content = raw_content
    contract = derive_verification_contract(content)
    content = _inject_verification_contract(content, contract)
    if conflict_report is not None:
        content = _inject_conflict_audit(content, conflict_report)
    content = sanitize_local_paths(content)
    dest_p.write_text(content, encoding="utf-8")

    # T139: /plan -> Testunex makine kabul sözleşmesi (.agent/plans/acceptance-contract.json)
    emit_acceptance_contract(content, root_p, slug=clean_slug or dest_p.stem, archived_plan_path=dest_p)

    src_norm = str(src_p).replace("\\", "/").lower()
    if move and src_p != dest_p and "docs/plans/" not in src_norm:
        try:
            src_p.unlink()
        except OSError:
            pass

    if seal_handoff:
        seal_plan_to_handoff(dest_p, root_p, sprint_label=sprint_label)

    return dest_p


def emit_acceptance_contract(
    plan_content: str,
    project_root: Path,
    slug: str,
    archived_plan_path: Optional[Path] = None,
) -> Path:
    """T139: Onaylanan plandan Testunex için makinece okunabilir `.agent/plans/acceptance-contract.json` üretir."""
    title_m = re.search(r"^#\s+(.+)$", plan_content, re.MULTILINE)
    feature = title_m.group(1).strip() if title_m else slug

    must_behaviors: List[str] = []
    negative_cases: List[str] = []
    ui_states: List[str] = []
    forbidden_patterns: List[str] = []

    for line in plan_content.splitlines():
        s = line.strip()
        if not s:
            continue
        scen_m = re.match(r"^(?:Scenario(?:\s+Outline)?|Then|And)\s*:?\s*(.+)$", s, re.IGNORECASE)
        if scen_m:
            val = scen_m.group(1).strip()
            if len(val) >= 8:
                if re.search(r"(?:400|401|403|404|429|hata|error|redded|yasak|bos|empty|invalid|negatif|brute|fail)", val, re.IGNORECASE):
                    if val not in negative_cases and len(negative_cases) < 20:
                        negative_cases.append(val)
                else:
                    if val not in must_behaviors and len(must_behaviors) < 25:
                        must_behaviors.append(val)
        if re.search(r"\b(?:loading|skeleton|empty\s+state|error\s+state|retry|success|4\s+ux\s+durum)\b", s, re.IGNORECASE):
            for st in ("loading", "empty", "error", "success"):
                if re.search(rf"\b{st}\b", s, re.IGNORECASE) and st not in ui_states:
                    ui_states.append(st)
        if re.search(r"(?:window\.confirm|hard[\s-]?delete|localStorage|expectVisible.*body)", s, re.IGNORECASE):
            for pat in ("window.confirm", "hard-delete", "localStorage", 'expectVisible: "body"'):
                if pat.lower() in s.lower() and pat not in forbidden_patterns:
                    forbidden_patterns.append(pat)

    if not ui_states:
        ui_states = ["loading", "empty", "error", "success"]

    contract_data = {
        "schema": "sb-acceptance-contract@1",
        "project": project_root.name,
        "feature": feature,
        "slug": slug,
        "plan_path": str(archived_plan_path.relative_to(project_root)).replace("\\", "/") if archived_plan_path else "",
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "must_behaviors": must_behaviors,
        "ui_states": ui_states,
        "negative_cases": negative_cases,
        "forbidden_patterns": forbidden_patterns,
    }
    out_path = project_root / ".agent" / "plans" / "acceptance-contract.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(contract_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return out_path


def archive_walkthrough(
    walkthrough_path: Path | str,
    project_root: Path | str,
    for_plan: Optional[Path | str] = None,
    slug: Optional[str] = None,
    subdir: bool = False,
    move: bool = False,
) -> Path:
    """Uygulanan plan, sprint veya geliştirme için walkthrough.md çıktısını repo içine arşivler.

    - `for_plan` verilirse: `<plan_stem>_walkthrough.md` (varsayılan `docs/plans/`, `subdir=True` ise `docs/plans/walkthrough/`).
    - `for_plan` yoksa (bağımsız sprint / geliştirme): `docs/plans/walkthrough/<slug>_<YYYYMMDD_HHMMSS>_walkthrough.md`.
    - Varsayılan `move=False` ile kaynak `<artifact-dir>/walkthrough.md` dosyası korunur.
    """
    src_p = Path(walkthrough_path).resolve()
    if not src_p.is_file():
        raise FileNotFoundError(f"Walkthrough dosyası bulunamadı: {src_p}")

    root_p = Path(project_root).resolve()
    plans_dir = root_p / "docs" / "plans"
    target_dir = (plans_dir / "walkthrough") if (subdir or not for_plan) else plans_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    if for_plan:
        plan_stem = Path(for_plan).stem
        if plan_stem.endswith("_walkthrough"):
            plan_stem = plan_stem[: -len("_walkthrough")]
        filename = f"{plan_stem}_walkthrough.md"
    else:
        clean_slug = _sanitize_token(slug) if slug else "walkthrough"
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{clean_slug}_{timestamp}_walkthrough.md"

    dest_p = target_dir / filename
    dest_p.write_text(sanitize_local_paths(src_p.read_text(encoding="utf-8", errors="replace")), encoding="utf-8")

    src_norm = str(src_p).replace("\\", "/").lower()
    if move and src_p != dest_p and "docs/plans/" not in src_norm:
        try:
            src_p.unlink()
        except OSError:
            pass

    return dest_p


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Onaylı plan dosyasını docs/plans/ altına tarih-saat damgasıyla arşivler."
    )
    parser.add_argument("--plan", required=True, help="Kaynak plan markdown dosyasının yolu")
    parser.add_argument("--slug", default=None, help="Dosya adına eklenecek kısa proje/özellik slug'ı")
    parser.add_argument("--prefix", default="plan", help="Dosya adı ön eki (varsayılan: plan)")
    parser.add_argument("--root", default=".", help="Hedef proje kök dizini (varsayılan: .)")
    parser.add_argument(
        "--move",
        action="store_true",
        help="Kopyalamadan sonra kaynak dosyayı sil (artifact-dir için önerilmez)",
    )
    parser.add_argument(
        "--seal-handoff",
        action="store_true",
        help="Planı arşivledikten sonra HANDOFF.md Gelecek Fazlar panosuna ⬜ Bekliyor olarak mühürle",
    )
    parser.add_argument(
        "--sprint-label",
        default="Planlı Backlog",
        help="--seal-handoff ile yazılacak hedef faz/sprint etiketi (örn. 'Sprint 21')",
    )
    parser.add_argument(
        "--allow-conflicts",
        action="store_true",
        help="CRITICAL çakışma/ezme bulgularına rağmen mühürlemeye izin ver ve raporu plana işle",
    )
    parser.add_argument(
        "--skip-conflict-check",
        action="store_true",
        help="Ön-mühürleme çakışma ve sıralı plan ezme taramasını atla",
    )
    parser.add_argument(
        "--allow-no-wireframe",
        action="store_true",
        help="UI etkileyen planda Before->After Wireframe yoksa çıkarılan [WARN] uyarısını sustur",
    )
    parser.add_argument(
        "--sb-consult-plan",
        default=None,
        help="İsteğe bağlı consult_plan JSON dosyası (varsayılan: .agent/plans/sb-consult-plan.json)",
    )
    parser.add_argument(
        "--allow-sb-plan-warnings",
        action="store_true",
        help="Second Brain P-SB kapısı (MISSING_EXPLICIT_APPROVAL_BLOCK / DEFERRED_PHASE_BREACH) uyarılarını/bloklarını sustur",
    )
    parser.add_argument(
        "--allow-no-e2e-strategy",
        action="store_true",
        help="Tier 1+ planda §1.4 E2E Stratejik Değerlendirme eksikse çıkarılan [WARN] uyarısını sustur",
    )
    parser.add_argument(
        "--strict-e2e",
        action="store_true",
        help="§1.4 E2E Stratejik Değerlendirme eksikliğini WARN yerine CRITICAL (exit 1) olarak blokla",
    )
    parser.add_argument(
        "--allow-no-gherkin",
        action="store_true",
        help="Planda Gherkin kabul kriteri eksikse çıkarılan [WARN] uyarısını sustur",
    )
    parser.add_argument(
        "--strict-gherkin",
        action="store_true",
        help="Gherkin kabul kriteri eksikliğini WARN yerine CRITICAL (exit 1) olarak blokla",
    )
    parser.add_argument(
        "--walkthrough",
        action="store_true",
        help="Plan yerine tamamlanan işin walkthrough.md özetini docs/plans/ veya docs/plans/walkthrough/ altına arşivle",
    )
    parser.add_argument(
        "--for-plan",
        default=None,
        help="--walkthrough modunda eşleşecek arşivli plan dosyası (<plan_stem>_walkthrough.md üretir)",
    )
    parser.add_argument(
        "--walkthrough-subdir",
        action="store_true",
        help="--walkthrough çıktısını docs/plans/walkthrough/ alt klasörüne yaz",
    )
    args = parser.parse_args()

    root_p = Path(args.root).resolve()
    if args.walkthrough:
        try:
            dest_p = archive_walkthrough(
                walkthrough_path=args.plan,
                project_root=root_p,
                for_plan=args.for_plan,
                slug=args.slug,
                subdir=args.walkthrough_subdir,
                move=args.move,
            )
        except FileNotFoundError as exc:
            print(f"[ERR] {exc}", file=sys.stderr)
            return 1
        try:
            rel = dest_p.relative_to(root_p)
        except ValueError:
            rel = dest_p
        print(f"[WALKTHROUGH-ARCHIVED] {str(rel).replace(chr(92), '/')}")
        return 0

    try:
        dest_p = archive_plan(
            plan_path=args.plan,
            project_root=root_p,
            slug=args.slug,
            prefix=args.prefix,
            move=args.move,
            seal_handoff=args.seal_handoff,
            sprint_label=args.sprint_label,
            allow_conflicts=args.allow_conflicts,
            skip_conflict_check=args.skip_conflict_check,
            allow_no_wireframe=args.allow_no_wireframe,
            sb_consult_plan=args.sb_consult_plan,
            allow_sb_plan_warnings=args.allow_sb_plan_warnings,
            allow_no_e2e_strategy=args.allow_no_e2e_strategy,
            strict_e2e=args.strict_e2e,
            allow_no_gherkin=args.allow_no_gherkin,
            strict_gherkin=args.strict_gherkin,
        )
    except (PlanConflictError, PlanSecondBrainGateError, PlanE2EStrategyGateError, PlanGherkinGateError) as exc:
        print(f"[BLOCKED] {exc}", file=sys.stderr)
        findings = exc.report.get("findings") or exc.report.get("errors") or []
        for f in findings:
            target = f.get("target", "PLAN")
            ftype = f.get("type") or f.get("code", "P-SB")
            print(f"  [{f['severity']}] [{ftype}] {target} -> {f['message']}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"[ERR] {exc}", file=sys.stderr)
        return 1

    try:
        rel = dest_p.relative_to(root_p)
    except ValueError:
        rel = dest_p
    print(f"[ARCHIVED] {str(rel).replace(chr(92), '/')}")
    if args.seal_handoff:
        print(f"[SEALED] HANDOFF.md -> '{args.sprint_label}' (⬜ Bekliyor)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
