# Otonom Öz-Doğrulama Refleksi (`--self-check`) ve Plan Ön-Uçuş Kapanış Sözleşmesi Uygulama Planı

> **Hedef Dal / Sürüm:** `main / v1.53.0` · **Tarih:** `2026-11-30`  
> **Standart:** `FAA AC 121-24C Dokümantasyon Standardı + /caveman`  
> **Görevlendirilen Skill'ler:** `council`, `karpathy-guidelines`, `musgoku`, `tdd`, `verify-last`, `code-review`, `smoke-test`  
> **Kullanılan MCP'ler:** `second-brain-vault` (`bootstrap`, `get_project_state`, `search`), `sequential-thinking`  
> **İlgili KANBAN Kartı:** `GSW-ARCH-006` / `GSW-FEAT-029` (Yeni Kart — Sprint 2)  
> **Desteklenen Ortamlar:** `Antigravity IDE`, `Antigravity CLI (agy)`, `Claude Code (claude)`, `OpenCode (opencode)`, `Genel Terminal / CLI`

---

## 1. [Goal Description] (Amaç & Kapsam)

Mevcut iş akışında kod ajanları `Proceed` veya tekil bir geliştirme/bugfix sonrasında işi tamamladığını beyan etmekte; ancak kullanıcı sonradan manuel `/verify-last` çalıştırdığında derleme/tip hataları (`tsc`/`mvn`), diff zemin ihlalleri (`@ts-ignore`, stub), belge/hafıza senkron sapmaları (`PROJECT_BRIEF.md`, `DB_MIGRATIONS.md`, `docs/APIs/`, `HANDOFF.md`) veya çalışma zamanı/kontrat kopuklukları (`smoke_runner.py`) ortaya çıkmaktadır.

**Kök Neden (Kod Tabanı Kanıtı):**
1. **Kapı Ayrışması:** `Proceed` Faz 4/5 yalnızca `run_all_gates.py` (varsayılan mod) çağırır. Oysa `run_all_gates.py` içinde:
   - `npx tsc --noEmit` hiç tanımlı değildir,
   - `diff_triage.py` (zemin ihlalleri: `@ts-ignore`, `eslint-disable`, `# noqa`, `SKIPPED_TEST`, `UNIMPLEMENTED_STUB`) hiç çağrılmaz,
   - `mvn test-compile` yalnızca `--include-slow`, `smoke_runner.py` yalnızca `--include-smoke` bayrağıyla çalışır.
2. **Aşırı Metin Kuralı vs. Ön-Uçuş Rehberliği Eksikliği:** Ajan 22 kural dosyasındaki yasakları akılda tutmaya zorlanmakta; bunun yerine kendi planında dokunacağı katmanların gerektirdiği somut 3-4 satırlık kapanış sözleşmesini görmemektedir.
3. **Sonradan Yamalama (Post-Hoc Patch) Algısı:** `/verify-last` içsel kapanış refleksi değil ayrı bir manuel komut olduğu için kullanıcıda *"ajanı mutlaka sonradan kontrol etmeliyim"* güvensizliği oluşmaktadır.

**Bu Değişiklik Neyi Başarır?**
- Kod ajanını yeni "yasak" duvarlarıyla baskılamadan, **tek bir kapsam-duyarlı deterministik motor (`run_all_gates.py --self-check`)** ve **plan anında türetilen 4 satırlık Ön-Uçuş Kapanış Sözleşmesi** ile eğitir/donatır.
- Ajan `Proceed` veya herhangi bir geliştirme kapanışında kullanıcıya *"bitti"* demeden önce bu motoru sessizce çalıştırır, bulguların kök nedenini içeride (en fazla 2 turluk bounded döngüde) onarır ve kullanıcıya **sıfır bulguyla** temiz sonuç sunar.
- `/verify-last` ile `Proceed` Faz 5 aynı deterministik çekirdeği paylaşır (sıfır drift).

