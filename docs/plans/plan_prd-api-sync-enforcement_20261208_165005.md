# PRD ve API Dokümantasyonu Senkronizasyon Zorunluluğu & Çoklu-Stack Kapısı Uygulama Planı

> **Hedef Dal / Sürüm:** `main / next-minor` · **Tarih:** `2026-12-08`  
> **Standart:** `FAA AC 121-24C Dokümantasyon Standardı + /caveman`  
> **Görevlendirilen Skill'ler:** `musgoku`, `tdd`, `council`, `karpathy-guidelines`  
> **Kullanılan MCP'ler:** `second-brain-vault` (`ask_decision`, `consult_plan`, `verify_plan_completeness` -> `SOLID_E2E`), `sequential-thinking`  
> **İlgili Görev Kimlikleri:** `SSW-FEAT-042` (PRD Senkron Kapısı & Kurallar), `SSW-FIX-043` (`check_api_docs.py` Çoklu-Stack & E3 Düzeltmesi)  
> **Desteklenen Ortamlar:** `Antigravity IDE`, `Antigravity CLI (agy)`, `Claude Code (claude)`, `OpenCode (opencode)`, `Genel Terminal / CLI`

---

## 1. [Goal Description] (Amaç & Kapsam)

Plan uygulama, sprint kapanışı veya anlamlı özellik/API geliştirmeleri sonrasında projelerin PRD (`PRODUCT.md` / `docs/**/*prd*.md`) ve API dokümantasyonu (`docs/APIs/`) dosyaları güncellenmeden teslimat tamamlanabiliyor.

