# KalanSüre Bulguları Kök Neden Analizi & Skillset Doğrulama/Planlama Sertleştirme Planı
<!-- 
  Kaynak: .agent/templates/PLAN.template.md · Standart: FAA AC 121-24C + /caveman
-->

> **Hedef Dal / Sürüm:** `main / v1.54.0` · **Tarih:** `2026-12-04`  
> **Standart:** `FAA AC 121-24C Dokümantasyon Standardı + /caveman`  
> **Görevlendirilen Skill'ler:** `musgoku`, `tdd`, `verify-prd`, `verify-sprint`, `test-spec-generator`, `review-prd`, `council`, `feature-architect`  
> **Kullanılan MCP'ler:** `second-brain-vault` (`bootstrap`, `get_project_state`), `sequential-thinking`  
> **İlgili KANBAN Kartı:** `GSW-ARCH-007 / GSW-GATE-003..007`  
> **Desteklenen Ortamlar:** `Antigravity IDE`, `Antigravity CLI (agy)`, `Claude Code (claude)`, `OpenCode (opencode)`, `Genel Terminal / CLI`

---

## 1. Goal Description (Kök Neden Tespiti, Amaç & Kapsam)

KalanSüre projesinde PRD v3.0 Ek Belgesi verildikten sonra `/6hat -> /council -> /plan -> TestSprite MCP -> /verify-sprint` zincirinden geçilmesine ve `818 unit test`, `db:check`, `rls:check`, `partner:check`, `bot:check` kapılarının yeşil görünmesine rağmen hem **mimari strateji sapması** hem de **4 kritik canlı kopukluk** yaşandı.

### Sistemdeki 5 Gerçek Kök Neden

1. **Kök Neden 1 — `fa_engine` Supabase / SQL-as-Backend Stack Körlüğü:**
   - `feature-architect/scripts/fa_engine/` (`discovery.py`, `backend.py`, `data.py`, `api_contract.py`, `authz.py`) yalnızca Spring Boot, Express, NestJS, Next.js API, FastAPI/Django tanır; **Supabase SQL View (`v_published` vs `v1_published`), PostgreSQL RPC (`CREATE FUNCTION` / `supabase.rpc`), Edge Functions (`supabase/functions/*/index.ts`), `outbox_events` üretici/tüketici dengesi, `fn_flag(...)` sunucu bayrak koruması ve auth role mapper (`mapRoleRow`)** sözleşmelerine %100 kördür.
   - Bu körlük yüzünden:
     * `src/features/content/api.ts` eski `v_published` okurken `v1_published` kolonları canlıda sessizce `undefined` döndü.
     * `mapRoleRow` (`partner_admin` için `null` dönmesi) yakalanamadı.
     * `platform.outbox_events` yazan ama okuyan tüketicisi olmayan `webhook-dispatcher` yakalanamadı.
     * `claim_gift_item` içindeki `auth.uid()`/sahiplik eksiği, `085` trigger regresyonu ve `partner-check.mjs`'in `postgres` superuser ile RLS atlaması yakalanamadı.

2. **Kök Neden 2 — `/verify-prd` Otomasyon Motoru Yokluğu & Sığ `/verify-sprint`:**
   - `.agent/skills/verify-prd/` altında **hiç Python denetim scripti yok** (yalnız `SKILL.md` prompt metni); büyük PRD'lerde LLM tüm kodu bağlamda tutamayıp yeşil test sayısına aldanıyor.
   - `.agent/skills/verify-sprint/scripts/sprint_auditor.py` ise **yalnızca `KANBAN.md` metadata alanlarını** (`gherkin:`, `test:`, `kullanici-rehberi.html`) denetliyor; `KANBAN.md` yoksa `SKIPPED` (exit 0) veriyor, varsa da `fa_scan` ile gerçek kod katmanlarını (`STUB_PAGE`, `UI_WITHOUT_BACKEND`, `LOCALSTORAGE_PHANTOM_PERSISTENCE`, `UNMOUNTED_COMPONENT`, view/RPC/role kopuklukları) kontrol etmiyor.

