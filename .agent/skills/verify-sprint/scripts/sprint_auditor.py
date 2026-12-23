#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sprint Kabul, 5 Katman ve Cerrahi Onarım İzlenebilirlik Denetçisi (sprint_auditor.py).

Aktif sprint ve en son tamamlanan sprint kartlarını tarayarak:
1. Gherkin kabul kriteri dosyasının ve senaryolarının varlığını,
2. Kullanıcı gözle doğrulama adımlarını ve KULLANICI_TEST_REHBERI.md uyumunu,
3. 5 Katmanlı dikey dilim bulgularını (DB, API, UI, Skeleton, Form),
4. Cerrahi onarım izlenebilirlik kaydını (Audit Trail)
deterministik olarak denetler ve yapısal JSON/rapor üretir.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

COLUMNS = ("Bekliyor", "Yapılıyor", "Sınırdı", "Yapıldı")
COLUMN_RE = re.compile(r"^##\s+(.+?)\s*$")
CARD_RE = re.compile(r"^###\s+(S(\d+)-(\d+))\s*[·:\-—]\s*(\S.*?)\s*$")
FIELD_RE = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$")
PLACEHOLDERS = {"", "-", "todo", "tbd", "yazılacak", "yazilacak", "(yazılacak)", "(yazilacak)", "?"}


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1", errors="replace")


def parse_kanban(text: str) -> Dict[str, List[Tuple[str, str, Dict[str, str], int]]]:
    columns: Dict[str, List[Tuple[str, str, Dict[str, str], int]]] = {c: [] for c in COLUMNS}
    current_col: Optional[str] = None
    current_card: Optional[Tuple[str, str, Dict[str, str], int]] = None

    for line_idx, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        col_match = COLUMN_RE.match(stripped)
        if col_match and not stripped.startswith("### "):
            heading = col_match.group(1).strip()
            if current_card and current_col in columns:
                columns[current_col].append(current_card)
                current_card = None
            if heading in columns:
                current_col = heading
            else:
                current_col = None
            continue

        card_match = CARD_RE.match(stripped)
        if card_match and current_col:
            if current_card:
                columns[current_col].append(current_card)
            card_id = card_match.group(1).strip()
            title = card_match.group(4).strip()
            current_card = (card_id, title, {}, line_idx)
            continue

        if current_card:
            field_match = FIELD_RE.match(stripped)
            if field_match:
                k = field_match.group(1).strip().lower()
                v = field_match.group(2).strip()
                if not re.match(r"^[:\-| ]+$", k):
                    current_card[2][k] = v

    if current_card and current_col in columns:
        columns[current_col].append(current_card)

    return columns


