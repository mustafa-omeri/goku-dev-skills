# Development Workflow — Adım 2.1 & Adım 2.2 Detay Referansı

> Bu dosya `.agent/rules/development-workflow.md` kuralının detay referansıdır; planlama ve icra sırasında derin detay gerektiğinde okunur.

## 1. Adım 2.1 Detayları — Planlama, E2E Veri Döngüsü, Wireframe & Blast Radius

### 1.1 Mimari Alternatifler & Konsey Eşiği
- 2+ geçerli mimari yaklaşım varsa `Option A/B/C` + `council_ranker.py` / Kör Hakemlik Borda skoru çıkarılır.
- **Trivial Bypass:** Tek alternatifli bug fix, tek bileşen CSS rötuşu, rutin CRUD/typo için konsey toplanmaz; doğrudan `musgoku` + `tdd` icra edilir.

### 1.2 Reaktif Spec-Literalism Yasağı & E2E Stratejik Planlama (`PLAN.template.md` §1.4)
`Tier 0` (1-2 dosyalık bugfix/rötuş) dışındaki her planda 4 boyut karara bağlanır:
1. **Next-State:** Yeni normal kullanım akışı, giriş noktası ve eski akışın geçiş/kaldırma kararı.
2. **Gap Discovery:** Eksik standartlar (`audit`, yetki, rate-limit, boş durum, idempotency, a11y) `Plana Dahil` / `Ertelendi (Seam + Trigger → §1.3)` / `Reddedildi` olarak atanır.
3. **Vizyon & Tema (`PRODUCT.md` + `DESIGN.md`):** Ürün vizyonu ve marka/ekran dili uyumu.
4. **FinOps / Cost Impact:** DB/depolama, harici API/LLM/SMS maliyeti, `budget_ceiling` ve `Cost Trigger`.

### 1.3 Uçtan Uca Veri Döngüsü (5 Zorunlu Halka)
- **Halka 1 (UI):** Form alanları, tip kontrolü, 4 UX durumu.
- **Halka 2 (Güvenlik):** Honeypot/Turnstile, rate limiting, Zod sanitizasyonu (`security-audit`).
- **Halka 3 (API):** Endpoint, DTO doğrulama, HTTP kodları (`201`, `400`, `429`).
- **Halka 4 (DB & RLS):** Tablo, migration, RLS (anonim için Blind Insert: `FOR INSERT WITH CHECK (true)`, `FOR SELECT USING (false)`).
- **Halka 5 (Loop Closure):** Veriyi hangi rol hangi ekrandan/mekanizmadan tüketecek?

### 1.4 Tema, 4 UX Durumu & Ön-Tasarım (`UI-WIREFRAME` / `--ui-preview`)
- `16 Kilitli Tema` + `55+ Bileşen` (`get_component.py --list`) + `18 Dashboard`.
- Loading'de Zero-CLS Skeleton Screen UI (spinner yalnız form submit'te).
- 3 Cihaz: Mobil `<768px`, Tablet `768–1024px`, Masaüstü `>1024px`.
- Ön-tasarım: Tier 0 (Bypass), Tier 1 (`Before -> After` ASCII Wireframe), Tier 2 (`diagram-design`), Tier 3 (`--ui-preview`/`--ui-ux` → `docs/plans/wireframes/` + `UI-PREVIEW-LOCK`).
- Kardeş frontend etkileniyorsa `sync_sibling_handoff.py --ui-wireframe-expected`.

### 1.5 Blast Radius & Dikiş Noktaları
- Paylaşılan sembolü değiştirmeden önce `grep` ile tüm çağıranları listele ve aynı batch'te güncelle.
- Testler yalnız `seam` arayüzlerinde yazılır; bug fix'te önce kırmızı döngü (`bug-diagnosis-enforcement.md`).

---

## 2. Adım 2.2 Detayları — Çoklu Araç Plan Modu & Faz 0..5

### 2.1 Second Brain `/plan` Danışma (`consult_plan` + `verify_plan_completeness`)
1. `Tier 0` (1-2 dosyalık typo/CSS/bugfix) için atlanır.
2. `.mcp.json` içinde `second-brain-vault` varsa `consult_plan` çıktısı `.agent/plans/sb-consult-plan.json` olarak kaydedilir.
3. `PLAN.template.md` §1.1–§1.3 doldurulur, `verify_plan_completeness` çalıştırılır.
4. **3 Katmanlı Geri Yazım:** Vault'a yazılmaz; onaylı ADR / Playbook kural adayları yalnız `<repo-kök>/knowledge-base.md` dosyasına eklenir.
5. **Charter Kapanışı:** `charter_status: missing|partial` ise §1.1'e `CHARTER_ONAYI` eklenir.
6. **Knowledge Gaps & Acceptance Contract:** `CRITICAL`/`HIGH` boşluklarda 3-5 soru sorulur; onayda `archive_plan.py` `.agent/plans/acceptance-contract.json` üretir.

### 2.2 Mod A (`/seal-plan`) vs Mod B (`Proceed`)
- **Mod A (`/seal-plan`):** `archive_plan.py --plan <plan> --slug <slug> --seal-handoff --sprint-label "<Sprint>"` ile plan `docs/plans/` altına alınır, görevler `HANDOFF.md` §3 ve `KANBAN.md`'ye eklenir; **koda dokunulmaz**.
- **Mod B (`Proceed`):**
  - **Faz 0:** `archive_plan.py --plan <plan> --slug <slug>` (`plan_conflict_guard.py`, `UI-WIREFRAME-MISSING`, `E2E-STRATEGY-MISSING` denetimi), `HANDOFF.md` §3 + `SPRINT_PLAN.md`/`KANBAN.md`/`RELEASE_PLAN.md` güncellemesi; kardeş repo varsa `sync_sibling_handoff.py` (farklı dizindeyse `ASK_USER_PREFER_SIBLING_AGENT` sorulur).
  - **Faz 1:** `docs/specs/<kart-id>.feature` + `KANBAN.md` `Yapılıyor` (WIP ≤ 3).
  - **Faz 2 (Red Loop):** Seam testi yazılır ve **FAIL** kanıtlanır.
  - **Faz 3 (Green Loop):** Minimal geçiş kodu yazılır ve **PASS** kanıtlanır.
  - **Faz 4:** 5 katman + tema/skeleton bağlanır.
  - **Faz 5:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` (maks 2 tur iç onarım), PRD/API docs/`HANDOFF.md` güncellemesi, `archive_plan.py --walkthrough` ile mühürleme.