3. **Kök Neden 3 — `test-spec-generator` & TestSprite MCP İllüzyonu:**
   - `test_spec_scanner.py` (`_collect_doc_files`) PRD içindeki `FR-*` / `AC-*` kimliklerini `inventory["requirements"]` içine topluyor; ancak `check_test_spec.py` (`validate_test_spec`) **yalnız `routes` ve `endpoints` kapsamasını denetleyip `inventory["requirements"]` listesini tamamen yok sayıyor** (`E11_UNCOVERED_REQUIREMENT` eksik).
   - Ayrıca `docs/plans/user-added/**/*.md` gibi kullanıcı ek PRD konumları scanner glob'unda garanti altında değil.
   - `testsprite_bridge.py` arayüzden doğrulanamayan senaryoları `NON_UI_OBSERVABLE` olarak ayırıyor ama bu senaryoların **mock'suz, superuser olmayan gerçek DB/RLS/RPC testiyle** doğrulandığına dair zorunlu kapanış kanıtı istemiyor; TestSprite ise `undefined` dönünce sessizce `null` basan bileşenleri "hata yok" sanıp `PASS` geçiyor.

4. **Kök Neden 4 — `/6hat`, `/council` ve `/plan` İçin Faz/Kapsam Kilidi Eksikliği:**
   - `review-prd` (`prd_review_helper.py`), `council` ve `PLAN.template.md`; PRD içindeki **"şema geniş, inşa dar / G0 -> G1..G4 fazlı açılım / özellik bayrağı kilidi"** kısıtlarını deterministik olarak çıkarmıyor ve planlama sırasında tek seferde tüm fazların kodlanmasını bloke etmiyor.

5. **Kök Neden 5 — `run_all_gates.py` Sığlık Tuzağı:**
   - `run_all_gates.py` içinde `sprint_auditor.py` koşuyor ama `verify_prd_auditor` yok ve `fa_scan` Phantom Done / Supabase BaaS / Unmounted Component kontrolleri kapıya bağlı değil.

### Kullanıcı Değer Önerisi & Kabul Kriterleri (Gherkin Senaryosu)
```gherkin
Feature: PRD, Sprint ve Canlı Katman Bütünlüğü Güvenilirlik Kapıları
  Scenario: Supabase View/RPC/Outbox/Role kopukluğu ve eksik PRD AC asla sessiz PASS alamaz
    Given projede v_published vs v1_published view sapması, auth korumasız RPC, tüketicisiz outbox, eksik role mapper veya kapsanmamış PRD AC-* maddesi vardır
    When ajan /verify-prd (verify_prd_auditor.py), /verify-sprint (sprint_auditor.py) veya check_test_spec.py çalıştırır
    Then tüm kapılar exit 1 (FAILED) döner ve dosya:satır kanıtıyla her kopukluğu raporlar
    And tekil birim testleri yeşil olsa dahi sprint/PRD "TAMAMLANDI" işaretlenemez
```

---

## 2. 🏛️ Council Deliberation & Alternatif Yaklaşımlar

| Seçenek | Yaklaşım | Avantajlar (+) | Riskler / Dezavantajlar (-) | Borda Puanı |
|---|---|---|---|:---:|
| **Option A (Modüler `fa_engine` + Deterministik Kapılar)** | Supabase BaaS analizini `fa_engine/analyzers/supabase_baas.py` modülüne koy; `verify_prd_auditor.py` ve `sprint_auditor.py` bu grafikten beslensen; `check_test_spec.py` + `prd_review_helper.py` sözleşmelerini genişlet. | Sıfır kod tekrarı; hem `verify-prd`, hem `verify-sprint`, hem `smoke-test`, hem `feature-architect` aynı gerçeklik motorunu paylaşır; tam test edilebilir. | İlk kurulumda birkaç analyzer/script bir arada güncellenir. | **2.9** |
| **Option B (Bağımsız Regex Scriptleri)** | Her skill (`verify-prd`, `verify-sprint`, `test-spec`) içine ayrı ayrı SQL/TS regex tarayıcı yaz. | Hızlı yazılır. | Mantık tekrarı (DRY ihlali), tutarsız false-positive'ler, yüksek bakım maliyeti. | **1.1** |

- **Seçilen Yol & Gerekçe:** **Option A** seçildi. Ortak analiz zekâsı `fa_engine` içinde tek kaynak olur; `verify-prd`, `verify-sprint`, `test-spec-generator` ve `review-prd` buradan deterministik okur.
- **Birleşik Planlama Ekosistemi Bağlantısı:** PRD Analizi (`review-prd` + Faz Kilidi) → Konsey (`council` + `PLAN.template.md`) → Test Spec (`test_spec_scanner` + `check_test_spec` `E11`) → Sprint/PRD Denetimi (`sprint_auditor` + `verify_prd_auditor` + `fa_engine/supabase_baas`).

