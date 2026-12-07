# E2E Stratejik Planlama Süreci (Next-State Karar, Best-Practice Eksik Tespiti, Vizyon, Tema & Maliyet) Uygulama Planı

> **Hedef Dal / Sürüm:** `main / v1.57.0` · **Tarih:** `2026-12-07`  
> **Standart:** `FAA AC 121-24C Dokümantasyon Standardı + /caveman`  
> **Görevlendirilen Skill'ler:** `musgoku`, `tdd`, `doc-coauthoring`, `council`, `karpathy-guidelines`  
> **Kullanılan MCP'ler:** `second-brain-vault` (`bootstrap`, `get_project_state`, `consult_plan`, `verify_plan_completeness`), `sequential-thinking`  
> **İlgili KANBAN Kartı:** `S2-30` (`GSW-FEAT-030` — Yeni Kart)  
> **Desteklenen Ortamlar:** `Antigravity IDE`, `Antigravity CLI (agy)`, `Claude Code (claude)`, `OpenCode (opencode)`, `Cursor`  

---

## 1. [Goal Description] (Amaç & Kapsam)

Second Brain (`consult_plan` + `verify_plan_completeness` + `P-SB` kapısı) entegrasyonu sonrası `/plan` çıktıları teknik olarak detaylandı; ancak mevcut süreçte yapısal bir boşluk bulunuyor: **planlar hâlâ reaktif / istek-sınırlı (spec-literalist) üretiliyor.**

Mevcut akışta yaşanan 4 somut eksiklik:
1. **Bundan Sonra Kullanım Kararı (Next-State / Target Operating Model) Eksik:** Plan, istenen özelliği 5 katmanda tarif edip bırakıyor; *"bu özellik yayına girdikten sonra ürünün/sürecin yeni normali nasıl olacak, kullanıcı nereden girecek, eski akış/veri ne olacak (migration/deprecation), operasyonel kapanış nasıl yürütülecek?"* kararını zorunlu kılmıyor.
2. **Proaktif Best-Practice Eksik Tespiti Yok:** Kullanıcının söylemeyi unuttuğu ama o iş alanında standart olması gereken kritik parçalar (audit/log, geri alma/undo, yetki sınırı, rate limit, boş durum, bildirim, veri saklama, idempotency, erişilebilirlik vb.) sistematik taranıp plana dahil edilmiyor.
3. **Vizyon & Tema Stratejik Çapası Zayıf:** `PRODUCT.md` / `PRD` vizyonuna uyum ve kapsam dağılma riski kontrol edilmiyor; `DESIGN.md` teması §7'de mekanik şablon seçimine sıkışıp bütünsel kullanıcı deneyimi/marka diliyle bağlanmıyor.
4. **Maliyet & Bütçe Etkisi (FinOps) Görünmez:** `consult_plan` Charter'dan bütçe tavanını (`Tier 0 / free-tier`) getirse de `PLAN.template.md` içinde özellik bazlı **Maliyet Değerlendirmesi** (DB/depolama büyümesi, harici API/LLM/SMS/e-posta birim maliyeti, bakım/operasyon yükü ve ücretli eşiğe geçiş tetikleyicisi) hiç yer almıyor.

Bu plan; yeni wrapper skill açmadan (context bütçesini koruyarak) mevcut `/plan` omurgasını (`PLAN.template.md`, `development-workflow.md`, `archive_plan.py`) **E2E Stratejik Planlama** katmanıyla güçlendirir.

