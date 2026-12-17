#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tek Dosya Acceptance Criteria & Gherkin Test Spesifikasyonu Doğrulama Kapısı (check_test_spec.py v2).

Üretilen `docs/testing/<SLUG>_ACCEPTANCE_TEST_SPEC.md` dosyasının yapısal bütünlüğünü,
Gherkin sözdizimini, placeholder temizliğini, RBAC güvenlik kapsamasını, envanterdeki
tüm aktif rota / API uç noktalarını kapsayıp kapsamadığını ve v2 state defteriyle
(`test-spec-state.json`) senkronunu deterministik olarak denetler.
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

REQUIRED_SECTION_PATTERNS = (
    ("Bölüm 0 (Test Ortamı & Auth)", re.compile(r"^##\s+0\b", re.MULTILINE)),
    ("Bölüm 1 (İzlenebilirlik Matrisi)", re.compile(r"^##\s+1\b", re.MULTILINE)),
    ("Bölüm 2 (Modül Bazlı AC & Gherkin)", re.compile(r"^##\s+2\b", re.MULTILINE)),
    ("Bölüm 3 (Çapraz Sistem / E2E)", re.compile(r"^##\s+3\b", re.MULTILINE)),
    ("Bölüm 4 (Kapsam Dışı & Çelişkiler)", re.compile(r"^##\s+4\b", re.MULTILINE)),
    ("Bölüm 5 (Otomasyon Çalıştırma)", re.compile(r"^##\s+5\b", re.MULTILINE)),
)

PLACEHOLDER_PATTERNS = (
    re.compile(r"<doldur[^>]*>", re.IGNORECASE),
    re.compile(r"\b(?:TODO|TBD|FIXME)\b"),
    re.compile(r"\((?:yazılacak|yazilacak)\)", re.IGNORECASE),
)

