# Walkthrough — KalanSüre PRD v3.0 & Doğrulama Sistemi Kök Neden Sertleştirmesi

> **Plan Referansı:** `docs/plans/plan_verification-hardening-kalansure_20261204_123737.md`  
> **Görevler:** `GSW-ARCH-007`, `GSW-GATE-003..006` · **Tarih:** `2026-12-04`

## 1. Uygulanan Değişiklikler

1. **Supabase / SQL-as-Backend & İstemci Parite Analizörü (`fa_engine`):**
   - [supabase_baas.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/feature-architect/scripts/fa_engine/analyzers/supabase_baas.py): `STALE_VIEW_REFERENCE`, `VIEW_COLUMN_MISMATCH`, `RPC_AUTH_OWNERSHIP_GAP`, `RPC_FLAG_GUARD_MISSING`, `TRIGGER_REGRESSION_RISK`, `ORPHAN_EVENT_PRODUCER`, `ROLE_MAPPER_DRIFT`, `RLS_SUPERUSER_TEST_ILLUSION` ve Supabase Edge Function endpoint düğümleri.
   - [discovery.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/feature-architect/scripts/fa_engine/discovery.py): `supabase/functions/*/index.*` otomatik keşfi.
   - [frontend.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/feature-architect/scripts/fa_engine/analyzers/frontend.py): `UNMOUNTED_COMPONENT` (aktif sayfa/rotaya bağlı olmayan yetim bileşen tespiti).
   - [fa_scan.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/feature-architect/scripts/fa_scan.py): `SupabaseBaasAnalyzer` varsayılan boru hattına bağlandı.

2. **Deterministik `/verify-prd` & Derin `/verify-sprint`:**
   - [verify_prd_auditor.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/verify-prd/scripts/verify_prd_auditor.py) & [verify-prd/SKILL.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/verify-prd/SKILL.md): Tüm PRD kaynakları (`PRODUCT.md`, `docs/**/*prd*.md`, `docs/plans/user-added/**/*.md`) + `fa_scan` kritik bulguları + `UNCOVERED_PRD_REQUIREMENT` kapısı.
   - [sprint_auditor.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/verify-sprint/scripts/sprint_auditor.py) & [verify-sprint/SKILL.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/verify-sprint/SKILL.md): `KANBAN.md` metadata denetimine ek olarak `fa_scan` 5-katman ve canlı kopukluk bloklayıcısı.
   - [run_all_gates.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/run_all_gates.py): `verify_prd_auditor.py` kapsam-duyarlı kapı entegrasyonu.

3. **`test-spec-generator`, TestSprite MCP Sınırı & `smoke_runner.py`:**
   - [test_spec_scanner.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/test-spec-generator/scripts/test_spec_scanner.py): `docs/plans/user-added/**/*.md` ve `docs/**/*PRD*.md` keşfi.
   - [check_test_spec.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/test-spec-generator/scripts/check_test_spec.py): `E11_UNCOVERED_REQUIREMENT` (PRD'deki her `FR-*`/`AC-*`/`US-*` kapsaması zorunlu).
   - [testsprite_bridge.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/test-spec-generator/scripts/testsprite_bridge.py), [test-spec-generator/SKILL.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/test-spec-generator/SKILL.md), [test-spec-run/SKILL.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/test-spec-run/SKILL.md): `non_ui_verification_gate` ve TestSprite kapsam sınırı (`verify_prd_auditor.py` zorunluluğu).
   - [smoke_runner.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/smoke-test/scripts/smoke_runner.py): Loopback (`127.0.0.1` / `localhost`) problarında sistem proxy bypass onarımı.

4. **Faz / Kapı Kilidi & Özellik Bayrağı Sözleşmesi (`/review-prd`, `/6hat`, `/council`, `/plan`):**
   - [prd_review_helper.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/review-prd/scripts/prd_review_helper.py): `phased_rollout_constraints` (`G0..G4`, `"şema geniş, inşa dar"`, `feature flag`).
   - [review-prd/SKILL.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/review-prd/SKILL.md), [council/SKILL.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/council/SKILL.md), [PLAN.template.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/templates/PLAN.template.md) (§5.3), [cognitive-counsel-framework.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/rules/cognitive-counsel-framework.md).

## 2. Doğrulama Sonuçları

| Test / Kapı | Sonuç |
|---|---|
| `python tests/test_supabase_baas_analyzer.py` | ✅ `2/2 OK` (KalanSüre 9 kopukluk yakalandı, temiz repo 0 false-positive) |
| `python tests/test_verify_prd_auditor.py` | ✅ `2/2 OK` |
| `python .agent/skills/verify-sprint/scripts/tests/test_sprint_auditor.py` | ✅ `6/6 OK` |
| `python tests/test_test_spec_generator.py` | ✅ `12/12 OK` (`E11_UNCOVERED_REQUIREMENT` dahil) |
| `python tests/test_review_prd.py` | ✅ `5/5 OK` (`phased_rollout_constraints` dahil) |
| `python tests/test_skills_catalog.py` | ✅ `8/8 PASS` |
| `python tests/test_project_brief.py` | ✅ `PASS` |
| `python tests/test_check_handoff.py` | ✅ `PASS` |
| `python tests/test_smoke_runner.py` | ✅ `7/7 OK` |
| `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` | ✅ `11 PASS · 10 SKIP · 0 FAIL` |
| `python tests/test_agy_global_plugin.py` | ✅ `4/4 OK` |