### Kullanıcı Değer Önerisi & Kabul Kriterleri (Gherkin Senaryosu)
```gherkin
Feature: E2E Stratejik Planlama Katmanı ve Kademeli Bütünlük Kapısı
  Scenario: Tier 1+ özellik planında 4 stratejik boyutun eksiksiz doğrulanması
    Given yeni bir özellik veya süreç değişikliği için taslak plan hazırlanmıştır
    And planda §1.4 altında Hedef Kullanım (Next-State), Best-Practice Eksik Tespiti, Vizyon & Tema Uyumu ve Maliyet/FinOps Değerlendirmesi doldurulmuştur
    When "python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan> --slug <slug>" çalıştırılır
    Then check_e2e_strategic_plan_gate 0 uyarı ve 0 hata ile geçer

  Scenario: Tier 1+ planda §1.4 eksik veya placeholder bırakıldığında uyarılması
    Given yeni bir özellik planında §1.4 bölümü atlanmış veya "<doldur" yer tutucusu bırakılmıştır
    When "python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan> --slug <slug>" çalıştırılır
    Then çıktı "[WARN] [E2E-STRATEGY-MISSING]" ve eksik alt boyutları (next_state / best_practice_gaps / vision_theme / cost_impact) raporlar
    And "--strict-e2e" bayrağı verildiğinde işlem exit 1 ile bloklanır

  Scenario: Tier 0 önemsiz/bugfix planında sıfır sürtünme bypass
    Given 1-2 dosyalık bugfix veya minor rötuş planında "Tier 0: Stratejik değerlendirme kapsam dışı" beyanı vardır
    When check_e2e_strategic_plan_gate çalıştırılır
    Then kapı 0 uyarı ile temiz geçer ve kullanıcıyı gereksiz tablolarla yormaz
```

### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar & Düşük Güvenli Varsayımlar
- **`CHARTER_ONAYI` (`[SB-Karar]` — `consult_plan: partial`):** `skillSetWorks` reposu için Proje Anayasası (`Charter`) Vault'ta `partial` durumda. Onaylarsan: `stage: active-tooling` (veya `mvp`), `default_tier: Tier 0`, `budget_ceiling: sıfır harici ücret / pure stdlib Python + Node.js` olarak `knowledge-base.md` içine `### Proje Anayasası (Charter) [scope: project]` bloğuyla mühürlenecek.
- **`E2E_GATE_SEVERITY` (`[Varsayım]`):** `check_e2e_strategic_plan_gate` varsayılan olarak **`WARN` (non-blocking)**, `--strict-e2e` verildiğinde **`CRITICAL` (exit 1)** çalışacak (mevcut projelerdeki eski plan akışlarını ve hızlı `/seal-plan` kullanımını kırmamak için). *(İstersen doğrudan `CRITICAL` zorunlu kilit yapabiliriz.)*
- **`SIBLING_MCP_SCOPE` (`[Varsayım]`):** `SecondBrainVaultMCP` içindeki `verify_plan_completeness` aracına da aynı 4 eksenin (`next_state`, `best_practice_gaps`, `vision_theme`, `cost_impact`) eklenmesi ayrı bir kardeş repo (`SecondBrainVaultMCP`) görevidir; bu plan `skillSetWorks` içinde tamamen **standalone** çalışır, kardeş MCP için sadece opsiyonel takip kartı/handoff önerisi bırakılır.

### 🧭 1.2 Mimari Karar Özeti (`[SB-Karar]` · `[SB-Çatışma]` · `[Varsayım]`)
| Alan / Soru | Alınan Karar | Kaynak Etiketi & Kanıt | Geri Dönüş Maliyeti |
|---|---|---|---|
| Skill / Context Bütçesi | Yeni wrapper skill açılmaz; mevcut `PLAN.template.md` + `development-workflow.md` + `archive_plan.py` güncellenir | `[SB-Karar]` (`.agent/AGENTS.md` context bütçesi & wrapper yasağı) | `easy` |
| Stratejik E2E Kapsam Eşiği | Kademeli: `Tier 0` (1-2 dosya / bugfix) tek satır bypass; `Tier 1+` (özellik/süreç/mimari) 4 eksen zorunlu | `[Varsayım]` (`development-workflow.md` Tier 0 bypass uyumu) | `easy` |
| Scope Creep Kalkanı | Tespit edilen her best-practice eksiği 3 net karara bağlanır: `Plana Dahil (Must-Have)` / `Ertelendi (Seam+Trigger)` / `Reddedildi` | `[SB-Karar]` (`cognitive-counsel-framework.md` PO 80/20 + Anti-Sycophancy) | `easy` |
| Kapı Uygulaması | Pure Python 3.11 stdlib regex/parser (`check_e2e_strategic_plan_gate`), sıfır harici bağımlılık | `[SB-Karar]` (`PROJECT_BRIEF.md` zero-dependency tooling) | `easy` |
| `consult_plan` Eşleşen Playbook Notu | `data-persistence` / `payments-billing` bu meta-tooling deposu için uygulama DB/ödeme içermediğinden kapsam dışı (`N/A`) | `[SB-Karar]` (`PROJECT_BRIEF.md`: uygulama kodu/DB yok) | `easy` |