```mermaid
flowchart LR
    P["/plan + archive_plan.py"] -->|"4 Satirlik On-Ucus Kapanis Sozlesmesi"| E["Proceed: Faz 1..3 (TDD + 5 Katman)"]
    E --> SC["Faz 4: Sessiz run_all_gates.py --self-check"]
    SC -->|"0 FAIL"| DONE["Kullaniciya Temiz Teslim & Onay"]
    SC -->|"FAIL + Remediation Hint (Tur <= 2)"| FIX["Ic Kok Neden Onarimi (Auto-Heal / fix-bug / tdd)"]
    FIX --> SC
    SC -->|"Tur > 2 veya >=8 Kod Dosyasi"| ESC["Doubt Isolation / Kullaniciya Seffaf Eskalasyon"]
```

### Kullanıcı Değer Önerisi & Kabul Kriterleri (Gherkin Senaryosu)
```gherkin
Feature: Otonom Öz-Doğrulama Refleksi (--self-check) ve Plan Ön-Uçuş Kapanış Sözleşmesi
  Scenario: Kod değişikliği sonrası tek komutla kapsam-duyarlı öz-doğrulama ve kök neden rehberliği
    Given projede TypeScript veya uygulama kodu dosyaları değişmiştir ve diff içinde bir zemin ihlali veya eksik senkron vardır
    When ajan "python .agent/skills/musgoku/scripts/run_all_gates.py --self-check --json" çalıştırır
    Then motor git diff kapsamını otomatik tespit ederek ilgili derleme, diff_triage, senkron ve smoke kapılarını koşar
    And her başarısız kapı için "root_cause_category", "target_skill" ve "remediation_hint" alanlarını deterministik üretir

  Scenario: Sadece doküman veya .agent kuralı değiştiğinde gereksiz ağır testlerin atlanması
    Given çalışma ağacında yalnızca ".agent/**" veya "*.md" dosyaları değişmiştir
    When ajan "python .agent/skills/musgoku/scripts/run_all_gates.py --self-check --json" çalıştırır
    Then ağır derleme (tsc/mvn) ve smoke testleri otomatik "SKIPPED" olarak raporlanır ve hızlı kural kapıları koşar

  Scenario: Plan arşivlenirken dokunulan katmanlardan Ön-Uçuş Kapanış Sözleşmesi türetilmesi
    Given bir planın "Proposed Changes" bölümünde DB migration, API endpoint ve UI bileşeni dosyaları yer almaktadır
    When "archive_plan.py" planı arşivler
    Then arşivlenen plana dokunulan katmanların zorunlu senkron hedeflerini ve "--self-check" komutunu içeren 4-5 satırlık Ön-Uçuş Kapanış Sözleşmesi otomatik işlenir
```

---

## 2. 🏛️ Council Deliberation & Alternatif Yaklaşımlar (3 Aşamalı Kör Hakemlik)

`council_ranker.py` ile 4 bağımsız hakem lensi (`Judge_Karpathy_Simplicity`, `Judge_QA_ZeroDefect`, `Judge_Agent_Autonomy_DX`, `Judge_Architecture_Maintainability`) üzerinden kör değerlendirme yürütüldü:

| Seçenek | Yaklaşım | Avantajlar (+) | Riskler / Dezavantajlar (-) | Ortalama Derece (1.00 en iyi) | 1.lik Oyu |
|---|---|---|---|:---:|:---:|
| **Option B (Kazanan)** | **Birleşik Kapsam-Duyarlı `--self-check` Motoru + Plan Ön-Uçuş Kapanış Sözleşmesi** | Tüm 4 bulgu tipini (derleme/tip, diff zemin, belge senkron, smoke) tek komutta yakalar; plan anında 4 satır rehberlik verir; kural şişkinliği yaratmaz; `Proceed` ↔ `/verify-last` sıfır drift. | ~250-300 satır Python + birim test + şablon/kural güncellemesi gerektirir. | **1.00** | **4/4** |
| **Option A (Elendi)** | **Saf Kural/Prompt Zorunluluğu (`AGENTS.md` + `development-workflow.md`)** | Kod değişikliği gerektirmez; hızlı eklenir. | LLM uzun bağlamda metin kurallarını unutur; `run_all_gates.py` içindeki eksik `tsc`/`diff_triage`/`smoke` boşluğunu kapatmaz; kural yorgunluğunu artırır. | **2.50** | 0/4 |
| **Option C (Elendi — Kısmi Sentez)** | **Her Görevde Zorunlu Bağımsız Hakem Alt-Ajan (Mandatory Reviewer Subagent)** | Fresh-context Doubt Isolation ile yüksek semantik kalite sağlar. | Her küçük/orta görevde yüksek gecikme ve token maliyeti üretir; rutin kodlamayı ağırlaştırır ve baskılayıcı hissettirir. | **2.50** | 0/4 |