---

## 3. User Review Required (Kullanıcı İncelemesi & Kritik Kararlar)

> [!IMPORTANT]
> **Kapsam & Etkilenen Yüzeyler:**
> 1. `sprint_auditor.py` artık `KANBAN.md` olmayan ama `PRODUCT.md` / PRD bulunduran yazılım projelerinde sessiz `SKIPPED` dönmek yerine `fa_scan` Phantom Done kontrolü çalıştıracak.
> 2. `check_test_spec.py` yeni `E11_UNCOVERED_REQUIREMENT` hatası verecek: PRD'deki her `FR-*`/`AC-*` ya senaryoda kapsanacak ya da Bölüm 4'te açıkça ertelenmiş/kapsam dışı olarak gerekçelendirilecek.
> 3. Bu plan onaylandığında değişiklikler **yalnızca `skillSetWorks` (`.agent/**` + `tests/**`)** içinde uygulanacak; ardından `scripts/sync_agy_global.py` ile global Antigravity CLI eklentisi (`~/.gemini/config/plugins/goku-dev-skills`) senkronu ve `kalansure` üzerinde kuru doğrulama (read-only tarama) yapılabilir.
>
> **2-Modlu Onay Seçenekleri (Planı Nasıl İlerletelim?):**
> - **Seçenek A — Mühürle & Sıraya Al (`/seal-plan`):** Planı `docs/plans/` altına arşivle, `HANDOFF.md` §3 Gelecek Fazlar'a yaz, koda dokunmadan dur.
> - **Seçenek B — Onayla & Hemen Başla (`Proceed` / `"onayla"`):** Faz 0 mühürlemesini yapıp Faz 1 (TDD kırmızı testler) ile uygulamaya başla.

## 4. Open Questions

1. Uygulama tamamlanıp tüm `tests/run_all.py` testleri geçtikten sonra, yeni `verify_prd_auditor.py` ve `supabase_baas.py` motorunu **`kalansure` reposu üzerinde salt-okunur (`--root <kalansure-yolu>`) test edip** yukarıda yapıştırdığınız bulguların tamamını otomatik yakaladığını doğrulamamı ister misiniz? (KalanSüre yolunu belirtmeniz yeterli.)

---

## 5. 📋 Sprint, HANDOFF & KANBAN Durumu (Deterministik Görev Kimlikleri)

| Görev ID (`[DOM]-[TIP]-[NO]`) | Mevcut Durum | Hedef Durum (Proceed Sonrası) | Kapsam / KANBAN Kartı |
|---|---|---|---|
| `GSW-ARCH-007` | `Bekliyor` | `Yapılıyor` | Supabase BaaS & View/RPC/Outbox/Role/Flag Analizörü (`supabase_baas.py`) + `fa_scan` entegrasyonu |
| `GSW-GATE-003` | `Bekliyor` | `Yapılıyor` | Deterministik `/verify-prd` Motoru (`verify_prd_auditor.py`) + `UNMOUNTED_COMPONENT` |
| `GSW-GATE-004` | `Bekliyor` | `Bekliyor` | Derin `/verify-sprint` (`sprint_auditor.py` + `fa_scan` Phantom Done + `run_all_gates.py`) |
| `GSW-GATE-005` | `Bekliyor` | `Bekliyor` | `test-spec-generator` (`E11_UNCOVERED_REQUIREMENT`, `user-added` glob) & `testsprite_bridge` `NON_UI_OBSERVABLE` kanıt kilidi |
| `GSW-GATE-006` | `Bekliyor` | `Bekliyor` | `review-prd` / `/6hat` / `/council` / `PLAN.template.md` Faz & Özellik Bayrağı Kilit Sözleşmesi |