### ⏸️ 1.3 Kapsam Dışı Bırakılanlar, Bilinçli Teknik Borç & Ölçek Tetikleyicileri (`Seam` + `Trigger`)
| Ertelenen Özellik / Bilinçli Borç | Koruyucu Mimari Dikiş (`Seam`) | Yükseltme Eşiği (`Upgrade Trigger`) |
|---|---|---|
| `SecondBrainVaultMCP` `verify_plan_completeness` içine 4 stratejik eksen denetimi eklenmesi | `archive_plan.py` `check_e2e_strategic_plan_gate` dönen standart JSON sözleşmesi (`code`, `missing_axes`) | Kullanıcı kardeş MCP reposunda da sunucu-taraflı denetim isterse |
| Otomatik bulut fiyat hesaplayıcı (AWS/Supabase/LLM API fiyat çekme) | `§1.4.4 Maliyet & FinOps` tablosu standart sütun sözleşmesi | 3+ projede canlı API/cloud fatura sapması gözlenirse |
| Eski arşivlenmiş `docs/plans/*.md` dosyalarına geriye dönük `§1.4` zorunluluğu | `archive_plan.py` yalnız yeni arşivlenen planlarda çalışır | Gerekmiyor (tarihsel planlar immutable) |

### 🎯 1.4 E2E Stratejik Değerlendirme (Hedef Kullanım, Best-Practice Eksikleri, Vizyon, Tema & Maliyet)
*(Bu bölüm aynı zamanda yeni şablonun kendisinin canlı ilk örneğidir.)*

#### 1.4.1 Bundan Sonra Kullanım Kararı (Target Operating Model / Next-State)
- **Mevcut Durum (As-Is):** `/plan` çağrıldığında ajan kullanıcının isteğini 5 katmana döküyor, `consult_plan` ile teknik kuralları çekiyor ama isteğin dışındaki kullanım, geçiş, vizyon ve maliyet sorularını sormuyor.
- **Hedef Kullanım (To-Be / Bundan Sonra Normal):** Her `Tier 1+` `/plan` oturumunda ajan önce **ürün sahibi + mimar + FinOps** gözüyle *"bu iş bittiğinde bundan sonra sistem nasıl kullanılacak?"* kararını koyar, eski akışın kaderini belirler, best-practice eksiklerini yakalayıp sınıflandırır ve ancak bu stratejik çapa oturduktan sonra dosya/kod/TDD detayına iner.
- **Giriş Noktası & Geçiş:** Tüm mevcut araçlar (`Antigravity IDE/CLI`, `Claude Code`, `OpenCode`, `Cursor`) aynı `.agent/templates/PLAN.template.md` ve `archive_plan.py` üzerinden çalıştığı için dağıtım (`delivery.py` + `sync_agy_global.py`) yapıldığı anda tüm projelerde otomatik devreye girer; eski plan şablonları geriye uyumlu kalır.