- **Chairman Nihai Sentezi & Gerekçe:** **Option B** oybirliğiyle (4/4, `1.00`) seçildi. **Option C**'nin en değerli parçası olan *Doubt Isolation* ise rutin görevlere değil, yalnızca **koşullu güvenlik supabı** olarak eklendi: içsel onarım döngüsü 2 turda kapanmazsa veya tek seferde `>= 8` üretim kodu dosyası değişmişse bağımsız inceleme / şeffaf kullanıcı eskalasyonu devreye girer.
- **Birleşik Planlama Ekosistemi Bağlantısı:** `council` (Borda 4/4) → `PLAN.template.md` (Pre-Flight Sözleşme) → `KANBAN.md` (`GSW-FEAT-029`) → TDD Kırmızı-Yeşil (`test_self_check_gates.py`) → `run_all_gates.py --self-check` → `verify-last` Birleşik Çekirdek.

---

## 3. User Review Required (Kullanıcı İncelemesi & Kritik Kararlar)

> [!IMPORTANT]
> 1. **Geriye Dönük Uyumluluk:** `run_all_gates.py` mevcut varsayılan çağrısı (`python .agent/skills/musgoku/scripts/run_all_gates.py`) mevcut hızını ve davranışını korur; yeni kapsam-duyarlı tam denetim **`--self-check`** bayrağıyla aktif olur (ve `Proceed` Faz 4/5 + `/verify-last` + `commitx` varsayılan olarak `--self-check` kullanır).
> 2. **Sınırlı İç Onarım Döngüsü (Bounded Loop = Maks 2 Tur):** Ajan bulgu gördüğünde kullanıcıya göstermeden içeride kök neden onarımı yapar. Ancak sonsuz döngüye girmemek için **en fazla 2 tur** dener; 2. tur sonunda hâlâ kırık kapı varsa gizlemez, kök neden raporuyla şeffafça kullanıcıya döner.
> 3. **Dağıtım Senkronu:** `.agent/` altındaki değişiklikler onaylı icra sonunda `tests/run_all.py` + `scripts/sync_agy_global.py` + `delivery.py` ile doğrulanacaktır (hedef projelere dağıtım yalnız talep edilirse / `check_agents_parity.py` gereğince).
>
> **2-Modlu Onay Seçenekleri (Planı Nasıl İlerletelim?):**
> - **Seçenek A — Mühürle & Sıraya Al (`/seal-plan`):** Planı `docs/plans/` altına arşivler, `HANDOFF.md` §3 Gelecek Fazlar (`⬜ Bekliyor`) ve `KANBAN.md` `Bekliyor` sütununa işler; **kod yazmadan durur**.
> - **Seçenek B — Onayla & Hemen Başla (`Proceed`):** Faz 0 mühürlemesini yapıp hemen Faz 1 (TDD Kırmızı Test) ile uygulamaya başlar.

## 4. Open Questions (Açık Sorular)
Açık soru bulunmamaktadır; önceki turda tüm yön seçimleri (1-D karışık bulgular, 2-1 sessiz iç öz-doğrulama + sıfır bulgu teslim) netleştirilmiştir.

---

## 5. 📋 Sprint, HANDOFF & KANBAN Durumu (Deterministik Görev Kimlikleri)