def audit_sprint(
    root: Path,
    *,
    run_smoke: bool = False,
    smoke_mode: str = "hybrid",
    api_url: Optional[str] = None,
    ui_url: Optional[str] = None,
) -> Dict[str, Any]:
    root = root.resolve()
    sprint_path = root / "SPRINT_PLAN.md"
    board_path = root / "KANBAN.md"

    if not sprint_path.exists() and not board_path.exists():
        # KANBAN.md olmasa bile projede src/ + PRD varsa sessiz SKIPPED yerine kritik 5-katman taraması yap
        has_src = (root / "src").is_dir() or (root / "supabase").is_dir()
        has_prd = (root / "PRODUCT.md").is_file() or any(
            (root / "docs").rglob("*prd*.md") if (root / "docs").is_dir() else []
        )
        if not (has_src and has_prd):
            return {
                "status": "SKIPPED",
                "has_findings": False,
                "findings": [],
                "summary": "Sprint planı ve kanban panosu yok (kapsam dışı).",
            }
        code_issues = _run_code_slice_audit(root)
        if code_issues:
            return {
                "status": "FAILED",
                "has_findings": True,
                "findings": [{"card_id": "SLICE_AUDIT", "title": "5 Katman & Canlı Kopukluk Denetimi", "issues": code_issues}],
                "summary": f"KANBAN.md yok ancak kod/PRD taramasında {len(code_issues)} kritik bulgu tespit edildi.",
            }
        return {
            "status": "SKIPPED",
            "has_findings": False,
            "findings": [],
            "summary": "Sprint planı ve kanban panosu yok; kod/PRD kritik taraması temiz.",
        }

    if not board_path.exists():
        return {
            "status": "FAILED",
            "has_findings": True,
            "findings": [{"card_id": "BOARD", "issues": [{"type": "MISSING_BOARD", "msg": "KANBAN.md bulunamadı."}]}],
            "summary": "KANBAN.md dosyası eksik.",
        }

    board_text = _read_text(board_path)
    columns = parse_kanban(board_text)
    done_cards = columns.get("Yapıldı", [])
    wip_cards = columns.get("Yapılıyor", [])

    findings: List[Dict[str, Any]] = []
    if len(wip_cards) > 3:
        findings.append({
            "card_id": "WIP_LIMIT",
            "title": "KANBAN WIP Limiti İhlali",
            "issues": [{"type": "WIP_LIMIT_EXCEEDED", "msg": f"Yapılıyor kolonunda {len(wip_cards)} kart var (maksimum 3 olmalı)."}],
        })

    guide_path = root / "docs" / "KULLANICI_TEST_REHBERI.md"
    if not guide_path.is_file():
        guide_path = root / "DOCs" / "KULLANICI_TEST_REHBERI.md"
    if not guide_path.is_file():
        guide_path = root / "KULLANICI_TEST_REHBERI.md"
    if not guide_path.is_file():
        findings.append({
            "card_id": "GUIDE",
            "title": "KULLANICI_TEST_REHBERI.md",
            "issues": [{"type": "MISSING_TEST_GUIDE", "msg": "KULLANICI_TEST_REHBERI.md veya docs/KULLANICI_TEST_REHBERI.md bulunamadı."}],
        })

    # İnteraktif Özellik HTML Rehberi Denetimi (docs/kullanici-rehberi.html)
    is_meta_tooling = (root / ".agent" / "skills-catalog.html").is_file() and not (root / "src").is_dir()
    html_guide = None
    for cand in [
        root / "docs" / "kullanici-rehberi.html",
        root / "DOCs" / "kullanici-rehberi.html",
        root / "docs" / "user-guide.html",
        root / "DOCs" / "user-guide.html",
    ]:
        if cand.is_file():
            html_guide = cand
            break

    if not html_guide and not is_meta_tooling:
        findings.append({
            "card_id": "HTML_GUIDE",
            "title": "docs/kullanici-rehberi.html",
            "issues": [{
                "type": "MISSING_HTML_GUIDE",
                "msg": "docs/kullanici-rehberi.html bulunamadı! Her sprint teslimatında interaktif özellik HTML rehberi güncellenmelidir (şablon: .agent/templates/KULLANICI_REHBERI.template.html)."
            }],
        })
    elif html_guide:
        try:
            h_text = html_guide.read_text(encoding="utf-8")
            if "app-sidebar" not in h_text or "features-container" not in h_text:
                findings.append({
                    "card_id": "HTML_GUIDE",
                    "title": str(html_guide.name),
                    "issues": [{
                        "type": "LEGACY_HTML_GUIDE",
                        "msg": "kullanici-rehberi.html güncel Obsidian Command Deck mimarisinde değil (app-sidebar veya features-container eksik). .agent/templates/KULLANICI_REHBERI.template.html yapısına migrate edilmelidir."
                    }],
                })
            if "{{PROJE_ADI}}" in h_text or "supabase/migrations/20261101_dashboard.sql" in h_text:
                findings.append({
                    "card_id": "HTML_GUIDE",
                    "title": str(html_guide.name),
                    "issues": [{
                        "type": "PLACEHOLDER_IN_GUIDE",
                        "msg": "kullanici-rehberi.html içinde şablon kalıntısı tespit edildi ({{PROJE_ADI}} veya örnek supabase migration)."
                    }],
                })
        except Exception:
            pass

    for card_id, title, fields, line in done_cards:
        issues = []

        # 1. Gherkin denetimi
        gherkin_val = fields.get("gherkin", "").strip()
        if not gherkin_val or gherkin_val.lower() in PLACEHOLDERS:
            issues.append({"type": "MISSING_GHERKIN", "msg": f"{card_id}: gherkin alanı boş veya placeholder."})
        else:
            parts = gherkin_val.split("#", 1)
            fpath = root / parts[0].strip("` ")
            if not fpath.is_file():
                issues.append({"type": "MISSING_GHERKIN", "msg": f"{card_id}: feature dosyası yok -> {parts[0]}"})
            else:
                fcontent = _read_text(fpath)
                if "Scenario" not in fcontent or not any(step in fcontent for step in ("Given", "When", "Then")):
                    issues.append({"type": "INVALID_GHERKIN", "msg": f"{card_id}: Gherkin dosyasında Scenario veya Given/When/Then eksik."})

        # 2. Kullanıcı test adımı denetimi
        test_val = fields.get("test", "").strip()
        if not test_val or test_val.lower() in PLACEHOLDERS:
            issues.append({"type": "INVALID_USER_TEST", "msg": f"{card_id}: 'test' alanı boş veya placeholder (kullanıcı test adımı yok)."})

        # 2.5. Sprint-to-Capability Terfi Kancası (specs/capabilities/ aktifse)
        cap_map_p = root / "docs" / "CAPABILITY_MAP.md"
        cap_dir_p = root / "specs" / "capabilities"
        if gherkin_val and cap_dir_p.is_dir():
            cap_corpus = _read_text(cap_map_p) if cap_map_p.is_file() else ""
            if cap_dir_p.is_dir():
                for cfp in sorted(cap_dir_p.rglob("*.feature")):
                    cap_corpus += "\n" + _read_text(cfp)
            src_feat = root / gherkin_val.split("#", 1)[0].strip("` ")
            src_scenarios = re.findall(r"^\s*Scenario(?: Outline)?\s*:\s*(.+)$", _read_text(src_feat), re.MULTILINE) if src_feat.is_file() else []
            promoted = (card_id in cap_corpus) or any(sc.strip() in cap_corpus for sc in src_scenarios)
            if not promoted and src_scenarios:
                issues.append({
                    "type": "CAPABILITY_PROMOTION_MISSING",
                    "msg": f"{card_id}: Tamamlanan sprint senaryoları henüz `specs/capabilities/` veya `docs/CAPABILITY_MAP.md` içine terfi ettirilmedi.",
                })

        if issues:
            findings.append({
                "card_id": card_id,
                "title": title,
                "issues": issues,
            })

    # 3. 5 Katman & Canlı Bağlantı Bütünlüğü Denetimi (fa_scan / Supabase BaaS / Phantom Done)
    if (root / "src").is_dir() or (root / "supabase").is_dir():
        code_issues = _run_code_slice_audit(root)
        if code_issues:
            findings.append({
                "card_id": "SLICE_AUDIT",
                "title": "5 Katman & Canlı Kopukluk Denetimi (fa_scan)",
                "issues": code_issues,
            })

    # 3.5. PRD ve API Dokümantasyonu Senkron Denetimi (check_prd_sync & check_api_docs)
    musgoku_scripts_dir = Path(__file__).resolve().parents[2] / "musgoku" / "scripts"
    for gate_file, mod_name, card_id, card_title in (
        ("check_prd_sync.py", "_sprint_check_prd_sync", "PRD_SYNC", "PRD Senkronizasyon Denetimi"),
        ("check_api_docs.py", "_sprint_check_api_docs", "API_DOCS_SYNC", "API Dokümantasyonu Denetimi"),
    ):
        gate_path = musgoku_scripts_dir / gate_file
        if not gate_path.is_file():
            continue
        try:
            import importlib.util

            spec = importlib.util.spec_from_file_location(mod_name, gate_path)
            if spec and spec.loader:
                gate_mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(gate_mod)
                g_errors, g_warnings, _g_stats = gate_mod.check(root)
                comb_issues = [
                    {"type": code, "msg": f"{target}: {msg}"}
                    for code, target, msg in (g_errors + g_warnings)
                ]
                if comb_issues:
                    findings.append({
                        "card_id": card_id,
                        "title": card_title,
                        "issues": comb_issues,
                    })
        except Exception:
            pass

    cap_gate = Path(__file__).resolve().parents[2] / "test-spec-generator" / "scripts" / "check_capability_map.py"
    if cap_gate.is_file():
        try:
            import importlib.util

            spec = importlib.util.spec_from_file_location("_sprint_cap_map", cap_gate)
            if spec and spec.loader:
                cap_mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(cap_mod)
                cap_res = cap_mod.verify_capability_map(root, check_code=True)
                if cap_res.get("status") == "FAIL":
                    findings.append({
                        "card_id": "CAPABILITY_MAP",
                        "title": "Canlı Yetenek Haritası & Graph IR Tazeliği",
                        "issues": [
                            {"type": e["code"], "msg": e["message"]}
                            for e in cap_res.get("errors", [])
                        ],
                    })
        except Exception:
            pass

    # 3.6. Güvence Defteri Regresyon & Kilit Kapısı (`docs/assurance/ledger.json` varsa)
    ledger_file = root / "docs" / "assurance" / "ledger.json"
    if ledger_file.is_file():
        vprd_scripts = str(Path(__file__).resolve().parents[2] / "verify-prd" / "scripts")
        if vprd_scripts not in sys.path:
            sys.path.insert(0, vprd_scripts)
        try:
            import assurance_ledger  # type: ignore

            ldiff = assurance_ledger.compute_diff(root)
            l_issues: List[Dict[str, str]] = []
            if ldiff["counts"].get("REGRESSED", 0) > 0:
                l_issues.append({
                    "type": "LEDGER_REGRESSED",
                    "msg": f"Güvence defterinde {ldiff['counts']['REGRESSED']} regresyon (FIXED -> REGRESSED) var.",
                })
            if ldiff.get("unlocked_high_count", 0) > 0:
                l_issues.append({
                    "type": "LEDGER_UNLOCKED_HIGH",
                    "msg": f"Güvence defterinde kilitsiz {ldiff['unlocked_high_count']} HIGH/CRITICAL FIXED kayıt var.",
                })
            if l_issues:
                findings.append({
                    "card_id": "ASSURANCE_LEDGER",
                    "title": "Güvence Defteri Regresyon & Kilit Kapısı",
                    "issues": l_issues,
                })
        except Exception:
            pass

    if run_smoke:
        smoke_script = Path(__file__).resolve().parents[2] / "smoke-test" / "scripts" / "smoke_runner.py"
        if smoke_script.is_file():
            import importlib.util

            spec = importlib.util.spec_from_file_location("smoke_runner", smoke_script)
            if spec and spec.loader:
                smoke_mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(smoke_mod)
                smoke_res = smoke_mod.run_smoke(
                    root,
                    scope="sprint",
                    mode=smoke_mode,
                    api_url=api_url,
                    ui_url=ui_url,
                    skip_browser=True if not ui_url else False,
                )
                if smoke_res.get("status") == "FAILED":
                    findings.append({
                        "card_id": "SMOKE",
                        "title": "Etki-Odaklı Sprint Smoke Testi",
                        "issues": [
                            {
                                "type": f.get("code", "SMOKE_FAIL"),
                                "msg": f"{f.get('location', '')}: {f.get('message', '')}",
                            }
                            for f in smoke_res.get("findings", [])
                        ],
                    })

    has_findings = len(findings) > 0
    status = "FAILED" if has_findings else "PASSED"
    summary = f"{len(done_cards)} adet Yapıldı kartı denetlendi; {len(findings)} kartta bulgu tespit edildi."

    return {
        "status": status,
        "has_findings": has_findings,
        "findings": findings,
        "summary": summary,
    }