#### 1.4.2 Proaktif Best-Practice Eksik Tespiti (Gap Discovery)
| Tespit Edilen Eksik / Kör Nokta | Karar | Gerekçe / Bağlantı |
|---|---|---|
| **Kapsam Şişmesi (Scope Creep) Koruması:** "Best-practice eksiklerini plana dahil et" kuralı kontrolsüz bırakılırsa ajan her küçük plana 15 ek özellik doldurur. | **Plana Dahil (`Must-Have`)** | 3-sınıflı karar tablosu (`Must-Have` vs `Seam+Trigger Ertelendi` vs `Reddedildi`) zorunlu kılınır. |
| **Tier 0 Sürtünme Koruması:** 1-2 dosyalık bugfix'te 4 stratejik tablo doldurmak geliştiriciyi yorar. | **Plana Dahil (`Must-Have`)** | `Tier 0: Stratejik değerlendirme kapsam dışı` tek satır bypass kuralı eklenir. |
| **Ölü / Eski Akış Temizliği (Deprecation & Migration):** Yeni akış yapılıp eski buton/rota/tablo yetim kalıyor. | **Plana Dahil (`Must-Have`)** | `§1.4.1` içine zorunlu `Eski Akış / Veri Geçişi & Kaldırma Kararı` satırı eklenir. |
| **Deterministik Kapı (`archive_plan.py`):** Yalnızca kural metni yazmak 2 hafta sonra unutulur. | **Plana Dahil (`Must-Have`)** | `check_e2e_strategic_plan_gate` + `--allow-no-e2e-strategy` / `--strict-e2e` bayrakları eklenir. |
| **Second Brain MCP Tarafı (`verify_plan_completeness`):** Vault MCP de bu 4 boyutu doğrulayabilir. | **Ertelendi (`Seam + Trigger`)** | Kardeş repo (`SecondBrainVaultMCP`) kapsamında; bu planda standalone çalışır, sonra senkronlanır. |

#### 1.4.3 Proje Vizyonu & Tema Uyumu (`PRODUCT.md` + `DESIGN.md`)
- **Vizyon Uyumu:** `skillSetWorks` vizyonu *"AI kod ajanlarının sıfır şişkinlik, yüksek mühendislik zanaatı ve deterministik kapılarla uçtan uca ürün teslim etmesi"*. Bu iyileştirme planlamayı "reaktif kod listesi"nden "ürün-farkında stratejik mühendislik planı"na taşıyarak doğrudan çekirdek vizyonu güçlendirir.
- **Tema & Tasarım Dili Etkisi:** `skillSetWorks` bir meta-tooling deposudur (UI yok -> `Tier 0`); ancak hedef frontend projelerinde `§1.4.3` alanı `DESIGN.md` ile `§7` arasında stratejik köprü kurarak *"bu özellik mevcut tema dilini bozuyor mu, yeni bileşen dili mi açıyor, mobil ana akışa nasıl oturuyor?"* sorusunu kod öncesinde netleştirir.

#### 1.4.4 Maliyet & Bütçe Değerlendirmesi (FinOps / Cost Impact)
| Maliyet Boyutu | Mevcut / Planlanan Etki | Bütçe / Tavan Durumu | Maliyet Eşiği (`Cost Trigger`) |
|---|---|---|---|
| **Altyapı / Cloud / API** | `$0` (Pure Python stdlib + Markdown şablon) | Charter `Tier 0 / Free` uyumlu | Yok |
| **Token / Context Bütçesi** | `PLAN.template.md` +~35 satır (~450 token); `AGENTS.md` `+0 B` (`< 24 KB` korunur) | Düşük / dengeli | `PLAN.template.md` > 300 satır olursa kompaktlaştırılır |
| **Bakım / Operasyon Yükü** | 1 yeni fonksiyon (`archive_plan.py`) + 1 izole test dosyası (`tests/test_e2e_strategic_plan.py`) | Çok düşük | Yeni plan kapısı sayısı > 5 olursa `plan_gates.py` modülüne ayrılır |

---

## 2. 🏛️ Council Deliberation & Alternatif Yaklaşımlar (3 Seçenek İncelemesi)