| Görev ID (`[DOM]-[TIP]-[NO]`) | Mevcut Durum | Hedef Durum (Proceed Sonrası) | Kapsam / KANBAN Kartı |
|---|---|---|---|
| `GSW-FEAT-029` | `Bekliyor` | `Yapılıyor` (`HANDOFF.md` §3 + `KANBAN.md`) | `S2-19` · `run_all_gates.py --self-check` (git kapsam, `tsc`, `diff_triage`, `mvn`, `smoke`, kök neden rehberi) |
| `GSW-ARCH-006` | `Bekliyor` | `Yapılıyor` (`HANDOFF.md` §3 + `KANBAN.md`) | `S2-20` · `archive_plan.py` & `PLAN.template.md` Ön-Uçuş Kapanış Sözleşmesi + Kural/Skill Birleşik Refleks Senkronu |

### 5.1 🔗 Kardeş Uygulama (Cross-Repo) Etkisi & Yürütme Sahipliği
Tek Repo / Kardeş Uygulama Etkisi Yok (`skillSetWorks` tek gerçek kaynak dağıtım deposudur).

### 5.2 🛡️ Ön-Mühürleme Çakışma, Tekrar ve Sıralı Plan Ezme Matrisi (Pre-Seal Conflict Check)
| Hedef / Yüzey | Sınıflandırma | İlgili Canlı Dosya / Bekleyen Plan | Alınacak Önlem |
|---|---|---|---|
| `.agent/skills/musgoku/scripts/run_all_gates.py` | `ENRICHED_SUPERSET` | Canlı dosya (287 satır) | `[MODIFY]` — Mevcut `run_gates()` imzasını koruyarak opsiyonel `self_check: bool = False` eklenir. |
| `.agent/skills/musgoku/scripts/archive_plan.py` | `ENRICHED_SUPERSET` | Canlı dosya (446 satır) | `[MODIFY]` — Mevcut arşiv/mühürleme akışını bozmadan `derive_verification_contract()` enjeksiyonu eklenir. |
| `tests/test_self_check_gates.py` | `NEW_CLEAN` | Yeni test paketi | `[NEW]` — `tests/run_all.py` listesine eklenir. |

---

## 6. 🏗️ 5 Katmanlı Dikey Dilim Mimarisi (Full-Stack Vertical Slice)

| Katman | Yapılacak İşlem / Değişiklik | İlgili Dosya / Şema |
|---|---|---|
| **1. DB / Şema / Migration** | Kapsam dışı (Skillset CLI & kural dağıtım deposu — veritabanı yok) | `—` |
| **2. Çekirdek Motor (Backend/CLI)** | `run_all_gates.py --self-check`: git kapsam analizi (`detect_changed_scope`), `diff_triage.py` zemin koruma, `npx tsc --noEmit`, `mvn test-compile`, `smoke_runner.py`, kök neden onarım haritası (`REMEDIATION_HINTS`). `archive_plan.py`: `derive_verification_contract()` + otomatik enjeksiyon. | `.agent/skills/musgoku/scripts/run_all_gates.py`, `.agent/skills/musgoku/scripts/archive_plan.py` |
| **3. Kural & Şablon Sözleşmesi (API/Kontrat)** | `PLAN.template.md` (§8 Ön-Uçuş Kapanış Sözleşmesi & Faz 4 `--self-check`), `development-workflow.md` (Sessiz İç Öz-Doğrulama Refleksi + maks 2 tur bounded döngü + Doubt Isolation supabı), `AGENTS.md`, `skill-trigger-routing.md`, `verify-last/SKILL.md`, `musgoku/SKILL.md`, `commitx/SKILL.md`. | `.agent/templates/PLAN.template.md`, `.agent/rules/development-workflow.md`, `.agent/AGENTS.md`, `.agent/rules/skill-trigger-routing.md`, `.agent/skills/verify-last/SKILL.md`, `.agent/skills/musgoku/SKILL.md`, `.agent/skills/commitx/SKILL.md` |
| **4. Regresyon & Sözleşme Testleri** | `tests/test_self_check_gates.py` (kapsam tespiti, floor ihlali, `doc_only` skip, kök neden rehberi, plan kapanış sözleşmesi türetimi) + `tests/run_all.py` kaydı + `test_skill_contracts`. | `tests/test_self_check_gates.py`, `tests/run_all.py` |
| **5. Yaşatma & Dağıtım Döngüsü** | `PROJECT_BRIEF.md`, `knowledge-base.md` (Council kararı), `HANDOFF.md`, `docs/KULLANICI_TEST_REHBERI.md` (yeni senaryo 3.57), `scripts/generate_skills_catalog.py` / `scripts/sync_agy_global.py` senkronu. | `PROJECT_BRIEF.md`, `knowledge-base.md`, `HANDOFF.md`, `docs/KULLANICI_TEST_REHBERI.md` |