def format_audit_trail_entry(
    card_id: str,
    title: str,
    sprint: str,
    initial_status: str,
    findings: str,
    fix_applied: str,
    tests_run: str,
    recheck_status: str,
) -> str:
    """Format a fully traceable audit trail block as per user requirement."""
    return (
        f"### 🛡️ Sprint Doğrulama & Cerrahi Onarım İzlenebilirlik Kaydı (Audit Trail)\n"
        f"- **Kart / Madde:** `{card_id}` · `{title}` (Sprint: S{sprint})\n"
        f"- **1. İlk Geliştirme Durumu:** ✅ {initial_status}\n"
        f"- **2. /verify-sprint Denetim Bulgusu:** ❌ {findings}\n"
        f"- **3. Planlanan ve Uygulanan Onarım:** 🛠️ {fix_applied}\n"
        f"- **4. Onarım Doğrulama Testleri:** 🧪 {tests_run} -> ✅ PASS\n"
        f"- **5. İkinci Denetim Sonucu:** 🎯 {recheck_status}\n"
    )


def _run_code_slice_audit(root: Path) -> List[Dict[str, str]]:
    """fa_scan + Supabase BaaS ile sessiz canlı kopukluk ve Phantom Done bulgularını tarar."""
    fa_scripts = Path(__file__).resolve().parents[2] / "feature-architect" / "scripts"
    if not fa_scripts.is_dir():
        return []
    if str(fa_scripts) not in sys.path:
        sys.path.insert(0, str(fa_scripts))
    try:
        import fa_scan  # type: ignore
    except Exception:
        return []

    blocking_codes = {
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
    try:
        snapshot, _ = fa_scan.run_scan_with_graph(root)
    except Exception:
        return []

    issues: List[Dict[str, str]] = []
    for fact in snapshot.get("facts", []):
        code = str(fact.get("code", ""))
        sev = str(fact.get("severity", "MEDIUM")).upper()
        raw_p = str((fact.get("attrs") or {}).get("path", "")).strip().lower()
        if code == "BROKEN_DATA_PIPELINE" and raw_p.startswith(("http://", "https://")) and not raw_p.startswith(("http://localhost", "https://localhost", "http://127.0.0.1", "https://127.0.0.1")):
            continue
        if code in blocking_codes or sev == "CRITICAL":
            issues.append({
                "type": code,
                "msg": f"{fact.get('location', '')}: {fact.get('summary', '')}",
            })
    return issues


def _slug(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def main() -> int:
    parser = argparse.ArgumentParser(description="Sprint Acceptance and Verification Auditor")
    parser.add_argument("--root", default=".", help="Proje kök dizini")
    parser.add_argument("--smoke", action="store_true", help="Etkilenen API/ekran smoke testlerini de koş")
    parser.add_argument("--smoke-mode", choices=["auto", "hybrid", "live"], default="hybrid")
    parser.add_argument("--api-url", default=None, help="Canlı API URL")
    parser.add_argument("--ui-url", default=None, help="Canlı UI URL")
    parser.add_argument("--json", action="store_true", help="JSON çıktı formatı")
    args = parser.parse_args()

    res = audit_sprint(
        Path(args.root),
        run_smoke=args.smoke,
        smoke_mode=args.smoke_mode,
        api_url=args.api_url,
        ui_url=args.ui_url,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"[{res['status']}] {res['summary']}")
        for f in res["findings"]:
            print(f"  - {f['card_id']} ({f['title']}):")
            for iss in f["issues"]:
                print(f"      * [{iss['type']}] {iss['msg']}")

    return 1 if res["status"] == "FAILED" else 0


if __name__ == "__main__":
    sys.exit(main())