| Seçenek | Yaklaşım | Avantajlar (+) | Riskler / Dezavantajlar (-) | Borda Puanı |
|---|---|---|---|:---:|
| **Option A (Yalnız Kural Metni)** | Sadece `development-workflow.md`'ye "E2E, vizyon, tema, maliyet düşün" paragrafı eklemek. | Çok hızlı, sıfır kod. | Deterministik kapı yok; ajan yoğun planda atlar, 2 hafta içinde eski alışkanlığa döner. | `2.67` |
| **Option B (Yeni Meta-Skill + 6 Alt Ajan)** | Her `/plan` için zorunlu 6 alt ajan koşturan yeni bir `strategic-plan` skill'i açmak. | Çok derin analiz. | Context bütçesi şişer, basit işlerde aşırı token/zaman yakar, AGENTS.md wrapper yasağını ihlal eder. | `2.33` |
| **Option C (Mevcut `/plan` Omurgasına Entegre `§1.4` + Kademeli Kapı)** | `PLAN.template.md` `§1.4` (4 eksen) + `development-workflow.md` proaktif E2E protokolü + `archive_plan.py` kademeli `check_e2e_strategic_plan_gate` (`Tier 0` bypass, `Tier 1+` WARN/strict). | Sıfır yeni wrapper skill, yüksek sinyal, scope creep kalkanı, deterministik doğrulama, tüm projelere `delivery.py` ile tek tuş dağıtım. | Plan dosyası ~35 satır büyür (Tier 0 bypass ile dengelenir). | **`1.00`** |

- **Seçilen Yol & Gerekçe:** **Option C** (`1.00`). Yeni skill şişkinliği yaratmadan hem şablon hem kural hem deterministik Python kapısı ile kalıcı davranış değişikliği sağlar.

---

## 3. User Review Required (Kullanıcı İncelemesi & Kritik Kararlar)
> [!IMPORTANT]
> Onaylamadan önce 3 noktada kararını netleştirmeni istiyorum:
> 1. **Kapı Sertliği (`E2E_GATE_SEVERITY`):** `Tier 1+` bir planda `§1.4` eksikse `archive_plan.py` varsayılan olarak **`WARN`** mı versin (önerilen, `--strict-e2e` ile `FAIL`), yoksa doğrudan **`FAIL` (bloklayıcı)** mı olsun?
> 2. **`skillSetWorks` Charter Onayı:** `stage: active-tooling`, `default_tier: Tier 0`, `budget_ceiling: $0 / pure stdlib` olarak `knowledge-base.md`'ye mühürleyelim mi?
> 3. **Kardeş Repo (`SecondBrainVaultMCP`):** Bu plan bittikten sonra `SecondBrainVaultMCP` içindeki `verify_plan_completeness` aracına da aynı 4 stratejik ekseni (`next_state`, `best_practice_gaps`, `vision_theme`, `cost_impact`) eklemek için kardeş `HANDOFF.md` görevi açalım mı?
>
> **Planı Nasıl İlerletelim?**
> - **Seçenek A — Mühürle & Sıraya Al (`/seal-plan`):** Planı `docs/plans/` altına arşivler, `HANDOFF.md` ve `KANBAN.md` backlog'una ekler; **kod yazmadan durur**.
> - **Seçenek B — Onayla & Hemen Başla (`onay` / `başla`):** Faz 0 mühürlemesini yapıp hemen Faz 1 (TDD Kırmızı Test) ile uygulamaya geçer.

## 4. Open Questions (Açık Sorular)
Yukarıdaki 3 karar noktası dışında teknik açık soru bulunmamaktadır.

---

## 5. 📋 Sprint, HANDOFF & KANBAN Durumu (Deterministik Görev Kimlikleri)
| Görev ID (`[DOM]-[TIP]-[NO]`) | Mevcut Durum | Hedef Durum (Onay Sonrası) | Kapsam / KANBAN Kartı |
|---|---|---|---|
| `GSW-FEAT-030` | `Yeni` | `Yapılıyor` (`HANDOFF.md` §3 + `KANBAN.md`) | `S2-30 · E2E Stratejik Planlama Katmanı (§1.4 + archive_plan kapısı)` |

### 5.1 🔗 Kardeş Uygulama (Cross-Repo) Etkisi & Yürütme Sahipliği
- **Birincil Kapsam:** Tek Repo (`skillSetWorks` — `delivery.py` + `sync_agy_global.py` ile hedef projelere dağıtılır).
- **Opsiyonel Kardeş Takip:** Kullanıcı 3. soruyu onaylarsa `C:\devtools\myProjectsAreaWS\toolsWS\SecondBrainVaultMCP` (Farklı Dizin — `ASK_USER_PREFER_SIBLING_AGENT`) için `sync_sibling_handoff.py` ile `verify_plan_completeness` güncelleme görevi bırakılır; kardeş reponun koduna onay olmadan dokunulmaz.