---

## 7. 🎨 Tema ve Bileşen İskeleti Sözleşmesi
Salt Backend / CLI & Skillset Deposu — UI Kapsam Dışı.

### 7.1 🖼️ UI/UX Ön-Tasarım Önizlemesi
`Tier 0: Salt Backend / CLI — UI Kapsam Dışı`

---

## 8. 🧪 TDD Kırmızı-Yeşil Dikiş Noktaları (Seams) ve Sıralı İcra Fazları (FAA AC 121-24C)

### 📌 Faz 0: Onay Sonrası Mühürleme (Koda Dokunmadan Önce Zorunlu)
1. **[Adım 1 - Planı Arşivle & Çakışma Kalkanını Koştur]:** `python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan-yolu> --slug autonomous-self-check-verify-last` -> **Beklenen Çıktı:** `plan_conflict_guard.py` temiz geçer ve `[ARCHIVED] docs/plans/plan_autonomous-self-check-verify-last_<timestamp>.md` basılır.
2. **[Adım 2 - `HANDOFF.md` §3 ve `KANBAN.md` Güncelle]:** `GSW-FEAT-029` ve `GSW-ARCH-006` görevlerini arşivli plan referansıyla `HANDOFF.md` §3 canlı panosuna ve `KANBAN.md` `Yapılıyor` sütununa işle -> **Beklenen Çıktı:** `python .agent/skills/musgoku/scripts/check_handoff.py` `0 hata` döner.

### 🔴 Faz 1: Dikiş Noktası & Kırmızı Test (Red Loop)
1. **[Adım 1 - `tests/test_self_check_gates.py` Yaz & Kırmızı Kanıtla]:** Aşağıdaki dikiş noktalarını (`seam`) test eden `tests/test_self_check_gates.py` dosyasını yaz ve `python tests/test_self_check_gates.py` çalıştır:
   - `run_all_gates.detect_changed_scope(root)` (`doc_only`, `ts_changed`, `java_changed`, `app_code_changed`, `db_changed`, `api_changed`, `ui_changed` sınıflandırması)
   - `run_all_gates.run_gates(root, self_check=True)` → git diff içinde `@ts-ignore` / `UNIMPLEMENTED_STUB` varsa `FAIL` + `root_cause_category == "FLOOR_VIOLATION"` + `remediation_hint`
   - `run_all_gates.run_gates(root, self_check=True)` → `doc_only` değişiklikte `tsc`, `mvn`, `smoke` kapılarının `SKIPPED` olması
   - `run_all_gates.run_gates(root, self_check=True)` → `HANDOFF.md` eksik/bayat olduğunda `root_cause_category == "DOC_SYNC"` ve `target_skill == "auto-heal"` dönmesi
   - `archive_plan.derive_verification_contract(plan_text)` → DB + API + UI dosyaları olan plandan doğru 4 satırlık Kapanış Sözleşmesi türetmesi ve doc-only planda ağır kapıları dışlaması
   -> **Beklenen Çıktı:** Fonksiyonlar henüz yazılmadığı için testler **KIRMIZI (FAIL / ImportError / AttributeError)** verir.

### 🟢 Faz 2: Minimal Geçiş Kodu (Green Loop)
1. **[Adım 1 - `run_all_gates.py` `--self-check` Motorunu Uygula]:** `.agent/skills/musgoku/scripts/run_all_gates.py` içine `detect_changed_scope()`, `REMEDIATION_HINTS`, `diff_triage.py` zemin koruma kapısı, kapsam-duyarlı `npx tsc --noEmit` / `mvn -B test-compile` / `smoke_runner.py --scope last --mode auto` ve `--self-check` CLI bayrağını ekle -> **Beklenen Çıktı:** `python tests/test_self_check_gates.py` içindeki `run_all_gates` testleri **YEŞİL (PASS)** olur.
2. **[Adım 2 - `archive_plan.py` Ön-Uçuş Kapanış Sözleşmesini Uygula]:** `.agent/skills/musgoku/scripts/archive_plan.py` içine `derive_verification_contract()` ve `_inject_verification_contract()` ekle -> **Beklenen Çıktı:** `python tests/test_self_check_gates.py` tüm testlerde **YEŞİL (PASS)** döner.

