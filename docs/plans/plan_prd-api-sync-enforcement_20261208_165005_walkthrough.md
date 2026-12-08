# Walkthrough — PRD & API Dokümantasyonu Senkronizasyon Kapıları

> **Tarih:** `2026-12-08` · **Plan:** [plan_prd-api-sync-enforcement_20261208_165005.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/docs/plans/plan_prd-api-sync-enforcement_20261208_165005.md)

## Yapılan Değişiklikler

### 1. Yeni PRD Senkronizasyon Kapısı ([check_prd_sync.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/check_prd_sync.py))
- `PRODUCT.md`, `docs/**/*prd*.md` ve `docs/plans/user-added/**/*.md` dosyalarını keşfeder (`docs/plans/plan_*.md` arşiv planları yanlışlıkla PRD sayılmaz).
- **Kontroller:**
  - `E1`: Yeni üretim kodu dosyası (`A`/`??`), yeni plan/walkthrough arşivi veya `KANBAN.md` `Yapıldı` kart geçişi var ama PRD güncellenmediyse (ve `[PRD-NO-CHANGE: ...]` muafiyeti yoksa) `exit 1`.
  - `E2`: PRD içinde doldurulmamış şablon yer tutucusu (`[PROJE_ADI]`, `{{PROJE_ADI}}`, `<doldur`) varsa `exit 1`.
  - `W1`: Yeni dosya olmadan `>= 3` mevcut üretim kodu dosyası değiştiyse uyarı (`--strict` ile `exit 1`); 1-2 dosyalık küçük bugfix'lerde false-positive üretmez.
  - `W2`: Güncellenen PRD içinde tarih damgası (`YYYY-MM-DD`) yoksa uyarı.
- `--since <git-ref>` ile commit sonrası PRD sapmasını da yakalar; PRD bulunmayan projelerde `[SKIP]` (`exit 0`) döner.

### 2. Çoklu-Stack & `E3` Düzeltmeli API Kapısı ([check_api_docs.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/check_api_docs.py))
- **`E3` Erken Dönüş Bug Düzeltmesi:** `check_git_diff_api_drift()` erken çıkış (`if not endpoints...`) **öncesine** taşındı; böylece regex ile parse edilemeyen route dosyalarında dahi `E3` yakalanıyor.
- **Yeni Stack Taramaları:** Supabase Edge Functions (`supabase/functions/<fn>/index.{ts,js}`), Next.js Pages Router (`pages/api/**`), Express/Fastify/Hono (`routes/`, `src/routes/`, `src/api/`), NestJS (`*.controller.ts`), Flask (`@app.route`) ve Java `*Resource.java`/`*Endpoint.java`.
- **Doküman & Commit Desteği:** `docs/APIs/` birincil kalmak üzere `docs/api/` ve `openapi.yaml`/`openapi.json` kabul edilir; `--since <git-ref>` ile commit sonrası API drift yakalanır.

### 3. Orkestratör & Kural Entegrasyonu
- [run_all_gates.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/run_all_gates.py): `check_prd_sync.py` `FAST_PYTHON_GATES` + `REMEDIATION_HINTS` içine eklendi; `supabase/functions/` ve `pages/api/` `api_changed = True` olarak sınıflandırıldı.
- [archive_plan.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/archive_plan.py): Ön-Uçuş Kapanış Sözleşmesi artık uygulama kodu planlarında `PRODUCT.md (veya docs/*-prd.md)` ve Supabase Edge / NestJS / Pages API planlarında `docs/APIs/` hedeflerini otomatik türetiyor.
- [sprint_auditor.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/verify-sprint/scripts/sprint_auditor.py): `/verify-sprint` kapanışında `check_prd_sync.py` ve `check_api_docs.py` otomatik denetleniyor.
- Kurallar & Şablon: [sprint-delivery-workflow.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/rules/sprint-delivery-workflow.md), [development-workflow.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/rules/development-workflow.md), [api-documentation-enforcement.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/rules/api-documentation-enforcement.md), [AGENTS.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/AGENTS.md) (`16.420 B < 24.000 B`), [PLAN.template.md](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/templates/PLAN.template.md) ve `GATE-TABLE` blokları senkronize edildi.

## Doğrulama Sonuçları
- `tests/test_prd_and_api_sync.py`: **21/21 PASS** (TDD kırmızı -> yeşil).
- `tests/test_rule_gates.py`: **PASS** (`22` kural, `12` ölçülebilir kapılı, `AGENTS.md` `16.420 B < 24.000 B`).
- `tests/test_self_check_gates.py`: **6/6 PASS**.
- `verify-sprint/scripts/tests/test_sprint_auditor.py`: **6/6 PASS**.
- `run_all_gates.py --self-check`: **10 PASS · 12 SKIP · 0 FAIL** (`[OK]`).
- `delivery.py --dry-run`: 4 aktif hedef proje için temiz önizleme (`TAMAM: 4 · ATLANDI: 12`).