### 5.1 🔗 Kardeş Uygulama (Cross-Repo) Etkisi & Yürütme Sahipliği
Tek Repo / Kardeş Uygulama Etkisi Yok (Global plugin senkronu `scripts/sync_agy_global.py` ile aynı depo script'inden yapılır).

### 5.2 🛡️ Ön-Mühürleme Çakışma Matrisi
- Tüm hedef dosyalar `skillSetWorks/.agent/` ve `skillSetWorks/tests/` altındadır; çalışma ağacındaki mevcut `02-snr-software-architect.md` değişikliğine dokunulmaz (`NEW_CLEAN`).

---

## 6. 🏗️ 5 Katmanlı Dikey Dilim Mimarisi

> Bu proje CLI/Skill/Gate Python altyapısı olduğundan 5 katman şu şekilde eşlenir:

| Katman | Yapılacak İşlem / Değişiklik | İlgili Dosya / Modül |
|---|---|---|
| **1. Keşif & Şema Çıkarımı (`discovery.py` + `supabase_baas.py`)** | Supabase SQL migration view/function/trigger/enum/outbox ayrıştırıcı; Edge Function (`supabase/functions/*/index.ts`) endpoint keşfi | `.agent/skills/feature-architect/scripts/fa_engine/analyzers/supabase_baas.py`, `discovery.py` |
| **2. Analiz & Sözleşme Motoru (`fa_scan.py` + `frontend.py`)** | `VIEW_COLUMN_MISMATCH`, `STALE_VIEW_REFERENCE`, `RPC_AUTH_OWNERSHIP_GAP`, `RPC_FLAG_GUARD_MISSING`, `ORPHAN_EVENT_PRODUCER`, `ROLE_MAPPER_DRIFT`, `TRIGGER_REGRESSION_RISK`, `RLS_SUPERUSER_TEST_ILLUSION`, `UNMOUNTED_COMPONENT` | `fa_scan.py`, `supabase_baas.py`, `frontend.py` |
| **3. Doğrulama Kapıları (`verify-prd`, `verify-sprint`, `test-spec`)** | `verify_prd_auditor.py` (PRD gereksinim + 5 katman + faz kilidi), `sprint_auditor.py` derin denetim, `check_test_spec.py` `E11`, `testsprite_bridge.py` non-UI kanıt kapısı | `verify_prd_auditor.py`, `sprint_auditor.py`, `check_test_spec.py`, `test_spec_scanner.py`, `testsprite_bridge.py`, `run_all_gates.py` |
| **4. Planlama & Konsey Sözleşmesi (`review-prd`, `council`, `PLAN.template`)** | `prd_review_helper.py` içinde `phased_rollout_constraints` çıkarımı; `SKILL.md`, `PLAN.template.md` ve `cognitive-counsel-framework.md` içine Faz/Özellik Bayrağı Kilidi | `prd_review_helper.py`, `review-prd/SKILL.md`, `council/SKILL.md`, `PLAN.template.md`, `cognitive-counsel-framework.md` |
| **5. Regresyon Testleri & Global Dağıtım (`tests/` + `sync_agy_global.py`)** | Sentetik KalanSüre benzeri mini repo fixture'ları ile her yakalanan bug için kırmızı->yeşil birim testleri + `tests/run_all.py` + global plugin senkronu | `tests/test_supabase_baas_analyzer.py`, `tests/test_verify_prd_auditor.py`, `test_sprint_auditor.py`, `test_test_spec_generator.py`, `test_review_prd.py`, `tests/run_all.py` |

---

## 7. 🎨 Tema ve Bileşen İskeleti Sözleşmesi
Tier 0: Salt Python CLI/Skill/Rule Altyapısı — UI Kapsam Dışı.

---

## 8. 🧪 TDD Kırmızı-Yeşil Dikiş Noktaları ve Sıralı İcra Fazları (FAA AC 121-24C)

### 📌 Faz 0: Onay Sonrası Mühürleme
1. **[Adım 1 - Plan Arşivi & HANDOFF Mühürleme]:** `python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan-yolu> --slug verification-hardening-kalansure` çalıştır ve görevleri `HANDOFF.md` / `KANBAN.md` / `SPRINT_PLAN.md`'ye işle -> **Beklenen Çıktı:** `[ARCHIVED] docs/plans/plan_verification_hardening_kalansure_*.md`.

### 🔴 Faz 1: Kırmızı Testler (Red Loop — KalanSüre Senaryo Fixture'ları)
1. **[Adım 1 - Supabase & Phantom Done Kırmızı Testleri]:** `tests/test_supabase_baas_analyzer.py` ve `tests/test_verify_prd_auditor.py` içine KalanSüre'deki 7 hatayı simüle eden sentetik mini-repo testlerini yaz (`v_published` vs `v1_published`, `mapRoleRow` eksik `partner_admin`, tüketicisiz `outbox_events`, `auth.uid()` eksik `claim_gift_item` RPC, `fn_flag` eksik RPC, `postgres` superuser check scripti, `UNMOUNTED_COMPONENT`, kapsanmamış `AC-105` ve `G0..G4` faz sızıntısı) ve `python tests/test_supabase_baas_analyzer.py` çalıştır -> **Beklenen Çıktı:** KIRMIZI (FAIL).
2. **[Adım 2 - Test-Spec & Sprint & Review-PRD Kırmızı Testleri]:** `tests/test_test_spec_generator.py`, `.agent/skills/verify-sprint/scripts/tests/test_sprint_auditor.py` ve `tests/test_review_prd.py` içine `E11_UNCOVERED_REQUIREMENT`, `docs/plans/user-added/` keşfi, `sprint_auditor` `fa_scan` engellemesi ve `phased_rollout_constraints` testlerini ekle ve koştur -> **Beklenen Çıktı:** KIRMIZI (FAIL).

### 🟢 Faz 2: Minimal & Sağlam Üretim Kodu (Green Loop)

#### Bileşen A — Supabase BaaS & İstemci-Veritabanı Parite Analizörü
- **[NEW] `.agent/skills/feature-architect/scripts/fa_engine/analyzers/supabase_baas.py`** (`SupabaseBaasAnalyzer`):
  - `applies()`: `supabase/` dizini, `*.sql` migration + `@supabase/supabase-js` veya `supabase.from`/`supabase.rpc` tespit edilirse aktif.
  - **SQL View & İstemci Kolon Paritesi (`VIEW_COLUMN_MISMATCH` / `STALE_VIEW_REFERENCE`):**
    * SQL migration dosyalarını kronolojik sırada tarar; her `CREATE [OR REPLACE] VIEW [schema.]view_name AS SELECT ...` için son kolon kümesini ve versiyon ailesini (`v_published` -> `v1_published`) çıkarır.
    * İstemcide `.from('view_name').select('...')` veya görünüm satırı map eden kodları tarar; hem eski sürüm (`v_published` varken `v1_published` kullanılmaması) hem de view'da olmayan kolon seçimi/erişimi için `HIGH`/`CRITICAL` fact üretir.
  - **RPC Sahiplik & Özellik Bayrağı Koruması (`RPC_AUTH_OWNERSHIP_GAP`, `RPC_FLAG_GUARD_MISSING`):**
    * İstemciden `supabase.rpc('fn_name', ...)` ile çağrılan mutasyon/claim RPC'lerinin SQL gövdelerini inceler: `SECURITY DEFINER` veya insert/update/delete yapan ama `auth.uid()`, `owner_id`, `role`/`membership` kontrolü içermeyen RPC'leri `CRITICAL` işaretler.
    * Projede `fn_flag(...)` veya `feature_flags` tablosu varsa, aynı modül grubundaki diğer RPC/UI yollarında `fn_flag` eksikse `HIGH` fact üretir.
  - **Artımlı Migration Trigger Regresyonu (`TRIGGER_REGRESSION_RISK`):**
    * Aynı `CREATE OR REPLACE FUNCTION fn_...` birden fazla migration'da tanımlanmışsa ve sonraki sürüm önceki sürümdeki `RAISE EXCEPTION` / `content_type` / domain dal sayısını azaltmışsa uyarı/bulgu üretir.
  - **Üretici–Tüketici / Outbox Yetimliği (`ORPHAN_EVENT_PRODUCER`):**
    * `INSERT INTO ...outbox_events` veya `enqueue_*` tanımı olup repoda (Edge Function/worker) hiçbir `SELECT/UPDATE ... outbox_events` veya `rpc('enqueue_*')` çağrısı yoksa `CRITICAL` bulgu üretir.
  - **Rol Eşleyici Sapması (`ROLE_MAPPER_DRIFT`):**
    * DB `CREATE TYPE ... role` / `App.tsx` / `compose.ts` içindeki roller ile `mapRoleRow` / rol dönüştürücü fonksiyonlarındaki dalları karşılaştırır; `return null` veya eksik case varsa `CRITICAL` fact üretir.
  - **Test Ortamı Superuser İllüzyonu (`RLS_SUPERUSER_TEST_ILLUSION`):**
    * `scripts/*check*.mjs|ts|js` veya `tests/*rls*` / `*partner*` dosyalarında RLS/yetki testi iddiası varken `postgres` / `SUPABASE_SERVICE_ROLE_KEY` ile bağlanıp `SET LOCAL ROLE` veya gerçek kullanıcı JWT oturumu (`signInWithPassword`) kullanmayan betikleri `HIGH` işaretler.
- **[MODIFY] `.agent/skills/feature-architect/scripts/fa_engine/discovery.py`**:
  - `supabase/functions/<fn>/index.ts` dosyalarını Edge Function endpoint'i olarak keşfet.
- **[MODIFY] `.agent/skills/feature-architect/scripts/fa_engine/analyzers/frontend.py`**:
  - Export edilen ama aktif hiçbir sayfa/rota/bileşen tarafından import edilmeyen (yalnız test dosyalarında veya hiç kullanılmayan) `UNMOUNTED_COMPONENT` tespitini ekle (ör. `ConsentSettingsCard.tsx`).
- **[MODIFY] `.agent/skills/feature-architect/scripts/fa_scan.py`**:
  - `SupabaseBaasAnalyzer`'ı `_default_analyzers()` listesine kaydet.

#### Bileşen B — Deterministik `/verify-prd` & Derin `/verify-sprint`
- **[NEW] `.agent/skills/verify-prd/scripts/verify_prd_auditor.py`**:
  - Tüm PRD kaynaklarını (`PRODUCT.md`, `docs/**/*prd*.md`, `docs/plans/user-added/**/*.md`, `docs/*spec*.md`) tarar; `FR-*`, `AC-*`, `G0..G4` faz/kapı ve özellik bayrağı kısıtlarını çıkarır.
  - `fa_scan.run_scan_with_graph()` çalıştırarak tüm `CRITICAL`/`HIGH` bulguları (`VIEW_COLUMN_MISMATCH`, `RPC_AUTH_OWNERSHIP_GAP`, `ORPHAN_EVENT_PRODUCER`, `ROLE_MAPPER_DRIFT`, `STUB_PAGE`, `BROKEN_ROUTE`, `UI_WITHOUT_BACKEND`, `LOCALSTORAGE_PHANTOM_PERSISTENCE`, `UNMOUNTED_COMPONENT`, `RLS_SUPERUSER_TEST_ILLUSION`) toplar.
  - PRD Gereksinim İzlenebilirliği: PRD'deki her `AC-*` / `FR-*` kimliğinin `HANDOFF.md` / `ACCEPTANCE_TEST_SPEC.md` / test dosyaları veya açık ertelenmiş faz listesinde izlenebilir olmasını zorunlu kılar (`UNCOVERED_PRD_REQUIREMENT`).
  - Fazlı İnşa Kilidi: PRD'de `"şema geniş, inşa dar"` / `G0..G4` faz ayrımı varsa ve ertelenen faz kodu bayraksız veya yarım UI ile açılmışsa `PHASED_SCOPE_DRIFT` üretir.
  - Çıkış kodu: `CRITICAL`/`HIGH` bulgu > 0 ise `exit 1` (`FAILED`).
- **[MODIFY] `.agent/skills/verify-prd/SKILL.md`**:
  - `verify_prd_auditor.py --root . --json` komutunu zorunlu ilk mekanik kapı olarak ekle.
- **[MODIFY] `.agent/skills/verify-sprint/scripts/sprint_auditor.py` & `.agent/skills/verify-sprint/SKILL.md`**:
  - `audit_sprint()` içine `fa_scan` Phantom Done + Supabase BaaS kritik bulgu kapısını ekle (birim testleri yeşil olsa dahi `CRITICAL` kopukluk varsa `FAILED`).
  - `KANBAN.md` / `SPRINT_PLAN.md` yoksa bile projede `PRODUCT.md` / PRD + `src/` varsa sessiz `SKIPPED` dönmek yerine `fa_scan` kritik bulgu taraması yap (`--strict-prd` veya otomatik).
- **[MODIFY] `.agent/skills/musgoku/scripts/run_all_gates.py`**:
  - `REMEDIATION_HINTS` ve kapsam-duyarlı kapılara `verify_prd_auditor.py` (PRD + kod değiştiğinde veya `--include-slow` / `--self-check` içinde hızlı mod) ekle.

#### Bileşen C — `test-spec-generator` & TestSprite MCP Kör Nokta Kapatma
- **[MODIFY] `.agent/skills/test-spec-generator/scripts/test_spec_scanner.py`**:
  - `_collect_doc_files` içine `docs/plans/user-added/**/*.md`, `docs/**/*PRD*.md` (case-insensitive) ve `req_sources` haritasını ekle.
- **[MODIFY] `.agent/skills/test-spec-generator/scripts/check_test_spec.py`**:
  - `E11_UNCOVERED_REQUIREMENT`: `inventory["requirements"]` içindeki her `FR-*`/`AC-*` ya senaryo/AC metninde geçmeli ya da `Bölüm 4` altında ertelenen faz olarak listelenmeli.
- **[MODIFY] `.agent/skills/test-spec-generator/scripts/testsprite_bridge.py` & `test-spec-generator/SKILL.md` & `test-spec-run/SKILL.md`**:
  - `triage` çıktısına `non_ui_verification_gate` uyarısı ve TestSprite kapsam sınırı dokümantasyonu ekle: TestSprite MCP **asla** RLS/RPC sahiplik/outbox/view paritesi yerine geçmez; `/test-spec-run` kapanışında `verify_prd_auditor.py` + non-superuser DB/RLS testi zorunludur.

#### Bileşen D — `/review-prd`, `/6hat`, `/council` & `PLAN.template.md` Faz/Kapsam Kilidi
- **[MODIFY] `.agent/skills/review-prd/scripts/prd_review_helper.py`**:
  - `analyze_prd()` içinde `phased_rollout` çıkarıcı ekle: `G0..G9` / `Faz \d+` kapıları, `"şema geniş, inşa dar"` / `"en fazla 1"` / `"feature flag"` / `"bayrak"` kuralları JSON'a `phased_rollout_constraints` olarak düşer.
- **[MODIFY] `.agent/skills/review-prd/SKILL.md`, `.agent/skills/council/SKILL.md`, `.agent/templates/PLAN.template.md`, `.agent/rules/cognitive-counsel-framework.md`**:
  - PRD fazlı inşa (`G0..G4`) veya özellik bayrağı içeriyorsa planlama sırasında **Aktif Kapı vs Ertelenen Kapılar & Bayrak Kilidi (`false` + sunucu `fn_flag` + UI `404`)** tablosu zorunlu kılınır; kullanıcının açık onayı olmadan ertelenen fazların kodu aynı sprintte yazılamaz.

### 🧹 Faz 3: Doğrulama & Global Plugin Senkronu
1. **[Adım 1 - Tüm Birim ve Kapı Testlerini Koş]:** `python tests/run_all.py` ve `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` çalıştır -> **Beklenen Çıktı:** Tüm testler ve kapılar `[OK]`.
2. **[Adım 2 - Global CLI Plugin Senkronu]:** `python scripts/sync_agy_global.py` ve `python tests/test_agy_global_plugin.py` çalıştır -> **Beklenen Çıktı:** `~/.gemini/config/plugins/goku-dev-skills` güncel sürümle senkron ve test yeşil.

---

## 9. Proposed Changes (Dosya Listesi)

### Feature Architect (`fa_engine`)
- #### [NEW] `.agent/skills/feature-architect/scripts/fa_engine/analyzers/supabase_baas.py`
- #### [MODIFY] `.agent/skills/feature-architect/scripts/fa_engine/discovery.py`
- #### [MODIFY] `.agent/skills/feature-architect/scripts/fa_engine/analyzers/frontend.py`
- #### [MODIFY] `.agent/skills/feature-architect/scripts/fa_scan.py`

### Verify PRD & Verify Sprint & Gate Runner
- #### [NEW] `.agent/skills/verify-prd/scripts/verify_prd_auditor.py`
- #### [MODIFY] `.agent/skills/verify-prd/SKILL.md`
- #### [MODIFY] `.agent/skills/verify-sprint/scripts/sprint_auditor.py`
- #### [MODIFY] `.agent/skills/verify-sprint/SKILL.md`
- #### [MODIFY] `.agent/skills/musgoku/scripts/run_all_gates.py`

### Test Spec Generator & TestSprite Bridge
- #### [MODIFY] `.agent/skills/test-spec-generator/scripts/test_spec_scanner.py`
- #### [MODIFY] `.agent/skills/test-spec-generator/scripts/check_test_spec.py`
- #### [MODIFY] `.agent/skills/test-spec-generator/scripts/testsprite_bridge.py`
- #### [MODIFY] `.agent/skills/test-spec-generator/SKILL.md`
- #### [MODIFY] `.agent/skills/test-spec-run/SKILL.md`

### Review PRD, Council & Plan Templates
- #### [MODIFY] `.agent/skills/review-prd/scripts/prd_review_helper.py`
- #### [MODIFY] `.agent/skills/review-prd/SKILL.md`
- #### [MODIFY] `.agent/skills/council/SKILL.md`
- #### [MODIFY] `.agent/templates/PLAN.template.md`
- #### [MODIFY] `.agent/rules/cognitive-counsel-framework.md`

### Tests
- #### [NEW] `tests/test_supabase_baas_analyzer.py`
- #### [NEW] `tests/test_verify_prd_auditor.py`
- #### [MODIFY] `.agent/skills/verify-sprint/scripts/tests/test_sprint_auditor.py`
- #### [MODIFY] `tests/test_test_spec_generator.py`
- #### [MODIFY] `tests/test_review_prd.py`
- #### [MODIFY] `tests/run_all.py`

---

## 10. Verification Plan (Doğrulama Planı)

### Automated Tests
```bash
# 1. Yeni ve güncellenen unit testler
python tests/test_supabase_baas_analyzer.py
python tests/test_verify_prd_auditor.py
python .agent/skills/verify-sprint/scripts/tests/test_sprint_auditor.py
python tests/test_test_spec_generator.py
python tests/test_review_prd.py

# 2. Tam regresyon paketi ve öz-doğrulama kapıları
python tests/run_all.py
python .agent/skills/musgoku/scripts/run_all_gates.py --self-check
```

### Manual Verification (FAA AC 121-24C)
1. **[Adım 1 - KalanSüre Benzeri Sentetik Repo Testi]:** `python tests/test_verify_prd_auditor.py` çalıştır -> **Beklenen Çıktı:** `VIEW_COLUMN_MISMATCH`, `ROLE_MAPPER_DRIFT`, `ORPHAN_EVENT_PRODUCER`, `RPC_AUTH_OWNERSHIP_GAP`, `UNCOVERED_PRD_REQUIREMENT` ve `UNMOUNTED_COMPONENT` deterministik yakalanır (`OK`).
2. **[Adım 2 - Gerçek KalanSüre Taraması (Opsiyonel)]:** `python .agent/skills/verify-prd/scripts/verify_prd_auditor.py --root <kalansure-dizin> --json` çalıştır -> **Beklenen Çıktı:** Raporda yapıştırılan 4 kritik kopukluk ve eksik PRD gereksinimleri otomatik `FAILED` olarak listelenir.

---

<!-- PRE-FLIGHT-CONTRACT:BEGIN -->
### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract — Otomatik Türetildi)
- **Dokunulan Katmanlar:** `DOCS_RULES`
- **Zorunlu Senkron Hedefleri:** `HANDOFF.md`, `rules_gates.py --strict`
- **Kapsam İçi Otomatik Kontroller:** `diff_triage`
- **Kapanış Öz-Doğrulama Komutu:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` *(Bitti demeden önce sessiz koş; bulgu varsa içeride maks 2 tur onar)*
<!-- PRE-FLIGHT-CONTRACT:END -->

## 11. 🚨 Ditching & Emergency Exit (Geri Dönüş & Acil Durum Tablosu)

| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |
|---|---|---|
| Mevcut projelerde aşırı false-positive | `supabase_baas.py` yorum satırlarını veya test dosyalarını tarıyor | `iter_repo_files` filtresinde test dosyalarını ve SQL `--` yorumlarını ayıkla |
| `rules_gates.py --strict` uyarısı | `cognitive-counsel-framework.md` veya rule tablosu senkronu kaydı | `python .agent/skills/musgoku/scripts/rules_gates.py --strict` çıktısına göre hizala |
| Global CLI eklentisinde eski script kalması | `sync_agy_global.py` çalıştırılmadı | `python scripts/sync_agy_global.py` çalıştır ve `test_agy_global_plugin.py` doğrula |