### 🧩 Faz 3: Kural, Şablon ve Skill Refleks Entegrasyonu (Sıfır Drift)
1. **[Adım 1 - Şablon ve Kural Senkronu]:** `PLAN.template.md`, `development-workflow.md`, `AGENTS.md`, `skill-trigger-routing.md`, `verify-last/SKILL.md`, `musgoku/SKILL.md` ve `commitx/SKILL.md` dosyalarını `--self-check` birleşik çekirdeğine ve sessiz maks-2-tur iç onarım refleksine bağla (yeni uzun yasak paragrafları yazmadan, mevcut dağınık satırları sadeleştirerek) -> **Beklenen Çıktı:** `python .agent/skills/musgoku/scripts/rules_gates.py --strict` ve `test_skill_contracts` `[OK]` döner.
2. **[Adım 2 - Test Runner & Katalog/Plugin Senkronu]:** `tests/run_all.py` içine `Test Self Check Gates` ekle; `python scripts/generate_skills_catalog.py` çalıştır -> **Beklenen Çıktı:** Katalog ve 41 test paketi senkronize olur.

### 🧹 Faz 4: Refactor, Öz-Doğrulama & Kapanış
1. **[Adım 1 - Öz-Doğrulama & Tam Regresyon]:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` ve `python tests/run_all.py` çalıştır -> **Beklenen Çıktı:** Tüm kapılar `[OK]` (0 başarısız) ve 41/41 test paketi PASS.
2. **[Adım 2 - Yaşayan Belgeler & Walkthrough Arşivi]:** `knowledge-base.md` (Council kararı), `PROJECT_BRIEF.md`, `docs/KULLANICI_TEST_REHBERI.md` (3.57), `HANDOFF.md` ve `KANBAN.md` güncelle; `walkthrough.md` özetini `archive_plan.py --walkthrough` ile mühürle -> **Beklenen Çıktı:** `run_all_gates.py --self-check` tekrar `0 FAIL` döner ve commit onayına hazır hale gelir.

---

## 9. Proposed Changes (Önerilen Dosya Değişiklikleri)

### Birleşik Öz-Doğrulama Motoru & Plan Ön-Uçuş Sözleşmesi
#### [MODIFY] `.agent/skills/musgoku/scripts/run_all_gates.py`
- `detect_changed_scope(root: Path) -> Dict[str, Any]` eklenir (`git status --porcelain` üzerinden değişen dosya listesi, `doc_only`, `ts_changed`, `java_changed`, `app_code_changed`, `db_changed`, `api_changed`, `ui_changed`, `code_file_count`).
- `REMEDIATION_HINTS` sözlüğü eklenir: Her kapı adı için `root_cause_category` (`BUILD_TYPE` | `FLOOR_VIOLATION` | `DOC_SYNC` | `UI_CRAFT` | `RUNTIME_SMOKE` | `PROCESS_CONTRACT`), `target_skill` (`fix-bug`, `tdd`, `auto-heal`, `db-migration-enforcement`, `ui-polish`) ve tek satırlık kök neden onarım yönlendirmesi eklenir.
- `run_gates(root, include_slow=False, include_smoke=False, self_check=False)` güncellenir:
  - `self_check=True` olduğunda:
    1. **Diff Zemin Koruması (`diff_triage.py`):** `git diff HEAD` üzerinde yeni `+` satırlarında `@ts-ignore`, `eslint-disable`, `# noqa`, `SKIPPED_TEST`, `UNIMPLEMENTED_STUB` yakalar (test fixture ve `diff_triage.py` hariç).
    2. **TypeScript Tip Kontrolü (`npx tsc --noEmit`):** Yalnız `ts_changed` ve `tsconfig.json` varsa koşar; aksi halde `SKIPPED`.
    3. **Java Derleme (`mvn -B test-compile`):** Yalnız `java_changed` ve `pom.xml` varsa koşar; aksi halde `SKIPPED`.
    4. **Etki-Odaklı Smoke (`smoke_runner.py --scope last --mode auto`):** Yalnız `app_code_changed` varsa koşar; `doc_only` ise `SKIPPED`.
  - JSON ve konsol çıktısına `scope`, `doubt_isolation_recommended` (`code_file_count >= 8`), ve `FAIL` kapıları için `remediation_hint` + `target_skill` eklenir.

