#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Birleşik Kapsam-Duyarlı Doğrulama Kapısı Orkestratörü (Unified Gate Runner).

AGENTS.md §3.1 ve §3.3 (Kapsam-Duyarlı Doğrulama İlkesi) uyarınca projedeki
ilgili tüm ölçülebilir doğrulama kapılarını tek komutla koşturur ve özetler.

Kullanım:
  python .agent/skills/musgoku/scripts/run_all_gates.py
  python .agent/skills/musgoku/scripts/run_all_gates.py --include-slow
  python .agent/skills/musgoku/scripts/run_all_gates.py --json
"""
import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

DOC_OR_AGENT_PREFIXES = (".agent/", "docs/")
DOC_ROOT_NAMES = {
    ".gitignore", "HANDOFF.md", "KANBAN.md", "SPRINT_PLAN.md", "RELEASE_PLAN.md",
    "PROJECT_BRIEF.md", "README.md", "knowledge-base.md", "DESIGN.md",
    "PRODUCT.md", "GLOSSARY.md", "DB_MIGRATIONS.md", "DEV_BRIEF.md",
}
TS_EXTENSIONS = (".ts", ".tsx", ".mts", ".cts")
JAVA_EXTENSIONS = (".java", ".kt")
UI_EXTENSIONS = (".tsx", ".jsx", ".vue", ".svelte", ".css", ".scss")
APP_CODE_EXTENSIONS = (
    ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs",
    ".java", ".kt", ".py", ".sql", ".prisma", ".vue", ".svelte",
    ".go", ".rs", ".css", ".scss", ".html",
)
APP_MANIFEST_NAMES = {"package.json", "pom.xml", "build.gradle", "build.gradle.kts", "pyproject.toml", "tsconfig.json"}

REMEDIATION_HINTS: Dict[str, Dict[str, str]] = {
    "Kural Seti & Tablo Senkronu": {
        "root_cause_category": "PROCESS_CONTRACT",
        "target_skill": "musgoku",
        "remediation_hint": "Kural front-matter veya AGENTS/development-workflow kapı tablosunu `rules_gates.py --strict` çıktısına göre hizala.",
    },
    "Oturum Devri (HANDOFF.md)": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "auto-heal",
        "remediation_hint": "HANDOFF.md §1/§2/§3 panosunu ve varsa docs/KULLANICI_TEST_REHBERI.md dosyasını mevcut değişiklikle senkronize et.",
    },
    "Bilgi Tabanı (knowledge-base.md)": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "auto-heal",
        "remediation_hint": "Kalıcı hata, karar, override veya bulgu onarımını `knowledge-base.md` dosyasına `Meta:` ve `Kaynak:` satırlarıyla append et (minor rötüş için `[KB-NO-CHANGE: gerekçe]`).",
    },
    "Lokal Path & Kişisel MCP Sızıntı Kalkanı": {
        "root_cause_category": "SECURITY_PRIVACY",
        "target_skill": "musgoku",
        "remediation_hint": ".mcp.json ve DEV_BRIEF.md dosyalarını .gitignore'a al (git rm --cached), mutlak kullanıcı/vault yollarını <ARTIFACT_DIR> / <VAULT_ROOT> placeholder'ı ile temizle.",
    },
    "Canlı Proje Mimarisi (PROJECT_BRIEF.md)": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "auto-heal",
        "remediation_hint": "Değişen paket, veritabanı veya env anahtarları için PROJECT_BRIEF.md dosyasını güncelle.",
    },
    "Veritabanı Migration (DB_MIGRATIONS.md)": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "db-migration-enforcement",
        "remediation_hint": "DB_MIGRATIONS.md ve PROJECT_BRIEF.md ikili eşlemesini (Dual Mapping) yeni migration/entity ile güncelle.",
    },
    "API Dokümantasyonu": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "auto-heal",
        "remediation_hint": "Yeni veya değişen endpoint'i `docs/APIs/` altına ekle ve POST-Only mutasyon kuralını doğrula.",
    },
    "PRD Senkronizasyonu (PRODUCT.md / PRD)": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "auto-heal",
        "remediation_hint": "Yeni/güncellenen özellik veya tamamlanan sprint/plan durumunu `PRODUCT.md` (veya `docs/*-prd.md`) dosyasına işle (otomatik senkron: `summarize_project.py --sync-prd`, bilinçli muafiyet: `[PRD-NO-CHANGE: gerekçe]`).",
    },
    "Canlı Yetenek Haritası (CAPABILITY_MAP.md)": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "test-spec-generator",
        "remediation_hint": "Kod değiştiğinde `python .agent/skills/test-spec-generator/scripts/check_capability_map.py --sync` ile `CAPABILITY_MAP.md`, `app-map.graph.json` ve `docs/diagrams/*.mmd` dosyalarını eşitle.",
    },
    "Artefakt Manifesti (artifact-manifest@1)": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "feature-architect",
        "remediation_hint": "`fa_scan.py --root . --out-dir docs/architecture` veya `check_capability_map.py --sync` ile `docs/architecture/artifact-manifest.json` kaydını yenile.",
    },
    "Tasarım Sözleşmesi (DESIGN.md)": {
        "root_cause_category": "UI_CRAFT",
        "target_skill": "ui-polish",
        "remediation_hint": "DESIGN.md token sözleşmesini ve Reddedilen Varsayılanlar kuralını kontrol et.",
    },
    "Tasarım Skill Sahipliği": {
        "root_cause_category": "PROCESS_CONTRACT",
        "target_skill": "musgoku",
        "remediation_hint": "design-skills-enforcement.md §3 sahiplik tablosunu güncelle.",
    },
    "Tasarım Anti-Slop": {
        "root_cause_category": "UI_CRAFT",
        "target_skill": "ui-polish",
        "remediation_hint": "Inline renk/px, emoji veya eksik Zero-CLS Skeleton bileşenlerini token/SVG/skeleton ile değiştir.",
    },
    "Tema Kontrastı & WCAG": {
        "root_cause_category": "UI_CRAFT",
        "target_skill": "ui-polish",
        "remediation_hint": "Düşük kontrastlı CSS token çiftini WCAG AA (>=4.5:1) seviyesine çıkar.",
    },
    "Frontend i18n": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "i18n-localization",
        "remediation_hint": "Hardcoded metinleri veya eksik tr/en sözlük anahtarlarını tamamla.",
    },
    "Sprint & Kanban Panosu": {
        "root_cause_category": "PROCESS_CONTRACT",
        "target_skill": "sprint-delivery-workflow",
        "remediation_hint": "KANBAN.md, SPRINT_PLAN.md ve docs/specs/*.feature alanlarını eşitle.",
    },
    "Sprint Kabul & 5 Katman (sprint_auditor)": {
        "root_cause_category": "PROCESS_CONTRACT",
        "target_skill": "verify-sprint",
        "remediation_hint": "Eksik katman, feature dosyası, Supabase view/RPC/outbox/role kopukluğu veya kullanıcı test rehberi bulgusunu tamamla.",
    },
    "PRD & 5 Katman Bütünlüğü (verify_prd_auditor)": {
        "root_cause_category": "PROCESS_CONTRACT",
        "target_skill": "verify-prd",
        "remediation_hint": "Kapsanmamış PRD gereksinimlerini (AC/FR) ve fa_scan kritik canlı kopukluklarını (View/RPC/Outbox/Role/Unmounted) çöz.",
    },
    "Dokümantasyon & Yanıt Standardı (FAA AC 121-24C)": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "auto-heal",
        "remediation_hint": "Kılavuz/plan sonuna Acil Durum Tablosu ve Eylem -> Beklenen Çıktı sözdizimi ekle.",
    },
    "İnteraktif Özellik HTML Rehberi": {
        "root_cause_category": "DOC_SYNC",
        "target_skill": "auto-heal",
        "remediation_hint": "docs/kullanici-rehberi.html şablon kalıntılarını temizle ve 3 sekmeli yapıyı tamamla.",
    },
    "Vite SPA İzolasyonu": {
        "root_cause_category": "BUILD_TYPE",
        "target_skill": "fix-bug",
        "remediation_hint": "Vite SPA ortam sızıntısını (process.env vb.) import.meta.env ile düzelt.",
    },
    "Skill Sözleşmesi & Tetikleyici Sözlüğü": {
        "root_cause_category": "PROCESS_CONTRACT",
        "target_skill": "musgoku",
        "remediation_hint": "SKILL.md description ve skill-trigger-routing.md tablosunu senkronize et.",
    },
    "Diff Zemin Koruması (diff_triage)": {
        "root_cause_category": "FLOOR_VIOLATION",
        "target_skill": "fix-bug",
        "remediation_hint": "Diff içindeki @ts-ignore, eslint-disable, # noqa, skip veya Not implemented stub'ını kök nedeninden temizle.",
    },
    "TypeScript Tip Kontrolü (tsc)": {
        "root_cause_category": "BUILD_TYPE",
        "target_skill": "fix-bug",
        "remediation_hint": "npx tsc --noEmit tip/import hatalarını (ve TS6133 unused sembolleri) düzelt.",
    },
    "Java / Spring Test-Compile": {
        "root_cause_category": "BUILD_TYPE",
        "target_skill": "fix-bug",
        "remediation_hint": "mvn -B test-compile derleme ve test imza hatalarını düzelt.",
    },
    "Java / Kullanılmayan Kod & Autowired": {
        "root_cause_category": "BUILD_TYPE",
        "target_skill": "fix-bug",
        "remediation_hint": "Kullanılmayan import, field @Autowired veya ölü sınıf bulgusunu temizle.",
    },
    "Frontend Bundle Bütçesi": {
        "root_cause_category": "BUILD_TYPE",
        "target_skill": "codebase-design",
        "remediation_hint": "500 kB chunk / 200 kB entry gzip bütçesini aşan modülleri React.lazy/code-splitting ile böl.",
    },
    "Etki-Odaklı Smoke Testi": {
        "root_cause_category": "RUNTIME_SMOKE",
        "target_skill": "fix-bug",
        "remediation_hint": "Kırık API/UI kontratını, 5xx hatasını veya console.error bulgusunu TDD ile düzelt.",
    },
}

DEFAULT_REMEDIATION = {
    "root_cause_category": "PROCESS_CONTRACT",
    "target_skill": "fix-bug",
    "remediation_hint": "Başarısız kapının stderr/stdout çıktısındaki ilk hatayı kök nedeninden düzelt.",
}


def _is_doc_or_agent_file(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    if norm.startswith("./"):
        norm = norm[2:]
    base = norm.rsplit("/", 1)[-1]
    if norm.startswith(DOC_OR_AGENT_PREFIXES) or norm.rstrip("/") == ".agent":
        return True
    if norm.lower().endswith(".md") or base in DOC_ROOT_NAMES:
        return True
    return False


def detect_changed_scope(root: Path) -> Dict[str, Any]:
    """Git çalışma ağacındaki değişiklikleri katman ve kapsam bayraklarına ayırır."""
    root = Path(root).resolve()
    empty_scope: Dict[str, Any] = {
        "git_available": False,
        "changed_files": [],
        "doc_only": False,
        "ts_changed": False,
        "java_changed": False,
        "ui_changed": False,
        "db_changed": False,
        "api_changed": False,
        "app_code_changed": False,
        "code_file_count": 0,
    }
    git_exe = shutil.which("git")
    if not git_exe or not (root / ".git").exists():
        return empty_scope

    res = subprocess.run(
        [git_exe, "status", "--porcelain", "-uall"],
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0:
        return empty_scope

    changed_files: List[str] = []
    for raw_line in res.stdout.splitlines():
        if len(raw_line) < 4:
            continue
        path_part = raw_line[3:].strip()
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1].strip()
        path_part = path_part.strip('"').replace("\\", "/")
        if path_part:
            changed_files.append(path_part)

    if not changed_files:
        return {**empty_scope, "git_available": True}

    doc_only = all(_is_doc_or_agent_file(f) for f in changed_files)
    ts_changed = False
    java_changed = False
    ui_changed = False
    db_changed = False
    api_changed = False
    app_code_changed = False
    code_file_count = 0

    for f in changed_files:
        if _is_doc_or_agent_file(f):
            continue
        low = f.lower()
        base = low.rsplit("/", 1)[-1]
        is_test = bool(re.search(r"(?:^|/)(?:tests?|__tests__|spec)/|\.(?:test|spec)\.", low))
        if low.endswith(TS_EXTENSIONS) or base in {"tsconfig.json", "package.json"}:
            ts_changed = True
        if low.endswith(JAVA_EXTENSIONS) or base in {"pom.xml", "build.gradle", "build.gradle.kts"}:
            java_changed = True
        if low.endswith(UI_EXTENSIONS) or (low.endswith(".html") and not is_test):
            ui_changed = True
        if low.endswith((".sql", ".prisma")) or "migration" in low or low.endswith("entity.java"):
            db_changed = True
        if not is_test and any(
            tok in low for tok in ("/api/", "pages/api/", "supabase/functions/", "controller", "router", "routes", "endpoint", "handler")
        ):
            api_changed = True
        if low.endswith(APP_CODE_EXTENSIONS) or base in APP_MANIFEST_NAMES:
            app_code_changed = True
            code_file_count += 1

    return {
        "git_available": True,
        "changed_files": changed_files,
        "doc_only": doc_only,
        "ts_changed": ts_changed,
        "java_changed": java_changed,
        "ui_changed": ui_changed,
        "db_changed": db_changed,
        "api_changed": api_changed,
        "app_code_changed": app_code_changed,
        "code_file_count": code_file_count,
    }


def _enrich_gate_result(entry: Dict[str, Any]) -> Dict[str, Any]:
    if entry.get("status") != "FAIL":
        return entry
    meta = REMEDIATION_HINTS.get(entry.get("name", ""), DEFAULT_REMEDIATION)
    return {**entry, **meta}


def _filter_code_diff(diff_text: str) -> str:
    """Test fixture dosyalarını ve kural/skill referanslarını zemin taramasından ayıklar."""
    kept_blocks: List[str] = []
    current_lines: List[str] = []
    keep_current = False
    skip_prefixes = (".agent/", "docs/", "tests/", "test/", "scout/")

    for line in diff_text.splitlines(keepends=True):
        if line.startswith("diff --git "):
            if keep_current and current_lines:
                kept_blocks.append("".join(current_lines))
            current_lines = [line]
            m = re.search(r" b/(.+)$", line.strip())
            rel = m.group(1).replace("\\", "/") if m else ""
            low = rel.lower()
            is_test_file = bool(re.search(r"\.(?:test|spec)\.|^test_[^/]+\.py$|/test_[^/]+\.py$", low))
            keep_current = bool(rel) and not low.startswith(skip_prefixes) and not low.endswith(".md") and not is_test_file
        elif keep_current:
            current_lines.append(line)

    if keep_current and current_lines:
        kept_blocks.append("".join(current_lines))
    return "".join(kept_blocks)


def _run_diff_triage_gate(root: Path, scope: Dict[str, Any]) -> Dict[str, Any]:
    name = "Diff Zemin Koruması (diff_triage)"
    cmd_str = "git diff HEAD | python .agent/skills/code-review/scripts/diff_triage.py --json"
    if not scope.get("git_available") or not scope.get("app_code_changed"):
        return {
            "name": name,
            "command": cmd_str,
            "status": "SKIPPED",
            "reason": "uygulama kodu diff'i yok (kapsam dışı)",
            "exit_code": 0,
        }

    triage_script = root / ".agent" / "skills" / "code-review" / "scripts" / "diff_triage.py"
    if not triage_script.is_file():
        return {
            "name": name,
            "command": cmd_str,
            "status": "SKIPPED",
            "reason": "diff_triage.py kurulu değil",
            "exit_code": 0,
        }

    git_exe = shutil.which("git")
    diff_res = subprocess.run(
        [git_exe, "diff", "HEAD"],
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    filtered_diff = _filter_code_diff(diff_res.stdout)
    if not filtered_diff.strip():
        return {
            "name": name,
            "command": cmd_str,
            "status": "SKIPPED",
            "reason": "taranacak üretim kodu diff'i yok",
            "exit_code": 0,
        }

    triage_res = subprocess.run(
        [sys.executable, str(triage_script), "--json"],
        cwd=str(root),
        input=filtered_diff,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if triage_res.returncode != 0:
        return {
            "name": name,
            "command": cmd_str,
            "status": "FAIL",
            "exit_code": triage_res.returncode,
            "summary": triage_res.stderr.strip()[:160] or "diff_triage çalıştırılamadı",
            "output": triage_res.stderr.strip(),
        }

    try:
        payload = json.loads(triage_res.stdout)
    except json.JSONDecodeError:
        return {
            "name": name,
            "command": cmd_str,
            "status": "FAIL",
            "exit_code": 1,
            "summary": "diff_triage JSON ayrıştırılamadı",
            "output": triage_res.stdout[:500],
        }

    violations = payload.get("floor_violations") or []
    if violations:
        details = [f"{v.get('file')}:{v.get('line')} [{v.get('pattern')}] {v.get('snippet', '')}" for v in violations[:10]]
        return {
            "name": name,
            "command": cmd_str,
            "status": "FAIL",
            "exit_code": 1,
            "summary": f"{len(violations)} diff zemin ihlali ({violations[0].get('pattern')})",
            "output": "\n".join(details),
        }

    return {
        "name": name,
        "command": cmd_str,
        "status": "PASS",
        "exit_code": 0,
        "summary": f"{payload.get('total_files', 0)} dosya temiz (0 zemin ihlali)",
        "output": "",
    }


def _find_manifest_dir(root: Path, filenames: tuple[str, ...], subdirs: tuple[str, ...]) -> Path | None:
    """Kök veya monorepo alt dizinlerinde belirtilen manifest/config dosyasını arar."""
    for base in (root, *(root / s for s in subdirs)):
        if base.is_dir() and any((base / f).is_file() for f in filenames):
            return base
    return None


def _run_tsc_gate(root: Path, scope: Dict[str, Any]) -> Dict[str, Any]:
    name = "TypeScript Tip Kontrolü (tsc)"
    cmd_str = "npx tsc --noEmit"
    ts_dir = _find_manifest_dir(root, ("tsconfig.json",), ("frontend", "client", "web"))
    if ts_dir is None:
        return {"name": name, "command": cmd_str, "status": "SKIPPED", "reason": "tsconfig.json yok", "exit_code": 0}
    if not scope.get("ts_changed"):
        return {"name": name, "command": cmd_str, "status": "SKIPPED", "reason": "TS dosyası değişmedi (kapsam dışı)", "exit_code": 0}

    npx_exe = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx_exe:
        return {"name": name, "command": cmd_str, "status": "SKIPPED", "reason": "npx bulunamadı", "exit_code": 0}

    res = subprocess.run(
        [npx_exe, "tsc", "--noEmit"],
        cwd=str(ts_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (res.stdout + "\n" + res.stderr).strip()
    last_line = out.splitlines()[-1] if out.splitlines() else "0 tip hatası"
    return {
        "name": name,
        "command": cmd_str,
        "status": "PASS" if res.returncode == 0 else "FAIL",
        "exit_code": res.returncode,
        "summary": last_line[:160],
        "output": out if res.returncode != 0 else "",
    }

FAST_PYTHON_GATES = [
    ("Kural Seti & Tablo Senkronu", ".agent/skills/musgoku/scripts/rules_gates.py", ["--strict"]),
    ("Oturum Devri (HANDOFF.md)", ".agent/skills/musgoku/scripts/check_handoff.py", []),
    ("Bilgi Tabanı (knowledge-base.md)", ".agent/skills/musgoku/scripts/check_kb.py", []),
    ("Lokal Path & Kişisel MCP Sızıntı Kalkanı", ".agent/skills/musgoku/scripts/check_no_local_paths.py", []),
    ("Canlı Proje Mimarisi (PROJECT_BRIEF.md)", ".agent/skills/musgoku/scripts/check_project_brief.py", []),
    ("Veritabanı Migration (DB_MIGRATIONS.md)", ".agent/skills/musgoku/scripts/check_db_migrations.py", []),
    ("API Dokümantasyonu", ".agent/skills/musgoku/scripts/check_api_docs.py", []),
    ("PRD Senkronizasyonu (PRODUCT.md / PRD)", ".agent/skills/musgoku/scripts/check_prd_sync.py", ["--strict", "--auto-since"]),
    ("Bahane Yorumu & Susturma Kilidi", ".agent/skills/musgoku/scripts/check_excuse_comments.py", []),
    ("Yüzey Haritası (FEATURE_MAP.md)", ".agent/skills/musgoku/scripts/check_feature_map.py", []),
    ("Tasarım Sözleşmesi (DESIGN.md)", ".agent/skills/musgoku/scripts/check_design_contract.py", []),
    ("Tasarım Skill Sahipliği", ".agent/skills/musgoku/scripts/check_design_skills.py", []),
    ("Tasarım Anti-Slop", ".agent/skills/musgoku/scripts/check_design_slop.py", []),
    ("Tema Kontrastı & WCAG", ".agent/skills/musgoku/scripts/check_theme_contrast.py", []),
    ("Frontend i18n", ".agent/skills/i18n-localization/scripts/i18n_checker.py", []),
    ("Sprint & Kanban Panosu", ".agent/skills/musgoku/scripts/check_sprint_board.py", []),
    ("Sprint Kabul & 5 Katman (sprint_auditor)", ".agent/skills/verify-sprint/scripts/sprint_auditor.py", []),
    ("Dokümantasyon & Yanıt Standardı (FAA AC 121-24C)", ".agent/skills/musgoku/scripts/check_aviation_docs.py", []),
    ("İnteraktif Özellik HTML Rehberi", ".agent/skills/musgoku/scripts/check_user_guide.py", []),
    ("Vite SPA İzolasyonu", ".agent/skills/musgoku/scripts/check_vite_spa.py", []),
]


def _run_fast_python_gate(root: Path, gate_spec: tuple[str, str, List[str]]) -> Dict[str, Any]:
    label, rel_script, extra_args = gate_spec
    script_path = root / rel_script
    if not script_path.is_file():
        return {
            "name": label,
            "command": rel_script,
            "status": "SKIPPED",
            "reason": "script kurulu değil (profil kapsamı dışı)",
            "exit_code": 0,
        }

    cmd = [sys.executable, str(script_path)] + extra_args
    res = subprocess.run(
        cmd,
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (res.stdout + "\n" + res.stderr).strip()
    last_line = out.splitlines()[-1] if out.splitlines() else ""
    status = "PASS" if res.returncode == 0 else "FAIL"
    if res.returncode == 0 and (
        out.startswith("[SKIP]")
        or out.startswith("[Kapsam")
        or out.startswith("[KAPSAM_DISI]")
        or "[kapsam_disi]" in last_line.lower()
        or "kapsam dışı" in last_line.lower()
        or "kapsam disi" in last_line.lower()
        or "0 migration" in last_line.lower()
        or "0 endpoint" in last_line.lower()
    ):
        status = "SKIPPED"
    elif res.returncode == 2 and ("--locales ile belirt" in out or "sözlük klasörü bulunamadı" in out.lower()):
        status = "SKIPPED"
        last_line = "sözlük klasörü bulunamadı (i18n kapsam dışı)"
    return {
        "name": label,
        "command": f"python {rel_script}" + (" " + " ".join(extra_args) if extra_args else ""),
        "status": status,
        "exit_code": 0 if status == "SKIPPED" else res.returncode,
        "summary": last_line[:160],
        "output": out if status == "FAIL" else "",
    }


def run_gates(
    root: Path,
    include_slow: bool = False,
    include_smoke: bool = False,
    self_check: bool = False,
    serial: bool = False,
) -> Dict[str, Any]:
    root = root.resolve()
    scope = detect_changed_scope(root)
    if serial:
        results: List[Dict[str, Any]] = [_run_fast_python_gate(root, g) for g in FAST_PYTHON_GATES]
    else:
        max_workers = min(8, os.cpu_count() or 4)
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            results = list(pool.map(lambda g: _run_fast_python_gate(root, g), FAST_PYTHON_GATES))

    # Skill sözleşme testi
    contracts_dir = root / ".agent" / "skills" / "ui-ux-pro-max" / "scripts" / "tests"
    if (contracts_dir / "test_skill_contracts.py").is_file():
        res = subprocess.run(
            [sys.executable, "-m", "unittest", "test_skill_contracts"],
            cwd=str(contracts_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        out = (res.stdout + "\n" + res.stderr).strip()
        results.append({
            "name": "Skill Sözleşmesi & Tetikleyici Sözlüğü",
            "command": "python -m unittest test_skill_contracts",
            "status": "PASS" if res.returncode == 0 else "FAIL",
            "exit_code": res.returncode,
            "summary": "OK" if res.returncode == 0 else out.splitlines()[-1][:160],
            "output": out if res.returncode != 0 else "",
        })

    # Java / Spring Boot kullanilmayan kod & gereksiz @Autowired kapisi (pom.xml varsa)
    pom_dir = _find_manifest_dir(root, ("pom.xml",), ("backend", "server", "api"))
    has_pom = pom_dir is not None
    check_unused_ps1 = root / ".agent" / "skills" / "musgoku" / "scripts" / "check-unused.ps1"
    if not has_pom:
        results.append({
            "name": "Java / Kullanılmayan Kod & Autowired",
            "command": "pwsh -NoProfile -File .agent/skills/musgoku/scripts/check-unused.ps1",
            "status": "SKIPPED",
            "reason": "pom.xml yok (Java kapsam dışı)",
            "exit_code": 0,
        })
    elif not check_unused_ps1.is_file():
        results.append({
            "name": "Java / Kullanılmayan Kod & Autowired",
            "command": "pwsh -NoProfile -File .agent/skills/musgoku/scripts/check-unused.ps1",
            "status": "SKIPPED",
            "reason": "check-unused.ps1 kurulu değil",
            "exit_code": 0,
        })
    else:
        pwsh_exe = shutil.which("pwsh")
        if not pwsh_exe:
            results.append({
                "name": "Java / Kullanılmayan Kod & Autowired",
                "command": "pwsh -NoProfile -File .agent/skills/musgoku/scripts/check-unused.ps1",
                "status": "SKIPPED",
                "reason": "pwsh bulunamadı",
                "exit_code": 0,
            })
        else:
            res = subprocess.run(
                [pwsh_exe, "-NoProfile", "-File", str(check_unused_ps1)],
                cwd=str(pom_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            out = (res.stdout + "\n" + res.stderr).strip()
            last_line = out.splitlines()[-1] if out.splitlines() else ""
            results.append({
                "name": "Java / Kullanılmayan Kod & Autowired",
                "command": "pwsh -NoProfile -File .agent/skills/musgoku/scripts/check-unused.ps1",
                "status": "PASS" if res.returncode == 0 else "FAIL",
                "exit_code": res.returncode,
                "summary": last_line[:160],
                "output": out if res.returncode != 0 else "",
            })

    if self_check:
        results.append(_run_diff_triage_gate(root, scope))
        results.append(_run_tsc_gate(root, scope))

    # Canlı Yetenek Haritası & Graph IR Tazelik Kapısı (check_capability_map)
    cap_script = root / ".agent" / "skills" / "test-spec-generator" / "scripts" / "check_capability_map.py"
    if cap_script.is_file():
        cap_args = ["--check"] if (include_slow or scope.get("app_code_changed")) else ["--skip-code-scan"]
        res = subprocess.run(
            [sys.executable, str(cap_script)] + cap_args,
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        out = (res.stdout + "\n" + res.stderr).strip()
        last_line = out.splitlines()[-1] if out.splitlines() else ""
        status = "SKIPPED" if res.returncode == 0 and out.startswith("[SKIP]") else ("PASS" if res.returncode == 0 else "FAIL")
        results.append({
            "name": "Canlı Yetenek Haritası (CAPABILITY_MAP.md)",
            "command": "python .agent/skills/test-spec-generator/scripts/check_capability_map.py " + " ".join(cap_args),
            "status": status,
            "exit_code": 0 if status == "SKIPPED" else res.returncode,
            "summary": last_line[:160],
            "output": out if status == "FAIL" else "",
        })

    # Kanonik Proje Artefakt Manifesti Kapısı (check_artifact_manifest) — manifest varsa doğrular, yoksa SKIPPED
    am_script = root / ".agent" / "skills" / "musgoku" / "scripts" / "check_artifact_manifest.py"
    if am_script.is_file():
        res = subprocess.run(
            [sys.executable, str(am_script), "--root", str(root)],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        out = (res.stdout + "\n" + res.stderr).strip()
        last_line = out.splitlines()[-1] if out.splitlines() else ""
        status = "SKIPPED" if res.returncode == 0 and out.startswith("[SKIP]") else ("PASS" if res.returncode == 0 else "FAIL")
        results.append({
            "name": "Artefakt Manifesti (artifact-manifest@1)",
            "command": "python .agent/skills/musgoku/scripts/check_artifact_manifest.py --root .",
            "status": status,
            "exit_code": 0 if status == "SKIPPED" else res.returncode,
            "summary": last_line[:160],
            "output": out if status == "FAIL" else "",
        })

    # PRD & 5 Katman Bütünlüğü (verify_prd_auditor) — yalnız uygulama kodu değiştiğinde veya --include-slow ile
    verify_prd_script = root / ".agent" / "skills" / "verify-prd" / "scripts" / "verify_prd_auditor.py"
    is_meta_tooling_repo = (
        (root / ".agent" / "skills-catalog.html").is_file()
        and not (root / "src").is_dir()
        and not (root / "frontend" / "src").is_dir()
        and not (root / "backend" / "src").is_dir()
    )
    if (include_slow or self_check) and verify_prd_script.is_file():
        if is_meta_tooling_repo or (self_check and not scope.get("app_code_changed")):
            results.append({
                "name": "PRD & 5 Katman Bütünlüğü (verify_prd_auditor)",
                "command": "python .agent/skills/verify-prd/scripts/verify_prd_auditor.py --root .",
                "status": "SKIPPED",
                "reason": "meta-tooling repo / uygulama kodu değişmedi (kapsam dışı)",
                "exit_code": 0,
            })
        else:
            res = subprocess.run(
                [sys.executable, str(verify_prd_script), "--root", str(root)],
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            out = (res.stdout + "\n" + res.stderr).strip()
            last_line = out.splitlines()[-1] if out.splitlines() else ""
            status = "SKIPPED" if res.returncode == 0 and "[SKIPPED]" in out else ("PASS" if res.returncode == 0 else "FAIL")
            results.append({
                "name": "PRD & 5 Katman Bütünlüğü (verify_prd_auditor)",
                "command": "python .agent/skills/verify-prd/scripts/verify_prd_auditor.py --root .",
                "status": status,
                "exit_code": 0 if status == "SKIPPED" else res.returncode,
                "summary": last_line[:160],
                "output": out if status == "FAIL" else "",
            })

    if include_slow or self_check:
        # Java / Spring Boot test-compile (pom.xml varsa; self_check'te yalniz java_changed ise kosar)
        if has_pom:
            if self_check and not scope.get("java_changed"):
                results.append({
                    "name": "Java / Spring Test-Compile",
                    "command": "mvn clean test-compile",
                    "status": "SKIPPED",
                    "reason": "Java dosyası değişmedi (kapsam dışı)",
                    "exit_code": 0,
                })
            else:
                mvnw_cmd = pom_dir / ("mvnw.cmd" if sys.platform.startswith("win") else "mvnw")
                mvn_exe = str(mvnw_cmd) if mvnw_cmd.is_file() else (shutil.which("mvn") or "mvn")
                mvn_args = [mvn_exe, "-B", "clean", "test-compile"]
                res = subprocess.run(
                    mvn_args,
                    cwd=str(pom_dir),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                out = (res.stdout + "\n" + res.stderr).strip()
                results.append({
                    "name": "Java / Spring Test-Compile",
                    "command": "mvn clean test-compile",
                    "status": "PASS" if res.returncode == 0 else "FAIL",
                    "exit_code": res.returncode,
                    "summary": out.splitlines()[-1][:160] if out.splitlines() else "",
                    "output": out if res.returncode != 0 else "",
                })

        # Bundle limits (only if vite config exists; self_check'te yalniz ui_changed veya ts_changed ise kosar)
        vite_dir = _find_manifest_dir(root, ("vite.config.ts", "vite.config.js", "vite.config.mjs"), ("frontend", "client", "web"))
        has_vite = vite_dir is not None
        bundle_script = root / ".agent" / "skills" / "musgoku" / "scripts" / "check_bundle_limits.py"
        if has_vite and bundle_script.is_file():
            if self_check and not (scope.get("ui_changed") or scope.get("ts_changed")):
                results.append({
                    "name": "Frontend Bundle Bütçesi",
                    "command": "python .agent/skills/musgoku/scripts/check_bundle_limits.py",
                    "status": "SKIPPED",
                    "reason": "UI/TS dosyası değişmedi (kapsam dışı)",
                    "exit_code": 0,
                })
            else:
                res = subprocess.run(
                    [sys.executable, str(bundle_script)],
                    cwd=str(root),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                out = (res.stdout + "\n" + res.stderr).strip()
                results.append({
                    "name": "Frontend Bundle Bütçesi",
                    "command": "python .agent/skills/musgoku/scripts/check_bundle_limits.py",
                    "status": "PASS" if res.returncode == 0 else "FAIL",
                    "exit_code": res.returncode,
                    "summary": out.splitlines()[-1][:160] if out.splitlines() else "",
                    "output": out if res.returncode != 0 else "",
                })

    if include_smoke or self_check:
        smoke_script = root / ".agent" / "skills" / "smoke-test" / "scripts" / "smoke_runner.py"
        smoke_in_scope = include_smoke or (
            scope.get("app_code_changed")
            and (scope.get("api_changed") or scope.get("ui_changed") or scope.get("ts_changed") or scope.get("java_changed"))
        )
        if self_check and not smoke_in_scope:
            results.append({
                "name": "Etki-Odaklı Smoke Testi",
                "command": "python .agent/skills/smoke-test/scripts/smoke_runner.py --scope last --mode auto",
                "status": "SKIPPED",
                "reason": "uygulama/API/UI kodu değişmedi (kapsam dışı)",
                "exit_code": 0,
            })
        elif smoke_script.is_file():
            smoke_mode = "auto" if self_check else "hybrid"
            res = subprocess.run(
                [sys.executable, str(smoke_script), "--root", str(root), "--scope", "last", "--mode", smoke_mode],
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            out = (res.stdout + "\n" + res.stderr).strip()
            last_line = out.splitlines()[-1] if out.splitlines() else ""
            status = "SKIPPED" if res.returncode == 0 and "[SKIPPED]" in out else ("PASS" if res.returncode == 0 else "FAIL")
            results.append({
                "name": "Etki-Odaklı Smoke Testi",
                "command": f"python .agent/skills/smoke-test/scripts/smoke_runner.py --scope last --mode {smoke_mode}",
                "status": status,
                "exit_code": 0 if status == "SKIPPED" else res.returncode,
                "summary": last_line[:160],
                "output": out if status == "FAIL" else "",
            })

    enriched_results = [_enrich_gate_result(r) for r in results]
    failed = [r for r in enriched_results if r["status"] == "FAIL"]
    passed = [r for r in enriched_results if r["status"] == "PASS"]
    skipped = [r for r in enriched_results if r["status"] == "SKIPPED"]

    return {
        "root": str(root),
        "self_check": self_check,
        "scope": scope,
        "doubt_isolation_recommended": bool(scope.get("code_file_count", 0) >= 8),
        "total": len(enriched_results),
        "passed_count": len(passed),
        "skipped_count": len(skipped),
        "failed_count": len(failed),
        "failed_gates": [r["name"] for r in failed],
        "results": enriched_results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Birleşik Kapsam-Duyarlı Doğrulama Kapısı Orkestratörü")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Proje kök dizini")
    parser.add_argument("--include-slow", action="store_true", help="Ağır build/bundle kapılarını da dahil et")
    parser.add_argument("--include-smoke", action="store_true", help="Etki-odaklı smoke testini de dahil et")
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="Otonom öz-doğrulama modu: kapsam-duyarlı tsc, diff_triage, mvn, smoke ve kök neden onarım rehberi üretir",
    )
    parser.add_argument("--serial", action="store_true", help="Kapıları paralel yerine seri koştur")
    parser.add_argument("--json", action="store_true", help="JSON çıktı üret")
    args = parser.parse_args()

    summary = run_gates(
        args.root,
        include_slow=args.include_slow,
        include_smoke=args.include_smoke,
        self_check=args.self_check,
        serial=args.serial,
    )
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 1 if summary["failed_count"] > 0 else 0

    print("=" * 68)
    print("Birleşik Doğrulama Kapıları (run_all_gates.py" + (" --self-check" if args.self_check else "") + ")")
    print("=" * 68)
    for r in summary["results"]:
        badge = {"PASS": "[PASS]", "SKIPPED": "[SKIP]", "FAIL": "[FAIL]"}[r["status"]]
        detail = r.get("summary") or r.get("reason") or ""
        print(f"  {badge:6} {r['name']:40} {detail}")
        if r["status"] == "FAIL":
            if r.get("output"):
                for line in r["output"].splitlines()[:10]:
                    print(f"         | {line}")
            if r.get("remediation_hint"):
                print(
                    f"         -> KÖK NEDEN [{r.get('root_cause_category')}] ({r.get('target_skill')}): "
                    f"{r.get('remediation_hint')}"
                )

    print("-" * 68)
    if summary.get("doubt_isolation_recommended"):
        print(
            f"[INFO] Değişen kod dosyası sayısı ({summary['scope']['code_file_count']}) >= 8: "
            "Kapanış öncesi bağımsız iki eksenli /code-review (Standartlar + Şartname / Doubt Isolation) zorunlu olarak devreye alınır."
        )
    print(
        f"ÖZET: {summary['passed_count']} geçti · "
        f"{summary['skipped_count']} kapsam dışı/atlandı · "
        f"{summary['failed_count']} başarısız (Toplam {summary['total']} kapı)"
    )
    if summary["failed_count"] > 0:
        print(f"[FAIL] Başarısız kapılar: {', '.join(summary['failed_gates'])}")
        return 1
    print("[OK] Tüm kapsam içi doğrulama kapıları yeşil.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