### 5.2 🛡️ Ön-Mühürleme Çakışma, Tekrar ve Sıralı Plan Ezme Matrisi
| Hedef / Yüzey | Sınıflandırma | İlgili Canlı Dosya / Bekleyen Plan | Alınacak Önlem |
|---|---|---|---|
| `.agent/templates/PLAN.template.md` | `MODIFY_CLEAN` | Mevcut şablon (219 satır) | `§1.4` bloğu `§1.3` sonrasına geriye uyumlu eklenir |
| `.agent/rules/development-workflow.md` | `MODIFY_CLEAN` | Adım 2.1 & 2.2 | Reaktif Spec-Literalism Yasağı + E2E Stratejik Planlama maddesi eklenir |
| `.agent/skills/musgoku/scripts/archive_plan.py` | `MODIFY_CLEAN` | `check_sb_consult_plan_gate` & `archive_plan` | `check_e2e_strategic_plan_gate` + `--allow-no-e2e-strategy` / `--strict-e2e` eklenir |
| `tests/test_e2e_strategic_plan.py` | `NEW_CLEAN` | Yok | `tests/run_all.py` listesine bağlanır |

### 5.3 🔒 PRD Faz / Kapı Kilidi & Özellik Bayrağı Sözleşmesi
Tek Faz / Bayrak Kısıtı Yok.

---

## 6. 🏗️ 5 Katmanlı Dikey Dilim Mimarisi (Meta-Tooling / CLI)
| Katman | Yapılacak İşlem / Değişiklik | İlgili Dosya / Şema |
|---|---|---|
| **1. Şablon / Sözleşme** | `PLAN.template.md` içine `§1.4 E2E Stratejik Değerlendirme` (Next-State, Best-Practice Eksikleri, Vizyon & Tema, Maliyet/FinOps) eklenmesi | `.agent/templates/PLAN.template.md` |
| **2. Kural / Orkestrasyon** | `development-workflow.md` Adım 2.1 & 2.2'ye Proaktif E2E Planlama & Reaktif Spec-Literalism Yasağı + 3-sınıflı Gap kararı eklenmesi | `.agent/rules/development-workflow.md` |
| **3. Deterministik Kapı** | `archive_plan.py` içine `check_e2e_strategic_plan_gate()` + CLI bayrakları (`--allow-no-e2e-strategy`, `--strict-e2e`) eklenmesi | `.agent/skills/musgoku/scripts/archive_plan.py` |
| **4. Doğrulama & Test** | Kırmızı-Yeşil birim testleri (`Tier 0` bypass, tam `§1.4` PASS, eksik boyut `WARN`, placeholder yakalama, `--strict-e2e` `CRITICAL`) | `tests/test_e2e_strategic_plan.py`, `tests/run_all.py` |
| **5. Döngü Kapanışı & Dağıtım** | `docs/specs/S2-30.feature`, `docs/KULLANICI_TEST_REHBERI.md` §3.60, `HANDOFF.md`, `KANBAN.md`, `delivery.py` & `sync_agy_global.py` | `docs/`, `delivery.py`, `scripts/sync_agy_global.py` |

---

## 7. 🎨 Tema ve Bileşen İskeleti Sözleşmesi
Tier 0: Salt Backend / CLI & Kural Aracı (UI Kapsam Dışı).

---

## 8. 🧪 TDD Kırmızı-Yeşil Dikiş Noktaları (Seams) ve Sıralı İcra Fazları (FAA AC 121-24C)

### 📌 Faz 0: Onay Sonrası Mühürleme
1. **[Adım 1 - Plan Arşivleme & Backlog]:** `python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan-yolu> --slug e2e-strategic-planning` -> **Beklenen Çıktı:** `docs/plans/plan_e2e-strategic-planning_<TS>.md` oluşur.
2. **[Adım 2 - HANDOFF & KANBAN & Charter]:** `GSW-FEAT-030` (`S2-30`) `HANDOFF.md` §3 ve `KANBAN.md` (`Yapılıyor`) içine işlenir; kullanıcı onaylarsa `knowledge-base.md`'ye Charter bloğu eklenir -> **Beklenen Çıktı:** `check_handoff.py` `0 hata` döner.