#### [MODIFY] `.agent/skills/musgoku/scripts/archive_plan.py`
- `derive_verification_contract(plan_text: str) -> Dict[str, Any]` eklenir: Plandaki `[NEW]`/`[MODIFY]`/`[DELETE]` dosya yollarını analiz edip dokunulan katmanları, zorunlu senkron dosyalarını (`DB_MIGRATIONS.md`, `PROJECT_BRIEF.md`, `docs/APIs/`, `DESIGN.md`, `HANDOFF.md`, `docs/KULLANICI_TEST_REHBERI.md`) ve kesin kapanış komutunu (`run_all_gates.py --self-check`) deterministik üretir.
- `_inject_verification_contract(content: str, contract: dict) -> str` eklenir ve `archive_plan()` içinde plana 4-5 satırlık kompakt **Pre-Flight Kapanış Sözleşmesi** bloğu olarak enjekte edilir (idempotent).

---

### Kural, Şablon ve Skill Refleks Senkronu (Baskılamadan Eğiten Sadeleştirme)
#### [MODIFY] `.agent/templates/PLAN.template.md`
- Faz 4 kapanış komutunu `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` olarak günceller ve kompakt `### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract)` tablosu ekler.

#### [MODIFY] `.agent/rules/development-workflow.md`
- `Proceed` Faz 5 (Adım 2.2) ve Adım 4'te sessiz **Öz-Doğrulama Refleksi** tanımlanır:
  - Kod değişikliği kapanışında kullanıcıya "bitti" demeden önce `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` çalıştırılır.
  - Bulgu varsa ajan ara onay sormadan `remediation_hint` + `target_skill` yönlendirmesiyle kök nedeni içeride onarır (maks 2 tur).
  - 2 turda kapanmazsa veya `doubt_isolation_recommended == true` (`>= 8` kod dosyası) ise şeffaf eskalasyon / bağımsız `code-review` devreye girer.

#### [MODIFY] `.agent/AGENTS.md`
- §2 Madde 1 ve §4 Otonom Bağlamsal Tetikleme satırına tek cümlelik `run_all_gates.py --self-check` içsel kapanış refleksi işlenir.

#### [MODIFY] `.agent/rules/skill-trigger-routing.md`
- §0 Otonom Tetikleme Tablosuna **"Geliştirme / `Proceed` Kapanışı"** satırı eklenir (`run_all_gates.py --self-check` + içsel kök neden onarımı).

#### [MODIFY] `.agent/skills/verify-last/SKILL.md`
- Aşama 1 doğrudan `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` komutuna bağlanır (sıfır drift); `/verify-last` artık `Proceed` içi otomatik refleksin manuel/ikinci-göz denetim arayüzü olarak konumlandırılır.

#### [MODIFY] `.agent/skills/musgoku/SKILL.md` & `.agent/skills/commitx/SKILL.md`
- `musgoku/SKILL.md` Always-On bölümüne 2 satırlık öz-doğrulama refleksi, `commitx/SKILL.md` Aşama 1'e `--self-check` seçeneği işlenir.

---

### Test ve Yaşatma Katmanı
#### [NEW] `tests/test_self_check_gates.py`
- `detect_changed_scope`, `diff_triage` floor yakalama, `doc_only` skip, `DOC_SYNC` remediation hint, `doubt_isolation_recommended` eşiği ve `archive_plan.derive_verification_contract` birim & entegrasyon testleri.

#### [MODIFY] `tests/run_all.py`
- `("Test Self Check Gates", HERE / "test_self_check_gates.py")` eklenir.