GHERKIN_FENCE_RE = re.compile(r"```gherkin\s*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)
FEATURE_RE = re.compile(r"^\s*Feature\s*:\s*\S", re.IGNORECASE | re.MULTILINE)
SCENARIO_SPLIT_RE = re.compile(r"(?=^\s*Scenario(?: Outline)?\s*:)", re.IGNORECASE | re.MULTILINE)
SCENARIO_ID_RE = re.compile(r"\b(SC-[A-Z0-9]+-\d+)\b")
GIVEN_RE = re.compile(r"^\s*Given\s+\S", re.IGNORECASE | re.MULTILINE)
WHEN_RE = re.compile(r"^\s*When\s+\S", re.IGNORECASE | re.MULTILINE)
THEN_RE = re.compile(r"^\s*Then\s+\S", re.IGNORECASE | re.MULTILINE)
AC_ID_RE = re.compile(r"\bAC-[A-Z0-9]+(?:-[A-Z0-9]+)*\b")
RBAC_MARKER_RE = re.compile(r"@(?:rbac|security|authz)\b|\b403\b", re.IGNORECASE)
NEGATIVE_MARKER_RE = re.compile(r"@(?:negative|validation|edge-case)\b|Scenario Outline:", re.IGNORECASE)
PERF_MARKER_RE = re.compile(r"@(?:perf|sla|pagination|idempotency|concurrency)\b", re.IGNORECASE)

DEFAULT_IGNORE_PREFIXES = (
    "/actuator",
    "/health",
    "/swagger",
    "/v3/api-docs",
    "/favicon",
)


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1", errors="replace")


def _is_ignored_surface(surface_path: str, extra_ignores: list[str] | None = None) -> bool:
    p = surface_path.strip()
    if not p or p == "*" or p == "/*":
        return True
    for pref in DEFAULT_IGNORE_PREFIXES:
        if p.startswith(pref):
            return True
    for ig in extra_ignores or []:
        if p == ig or p.startswith(ig):
            return True
    return False


def _add_issue(bucket: list[dict[str, str]], code: str, message: str) -> None:
    bucket.append({"code": code, "message": message})


def _fold_tr(s: str) -> str:
    return (
        s.lower()
        .replace("ı", "i")
        .replace("ğ", "g")
        .replace("ü", "u")
        .replace("ş", "s")
        .replace("ö", "o")
        .replace("ç", "c")
    )


def _has_second_brain_mcp(start_dir: Path) -> bool:
    """Proje kökünde veya üst dizinlerde `second-brain-vault` içeren `.mcp.json` arar."""
    cur = start_dir.resolve()
    for _ in range(4):
        mcp_file = cur / ".mcp.json"
        if mcp_file.is_file():
            if "second-brain-vault" in _read_text(mcp_file).lower():
                return True
        if cur.parent == cur:
            break
        cur = cur.parent
    return False


def _iter_sb_modules(sb_advisory: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(sb_advisory.get("modules"), list):
        return [m for m in sb_advisory["modules"] if isinstance(m, dict)]
    if isinstance(sb_advisory.get("expectations"), list):
        return [sb_advisory]
    return []


def _sb_expectation_covered(exp: dict[str, Any], text_fold: str) -> bool:
    exp_id = _fold_tr(str(exp.get("id", "")).strip())
    src_id = _fold_tr(str(exp.get("source_id", "")).strip())
    if exp_id and exp_id in text_fold:
        return True
    if src_id and src_id in text_fold:
        return True
    hints = [_fold_tr(str(h).strip()) for h in (exp.get("detect_hints") or []) if str(h).strip()]
    exact_short = 0
    for h in hints:
        if h in text_fold:
            if len(h) >= 5 or re.fullmatch(r"\d{3}", h) or " " in h:
                return True
            exact_short += 1
    return exact_short >= 2


def validate_test_spec(
    spec_path: Path | str,
    *,
    inventory: dict[str, Any] | None = None,
    state: dict[str, Any] | None = None,
    sb_advisory: dict[str, Any] | None = None,
    project_root: Path | str | None = None,
    ignore_routes: list[str] | None = None,
) -> dict[str, Any]:
    """Tek dosya test spesifikasyonunu yapı, Gherkin, kapsama ve state uyumu açısından doğrular."""
    spec_p = Path(spec_path).resolve()
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    if not spec_p.is_file():
        _add_issue(errors, "E1_MISSING_SPEC_FILE", f"Spesifikasyon dosyası bulunamadı: {spec_p}")
        return {"status": "FAIL", "errors": errors, "warnings": warnings, "metrics": {}}

    text = _read_text(spec_p)
    if not text.strip():
        _add_issue(errors, "E1_MISSING_SPEC_FILE", "Spesifikasyon dosyası boş.")
        return {"status": "FAIL", "errors": errors, "warnings": warnings, "metrics": {}}

    # E2: Zorunlu 6 bölüm
    missing_sections = [label for label, pat in REQUIRED_SECTION_PATTERNS if not pat.search(text)]
    if missing_sections:
        _add_issue(
            errors,
            "E2_MISSING_REQUIRED_SECTIONS",
            f"Eksik zorunlu bölümler: {', '.join(missing_sections)}",
        )

    # E3: Şablon / Placeholder sızıntısı
    leaks: list[str] = []
    for pat in PLACEHOLDER_PATTERNS:
        for m in pat.finditer(text):
            leaks.append(m.group(0))
    if leaks:
        _add_issue(
            errors,
            "E3_PLACEHOLDER_LEAK",
            f"Şablon yer tutucu / tamamlanmamış ifade bulundu: {', '.join(sorted(set(leaks))[:5])}",
        )

    # E4 & E10: Gherkin blokları, Given/When/Then geçerliliği ve mükerrer SC-ID kontrolü
    blocks = [m.group(1) for m in GHERKIN_FENCE_RE.finditer(text)]
    total_features = 0
    total_scenarios = 0
    broken_scenarios: list[str] = []
    seen_sc_ids: set[str] = set()
    dup_sc_ids: set[str] = set()

    for idx, blk in enumerate(blocks, start=1):
        if not FEATURE_RE.search(blk):
            broken_scenarios.append(f"Blok #{idx}: Feature: başlığı eksik")
            continue
        total_features += len(FEATURE_RE.findall(blk))
        parts = SCENARIO_SPLIT_RE.split(blk)
        has_background = bool(re.search(r"^\s*Background\s*:", blk, re.IGNORECASE | re.MULTILINE))
        blk_scenarios = [p for p in parts if re.match(r"^\s*Scenario(?: Outline)?\s*:", p, re.IGNORECASE)]
        if not blk_scenarios:
            broken_scenarios.append(f"Blok #{idx}: hiç Scenario tanımlı değil")
            continue
        for sc in blk_scenarios:
            total_scenarios += 1
            title = sc.splitlines()[0].strip()
            idm = SCENARIO_ID_RE.search(title)
            if idm:
                sid = idm.group(1)
                if sid in seen_sc_ids:
                    dup_sc_ids.add(sid)
                seen_sc_ids.add(sid)
            has_given = bool(GIVEN_RE.search(sc)) or has_background
            has_when = bool(WHEN_RE.search(sc))
            has_then = bool(THEN_RE.search(sc))
            if not (has_given and has_when and has_then):
                broken_scenarios.append(f"{title} (Given/When/Then eksik)")

    if not blocks or total_features == 0 or total_scenarios == 0 or broken_scenarios:
        detail = "; ".join(broken_scenarios[:5]) if broken_scenarios else "Hiç ```gherkin bloğu bulunamadı."
        _add_issue(errors, "E4_INVALID_GHERKIN", f"Geçersiz veya eksik Gherkin yapısı: {detail}")

    if dup_sc_ids:
        _add_issue(
            errors,
            "E10_DUPLICATE_SCENARIO_ID",
            f"Mükerrer senaryo kimlikleri tespit edildi: {', '.join(sorted(dup_sc_ids))}",
        )

    # E5: Acceptance Criteria ID varlığı
    ac_ids = sorted(set(AC_ID_RE.findall(text)))
    if not ac_ids:
        _add_issue(
            errors,
            "E5_MISSING_ACCEPTANCE_CRITERIA",
            "Ölçülebilir Kabul Kriteri kimliği (AC-MOD-01 vb.) bulunamadı.",
        )

    # E6, E7, W2: Envanter tabanlı kapsama, RBAC ve performans/idempotency doğrulaması
    uncovered_routes: list[str] = []
    uncovered_endpoints: list[str] = []
    blocks_text = "\n".join(blocks)
    if inventory is not None:
        for route in inventory.get("routes", []):
            r_str = str(route).strip()
            if _is_ignored_surface(r_str, ignore_routes):
                continue
            if r_str not in text:
                uncovered_routes.append(r_str)

        for ep in inventory.get("endpoints", []):
            method = str(ep.get("method", "GET")).upper()
            path = str(ep.get("path", "")).strip()
            if _is_ignored_surface(path, ignore_routes):
                continue
            sig = f"{method} {path}"
            ep_re = re.compile(rf"\b{re.escape(method)}\s+[^\s`\"']*{re.escape(path)}(?![A-Za-z0-9_/-])")
            if sig not in text and not ep_re.search(text):
                uncovered_endpoints.append(sig)

        if uncovered_routes or uncovered_endpoints:
            parts_msg: list[str] = []
            if uncovered_routes:
                parts_msg.append(f"Rotalar: {', '.join(uncovered_routes[:8])}")
            if uncovered_endpoints:
                parts_msg.append(f"Endpointler: {', '.join(uncovered_endpoints[:8])}")
            _add_issue(
                errors,
                "E6_UNCOVERED_SURFACE",
                "Envanterdeki aktif yüzeyler test spesifikasyonunda kapsanmamış -> " + " | ".join(parts_msg),
            )

        # E11: PRD Gereksinim (FR/AC/US) İzlenebilirlik Kapsaması
        uncovered_reqs: list[str] = []
        for req_id in inventory.get("requirements", []):
            rid = str(req_id).strip()
            if rid and rid not in text:
                uncovered_reqs.append(rid)
        if uncovered_reqs:
            _add_issue(
                errors,
                "E11_UNCOVERED_REQUIREMENT",
                f"PRD dokümanlarındaki {len(uncovered_reqs)} gereksinim test spesifikasyonunda (veya Bölüm 4 ertelenen faz listesinde) kapsanmamış -> {', '.join(uncovered_reqs[:10])}",
            )

        roles = [r for r in inventory.get("roles", []) if r]
        if roles and not RBAC_MARKER_RE.search(blocks_text):
            _add_issue(
                errors,
                "E7_MISSING_RBAC_SCENARIOS",
                f"Projede roller ({', '.join(roles)}) tespit edildi ancak Gherkin bloklarında @rbac/@security/403 senaryosu yok.",
            )

        has_mutations_or_lists = any(
            str(ep.get("method", "GET")).upper() in {"POST", "PUT", "PATCH", "GET"}
            for ep in inventory.get("endpoints", [])
        )
        if has_mutations_or_lists and not PERF_MARKER_RE.search(blocks_text):
            _add_issue(
                warnings,
                "W2_MISSING_PERF_OR_IDEMPOTENCY",
                "Endpoint envanterinde liste/mutasyon uçları var ancak @perf/@sla/@pagination/@idempotency/@concurrency senaryosu görülmedi.",
            )

    # E8 & E9: State defteri uyumu ve bayat PASS iddiası kontrolü
    if state is not None:
        state_scenarios = state.get("scenarios", {})
        active_state_ids = {
            sid for sid, sc in state_scenarios.items() if sc.get("status") != "DEPRECATED"
        }
        missing_in_spec = sorted(active_state_ids - seen_sc_ids)
        missing_in_state = sorted(seen_sc_ids - set(state_scenarios.keys()))
        if missing_in_spec or missing_in_state:
            _add_issue(
                errors,
                "E8_STATE_DRIFT",
                f"Spec ve test-spec-state.json uyuşmuyor (spec eksikleri: {missing_in_spec[:5]}, state eksikleri: {missing_in_state[:5]}).",
            )

        stale_pass_claims: list[str] = []
        for sid, sc in state_scenarios.items():
            if sc.get("status") == "PASS":
                pref = sc.get("pass_ref") or {}
                if pref.get("verified_contract_hash") != sc.get("contract_hash"):
                    stale_pass_claims.append(sid)
        if stale_pass_claims:
            _add_issue(
                errors,
                "E9_STALE_PASS_CLAIM",
                f"Kontratı değiştiği halde hâlâ PASS işaretli bayat senaryolar: {', '.join(sorted(stale_pass_claims))}",
            )

    if not NEGATIVE_MARKER_RE.search(text):
        _add_issue(
            warnings,
            "W1_MISSING_NEGATIVE_OR_EDGE",
            "Negatif/validasyon (@negative/@validation) veya Scenario Outline senaryosu görülmedi.",
        )

    # E12, W3, W4: Second Brain QA Danışmanı (sb-advisory.json) kapsama & zenginlik kapısı
    sb_must_total = 0
    sb_must_uncovered: list[str] = []
    sb_low_scores: list[str] = []

    if sb_advisory is not None:
        text_fold = _fold_tr(text)
        for mod_blk in _iter_sb_modules(sb_advisory):
            mod_name = str(mod_blk.get("module") or "general")
            for exp in mod_blk.get("expectations") or []:
                if not isinstance(exp, dict):
                    continue
                if str(exp.get("priority", "")).upper() != "MUST":
                    continue
                sb_must_total += 1
                if not _sb_expectation_covered(exp, text_fold):
                    label = f"{mod_name}:{exp.get('id', '?')}({exp.get('source_id', '')})"
                    sb_must_uncovered.append(label)

            rev = mod_blk.get("review")
            if isinstance(rev, dict) and isinstance(rev.get("richness_score"), (int, float)):
                if float(rev["richness_score"]) < 85:
                    sb_low_scores.append(f"{mod_name}={rev['richness_score']}")

        if sb_must_uncovered:
            _add_issue(
                errors,
                "E12_SB_MUST_UNCOVERED",
                f"Second Brain MUST QA beklentileri ({len(sb_must_uncovered)}/{sb_must_total}) senaryolarda veya Bölüm 4 gerekçelerinde kapsanmamış -> {', '.join(sb_must_uncovered[:10])}",
            )
        if sb_low_scores:
            _add_issue(
                warnings,
                "W4_SB_LOW_RICHNESS",
                f"Second Brain review_test_cases zenginlik skoru 85 altında kalan modüller -> {', '.join(sb_low_scores[:8])}",
            )
    else:
        probe_root = Path(project_root).resolve() if project_root else spec_p.parent
        if _has_second_brain_mcp(probe_root):
            _add_issue(
                warnings,
                "W3_SB_ADVISORY_MISSING",
                "Projede second-brain-vault MCP tanımlı ancak `sb-advisory.json` bulunamadı — Aşama 1.5/2.5 Second Brain danışması atlanmış olabilir.",
            )

    return {
        "status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "ac_count": len(ac_ids),
            "feature_count": total_features,
            "scenario_count": total_scenarios,
            "uncovered_routes": len(uncovered_routes),
            "uncovered_endpoints": len(uncovered_endpoints),
            "sb_must_total": sb_must_total,
            "sb_must_uncovered": len(sb_must_uncovered),
        },
    }


def validate_capability_coverage(
    graph_path: Path | str,
    *,
    specs_dir: Path | str | None = None,
    testunex_report_path: Path | str | None = None,
    threshold: float = 0.90,
) -> dict[str, Any]:
    """Completeness & Mathematical Edge Coverage Gate over `docs/app-map.graph.json`."""
    gp = Path(graph_path)
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    if not gp.is_file():
        _add_issue(errors, "E_MISSING_APP_MAP_GRAPH", f"Graph IR bulunamadı: {gp}")
        return {"status": "FAIL", "errors": errors, "warnings": warnings, "metrics": {}}

    graph = json.loads(_read_text(gp))
    edges = graph.get("edges", [])
    orphans = graph.get("orphans", [])

    # Collect feature text corpus from specs/capabilities/**/*.feature
    corpus = ""
    if specs_dir and Path(specs_dir).is_dir():
        for fp in sorted(Path(specs_dir).rglob("*.feature")):
            corpus += "\n" + _read_text(fp)

    # Check P0 flows for negative/edge scenarios (reject happy-path-only)
    happy_only_flows: list[str] = []
    if specs_dir and Path(specs_dir).is_dir():
        for fp in sorted(Path(specs_dir).rglob("*.feature")):
            txt = _read_text(fp)
            if "@p0" in txt.lower() and not any(
                tag in txt.lower() for tag in ("@edge-case", "@negative", "@security", "@validation", "401", "403", "422", "500")
            ):
                happy_only_flows.append(fp.name)

    uncovered_edges: list[str] = []
    total_branches = 0
    covered_branches = 0
    report_uncovered: set[str] = set()
    if testunex_report_path and Path(testunex_report_path).is_file():
        rep = json.loads(_read_text(Path(testunex_report_path)))
        for ue in rep.get("coverage_and_drift", {}).get("uncoveredEdges", []):
            if ue.get("edgeId"):
                report_uncovered.add(str(ue["edgeId"]))

    for e in edges:
        eid = str(e.get("id", ""))
        outcomes = e.get("outcomes") or [{}]
        total_branches += max(1, len(outcomes))
        ver = e.get("verificationStatus", "untested")
        api_info = e.get("api") or {}
        api_sig = f"{api_info.get('method', '')} {api_info.get('path', '')}".strip()
        covered_in_spec = bool(corpus and ((eid and eid in corpus) or (api_sig and api_sig in corpus)))
        if ver == "covered" or (ver == "untested" and covered_in_spec and eid not in report_uncovered):
            covered_branches += max(1, len(outcomes))
        else:
            uncovered_edges.append(eid)

    ratio = (covered_branches / total_branches) if total_branches else 1.0
    if orphans:
        _add_issue(errors, "E_UNTRACKED_SURFACE", f"{len(orphans)} yetim/kapsanmayan yüzey tespit edildi.")
    if happy_only_flows:
        _add_issue(errors, "E_HAPPY_PATH_ONLY", f"P0 akışlarda negatif/kenar senaryo eksik: {', '.join(happy_only_flows[:5])}")
    if ratio < threshold and total_branches > 0:
        _add_issue(
            errors,
            "E_EDGE_COVERAGE_BELOW_THRESHOLD",
            f"Graf kenar/dal kapsama oranı {ratio:.1%} < {threshold:.0%} ({len(uncovered_edges)} kapsanmayan kenar).",
        )

    return {
        "status": "FAIL" if errors else "PASS",
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "total_edges": len(edges),
            "total_branches": total_branches,
            "covered_branches": covered_branches,
            "edge_coverage_ratio": round(ratio, 4),
            "uncovered_edges": uncovered_edges[:20],
            "orphans_count": len(orphans),
            "happy_path_only_flows": happy_only_flows,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Tek dosya ACCEPTANCE_TEST_SPEC.md ve app-map.graph.json kapsama, Gherkin ve state kapısı."
    )
    parser.add_argument("--spec", default="", help="Doğrulanacak test spesifikasyonu (.md) yolu")
    parser.add_argument("--graph", default="", help="app-map.graph.json yolu (Edge Coverage Gate)")
    parser.add_argument("--capability-dir", default="specs/capabilities", help="Kanonik .feature klasörü")
    parser.add_argument("--testunex-report", default="", help="Opsiyonel testunex-report.json yolu")
    parser.add_argument("--threshold", type=float, default=0.90, help="Minimum kenar kapsama eşiği")
    parser.add_argument("--inventory", default="", help="test_spec_scanner.py tarafından üretilen JSON dosyası")
    parser.add_argument("--state", default="", help="test-spec-state.json defteri yolu")
    parser.add_argument("--sb-advisory", default="", help="Second Brain QA danışma özeti (docs/testing/sb-advisory.json) yolu")
    parser.add_argument("--no-sb-advisory", action="store_true", help="Otomatik sb-advisory.json keşfini devre dışı bırak")
    parser.add_argument("--root", default="", help="Envanter dosyası yoksa projeyi anında tara")
    parser.add_argument("--ignore-route", action="append", default=[], help="Hariç tutulacak rota/prefix")
    parser.add_argument("--json", action="store_true", help="JSON çıktısı ver")
    args = parser.parse_args(argv)

    if args.graph and not args.spec:
        gres = validate_capability_coverage(
            args.graph,
            specs_dir=args.capability_dir,
            testunex_report_path=args.testunex_report or None,
            threshold=args.threshold,
        )
        if args.json:
            print(json.dumps(gres, ensure_ascii=False, indent=2))
        else:
            print(f"[{gres['status']}] Edge Coverage: {gres['metrics'].get('edge_coverage_ratio', 0):.1%}")
            for e in gres["errors"]:
                print(f"  ERROR {e['code']}: {e['message']}")
        return 0 if gres["status"] == "PASS" else 1

    if not args.spec:
        print("[FAIL] --spec veya --graph parametresi gerekli.", file=sys.stderr)
        return 2

    inv: dict[str, Any] | None = None
    if args.inventory:
        inv_p = Path(args.inventory)
        if not inv_p.is_file():
            print(f"[FAIL] Envanter dosyası bulunamadı: {inv_p}", file=sys.stderr)
            return 2
        inv = json.loads(_read_text(inv_p))
    elif args.root:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import test_spec_scanner  # noqa: E402

        inv = test_spec_scanner.build_test_inventory(args.root)

    st: dict[str, Any] | None = None
    if args.state:
        st_p = Path(args.state)
        if not st_p.is_file():
            print(f"[FAIL] State dosyası bulunamadı: {st_p}", file=sys.stderr)
            return 2
        st = json.loads(_read_text(st_p))

    sb_adv: dict[str, Any] | None = None
    if args.sb_advisory:
        sb_p = Path(args.sb_advisory)
        if not sb_p.is_file():
            print(f"[FAIL] Second Brain advisory dosyası bulunamadı: {sb_p}", file=sys.stderr)
            return 2
        sb_adv = json.loads(_read_text(sb_p))
    elif not args.no_sb_advisory:
        auto_sb = Path(args.spec).resolve().parent / "sb-advisory.json"
        if auto_sb.is_file():
            sb_adv = json.loads(_read_text(auto_sb))

    res = validate_test_spec(
        args.spec,
        inventory=inv,
        state=st,
        sb_advisory=sb_adv,
        project_root=args.root or None,
        ignore_routes=args.ignore_route,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(
            f"[{res['status']}] AC: {res['metrics'].get('ac_count', 0)} · "
            f"Feature: {res['metrics'].get('feature_count', 0)} · "
            f"Scenario: {res['metrics'].get('scenario_count', 0)}"
        )
        for e in res["errors"]:
            print(f"  ERROR {e['code']}: {e['message']}")
        for w in res["warnings"]:
            print(f"  WARN  {w['code']}: {w['message']}")

    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