### 🔴 Faz 1: Dikiş Noktası & Kırmızı Test (Red Loop)
1. **[Adım 1 - Kırmızı Test Yaz & Koştur]:** `tests/test_e2e_strategic_plan.py` içinde `check_e2e_strategic_plan_gate` için 6 senaryo (Tier 0 bypass, eksiksiz §1.4 PASS, §1.4 yok WARN, alt boyut eksik WARN, `<doldur` placeholder WARN, `--strict-e2e` CRITICAL/exit 1) yazıp `python tests/test_e2e_strategic_plan.py` çalıştır -> **Beklenen Çıktı:** `ImportError` / **KIRMIZI (FAIL)**.

### 🟢 Faz 2: Minimal Geçiş Kodu (Green Loop)
1. **[Adım 1 - `check_e2e_strategic_plan_gate` Ekle]:** `.agent/skills/musgoku/scripts/archive_plan.py` içine `check_e2e_strategic_plan_gate()` fonksiyonunu ve `archive_plan()` / `main()` entegrasyonunu (`--allow-no-e2e-strategy`, `--strict-e2e`) yazıp `python tests/test_e2e_strategic_plan.py` çalıştır -> **Beklenen Çıktı:** `6/6` **YEŞİL (PASS)**.

### 🧩 Faz 3: Şablon, Kural, Gherkin & Test Rehberi Entegrasyonu
1. **[Adım 1 - Şablon & Kural Güncelle]:** `.agent/templates/PLAN.template.md` (`§1.4`) ve `.agent/rules/development-workflow.md` (Adım 2.1 & 2.2) dosyalarını güncelle -> **Beklenen Çıktı:** `check_aviation_docs.py` ve `rules_gates.py --strict` `[OK]` döner.
2. **[Adım 2 - Gherkin, Test Paketi & Rehber]:** `docs/specs/S2-30.feature`, `tests/run_all.py` kaydı ve `docs/KULLANICI_TEST_REHBERI.md` §3.60 senaryosunu ekle -> **Beklenen Çıktı:** `check_sprint_board.py` `[OK]` döner.

### 🧹 Faz 4: Öz-Doğrulama, Dağıtım & Kapanış
1. **[Adım 1 - Tüm Kapılar & Dağıtım]:** `python delivery.py`, `python scripts/sync_agy_global.py`, `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` ve `python tests/run_all.py` çalıştır -> **Beklenen Çıktı:** `run_all_gates` `0 başarısız`, `tests/run_all.py` `44/44 PASS`, 4 hedef proje TEMİZ.

---

## 9. Proposed Changes (Önerilen Dosya Değişiklikleri)

### Plan Şablonu & İş Akışı Kuralları
#### [MODIFY] `.agent/templates/PLAN.template.md`
- `§1.3` altına `### 🎯 1.4 E2E Stratejik Değerlendirme (Hedef Kullanım, Best-Practice Eksikleri, Vizyon, Tema & Maliyet)` bölümü (4 kompakt alt blok + `Tier 0` bypass notu) eklenir.

#### [MODIFY] `.agent/rules/development-workflow.md`
- Adım 2.1'e **"Reaktif Spec-Literalism Yasağı & Proaktif E2E Stratejik Planlama"** maddesi (Next-State Target Operating Model, 3-sınıflı Best-Practice Gap Discovery, Vizyon & Tema çapası, FinOps Maliyet & Cost Trigger) eklenir.
- Adım 2.2 `archive_plan.py` açıklamasına `check_e2e_strategic_plan_gate` (`[E2E-STRATEGY-MISSING]`, `--allow-no-e2e-strategy`, `--strict-e2e`) bilgisi eklenir.