#### [MODIFY] `PROJECT_BRIEF.md`, `knowledge-base.md`, `HANDOFF.md`, `KANBAN.md`, `docs/KULLANICI_TEST_REHBERI.md`
- Council kararı `knowledge-base.md`'ye işlenir; `PROJECT_BRIEF.md` motor açıklaması ve `docs/KULLANICI_TEST_REHBERI.md` 3.57 doğrulama senaryosu güncellenir.

---

## 10. Verification Plan (Doğrulama Planı)

### Automated Tests (Otomasyon Testleri)
```bash
# 1. Yeni birim & entegrasyon testleri (Faz 1 Kırmızı -> Faz 2 Yeşil)
python tests/test_self_check_gates.py

# 2. Yeni birleşik öz-doğrulama motorunun kendi deposu üzerinde doğrulanması
python .agent/skills/musgoku/scripts/run_all_gates.py --self-check

# 3. Skill sözleşme ve kural kapıları
python .agent/skills/musgoku/scripts/rules_gates.py --strict
python tests/test_check_handoff.py

# 4. Tam regresyon paketi (41/41 paket)
python tests/run_all.py
```

### Manual Verification (Kullanıcı Doğrulama Adımları — FAA AC 121-24C Standardı)
1. **[Adım 1 - `--self-check` JSON Çıktısı Doğrulama]:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check --json` çalıştır -> **Beklenen Çıktı:** `scope` bloğu, `failed_count: 0`, `doc_only` iken ağır derleme/smoke kapılarının `SKIPPED` olduğu görülür.
2. **[Adım 2 - Kök Neden Rehberi Kontrolü]:** Geçici bir dosyada `@ts-ignore` içeren diff veya eksik `HANDOFF` senaryosuyla `python tests/test_self_check_gates.py` çalıştır -> **Beklenen Çıktı:** `FLOOR_VIOLATION` / `DOC_SYNC`, `target_skill` ve `remediation_hint` alanlarının eksiksiz üretildiği görülür.
3. **[Adım 3 - Plan Ön-Uçuş Sözleşmesi Kontrolü]:** Arşivlenen plan dosyasında (`docs/plans/plan_autonomous-self-check-verify-last_*.md`) `Ön-Uçuş Kapanış Sözleşmesi` bloğunun otomatik oluştuğunu açıp kontrol et -> **Beklenen Çıktı:** Dokunulan katmanlar, senkron hedefleri ve `--self-check` komutu tek kompakt tabloda görünür.

---

## 11. 🚨 Ditching & Emergency Exit (Plan Geri Dönüş ve Acil Durum Tablosu)

| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |
|---|---|---|
| `run_all_gates.py --self-check` içinde `diff_triage.py` test fixture dosyalarında yanlış pozitif veriyor | Test dosyaları veya `diff_triage.py`'nin kendi regex tanımı taramaya girmiştir | `run_all_gates.py` içinde `diff_triage` çalıştırılırken `tests/` fixture yolları ve `diff_triage.py` kendisi hariç tutulur; `python tests/test_self_check_gates.py` tekrar koşulur. |
| `npx tsc --noEmit` Windows'ta `FileNotFoundError` veya timeout veriyor | `npx` yerine `npx.cmd` gereklidir veya `node_modules/.bin/tsc` eksiktir | `shutil.which("npx") or shutil.which("npx.cmd")` ile çözümle, bulunamazsa sessiz PASS yerine dürüstçe `SKIPPED (tsc aracı bulunamadı)` raporla. |
| `tests/check_agents_parity.py` hedef projelerde `.agent/AGENTS.md` farkı bildiriyor | Kaynak `.agent/AGENTS.md` güncellendi ama hedef repolara dağıtılmadı | Değişiklikler onaylandıktan sonra `python delivery.py` ve `python scripts/sync_agy_global.py` ile senkronize et. |
| İçsel onarım döngüsü 2 turda kapanmıyor | Kök neden ortam/yetki kaynaklı veya çok katmanlıdır | 2. tur sonunda döngüyü durdur; kırık kapı çıktısını ve `remediation_hint` detayını kullanıcıya şeffafça sun (sessiz geçme yok). |