### Tespit Edilen Kök Nedenler
1. **PRD Senkronizasyon Eksikliği:**
   - [AGENTS.md §2](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/AGENTS.md#L73-L94), [development-workflow.md Adım 2.2 Faz 5](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/rules/development-workflow.md#L172) ve [sprint-delivery-workflow.md §2.5](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/rules/sprint-delivery-workflow.md#L145-L171) kapanış adımlarında PRD güncelleme zorunluluğu yok (yalnızca §2.4 "sprint ortası major değişiklik" için tanımlı).
   - [archive_plan.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/archive_plan.py#L502-L505) Ön-Uçuş Kapanış Sözleşmesine uygulama kodu planlarında `PRODUCT.md` / PRD eklemiyor.
   - [run_all_gates.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/run_all_gates.py#L428-L444) içinde ölçülebilir PRD senkron kapısı yok ([verify_prd_auditor.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/verify-prd/scripts/verify_prd_auditor.py) yalnızca tek yönlü PRD -> kod kontrolü yapıyor).
2. **API Dokümantasyon Kapısı Körlüğü ([check_api_docs.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/check_api_docs.py)):**
   - **Stack Körlüğü:** Yalnızca Java Spring (`src/main/java`), Next.js App Router (`app/api/**/route.*`) ve FastAPI (`app/`, `routers/`, `src/api/`) taranıyor; **Supabase Edge Functions, Express/Fastify/Hono, NestJS, Next.js Pages Router, Flask/Django** ve `*Resource.java`/`*Endpoint.java` sessizce `0 endpoint -> exit 0 (SKIPPED)` dönüyor.
   - **`E3` Erken Dönüş Bug'ı:** `check_git_diff_api_drift()` [satır 533](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/check_api_docs.py#L533)'te çağrıldığı için [satır 507](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/check_api_docs.py#L507) erken return bloğundan geçemiyor; desteklenmeyen stack'te veya yeni/güncellenen route dosyasında `E3` hiç tetiklenmiyor.
   - **Commit Sonrası Körlük:** Sadece uncommitted `git status --porcelain` okuyor; commit sonrası (`--since HEAD~1`) sapmayı yakalamıyor.

### Hedef Mimari Akışı

```mermaid
flowchart LR
    Plan["Plan Onayı (archive_plan.py)"] -->|"Ön-Uçuş Sözleşmesi: PRD + docs/APIs"| Dev["Geliştirme / Sprint"]
    Dev -->|"Faz 5 Kapanış"| Gates["run_all_gates.py --self-check"]
    Gates --> PRD["check_prd_sync.py (E1/E2/W1/W2)"]
    Gates --> API["check_api_docs.py (Multi-Stack + E3 fix)"]
    Gates --> Sprint["sprint_auditor.py (/verify-sprint)"]
    PRD -->|"FAIL -> auto-heal"| Sync["PRODUCT.md / docs/*-prd.md + docs/APIs/ Güncel"]
    API -->|"FAIL -> auto-heal"| Sync
```

### Kullanıcı Değer Önerisi & Kabul Kriterleri (Gherkin Senaryosu)
```gherkin
Feature: PRD ve API Dokümantasyonu Zorunlu Senkronizasyon Kapıları

  Scenario: Yeni özellik, plan veya sprint teslimatında PRD güncellenmezse kapı engeller
    Given projede PRODUCT.md (veya docs/*-prd.md) dosyası mevcuttur
    When ajan yeni bir üretim kodu dosyası (src/app/supabase) ekler veya KANBAN kartını Yapıldı sütununa taşır veya docs/plans/plan_*.md arşivler
    And PRD dosyalarında değişiklik yapmaz ve muafiyet etiketi belirtmez
    Then check_prd_sync.py E1 hatasıyla exit 1 döner
    And run_all_gates.py --self-check kapanışı bloke eder

  Scenario: Küçük bugfix veya muafiyetli refactor'da false-positive oluşmaz
    Given projede PRODUCT.md mevcuttur
    When ajan yalnızca mevcut 1-2 dosyada bugfix yapar ve yeni özellik/kart kapanışı yoktur
    Then check_prd_sync.py exit 0 döner

  Scenario: Supabase Edge Function, Express, NestJS veya Next.js Pages Router eklendiğinde docs/APIs zorunlu olur
    Given projede supabase/functions/send-mail/index.ts veya src/routes/orders.ts veya src/users/users.controller.ts veya pages/api/health.ts değişir
    When check_api_docs.py çalıştırılır
    Then endpoint otomatik keşfedilir
    And docs/APIs/ güncellenmediyse E1/E2/E3 ile exit 1 döner
    And docs/APIs/ güncellendiğinde exit 0 döner

  Scenario: Erken dönüş bug'ı kapatılır ve commit sonrası sapma --since ile yakalanır
    Given regex ile parse edilemeyen bir route dosyası (routes/custom.ts) değişir veya route/özellik değişikliği commit edilmiştir
    When check_api_docs.py (veya --since HEAD~1) ve check_prd_sync.py --since HEAD~1 çalıştırılır
    Then her iki kapı da ilgili sapmayı E3/E1 olarak yakalar ve exit 1 döner
```

### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar & Düşük Güvenli Varsayımlar
- **Kural Sayısı & Kapı Yerleşimi (`[Varsayım]` — geri dönüş: `easy`):** `check_prd_sync.py` ayrı 23. kural dosyası açmak yerine mevcut `sprint-delivery-workflow.md` front-matter `kapi:` listesine 3. ölçülebilir kapı olarak eklenecek (`len(rules) == 22` korunur, `AGENTS.md` 24 KB bütçesi güvende kalır).
- **Hedef Projelere Dağıtım (`[Varsayım]` — geri dönüş: `easy`):** Önce `skillSetWorks/.agent/` kaynağı güncellenip tüm regresyon testleriyle doğrulanacak. `tests/check_agents_parity.py` hedef projelerdeki `.agent/AGENTS.md` paritesini denetlediğinden, hedef projelere `python delivery.py` dağıtımı **onayınla** yürütülecektir.
- *(Not: `consult_plan` çıktısında otomatik eşleşen `payments-billing` playbook'u bu meta-tooling göreviyle ilgisiz olduğu için uygulanmayacaktır.)*

### 🧭 1.2 Mimari Karar Özeti (`[SB-Karar]` · `[SB-Çatışma]` · `[Varsayım]`)
| Alan / Soru | Alınan Karar | Kaynak Etiketi & Kanıt | Geri Dönüş Maliyeti |
|---|---|---|---|
| Dokümantasyon-Kod Disiplini | Özellik/API/sprint teslimatında PRD ve `docs/APIs/` aynı oturumda güncellenir | `[SB-Karar]` (`projects/_STANDARTLAR/decisions/dokumantasyon-once-kod-sonra.md`) | `easy` |
| Runtime & Bağımlılıklar | Pure Python 3.11+ stdlib, `$0` harici bağımlılık | `[SB-Karar]` (`skillSetWorks` Charter, Tier 0) | `easy` |
| PRD Kapısı Kural Bağlantısı | `sprint-delivery-workflow.md` içine 3. `kapi:` girişi (Option B) | `[Varsayım]` (22 kural sabit + kompakt `AGENTS.md`) | `easy` |
| E3 Git-Diff Konumu | `check_git_diff_api_drift()` erken dönüş (satır 507) **öncesine** taşınır + `--since` eklenir | `[Varsayım]` (kök neden onarımı) | `easy` |

### ⏸️ 1.3 Kapsam Dışı Bırakılanlar, Bilinçli Teknik Borç & Ölçek Tetikleyicileri (`Seam` + `Trigger`)
| Ertelenen Özellik / Bilinçli Borç | Koruyucu Mimari Dikiş (`Seam`) | Yükseltme Eşiği (`Upgrade Trigger`) |
|---|---|---|
| AST tabanlı alan-seviyesi (field-level) Request/Response şema diff | `check_api_docs.py` içinde `scan_multi_stack_routes` + `check_git_diff_api_drift` modüler ayrımı | Dosya-diff (`E3`) yetersiz kalıp 3+ projede payload sözleşme sapması kaçarsa |
| PRD metninin LLM ile semantik kalite puanlaması | `check_prd_sync.py` deterministik `check(root, since=...)` arayüzü | Deterministik diff + `verify_prd_auditor.py` dışında anlamsal drift denetimi gerekirse |
| Go / Ruby / C# framework spesifik AST endpoint çıkarıcıları | `scan_multi_stack_routes(root)` genişletilebilir tarayıcı kayıtları + genel `E3` route diff | Bu dillerde aktif hedef proje sayısı >= 1 olduğunda |

### 🎯 1.4 E2E Stratejik Değerlendirme (Hedef Kullanım, Best-Practice Eksikleri, Vizyon, Tema & Maliyet)

#### 1.4.1 Bundan Sonra Kullanım Kararı (Target Operating Model / Next-State)
- **As-Is -> To-Be:** Plan onaylanıp `archive_plan.py` ile arşivlendiğinde Ön-Uçuş Kapanış Sözleşmesi uygulama kodu içeren her plana `PRODUCT.md` (veya `docs/*-prd.md`) ve API içeren (Supabase Edge dahil) her plana `docs/APIs/` senkron zorunluluğunu işler. Faz 5'te `run_all_gates.py --self-check` koşulduğunda `check_prd_sync.py` ve `check_api_docs.py` eksiklikleri `auto-heal` ipucuyla yakalar; `/verify-sprint` (`sprint_auditor.py`) ve `AGENTS.md §2` Devir Raporu bunu şeffafça raporlar.
- **Eski Akış / Geriye Dönük Uyum:** `check_api_docs.py` mevcut arayüzü (`--root`, `--json`, `--verbose`, `E1-E5`, `W1-W3`) %100 korunur. `delivery.py` hedef projelerin `.agent/` klasörlerini güncellediğinde yeni kapı otomatik devreye girer.

#### 1.4.2 Proaktif Best-Practice Eksik Tespiti (Gap Discovery)
| Tespit Edilen Eksik / Kör Nokta | Karar | Gerekçe / Bağlantı |
|---|---|---|
| Küçük bugfix / CSS rötuşlarında PRD kapısının false-positive üretmesi | `Plana Dahil (Must-Have)` | Yalnız yeni üretim dosyası ekleme (`A`/`??`), plan/walkthrough arşivi veya `Yapıldı` kart geçişi `E1` üretir; mevcut 1-2 dosya düzenlemesi temiz geçer, bilinçli muafiyet `[PRD-NO-CHANGE: <neden>]` desteklenir |
| `docs/api/` (küçük harf) veya `openapi.yaml` kullanan projelerde yanlış `E2` | `Plana Dahil (Must-Have)` | `docs/APIs/` birincil kalır, `docs/api/` ve kök/docs `openapi.yaml`/`openapi.json` da geçerli doküman kaynağı olarak tanınır |
| Commit sonrası `/verify-last` denetiminde working tree temiz olduğu için `E3`/`E1` kaçırması | `Plana Dahil (Must-Have)` | Hem `check_api_docs.py` hem `check_prd_sync.py` için `--since <git-ref>` desteği eklenir |
| PRD dosyası olmayan (meta-tooling / ufak script) repoların kırılması | `Plana Dahil (Must-Have)` | Projede PRD yoksa `check_prd_sync.py` temiz `[SKIPPED]` (exit 0) döner |

#### 1.4.3 Proje Vizyonu & Tema Uyumu (`PRODUCT.md` + `DESIGN.md`)
- **Vizyon Uyumu:** `skillSetWorks` anayasasının temel ilkesi *"ölçülemeyen kural ölü kuraldır"* (`sprint-delivery-workflow.md §0`). Bu değişiklik PRD ve API dokümantasyonunu deterministik ölçülebilir kapılara bağlar.
- **Tema & Tasarım Dili Bütünlüğü:** `Tier 0 / UI Kapsam Dışı` (yalnızca Python CLI kapı scriptleri ve `.agent/` kural dosyaları).

#### 1.4.4 Maliyet & Bütçe Değerlendirmesi (FinOps / Cost Impact)
| Maliyet Boyutu | Mevcut / Planlanan Etki | Bütçe / Charter Uyumu | Maliyet Eşiği (`Cost Trigger`) |
|---|---|---|---|
| **Altyapı / Cloud / Harici API** | `$0` — Pure Python stdlib + yerel `git` CLI | Charter `$0` bütçesine %100 uyumlu | Yok |
| **Operasyon & Bakım Yükü** | Düşük — `run_all_gates.py` paralel havuzda ~30–50ms ek süre; `AGENTS.md` ~16.8 KB (< 24 KB limit) | Düşük | `AGENTS.md` > 22 KB olursa alt referansa ayırma |

---

## 2. 🏛️ Council Deliberation & Alternatif Yaklaşımlar

| Seçenek | Yaklaşım | Avantajlar (+) | Riskler / Dezavantajlar (-) | Borda Puanı |
|---|---|---|---|:---:|
| **Option A (Yeni 23. Kural Dosyası)** | `.agent/rules/prd-sync-enforcement.md` + `check_prd_sync.py` | PRD senkronu ayrı kural dosyasında bağımsız durur | Kural sayısı 22->23 büyür, `test_rule_gates.py` sabit sayısı ve plugin referans listesi artar | 1.8 |
| **Option B (Yalın — Mevcut Kurala Kapı Ekleme)** | `sprint-delivery-workflow.md` front-matter'ına 3. `kapi:` (`check_prd_sync.py`) + `§6.3 PRD Senkronizasyonu` | Sıfır dosya patlaması, 22 kural sabit, `rules_gates.py --emit-table` ile tabloda ayrı satır çıkar, `AGENTS.md` kompakt kalır | PRD kuralını dosya adıyla arayan için `AGENTS.md §0.1` lookup satırı gerekir (plana dahil) | **2.8** |

- **Seçilen Yol & Gerekçe:** **Option B** seçildi. `sprint-delivery-workflow.md` halihazırda hem `check_sprint_board.py` hem `check_user_guide.py` teslimat kapılarını barındırır; `check_prd_sync.py` de sprint/plan teslimat kapısının doğal üçüncü parçasıdır.
- **Birleşik Planlama Ekosistemi Bağlantısı:** Şartname/PRD (`doc-coauthoring`) → Plan & Ön-Uçuş Sözleşmesi (`archive_plan.py`) → TDD (`tests/test_prd_and_api_sync.py`) → Öz-Doğrulama & Sprint Denetimi (`run_all_gates.py --self-check` + `sprint_auditor.py`).

---

## 3. User Review Required (Kullanıcı İncelemesi & Kritik Kararlar)

> [!IMPORTANT]
> 1. **Kural Yerleşimi (Option B):** `check_prd_sync.py` ayrı 23. kural dosyası yerine `sprint-delivery-workflow.md` kapı listesine 3. ölçülebilir kapı olarak eklenecek (tabloda kendi satırıyla görünür, `AGENTS.md` 24 KB sınırında kalır).
> 2. **Hedef Projelere Dağıtım (`delivery.py`):** Önce `skillSetWorks/.agent/` kaynağı güncellenip test edilecek; `check_agents_parity.py` hedef projelerle parite farkı göstereceği için, tüm testler geçtikten sonra `python delivery.py` ile aktif projelere dağıtım yapmamı ister misin, yoksa sadece `skillSetWorks` içinde mi bırakalım?
>
> **2-Modlu Onay Seçenekleri (Planı Nasıl İlerletelim?):**
> - **Seçenek A — Mühürle & Sıraya Al (`/seal-plan`):** Planı `docs/plans/` altına arşivler ve `HANDOFF.md` §3 backlog'una ekler; **kod yazmadan durur**.
> - **Seçenek B — Onayla & Hemen Başla (yanıtla: `"onayla"`, `"başla"` veya `"onayla + delivery yap"`):** Faz 0 arşivlemesini yapıp hemen Faz 1 (TDD Kırmızı Test) ile uygulamaya başlar.

## 4. Open Questions (Açık Sorular)
Açık soru bulunmamaktadır (yalnızca yukarıdaki dağıtım tercihi: sadece `skillSetWorks` mi, yoksa kapanışta `python delivery.py` de çalıştırılsın mı?).

---

## 5. 📋 Sprint, HANDOFF & KANBAN Durumu (Deterministik Görev Kimlikleri)

| Görev ID (`[DOM]-[TIP]-[NO]`) | Mevcut Durum | Hedef Durum (Onay Sonrası) | Kapsam |
|---|---|---|---|
| `SSW-FEAT-042` | `Bekliyor` | `Yapılıyor` | `check_prd_sync.py` kapısı + PRD senkron kuralları & orkestratör entegrasyonu |
| `SSW-FIX-043` | `Bekliyor` | `Yapılıyor` | `check_api_docs.py` çoklu-stack tarama + `E3` erken çıkış bug düzeltmesi + `--since` |

### 5.1 🔗 Kardeş Uygulama (Cross-Repo) Etkisi & Yürütme Sahipliği
Tek Repo / Kardeş Uygulama Etkisi Yok *(hedef projelere dağıtım yalnızca kullanıcı onayıyla `delivery.py` üzerinden yapılır)*.

### 5.2 🛡️ Ön-Mühürleme Çakışma, Tekrar ve Sıralı Plan Ezme Matrisi
| Hedef / Yüzey | Sınıflandırma | İlgili Canlı Dosya | Alınacak Önlem |
|---|---|---|---|
| `.agent/skills/musgoku/scripts/check_prd_sync.py` | `NEW_CLEAN` | Yok | Yeni modül olarak oluşturulur |
| `.agent/skills/musgoku/scripts/check_api_docs.py` | `MODIFY` | Canlı kapı scripti | Mevcut `E1-E5`, `W1-W3`, `--json`, `--verbose` sözleşmesi %100 korunur |
| `.agent/AGENTS.md` & `.agent/rules/development-workflow.md` | `MODIFY` | Canlı kural dosyaları | `GATE-TABLE` manuel değil `rules_gates.py --emit-table` ile güncellenir |
| `tests/test_self_check_gates.py` | `READ_VERIFY` | Canlı test | `derive_verification_contract` mevcut assert'leri korunarak uyumluluk doğrulanır |

### 5.3 🔒 PRD Faz / Kapı Kilidi
Tek Faz / Bayrak Kısıtı Yok.

---

## 6. 🏗️ 5 Katmanlı Dikey Dilim Mimarisi

| Katman | Yapılacak İşlem / Değişiklik | İlgili Dosya |
|---|---|---|
| **1. DB / Şema / Migration** | Kapsam dışı (meta-tooling Python & Markdown deposu) | `Yok` |
| **2. Çekirdek Kapı Motoru** | `check_prd_sync.py` (E1/E2/W1/W2 + `--since` + `--strict` + `--json`) ve `check_api_docs.py` (Supabase Edge, Express/Fastify/Hono, NestJS, Pages Router, Flask/Django, `*Resource`/`*Endpoint` + `E3` erken çıkış düzeltmesi + `--since`) | `.agent/skills/musgoku/scripts/check_prd_sync.py`, `check_api_docs.py` |
| **3. Orkestratör Entegrasyonu** | `run_all_gates.py` (`FAST_PYTHON_GATES` + `REMEDIATION_HINTS` + `supabase/functions/` tespiti), `archive_plan.py` (Ön-Uçuş Sözleşmesine PRD & Edge API ekleme), `sprint_auditor.py` (sprint kapanışında PRD + API senkron denetimi) | `run_all_gates.py`, `archive_plan.py`, `sprint_auditor.py` |
| **4. Kural & Şablon Sözleşmesi** | `AGENTS.md` (§0.1, §2.6, §2.8, §3.1), `sprint-delivery-workflow.md` (`kapi:` + §2.5 + §6.3), `development-workflow.md` (Adım 2.2 Faz 5, Adım 3, Adım 4), `api-documentation-enforcement.md` (çoklu-stack kapsam), `PLAN.template.md` (Faz 4) | `.agent/AGENTS.md`, `.agent/rules/*.md`, `.agent/templates/PLAN.template.md` |
| **5. Doğrulama & Regresyon Kapanışı** | `tests/test_prd_and_api_sync.py` TDD paketi + `tests/run_all.py` kaydı + `rules_gates.py --strict` + `run_all_gates.py --self-check` | `tests/test_prd_and_api_sync.py`, `tests/run_all.py` |

---

## 7. 🎨 Tema ve Bileşen İskeleti Sözleşmesi
Salt Backend / CLI Meta-Tooling — UI Kapsam Dışı.

### 7.1 🖼️ UI/UX Ön-Tasarım Önizlemesi
Tier 0: Salt Backend / UI Kapsam Dışı.

---

## 8. 🧪 TDD Kırmızı-Yeşil Dikiş Noktaları (Seams) ve Sıralı İcra Fazları (FAA AC 121-24C)

### 📌 Faz 0: Onay Sonrası Mühürleme
1. **[Adım 1 - Planı Arşivle]:** `python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan-yolu> --slug prd-api-sync-enforcement` -> **Beklenen Çıktı:** `[ARCHIVED] docs/plans/plan_prd-api-sync-enforcement_<YYYYMMDD_HHMMSS>.md` oluşur.
2. **[Adım 2 - `HANDOFF.md` Kontrolü]:** `skillSetWorks` kökünde `HANDOFF.md` mevcutsa `SSW-FEAT-042` ve `SSW-FIX-043` görevlerini işle -> **Beklenen Çıktı:** `python .agent/skills/musgoku/scripts/check_handoff.py` `0 hata` döner.

### 🔴 Faz 1: Dikiş Noktası & Kırmızı Test (Red Loop)
1. **[Adım 1 - TDD Test Dosyasını Yaz]:** `tests/test_prd_and_api_sync.py` dosyasında şu genel dikiş noktalarını (`check_prd_sync.check`, `check_api_docs.check`, `archive_plan.derive_verification_contract`, `run_all_gates.run_gates`) test eden senaryoları yaz:
   - PRD yoksa `SKIPPED` (`exit 0`).
   - Yeni üretim kodu dosyası / migration eklendi veya `KANBAN.md` kartı `Yapıldı` oldu ya da `docs/plans/plan_*.md` eklendi ama `PRODUCT.md`/`docs/*-prd.md` güncellenmedi -> `E1` (`exit 1`).
   - `PRODUCT.md` güncellenince `exit 0`; bilinçli `[PRD-NO-CHANGE: refactor]` muafiyetiyle `exit 0`.
   - Mevcut 1-2 dosyada küçük bugfix -> false-positive yok (`exit 0`); >= 3 mevcut kod dosyası değişip PRD dokunulmadıysa `W1` uyarısı (`--strict` ile `exit 1`).
   - `PRODUCT.md` içinde `<doldur` / `[PROJE_ADI]` şablon kalıntısı -> `E2` (`exit 1`).
   - `--since HEAD~1` ile commit sonrası PRD sapması -> `E1`.
   - Supabase Edge Function (`supabase/functions/send-mail/index.ts`), Express (`src/routes/orders.ts`), NestJS (`src/users/users.controller.ts`), Next.js Pages Router (`pages/api/health.ts`) -> endpoint tespiti + `docs/APIs/` yoksa `E2`/`E1` + git diff'te `E3`.
   - Erken dönüş regresyonu: Regex ile parse edilemeyen `src/routes/custom.ts` değiştiğinde `endpoints == 0` olsa bile `E3` tetiklenir (sessiz `exit 0` dönmez!).
   - Mevcut belgeli endpoint dosyası güncellendiğinde `E3` tetiklenir; `--since HEAD~1` ile commit sonrası `E3` tetiklenir.
   - `archive_plan.derive_verification_contract()` uygulama kodu planında `PRODUCT.md` ve Supabase Edge planında `docs/APIs/` üretir.
2. **[Adım 2 - Kırmızı Kanıtı Al]:** `python tests/test_prd_and_api_sync.py` çalıştır -> **Beklenen Çıktı:** Testlerin **KIRMIZI (FAIL)** olduğu terminalde kanıtlanır.

### 🟢 Faz 2: Minimal Geçiş Kodu (Green Loop)
1. **[Adım 1 - `check_prd_sync.py` Oluştur]:** `.agent/skills/musgoku/scripts/check_prd_sync.py` kapısını pure Python stdlib ile yaz (`discover_prd_files`, git working-tree + `--since` diff analizi, `E1`/`E2`/`W1`/`W2`, `--root`, `--since`, `--strict`, `--json`) -> **Beklenen Çıktı:** `test_prd_and_api_sync.py` PRD testleri yeşil geçer.
2. **[Adım 2 - `check_api_docs.py` Güncelle]:**
   - `check_git_diff_api_drift(root, since=None)` fonksiyonunu [satır 507](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/check_api_docs.py#L507) erken return **öncesine** taşı.
   - `scan_multi_stack_routes()` içine Supabase Edge Functions, Next.js Pages Router, Express/Fastify/Hono, NestJS ve Flask/Django tarayıcılarını ekle.
   - `is_route` filtresine `*Resource.java`, `*Endpoint.java`, `supabase/functions/`, `pages/api/`, `*.controller.ts`, `(src/)?(routes|routers|api|controllers|endpoints)/` (testler hariç) ekle; `docs/api/` ve `openapi.yaml`/`openapi.json` kabulünü ekle.
   - CLI'ye `--since` argümanı ekle (`git diff --name-status <ref>..HEAD`).
   - **Beklenen Çıktı:** `python tests/test_prd_and_api_sync.py` ve `python tests/test_rule_gates.py` API bölümü yeşil geçer.

### 🧩 Faz 3: Orkestratör & Kural Sözleşmesi Entegrasyonu
1. **[Adım 1 - Orkestratörleri Bağla]:**
   - [run_all_gates.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/run_all_gates.py): `FAST_PYTHON_GATES` + `REMEDIATION_HINTS` içine `check_prd_sync.py` ekle; `detect_changed_scope()` içine `supabase/functions/` -> `api_changed = True` ekle.
   - [archive_plan.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/musgoku/scripts/archive_plan.py): `derive_verification_contract()` içinde `has_api` desenine `supabase/functions/` ve `.controller.` ekle; `has_app_code` bloğuna `"PRODUCT.md (veya docs/*-prd.md)"` ekle.
   - [sprint_auditor.py](file:///C:/devtools/myProjectsAreaWS/toolsWS/skillSetWorks/.agent/skills/verify-sprint/scripts/sprint_auditor.py): Sprint kapanışında `check_prd_sync.check(root)` ve `check_api_docs.check(root)` çalıştırıp hata varsa `PRD_SYNC` / `API_DOCS_SYNC` bulgusu ekle.
   - **Beklenen Çıktı:** `python tests/test_prd_and_api_sync.py`, `python tests/test_self_check_gates.py` ve `python .agent/skills/verify-sprint/scripts/tests/test_sprint_auditor.py` PASS.
2. **[Adım 2 - Kural ve Şablonları Güncelle & Tabloları Senkronize Et]:**
   - `.agent/rules/sprint-delivery-workflow.md`: Front-matter `kapi:` listesine `check_prd_sync.py` ekle, `§2.5` ve `§6.3 PRD Senkronizasyonu` bölümünü ekle.
   - `.agent/rules/development-workflow.md`: Adım 2.2 Faz 5 ve Adım 3 kapanışlarına PRD + çoklu-stack `docs/APIs/` zorunluluğunu ekle.
   - `.agent/rules/api-documentation-enforcement.md`: Kapsam satırını tüm backend/serverless API yığınlarına genişlet.
   - `.agent/AGENTS.md`: §0.1 lookup, §2.6 Canlı Dosya Senkronu ve §2.8 Devir Raporu bloğuna PRD & API Docs senkronunu ekle.
   - `.agent/templates/PLAN.template.md`: Faz 4 kapanış adımına PRD ve `docs/APIs/` ekle.
   - `python .agent/skills/musgoku/scripts/rules_gates.py --emit-table` ile `AGENTS.md` ve `development-workflow.md` içindeki `GATE-TABLE` bloklarını güncelle.
   - **Beklenen Çıktı:** `python .agent/skills/musgoku/scripts/rules_gates.py --strict` -> `[OK]`, `AGENTS.md` < 24.000 byte.

### 🧹 Faz 4: Regresyon Testleri, Öz-Doğrulama & Kapanış
1. **[Adım 1 - Test Paketini Kaydet & Koştur]:** `tests/run_all.py` listesine `("Test PRD & API Sync", HERE / "test_prd_and_api_sync.py")` ekle ve aşağıdaki komutları çalıştır -> **Beklenen Çıktı:**
   - `python tests/run_all.py` (not: `check_agents_parity.py` hedef projeler dağıtılmadan önce parite farkı bildirir; kullanıcı onayıyla `delivery.py` sonrası tamamen yeşil olur)
   - `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` -> `[OK]`
   - `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"` -> `OK`
2. **[Adım 2 - Dağıtım Ön Kontrolü (`--dry-run`)]:** `python delivery.py --dry-run` çalıştır -> **Beklenen Çıktı:** Değişen script ve kuralların hedef projelere temiz dağıtılacağı görülür.
3. ⚠️ **CRITICAL: [Adım 3 - Hedef Projelere Dağıtım (Yalnızca Kullanıcı Onayı Varsa)]:** Kullanıcı onayladıysa `python delivery.py` çalıştır ve `python tests/check_agents_parity.py` doğrula -> **Beklenen Çıktı:** `SONUC: YENIDEN DAGITIM GEREKMIYOR`.

---

## 9. Proposed Changes (Önerilen Dosya Değişiklikleri)

### Çekirdek Kapı Scriptleri
#### [NEW] `.agent/skills/musgoku/scripts/check_prd_sync.py`
- `discover_prd_files(root)`: `PRODUCT.md`, `docs/**/*prd*.md`, `docs/plans/user-added/**/*.md` (`.agent/`, `docs/testing/`, `walkthrough`, `node_modules` hariç).
- `collect_git_changes(root, since=None)`: `git status --porcelain -uall` ve opsiyonel `git diff --name-status <since>..HEAD` üzerinden `(status, path)` listesi.
- `check(root, since=None, strict=False)`:
  - PRD yoksa -> `SKIPPED` (`exit 0`).
  - `E1`: Yeni üretim dosyası eklendi (`A`/`??`) veya yeni `docs/plans/plan_*.md`/`*_walkthrough.md` eklendi veya `KANBAN.md` içinde yeni `Yapıldı` kart geçişi var, ama hiçbir PRD güncellenmedi ve `[PRD-NO-CHANGE:` muafiyeti yok -> `FAIL (exit 1)`.
  - `E2`: PRD dosyasında doldurulmamış şablon yer tutucusu (`[PROJE_ADI]`, `{{PROJE_ADI}}`, `<doldur`) -> `FAIL (exit 1)`.
  - `W1`: Yeni dosya yok ama >= 3 mevcut üretim kodu dosyası değişti ve PRD güncellenmedi -> `WARN` (`--strict` ile `exit 1`).
  - `W2`: PRD güncellendi ancak içinde tarih damgası (`YYYY-MM-DD`) hiç yok -> `WARN`.
- CLI: `--root`, `--since`, `--strict`, `--json`.

#### [MODIFY] `.agent/skills/musgoku/scripts/check_api_docs.py`
- `scan_multi_stack_routes(root)` genişletmesi:
  - **Supabase Edge Functions:** `supabase/functions/<name>/index.{ts,js}` (`_shared` hariç) -> `POST /functions/v1/<name>` (+ `GET` tespiti).
  - **Next.js Pages Router:** `(src/)?pages/api/**/*.{ts,js}` -> `POST`/`GET` tespiti.
  - **Express / Fastify / Hono:** `(src/)?(routes|api|server/routes|backend/src/routes)/**/*.{ts,js}` içinde `(app|router|fastify|server).(get|post|put|patch|delete)('...')`.
  - **NestJS:** `*.controller.ts` içinde `@Controller('...')` + `@Get`/`@Post`/`@Put`/`@Patch`/`@Delete`.
  - **Flask / Django REST:** `@(app|bp|blueprint).route('...')` ve `@api_view([...])`.
- `collect_doc_paths(root)` & `docs_dir` genişletmesi: `docs/APIs/` birincil; ayrıca `docs/api/` (küçük harf) ve `openapi.yaml`/`openapi.json`/`swagger.json` taranır.
- `check_git_diff_api_drift(root, since=None)`:
  - Erken dönüş (`if not endpoints...`) **öncesine** taşınır.
  - `is_route`: `Controller.java`, `Resource.java`, `Endpoint.java`, `app/api/.../route.*`, `pages/api/...`, `supabase/functions/<fn>/index.*`, `*.controller.ts`, `(src/)?(routes|routers|api|controllers|endpoints)/` (test dosyaları hariç).
  - `--since <ref>` ile commit sonrası diff tarama desteği eklenir.

---

### Orkestratörler
#### [MODIFY] `.agent/skills/musgoku/scripts/run_all_gates.py`
- `FAST_PYTHON_GATES`: `("PRD Senkronizasyonu (PRODUCT.md / PRD)", ".agent/skills/musgoku/scripts/check_prd_sync.py", [])` eklenir.
- `REMEDIATION_HINTS`: `PRD Senkronizasyonu` için `root_cause_category: "DOC_SYNC"`, `target_skill: "auto-heal"` ve onarım rehberi eklenir.
- `detect_changed_scope`: `supabase/functions/` ve `pages/api/` de `api_changed = True` olarak sınıflandırılır.

#### [MODIFY] `.agent/skills/musgoku/scripts/archive_plan.py`
- `derive_verification_contract`:
  - `has_api` desenlerine `supabase/functions/`, `pages/api/`, `.controller.` eklenir.
  - `has_app_code` olduğunda `required_syncs` listesine `"PRODUCT.md (veya docs/*-prd.md)"` eklenir.

#### [MODIFY] `.agent/skills/verify-sprint/scripts/sprint_auditor.py`
- Sprint kapanış denetimine `check_prd_sync.check(root)` ve `check_api_docs.check(root)` çağrıları eklenir; hata varsa `PRD_SYNC` / `API_DOCS_SYNC` bulgusu raporlanır.

---

### Kurallar & Şablonlar
#### [MODIFY] `.agent/rules/sprint-delivery-workflow.md`
- Front-matter `kapi:` bloğuna 3. kapı eklenir:
  ```yaml
    - yigin: "Ürün Şartnamesi / PRD Senkronu"
      komut: "python .agent/skills/musgoku/scripts/check_prd_sync.py"
  ```
- `§2.5` Sprint Sonu Kapanış akışına ve yeni `§6.3 PRD Senkronizasyonu (Plan & Sprint Kapanışı)` bölümüne PRD güncelleme zorunluluğu ve `[PRD-NO-CHANGE: ...]` muafiyet kuralı eklenir.

#### [MODIFY] `.agent/rules/development-workflow.md`
- Adım 2.2 Faz 5 (satır 172) ve Adım 3 (satır 185-187): Yeni özellik/plan/sprint teslimatında `PRODUCT.md` / `docs/*-prd.md` güncellemesi ve tüm API/Edge Function değişikliklerinde `docs/APIs/` güncellemesi açıkça zorunlu kılınır.
- Adım 4 `GATE-TABLE` bloğu `rules_gates.py --emit-table` ile güncellenir.

#### [MODIFY] `.agent/rules/api-documentation-enforcement.md`
- Kapsam tanımı tüm backend ve serverless API yığınlarını (Spring Boot, Next.js App/Pages Router, Supabase Edge Functions, FastAPI, Express/NestJS/Fastify/Hono, Flask/Django) kapsayacak şekilde güncellenir.

#### [MODIFY] `.agent/AGENTS.md`
- §0.1 Pre-Action Lookup tablosuna `PRD / Özellik Teslimatı` satırı eklenir.
- §2.6 Canlı Dosya Senkronu maddesine `PRODUCT.md` / PRD ve `docs/APIs/` eklenir.
- §2.8 Devir Raporu bloğuna `- **PRD & API Docs Senkronu:** [...]` satırı eklenir.
- §3.1 `GATE-TABLE` bloğu `rules_gates.py --emit-table` ile güncellenir (`< 24.000 byte` doğrulanır).

#### [MODIFY] `.agent/templates/PLAN.template.md`
- Faz 4 Kapanış adımına `PRODUCT.md` / PRD ve (API değiştiyse) `docs/APIs/` senkronu eklenir.

---

### Testler
#### [NEW] `tests/test_prd_and_api_sync.py`
- `check_prd_sync.py`, çoklu-stack `check_api_docs.py`, `E3` erken çıkış regresyonu, `--since HEAD~1`, `archive_plan.py` ve `run_all_gates.py` için kapsamlı birim/entegrasyon testleri.

#### [MODIFY] `tests/run_all.py`
- `TEST_SCRIPTS` listesine `("Test PRD & API Sync", HERE / "test_prd_and_api_sync.py")` eklenir.

---

## 10. Verification Plan (Doğrulama Planı)

### Automated Tests (Otomasyon Testleri)
```bash
# 1. Yeni TDD paketi (Faz 1 kırmızı -> Faz 2/3 yeşil)
python tests/test_prd_and_api_sync.py

# 2. Kural kapıları, tablo senkronu ve 24KB bütçe testi
python tests/test_rule_gates.py
python .agent/skills/musgoku/scripts/rules_gates.py --strict

# 3. Öz-doğrulama ve sprint denetçisi regresyon testleri
python tests/test_self_check_gates.py
python .agent/skills/verify-sprint/scripts/tests/test_sprint_auditor.py

# 4. Depo genel test ve doğrulama kapıları
python tests/run_all.py
python .agent/skills/musgoku/scripts/run_all_gates.py --self-check
cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"
```

### Manual Verification (Kullanıcı Doğrulama Adımları — FAA AC 121-24C)
1. **[Adım 1 - `AGENTS.md` Boyut & Tablo Kontrolü]:** `python .agent/skills/musgoku/scripts/rules_gates.py --strict` çalıştır -> **Beklenen Çıktı:** `[OK]` ve `GATE-TABLE` içinde `check_prd_sync.py` ile `check_api_docs.py` görünür.
2. **[Adım 2 - Dağıtım Ön İzleme]:** `python delivery.py --dry-run` çalıştır -> **Beklenen Çıktı:** Hedef projelere eklenecek yeni `check_prd_sync.py` ve güncellenecek kurallar hatasız listelenir.

---

<!-- PRE-FLIGHT-CONTRACT:BEGIN -->
### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract — Otomatik Türetildi)
- **Dokunulan Katmanlar:** `DOCS_RULES`
- **Zorunlu Senkron Hedefleri:** `HANDOFF.md`, `docs/KULLANICI_TEST_REHBERI.md`
- **Kapsam İçi Otomatik Kontroller:** `diff_triage`
- **Kapanış Öz-Doğrulama Komutu:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` *(Bitti demeden önce sessiz koş; bulgu varsa içeride maks 2 tur onar)*
<!-- PRE-FLIGHT-CONTRACT:END -->

## 11. 🚨 Ditching & Emergency Exit (Plan Geri Dönüş ve Acil Durum Tablosu)

| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |
|---|---|---|
| `rules_gates.py` `E7`/`E8` tablo bayat hatası | `AGENTS.md` veya `development-workflow.md` içindeki `GATE-TABLE` elle düzenlendi | `python .agent/skills/musgoku/scripts/rules_gates.py --emit-table` çıktısını birebir ilgili bloklara yapıştır |
| `AGENTS.md` >= 24.000 byte bütçe aşımı | Global anayasaya uzun paragraf eklendi | Metni telegrafik kısalt, detayı `.agent/rules/sprint-delivery-workflow.md` §6.3 içinde tut |
| `check_prd_sync.py` küçük bugfix'te yanlış `E1` | Mevcut dosya düzenlemesi yeni dosya gibi sayıldı | Yalnız `A`/`??` yeni üretim dosyası, plan/walkthrough veya `Yapıldı` kartını `E1` yap; düzenlemeleri `W1` tut |
| `check_agents_parity.py` FAIL | Hedef projelere henüz `delivery.py` dağıtılmadı | Kullanıcı onayıyla `python delivery.py` çalıştırıp tüm aktif projeleri eşitle |
| Mevcut bir projede eski `check_api_docs.py` testi kırıldı | Yeni stack regex'i test dosyasını veya fixture'ı taradı | `IGNORE_DIRS` ve `*.test.*`/`*.spec.*` dışlama filtresini daraltıp `python tests/test_rule_gates.py` tekrar koş |