### Deterministik Kapı & Testler
#### [MODIFY] `.agent/skills/musgoku/scripts/archive_plan.py`
- `check_e2e_strategic_plan_gate(plan_content: str, strict: bool = False, allow_warnings: bool = False) -> dict` fonksiyonu eklenir:
  - `Tier 0` / `Stratejik değerlendirme kapsam dışı` beyanında temiz `skipped` döner.
  - Aksi halde 4 alt boyutun (`Hedef Kullanım / Next-State`, `Best-Practice Eksik`, `Vizyon & Tema`, `Maliyet / FinOps`) varlığını ve `<doldur` placeholder kalmadığını doğrular.
  - Eksik boyutları `E2E-STRATEGY-MISSING` koduyla (`WARN` veya `--strict-e2e` ile `CRITICAL`) raporlar.

#### [NEW] `tests/test_e2e_strategic_plan.py`
- 6 birim + CLI entegrasyon testi (`Tier 0`, tam plan, eksik bölüm, eksik alt boyut, placeholder, `--strict-e2e`).

#### [MODIFY] `tests/run_all.py`
- `test_e2e_strategic_plan.py` regresyon paketine eklenir.

#### [NEW] `docs/specs/S2-30.feature`
- `GSW-FEAT-030` kabul Gherkin senaryoları.

---

## 10. Verification Plan (Doğrulama Planı)

### Automated Tests
```bash
python tests/test_e2e_strategic_plan.py
python .agent/skills/musgoku/scripts/run_all_gates.py --self-check
python tests/run_all.py
python delivery.py --verify
```

### Manual Verification (FAA AC 121-24C)
1. **[Adım 1 - Eksik Plan Testi]:** `§1.4` içermeyen bir taslak planda `python .agent/skills/musgoku/scripts/archive_plan.py --plan <taslak> --slug test --dry-run` çalıştır -> **Beklenen Çıktı:** `[WARN] [E2E-STRATEGY-MISSING]` ve 4 eksik boyut listelenir.
2. **[Adım 2 - Strict Kilidi]:** Aynı komutu `--strict-e2e` ile çalıştır -> **Beklenen Çıktı:** `exit 1` ile arşivleme durdurulur.
3. **[Adım 3 - Gerçek `/plan` Denemesi]:** Hedef projelerden birinde (`kalansure` veya `ocai`) yeni bir özellik için `/plan` başlat -> **Beklenen Çıktı:** Planın `§1.4` bölümünde Next-State, 3-sınıflı Best-Practice eksikleri, Vizyon/Tema uyumu ve Maliyet/FinOps tablosu somut doldurulmuş olarak gelir.

---

<!-- PRE-FLIGHT-CONTRACT:BEGIN -->
### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract — Otomatik Türetildi)
- **Dokunulan Katmanlar:** `DOCS_RULES`
- **Zorunlu Senkron Hedefleri:** `HANDOFF.md`, `docs/KULLANICI_TEST_REHBERI.md`
- **Kapsam İçi Otomatik Kontroller:** `diff_triage`
- **Kapanış Öz-Doğrulama Komutu:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` *(Bitti demeden önce sessiz koş; bulgu varsa içeride maks 2 tur onar)*
<!-- PRE-FLIGHT-CONTRACT:END -->

## 11. 🚨 Ditching & Emergency Exit (Acil Durum Tablosu)

| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |
|---|---|---|
| Mevcut testler (`test_check_handoff.py` vb.) yeni `WARN` çıktısından etkileniyor | Eski test fixture'larında `§1.4` yok | `check_e2e_strategic_plan_gate` varsayılan `WARN` (exit 0) döner; yalnız `--strict-e2e` exit 1 verir |
| `check_aviation_docs.py` `PLAN.template.md` üzerinde uyarı veriyor | Yeni bölümde FAA format sapması | `python .agent/skills/musgoku/scripts/check_aviation_docs.py` koşup sözdizimini düzelt |
| `AGENTS.md` boyutu 24 KB sınırına yaklaşıyor | Kural metni yanlışlıkla `AGENTS.md`'ye taşındı | Kural detayını yalnızca `development-workflow.md` ve `PLAN.template.md`'de tut |
