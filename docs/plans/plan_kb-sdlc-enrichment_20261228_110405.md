# Knowledge Base & SDLC Geri Besleme Zenginleştirmesi Uygulama Planı
<!--
  Kaynak: .agent/templates/PLAN.template.md · Kural: .agent/rules/development-workflow.md Adım 2.1 & 2.2 · .agent/rules/aviation-documentation-standard.md (FAA AC 121-24C + /caveman)
-->

> **Hedef Dal / Sürüm:** `main` / sonraki PATCH/MINOR (`delivery.py` senkronu dahil) · **Tarih:** `2026-12-28`  
> **Standart:** `FAA AC 121-24C Dokümantasyon Standardı + /caveman`  
> **Görevlendirilen Skill'ler:** `musgoku`, `tdd`, `seal-plan`, `code-review` (uygulama sonrası), `verify-last` (opsiyonel manuel)  
> **Kullanılan MCP'ler:** `second-brain-vault` (`consult_plan`, `verify_plan_completeness`)  
> **İlgili KANBAN Kartı:** `Yeni Kart` (`SSW-KB-001` .. `SSW-KB-006`)  
> **Desteklenen Ortamlar:** `Antigravity IDE`, `Antigravity CLI (agy)`, `Claude Code (claude)`, `OpenCode (opencode)`, `Genel Terminal / CLI`  

---

## 1. [Goal Description] (Amaç & Kapsam)

Projelerde kullanıcı kaynaklı onarımlar, mimari yaklaşımlar, **ajan önerisinden farklı sırada/öncelikte verilen kullanıcı kararları (`override`)**, **dış/çapraz AI ajan bulgularının elenmesi/kabulü (`external-agent`)** ve **`verify-sprint` / `verify-last` / `smoke-test` / `security-audit` bulgu onarımları** şu an 14 SDLC skill'inde `knowledge-base.md` dosyasına yazılmıyor; şablon↔kural çelişkisi (`Kaynak:` eksik, `append` vs `en üste`, `HANDOFF.md` §4 vs §5) ve mekanik kapı yokluğu (`sinif: TUTUM`) nedeniyle kayıtlar sessizce buharlaşıyor.

Bu plan:
1. `knowledge-base-management.md` kuralını ve `knowledge-base.template.md` şablonunu 4 kayıt tipi (`fix`, `decision`, `override`, `finding-fix`) ve tek satır makine-okur `Meta:` satırıyla (`type`, `source`, `scope`, `lock`) genişletir.
2. Tüm eksik SDLC skill'lerine (`verify-sprint`, `verify-last`, `smoke-test`, `security-audit`, `seal-plan`, `review-prd`, `spec-reconciler`, `feature-architect`, `domain-modeling`, `my-idea`, `tdd`, `denetci`, `prelaunch-audit`, `tr-app-compliance`) cerrahi KB çıkış kapısı ekler; mevcut KB yazıcılarını (`diagnosing-bugs`, `verify-prd`, `test-spec-generator`, `code-review`, `task-observer`, `git-release-workflow`) aynı meta standardına hizalar.
3. Geriye uyumlu, 0-LLM, salt stdlib çalışan `.agent/skills/musgoku/scripts/check_kb.py` doğrulama kapısını oluşturur (`W` ağırlıklı, sıfır yanlış-pozitif odaklı) ve `run_all_gates.py` + `rules_gates.py` + `AGENTS.md` + `development-workflow.md` kapı tablolarına bağlar (`knowledge-base-management.md`: `TUTUM` → `OLCULEBILIR`).
4. `HANDOFF.md` §4/§5 numara uyumsuzluğunu giderir ve `tests/test_check_kb.py` regresyon test paketini `tests/run_all.py`'ye ekler.

### Kullanıcı Değer Önerisi & Kabul Kriterleri (Gherkin Senaryosu)
```gherkin
Feature: SDLC genelinde izlenebilir ve doğrulanabilir knowledge-base.md geri beslemesi

  Scenario: Kullanıcı ajan önerisinden farklı sıra/yaklaşım seçtiğinde override kaydı zorunlu olur
    Given bir plan, PRD incelemesi veya uzlaşma oturumunda ajan Option A (1→2→3) önerir
    When kullanıcı farklı sıra veya yaklaşım (örn. 3→1 / Option B) onaylar
    Then ilgili skill knowledge-base.md dosyasına type=override ve source=user etiketli kayıt eklenmesini ister

  Scenario: Verify, smoke veya security bulgusu onarıldığında finding-fix kaydı üretilir
    Given verify-sprint, verify-last, smoke-test veya security-audit bir bulgu yakalayıp onarır
    When onarım re-audit veya re-smoke ile doğrulanır
    Then hata sınıfı başına tek type=finding-fix ve source=audit kaydı lock=<test|gate|none> ile yazılır

  Scenario: Kod veya onarım değişip knowledge-base.md güncellenmediğinde kapı uyarır
    Given git çalışma ağacında uygulama/skill kaynak dosyaları değişmiştir
    And knowledge-base.md güncellenmemiştir ve [KB-NO-CHANGE: ...] muafiyeti yoktur
    When python .agent/skills/musgoku/scripts/check_kb.py çalıştırılır
    Then W1 uyarısı üretilir ve --strict modunda exit 1 döner

  Scenario: Mevcut legacy ve ASSURE-CLASS kayıtları yanlış pozitif üretmez
    Given knowledge-base.md içinde eski tarihli kayıtlar, ## [ASSURE-CLASS] ve ### QA Beklenti / Bulgu blokları vardır
    When check_kb.py çalıştırılır
    Then eski kayıtlar format hatası olarak işaretlenmez ve yalnız yeni eklenen/git-diff blokları denetlenir
```

### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar & Düşük Güvenli Varsayımlar
- **Kural Sınıfı Terfisi (`TUTUM` → `OLCULEBILIR`) (`[Varsayım]`):** `knowledge-base-management.md` içine `kapi:` bloğu eklenecek; `rules_gates.py --emit-table` ile hem `.agent/AGENTS.md` §3 hem `.agent/rules/development-workflow.md` kapı tablosu güncellenecek ve kural `### 3.2 Ölçülemeyen kurallar` listesinden çıkacak. Geri dönüş kolay (`git revert`), ancak dağıtılan tüm hedef projelerde `run_all_gates.py` çıktısına 1 yeni kapı satırı ekler.
- **`check_kb.py` Varsayılan Davranışı (`W`-only vs `E`-blocking) (`[Varsayım]`):** Yanlış pozitif yorgunluğunu önlemek için ilk sürümde içerik/eksik güncelleme bulguları **`WARN` (`exit 0`, `--strict` ile `exit 1`)**; yalnız gizli bilgi/token sızıntısı veya bozuk encoding gibi kesin ihlaller `ERR` olur. *(Özel istisna: `[KB-NO-CHANGE: <gerekçe>]` commit/yanıt veya HANDOFF notu ile `W1` bastırılabilir).*
- **Second Brain `consult_plan` DB Bulguları:** `consult_plan` bu depo için `data-persistence` playbook'unu eşleştirdi ancak `skillSetWorks` veritabanı içermeyen pure Python/Markdown/CLI deposudur (`[SB-Karar]` `data.engine`, `data.deletion_and_retention`, `data.migration_and_rollback` bu görevde **kapsam dışı / N/A**).
- **`delivery.py` Canlı Dağıtım Etkisi (`[Varsayım]`):** `skillSetWorks/.agent/` tek gerçek kaynaktır; doğrulama sonrası `python delivery.py --dry-run` koşulacak, canlı hedef projelere dağıtım (`python delivery.py`) yalnızca kullanıcı onaylarsa yapılacak.

### 🧭 1.2 Mimari Karar Özeti (`[SB-Karar]` · `[SB-Çatışma]` · `[Varsayım]`)
| Alan / Soru | Alınan Karar | Kaynak Etiketi & Kanıt | Geri Dönüş Maliyeti |
|---|---|---|---|
| **Kayıt şeması** | 4 kayıt tipi (`fix`, `decision`, `override`, `finding-fix`) + tek satır `- **Meta:** type=... · source=... · scope=... · lock=...` | `[SB-Karar]` emsal `EMS-1a399d62` + `EMS-b1af7108` + `EMS-075ceb5f` | `easy` |
| **Geriye uyumluluk** | `## [ASSURE-CLASS]` ve `### QA Beklenti / Bulgu` formatları korunur; `check_kb.py` yalnız `git diff` ile **yeni eklenen** blokları şema açısından uyarır | `[Varsayım]` (`knowledge-base.md` 3420 satır, mevcut 4+ hedef proje) | `easy` |
| **Kapı yerleşimi** | Ayrı `check_kb.py` (stdlib, `check_handoff.py` benzeri bağımsız kapı) + `run_all_gates.py` kaydı | `[SB-Karar]` emsal `PLN-7350d0ea` (modüler deterministik kapı) | `easy` |
| **Kayıt yönü** | **En üste değil, dosya sonuna `append`** (git diff ve `assurance_ledger.py` `.open("a")` ile birebir uyumlu); şablon satır 15 düzeltilir | `[Varsayım]` (mevcut `AGENTS.md` §1 + `assurance_ledger.py:826`) | `easy` |
| **Yeni skill açma** | Yeni skill **açılmaz**; tüm değişiklik mevcut kural/şablon/skill dosyalarında yapılır (token bütçesi koruması) | `[SB-Karar]` (`AGENTS.md` Proje Bazlı Ek Kurallar) | `easy` |
| **Kardeş repo (`SecondBrainVaultMCP`)** | Bu plan `skillSetWorks` içinde **standalone** tamamlanır; Vault Collector / `qa-ogrenme-motoru` parser genişletmesi ayrı takip işidir | `[SB-Karar]` emsal `PLN-073cda4d` | `easy` |

### ⏸️ 1.3 Kapsam Dışı Bırakılanlar, Bilinçli Teknik Borç & Ölçek Tetikleyicileri (`Seam` + `Trigger`)
| Ertelenen Özellik / Bilinçli Borç | Koruyucu Mimari Dikiş (`Seam`) | Yükseltme Eşiği (`Upgrade Trigger`) |
|---|---|---|
| `SecondBrainVaultMCP` Collector'ının yeni `type=override` ve `source=external-agent` alanlarını otomatik indekslemesi | `Meta:` satırı deterministik `key=value` formatında (`·` ayraçlı) | Vault tarafında override/finding-fix sorguları yoğunlaştığında kardeş repo görevi aç |
| `knowledge-base.md` otomatik kural/skill terfi (promotion) otomasyonu | `check_kb.py` `W4` (mükerrer konu / 2+ eşleşme uyarısı) yalnız uyarı üretir | Aynı başlık/sınıf ≥ 3 farklı projede tekrarlandığında |
| `check_kb.py` içindeki `W1` uyarısının `ERR` (hard-block) yapılması | `--strict` bayrağı ve `KB_GATE_CODES` sabit tablosu | 30 günlük gerçek kullanımda yanlış pozitif oranı `< %5` ölçüldüğünde |
| `skillSetWorks` `PROJECT.md` meta alanlarının (`vision`, `repo_topology`, `team_size`) Vault'ta doldurulması | Salt okunur Vault sınırı (ajan Vault'a yazmaz) | Kullanıcı istediğinde manuel `raw/` veya Vault güncellemesi |
| Veritabanı/soft-delete/pagination (`consult_plan` `data-persistence` eşleşmesi) | N/A — bu repo DB kullanmaz | Repo CLI'dan web servisine dönerse |

### 🎯 1.4 E2E Stratejik Değerlendirme (Hedef Kullanım, Best-Practice Eksikleri, Vizyon, Tema & Maliyet)

#### 1.4.1 Bundan Sonra Kullanım Kararı (Target Operating Model / Next-State)
- **Mevcut Durum (As-Is) -> Hedef Kullanım (To-Be):**
  - *As-Is:* `knowledge-base.md` yalnız `diagnosing-bugs`, `verify-prd`, `test-spec-generator`, `code-review`, `task-observer` ve genel oturum sonu kuralında anılıyor; 14 SDLC skill'i ve `check_handoff.py` KB'den habersiz.
  - *To-Be:* Planlama/karar (`review-prd`, `spec-reconciler`, `seal-plan`, `feature-architect`, `domain-modeling`, `my-idea`), geliştirme/onarım (`tdd`, `diagnosing-bugs`, `code-review`) ve doğrulama (`verify-sprint`, `verify-last`, `smoke-test`, `security-audit`, `prelaunch-audit`, `tr-app-compliance`, `denetci`) aşamalarının tamamı tek satır `Meta:` formatıyla `<repo-kök>/knowledge-base.md`'ye **append** eder; `check_kb.py` her `run_all_gates.py` koşumunda unutulan kayıtları, eksik `Kaynak:`/`Değerlendirilen Alternatifler` alanlarını ve tekrar eden sınıfları hafif `WARN` ile yakalar.
- **Eski Akış / Veri Geçişi & Kaldırma (Migration / Deprecation):** Eski KB kayıtları silinmez veya yeniden yazılmaz. `knowledge-base.template.md`'deki çelişkili *"yeni kayıt en üste eklenir"* satırı kaldırılıp `append` (dosya sonuna) tek standardına çekilir. `HANDOFF.md` §4/§5 numara atıfları `HANDOFF.template.md` (`§4 Bu Projede Alınan Kararlar`) ile hizalanır.

#### 1.4.2 Proaktif Best-Practice Eksik Tespiti (Gap Discovery)
| Tespit Edilen Eksik / Kör Nokta | Karar | Gerekçe / Bağlantı |
|---|---|---|
| Dış/çapraz AI ajan bulgularının (AI slop eleme dahil) kaynağı (`EMS-075ceb5f`) | `Plana Dahil (Must-Have)` | `source=external-agent` değeri `Meta:` satırına eklenir; başka ajanın önerisi neden kabul/reddedildi izlenir. |
| Kullanıcı *"ne istiyorum"* unutma riski (`EMS-b1af7108`) | `Plana Dahil (Must-Have)` | `type=override` + `source=user` ile *"Ajan önerisi → Kullanıcı seçimi/sırası → Gerekçe"* kalıcılaşır. |
| Secret/PII sızıntısı riski (`knowledge-base.md` büyürken) | `Plana Dahil (Must-Have)` | `check_kb.py` `E1` kuralıyla açık API key/token desenlerini yeni eklenen satırlarda reddeder. |
| Token bütçesi şişme riski (`SKILL.md` ve `AGENTS.md` büyümesi) | `Plana Dahil (Must-Have)` | Her skill'e en fazla 2-4 satırlık kompakt KB kancası eklenir; `check_token_budget.py --enforce` ile doğrulanır. |
| Gürültü/şişme riski (her küçük typo için KB kaydı) | `Plana Dahil (Must-Have)` | Minor rötüşlerde `[KB-NO-CHANGE: gerekçe]` muafiyeti ve *"sınıf başına tek kayıt"* kuralı korunur. |
| `assurance_ledger.py lesson` çıktısının yeni `Meta:` satırını taşıması | `Plana Dahil (Must-Have)` | Yeni `## [ASSURE-CLASS]` kayıtları `Meta: type=finding-fix · source=audit · scope=project · lock=...` satırıyla yazılır; eski başlık formatı bozulmaz. |
| `SecondBrainVaultMCP` parser senkronu | `Ertelendi (Seam+Trigger)` | Kardeş repo kuralı gereği (`PLN-073cda4d`) bu plan `skillSetWorks` içinde standalone kalır. |

#### 1.4.3 Proje Vizyonu & Tema Uyumu (`PRODUCT.md` + `DESIGN.md`)
- **Vizyon Uyumu:** `skillSetWorks` projeler arası ortak ajan anayasası ve dağıtım kaynağıdır; `knowledge-base.md` yazımını ölçülebilir ve SDLC boyunca kesintisiz yapmak doğrudan çekirdek vizyonu güçlendirir.
- **Tema & Tasarım Dili Bütünlüğü:** `Tier 0 / UI Kapsam Dışı` (yalnız Markdown kural/skill/şablon + Python CLI kapısı ve testler).

#### 1.4.4 Maliyet & Bütçe Değerlendirmesi (FinOps / Cost Impact)
| Maliyet Boyutu | Mevcut / Planlanan Etki | Bütçe / Charter Uyumu | Maliyet Eşiği (`Cost Trigger`) |
|---|---|---|---|
| **Altyapı / Cloud / Harici API** | `$0` — pure Python 3.11+ stdlib + Markdown | Charter `budget_ceiling` ile tam uyumlu | Yok (sıfır harici servis) |
| **Token / Context Yükü** | Skill başına +2-4 satır (~30–60 token), `AGENTS.md` ~+100 byte (24 KB sınırının çok altında) | `check_token_budget.py --enforce` geçecek | `check_token_budget.py` eşiğine yaklaşılırsa ayrı referans dosyasına taşınır |
| **Operasyon & Bakım Yükü** | Düşük — tek `check_kb.py` + 1 regresyon testi + `delivery.py` | Mevcut mimariyle tam uyumlu | Yanlış pozitif şikâyeti → kod/kural eşiği gevşetilir |

---

## 2. 🏛️ Council Deliberation & Alternatif Yaklaşımlar (2+ Seçenek İncelemesi)

| Seçenek | Yaklaşım | Avantajlar (+) | Riskler / Dezavantajlar (-) | Borda Puanı |
|---|---|---|---|:---:|
| **Option A (Modüler `check_kb.py` + Kompakt Kanca)** | Ayrı `check_kb.py` (stdlib, `W`-ağırlıklı, git-diff odaklı), `knowledge-base-management.md` `OLCULEBILIR` terfisi, 14 eksik skill'e 2–4 satırlık KB kancası | Tek sorumluluk (SRP), `test_check_handoff.py` kırılmaz, `rules_gates.py` ile otomatik tablo senkronu, sıfır geriye-uyumsuzluk riski | `AGENTS.md` ve `development-workflow.md` kapı tablosuna 1 satır eklenir | **2.9** |
| **Option B (`check_handoff.py` içine gömme)** | KB kontrollerini `check_handoff.py` içine eklemek | Yeni `.py` dosyası açılmaz | İki dosya tek sorumluluk kuralını (`knowledge-base-management.md` §0) bozar; `HANDOFF.md` ve `knowledge-base.md` hataları birbirini maskeler; `knowledge-base-management.md` `TUTUM` kalır | 1.6 |
| **Option C (Hard-block `ERR` + tam dosya lint)** | Tüm `knowledge-base.md` dosyasını katı şemayla tarayıp `exit 1` döndürmek | Yüksek katılık | Mevcut 3420 satırlık ve 4+ projedeki eski KB kayıtlarında yoğun yanlış pozitif üretir; ajan kapıyı susturur (`2026-10-13` dersi) | 1.1 |

- **Seçilen Yol & Gerekçe:** **Option A** — `check_kb.py` modüler kapısı + geriye uyumlu `git-diff` denetimi + kompakt skill kancaları + `HANDOFF.md` §4/§5 hizalaması.

---

## 3. User Review Required (Kullanıcı İncelemesi & Kritik Kararlar)

> [!IMPORTANT]
> Onay öncesi gözden geçirmeniz gereken 3 nokta:
> 1. `knowledge-base-management.md` `sinif: TUTUM` → `sinif: OLCULEBILIR` olacak (yeni `check_kb.py` kapısı `AGENTS.md` §3 ve `development-workflow.md` tablosuna eklenecek).
> 2. `check_kb.py` başlangıçta içerik/güncelleme eksiklerini **`WARN`** (non-blocking) üretecek; `--strict` ile hata olur. Yalnız yeni eklenen satırlardaki açık secret/token sızıntısı **`ERR`** (blocking) olur.
> 3. Doğrulama sonunda `python delivery.py --dry-run` çalıştırılacak; **hedef projelere canlı dağıtım (`python delivery.py`)** bu plan kapsamında otomatik yapılmayacak, ayrıca onayınız beklenecek.
>
> **2-Modlu Onay Seçenekleri (Planı Nasıl İlerletelim?):**
> - **Seçenek A — Mühürle & Sıraya Al (`/seal-plan` / `"planı mühürle, kodlama yapma"`):** Planı `docs/plans/` altına arşivler ve `HANDOFF.md` §3 backlog'una `⬜ Bekliyor` olarak mühürler; kodlama yapmadan durur.
> - **Seçenek B — Onayla & Hemen Başla (`Proceed` / `"onayla ve başla"`):** Faz 0 mühürlemesini yapıp Faz 1 (TDD kırmızı test) → Faz 4 doğrulama akışını kesintisiz çalıştırır.

## 4. Open Questions (Açık Sorular)
Açık soru bulunmamaktadır. (Yalnız canlı hedef projelere `delivery.py` dağıtımı isteyip istemediğinizi uygulama sonrası onay adımında belirtebilirsiniz.)

---

## 5. 📋 Sprint, HANDOFF & KANBAN Durumu (Deterministik Görev Kimlikleri)
| Görev ID (`[DOM]-[TIP]-[NO]`) | Mevcut Durum | Hedef Durum (Proceed Sonrası) | Kapsam / KANBAN Kartı |
|---|---|---|---|
| `SSW-KB-001` | `Bekliyor` | `Yapıldı` | Kural + Şablon: 4 kayıt tipi (`fix`, `decision`, `override`, `finding-fix`), `Meta:` satırı, `append` tek standardı, `HANDOFF` §4/§5 hizalaması |
| `SSW-KB-002` | `Bekliyor` | `Yapıldı` | `check_kb.py` TDD + `tests/test_check_kb.py` + `tests/run_all.py` kaydı |
| `SSW-KB-003` | `Bekliyor` | `Yapıldı` | `rules_gates.py --emit-table`, `run_all_gates.py`, `AGENTS.md`, `development-workflow.md` kapı entegrasyonu |
| `SSW-KB-004` | `Bekliyor` | `Yapıldı` | Eksik doğrulama/onarım skill'leri (`verify-sprint`, `verify-last`, `smoke-test`, `security-audit`, `prelaunch-audit`, `tr-app-compliance`, `denetci`) + `assurance_ledger.py` `Meta:` uyumu |
| `SSW-KB-005` | `Bekliyor` | `Yapıldı` | Eksik plan/karar/inşa skill'leri (`seal-plan`, `review-prd`, `spec-reconciler`, `feature-architect`, `domain-modeling`, `my-idea`, `tdd`) + mevcut KB skill'lerinin hizalaması (`diagnosing-bugs`, `verify-prd`, `code-review`, `test-spec-generator`, `task-observer`, `git-release-workflow`) |
| `SSW-KB-006` | `Bekliyor` | `Yapıldı` | Tam doğrulama (`run_all.py`, `run_all_gates.py --self-check`, `rules_gates.py --strict`, `check_token_budget.py --enforce`, `delivery.py --dry-run`) + `walkthrough.md` arşivi |

### 5.1 🔗 Kardeş Uygulama (Cross-Repo) Etkisi & Yürütme Sahipliği
Tek Repo / Kardeş Uygulama Etkisi Yok. *(Opsiyonel takip notu: `SecondBrainVaultMCP` Collector/öğrenme motoru genişletmesi bu planın dışında ayrı görev olarak önerilebilir.)*

### 5.2 🛡️ Ön-Mühürleme Çakışma, Tekrar ve Sıralı Plan Ezme Matrisi (Pre-Seal Conflict Check)
`python .agent/skills/musgoku/scripts/plan_conflict_guard.py` çalıştırıldı (Kritik: `0`, Uyarı: `1`).

| Hedef / Yüzey | Sınıflandırma | İlgili Canlı Dosya / Bekleyen Plan | Alınacak Önlem |
|---|---|---|---|
| `.agent/rules/knowledge-base-management.md` | `SHARED_SURFACE_OVERWRITE` (Uyarı) | `docs/plans/council_plan_token-cost-tracking_20261125_105503.md` | Cerrahi `edit_file` ile yalnız yeni `Meta:`, 4 kayıt tipi, `kapi:` ve §4/§5 düzeltmesi eklenecek; mevcut token takip bölümleri korunacak / diğer plan uygulanırken `git diff` ile çakışmasız birleştirilecek. |
| `.agent/skills/musgoku/scripts/check_kb.py` + `tests/test_check_kb.py` | `NEW_CLEAN` | — | Doğrudan oluşturulabilir. |

### 5.3 🔒 PRD Faz / Kapı Kilidi & Özellik Bayrağı Sözleşmesi (Phased Scope Guard)
Tek Faz / Bayrak Kısıtı Yok.

---

## 6. 🏗️ 5 Katmanlı Dikey Dilim Mimarisi (Full-Stack Vertical Slice)

> Not: `skillSetWorks` uygulama kodu/DB/UI içermez; 5 katman burada **kural-şablon-kapı-skill-dağıtım** dikey dilimi olarak eşlenir.

| Katman | Yapılacak İşlem / Değişiklik | İlgili Dosya / Şema |
|---|---|---|
| **1. Kural / Şema Sözleşmesi** | 4 kayıt tipi, `Meta:` satırı, `external-agent` kaynağı, `append` tek kuralı, `sinif: OLCULEBILIR` + `kapi:`, `HANDOFF` §4 hizalaması | `.agent/rules/knowledge-base-management.md`, `.agent/templates/knowledge-base.template.md`, `.agent/rules/handoff-session-continuity.md` |
| **2. Deterministik Kapı (CLI)** | `check_kb.py` (`E1` secret sızıntısı, `W1` kod/skill değişti KB değişmedi, `W2` yeni blokta `Kaynak:`/`Meta:` eksik, `W3` karar/override bloğunda `Değerlendirilen Alternatifler` boş, `W4` aynı başlık/sınıf 2+ kez) | `.agent/skills/musgoku/scripts/check_kb.py` |
| **3. Orkestrasyon & Tablo Senkronu** | `run_all_gates.py` kaydı + `REMEDIATION_HINTS`, `rules_gates.py` ile `AGENTS.md` ve `development-workflow.md` kapı tablosu senkronu | `.agent/skills/musgoku/scripts/run_all_gates.py`, `.agent/AGENTS.md`, `.agent/rules/development-workflow.md` |
| **4. SDLC Skill Entegrasyonu** | 14 eksik skill'e kompakt KB çıkış kancası + 6 mevcut KB yazıcısına `Meta:` uyumu + `assurance_ledger.py` `Meta:` satırı | `.agent/skills/*/SKILL.md`, `.agent/skills/verify-prd/scripts/assurance_ledger.py` |
| **5. Doğrulama & Dağıtım Döngüsü** | `tests/test_check_kb.py` + `tests/run_all.py` + `delivery.py --dry-run` + `test_rule_gates.py` + `check_token_budget.py` | `tests/test_check_kb.py`, `tests/run_all.py` |

---

## 7. 🎨 Tema ve Bileşen İskeleti Sözleşmesi
Salt Kural/CLI/Skill Altyapısı — UI Kapsam Dışı (`Tier 0`).

### 7.1 🖼️ UI/UX Ön-Tasarım Önizlemesi
`Tier 0: Salt CLI/Markdown — UI Kapsam Dışı`

---

## 8. 🧪 TDD Kırmızı-Yeşil Dikiş Noktaları (Seams) ve Sıralı İcra Fazları (FAA AC 121-24C)

### 📌 Faz 0: Onay Sonrası Mühürleme
1. **[Adım 1 - Ön-Mühürleme Çakışma Kalkanı & Arşivleme]:** `python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan-yolu> --slug kb-sdlc-enrichment --seal-handoff` -> **Beklenen Çıktı:** `plan_conflict_guard.py` temiz, `[ARCHIVED] docs/plans/plan_kb-sdlc-enrichment_*.md`.
2. **[Adım 2 - HANDOFF Kontrolü]:** `python .agent/skills/musgoku/scripts/check_handoff.py` -> **Beklenen Çıktı:** `0` hata, `0` W3/W4 uyarısı.

### 🔴 Faz 1: Dikiş Noktası & Kırmızı Test (Red Loop — `check_kb.py`)
Test dikiş noktası (`seam`): `check_kb.validate_kb(root: Path, ignore_git_diff: bool = False) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]` ve CLI exit kodu (`--strict`).
1. **[Adım 1 - Kırmızı Test Yaz & Koştur]:** `tests/test_check_kb.py` oluştur (`E1` yeni satırda secret sızıntısı, `W1` kaynak/skill değişti KB değişmedi, `W1` `[KB-NO-CHANGE: gerekçe]` muafiyeti, `W2` yeni kayıtta `Kaynak:`/`Meta:` eksik, `W3` yeni `decision`/`override` bloğunda `Değerlendirilen Alternatifler` boş, `W4` aynı hata/sınıf başlığı ≥2 kez, geriye uyumluluk: eski blok ve `## [ASSURE-CLASS]` sıfır uyarı, gerçek `skillSetWorks` reposu `0` hata) ve `python tests/test_check_kb.py` çalıştır -> **Beklenen Çıktı:** `FAIL` (`check_kb` henüz yok).

### 🟢 Faz 2: Minimal Geçiş Kodu (Green Loop — `check_kb.py` + `tests/run_all.py`)
1. **[Adım 1 - `check_kb.py` Oluştur]:** `.agent/skills/musgoku/scripts/check_kb.py` (pure Python stdlib; `git diff --unified=0 -- knowledge-base.md` ile **yalnız eklenen satırları** denetler; `git` yoksa güvenli no-op / başlık taraması yapar) -> **Beklenen Çıktı:** `python tests/test_check_kb.py` **PASS**.
2. **[Adım 2 - Test Runner Kaydı]:** `tests/run_all.py` `TEST_SCRIPTS` listesine `("Test Check KB", HERE / "test_check_kb.py")` ekle.

### 🧩 Faz 3: Kural, Şablon, Kapı Tablosu & SDLC Skill Entegrasyonu
1. **[Adım 1 - Kural & Şablon Hizalaması]:**
   - `.agent/rules/knowledge-base-management.md`: `sinif: OLCULEBILIR` + `kapi:` (`check_kb.py`), 4 kayıt tipi (`fix`, `decision`, `override`, `finding-fix`), `Meta:` satırı, `source=user|agent|audit|external-agent`, `append` tek kuralı, `HANDOFF.md` §5 → §4 düzeltmesi, `[KB-NO-CHANGE: gerekçe]` muafiyet kuralı.
   - `.agent/templates/knowledge-base.template.md`: `append` (dosya sonu) notu, `Kaynak:`, `Meta:` satırı ve 4 kayıt tipi şablonu.
   - `.agent/rules/handoff-session-continuity.md`: `§4 kararlar` tutarlılık teyidi ve KB çıkış hatırlatması.
   - `.agent/rules/bug-diagnosis-enforcement.md`: `type=fix` + `Meta:` satırı referansı.
2. **[Adım 2 - Kapı Orkestrasyonu & Tablo Senkronu]:**
   - `.agent/skills/musgoku/scripts/run_all_gates.py`: `Bilgi Tabanı (knowledge-base.md)` kapısını ve `REMEDIATION_HINTS` girdisini ekle (`DOC_OR_AGENT_PREFIXES` kapsamı uyumlu).
   - `python .agent/skills/musgoku/scripts/rules_gates.py --emit-table` çıktısıyla `.agent/AGENTS.md` §3 ve `.agent/rules/development-workflow.md` Adım 4 tablolarını güncelle; `knowledge-base-management.md`'yi `AGENTS.md` §3.2 `Ölçülemeyen kurallar` listesinden çıkar.
3. **[Adım 3 - 14 Eksik SDLC Skill + 6 Mevcut KB Skill + `assurance_ledger.py`]:**
   - **Doğrulama & Güvenlik (Finding-Fix):** `verify-sprint`, `verify-last`, `smoke-test`, `security-audit`, `prelaunch-audit`, `tr-app-compliance`, `denetci` (`SKILL.md` sonuna 2–3 satırlık kompakt `KB Çıkış Kapısı` bölümü).
   - **Planlama, Karar & İnşa (Decision / Override / Fix):** `seal-plan`, `review-prd`, `spec-reconciler`, `feature-architect`, `domain-modeling`, `my-idea`, `tdd` (`SKILL.md` içinde kullanıcı onayı/sıra sapması/çelişki çözümü/ADR/fikir eleme/seam kararı için kompakt `KB Çıkış Kapısı`).
   - **Mevcut KB Yazıcıları (Meta Hizalaması):** `diagnosing-bugs` (`fix-bug-report.md`), `verify-prd` (`SKILL.md` + `assurance_ledger.py` `lesson()`), `test-spec-generator`, `code-review`, `task-observer`, `git-release-workflow` (`commitx-protocol.md`).

### 🧹 Faz 4: Öz-Doğrulama, Kapanış & Dağıtım Önizlemesi
1. **[Adım 1 - Tüm Test & Kapı Doğrulaması]:**
   - `python tests/run_all.py`
   - `python .agent/skills/musgoku/scripts/rules_gates.py --strict`
   - `python .agent/skills/musgoku/scripts/check_token_budget.py --enforce`
   - `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check`
   - `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"`
   - `python delivery.py --dry-run`
   -> **Beklenen Çıktı:** Tüm testler ve kapılar `[OK]` (`0` hata); token bütçesi geçer; `delivery.py --dry-run` yeni dosyayı ve güncel skill/kuralları listeler.
2. **[Adım 2 - Belge Senkronu & Walkthrough]:** `HANDOFF.md` ve bu repo `knowledge-base.md` dosyasına yeni `type=decision` kaydı ekle (yeni `Meta:` formatının ilk canlı kanıtı); `walkthrough.md` dosyasını `archive_plan.py --walkthrough --for-plan <arşivli-plan>` ile taşı.
3. **[Adım 3 - Onaylı Kapanış Menüsü]:** Değişen dosyaları, commit mesajı önerisini ve *"Hedef projelere `python delivery.py` ile dağıtılsın mı?"* sorusunu sun; onaysız commit/push/dağıtım yapma.

---

## 9. Proposed Changes (Önerilen Dosya Değişiklikleri)

### 1. Çekirdek Kural & Şablon
#### [MODIFY] `.agent/rules/knowledge-base-management.md`
- `sinif: TUTUM` → `sinif: OLCULEBILIR` + `kapi:` (`python .agent/skills/musgoku/scripts/check_kb.py`).
- 4 kayıt tipi (`fix`, `decision`, `override`, `finding-fix`) + `- **Meta:**` + `source=user|agent|audit|external-agent` + `[KB-NO-CHANGE: gerekçe]`.
- `HANDOFF.md` §5 kararlar atfını `§4` olarak düzelt; *"append (dosya sonuna)"* tek kuralını sabitle.

#### [MODIFY] `.agent/templates/knowledge-base.template.md`
- *"en üste eklenir"* → *"dosya sonuna append edilir"*.
- `Kaynak:`, `Meta:` satırı ve 4 kayıt tipi şablonu ekle.

#### [MODIFY] `.agent/rules/handoff-session-continuity.md`
- §4 kararlar ↔ `knowledge-base.md` yönlendirme satırını hizala.

#### [MODIFY] `.agent/rules/bug-diagnosis-enforcement.md`
- Bölüm 3.3'te `type=fix` + `Meta:` satırını referansla.

### 2. Deterministik Kapı & Regresyon Testi
#### [NEW] `.agent/skills/musgoku/scripts/check_kb.py`
- `validate_kb(root, ignore_git_diff=False)` ve CLI (`--root`, `--strict`, `--ignore-git-diff`, `--json`).
- Kodlar: `E1` (yeni satırda secret/token sızıntısı), `W1` (kaynak/skill değişti, `knowledge-base.md` değişmedi ve `[KB-NO-CHANGE:` yok), `W2` (yeni KB bloğunda `Meta:` veya `Kaynak:` eksik), `W3` (yeni `decision`/`override` bloğunda `Değerlendirilen Alternatifler` boş), `W4` (aynı başlık/sınıf 2+ kez — terfi adayı).
- Geriye uyumluluk: yalnız `git diff --unified=0 -- knowledge-base.md` eklenen satırları `E1`/`W2`/`W3` için taranır; `## [ASSURE-CLASS]` ve `### QA Beklenti / Bulgu` blokları tanınır.

#### [NEW] `tests/test_check_kb.py`
- Gerçek repo, boş/kapsam dışı dizin, `E1`, `W1`, `[KB-NO-CHANGE:]` muafiyeti, `W2`, `W3`, `W4`, geriye uyumluluk ve `--strict` testleri.

#### [MODIFY] `tests/run_all.py`
- `Test Check KB` girdisini `TEST_SCRIPTS` listesine ekle.

### 3. Orkestrasyon & Tablo Senkronu
#### [MODIFY] `.agent/skills/musgoku/scripts/run_all_gates.py`
- `Bilgi Tabanı (knowledge-base.md)` kapısı ve `REMEDIATION_HINTS` girişi.

#### [MODIFY] `.agent/AGENTS.md`
- `<!-- GATE-TABLE:BEGIN..END -->` tablosunu `rules_gates.py` ile eşitle; `knowledge-base-management.md`'yi §3.2 `Ölçülemeyen kurallar` listesinden çıkar.

#### [MODIFY] `.agent/rules/development-workflow.md`
- Adım 4 kapı tablosunu `rules_gates.py` ile eşitle; Adım 5'te `Meta:` ve `override`/`finding-fix` hatırlatmasını ekle.

### 4. SDLC Skill'leri (Kompakt 2–4 Satırlık KB Çıkış Kancaları)
#### [MODIFY] Doğrulama & Güvenlik (7 skill)
- `.agent/skills/verify-sprint/SKILL.md` (Aşama 5: `finding-fix` + `source=audit` + `lock=test|gate`)
- `.agent/skills/verify-last/SKILL.md` (Aşama 4: kalıcı onarımlar `finding-fix`)
- `.agent/skills/smoke-test/SKILL.md` (Aşama 3: onarılan smoke bulgusu `finding-fix`)
- `.agent/skills/security-audit/SKILL.md` (doğrulanan zafiyet + en küçük düzeltme `finding-fix`)
- `.agent/skills/prelaunch-audit/SKILL.md` (kritik/blocker bulgu onarımı `finding-fix`)
- `.agent/skills/tr-app-compliance/SKILL.md` (mevzuat uyum kararı/onarımı `decision`/`finding-fix`)
- `.agent/skills/denetci/SKILL.md` (onaylanan sistem/hijyen bulguları `finding-fix`/`decision`)

#### [MODIFY] Planlama, Karar & İnşa (7 skill)
- `.agent/skills/seal-plan/SKILL.md` (kapsam/sıra/ertelemeler `decision`/`override`)
- `.agent/skills/review-prd/SKILL.md` (konsey/kullanıcı kararları + sıra sapmaları `decision`/`override`)
- `.agent/skills/spec-reconciler/SKILL.md` (`Koda Uydur` vs `Şartnameye Uydur` seçimi `decision`/`override`)
- `.agent/skills/feature-architect/SKILL.md` (onaylanan/ertelenen konsey kararları `decision`/`override`)
- `.agent/skills/domain-modeling/SKILL.md` (ADR açılmayan ama kalıcı domain/kavram kararları `decision`)
- `.agent/skills/my-idea/SKILL.md` (`[DROPPED]`/`[DEFERRED]` gerekçeleri ve seçilen fikir kararı `decision`)
- `.agent/skills/tdd/SKILL.md` (mutasyon/regresyon bulgusu veya kritik `seam` kararı `fix`/`decision`)

#### [MODIFY] Mevcut KB Yazıcıları (Meta Hizalaması — 6 skill + 1 script)
- `.agent/skills/verify-prd/scripts/assurance_ledger.py` (`lesson()` yeni kayıtlara `Meta: type=finding-fix · source=audit · scope=project · lock=...` satırı ekler)
- `.agent/skills/verify-prd/SKILL.md` (`lesson` formatına `Meta:` atfı)
- `.agent/skills/diagnosing-bugs/references/fix-bug-report.md` (`type=fix` + `Meta:` atfı)
- `.agent/skills/test-spec-generator/SKILL.md` (Adım 8'de `Meta: type=finding-fix · source=audit|user`)
- `.agent/skills/code-review/SKILL.md` (konsey/rejection-log/dış-ajan bulgu kararlarında `source=external-agent|agent`)
- `.agent/skills/task-observer/SKILL.md` (`Meta:` satırı uyumu)
- `.agent/skills/git-release-workflow/references/commitx-protocol.md` (Adım 2'de `check_kb.py` / `[KB-NO-CHANGE: ...]`)

---

## 10. Verification Plan (Doğrulama Planı)

### Automated Tests (Otomasyon Testleri)
```bash
# 1. Yeni kapı regresyon testi (Faz 1 kırmızı -> Faz 2 yeşil)
python tests/test_check_kb.py

# 2. Kural sınıfı & tablo senkronu
python .agent/skills/musgoku/scripts/rules_gates.py --strict

# 3. Token ve context bütçesi
python .agent/skills/musgoku/scripts/check_token_budget.py --enforce

# 4. Tüm repo test paketi + birleşik kapı öz-doğrulaması
python tests/run_all.py
python .agent/skills/musgoku/scripts/run_all_gates.py --self-check

# 5. Skill sözleşme & tetikleyici testleri
cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"

# 6. Dağıtım önizlemesi (hedef projelere yazmadan)
python delivery.py --dry-run
```

### Manual Verification (Kullanıcı Doğrulama Adımları — FAA AC 121-24C Standardı)
1. **[Adım 1 - Kural/Şablon]:** `.agent/templates/knowledge-base.template.md` aç -> **Beklenen Çıktı:** `append` notu, `Kaynak:`, `Meta:` ve 4 kayıt tipi (`fix`, `decision`, `override`, `finding-fix`) net görünür.
2. **[Adım 2 - Kapı Çıktısı]:** `python .agent/skills/musgoku/scripts/check_kb.py --root .` çalıştır -> **Beklenen Çıktı:** `[OK] check_kb:` basılır, mevcut 3420 satırlık legacy KB kayıtlarında yanlış pozitif uyarı üretilmez.
3. **[Adım 3 - Skill Kancası]:** `.agent/skills/verify-sprint/SKILL.md` ve `.agent/skills/spec-reconciler/SKILL.md` sonunu kontrol et -> **Beklenen Çıktı:** Kompakt KB çıkış kancaları `finding-fix` / `override` / `decision` tiplerini doğru eşleştirir.

---

<!-- PRE-FLIGHT-CONTRACT:BEGIN -->
### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract — Otomatik Türetildi)
- **Dokunulan Katmanlar:** `DOCS_RULES`
- **Zorunlu Senkron Hedefleri:** `HANDOFF.md`, `PRODUCT.md (veya docs/*-prd.md)`, `docs/KULLANICI_TEST_REHBERI.md`
- **Kapsam İçi Otomatik Kontroller:** `diff_triage`
- **Kapanış Öz-Doğrulama Komutu:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` *(Bitti demeden önce sessiz koş; bulgu varsa içeride maks 2 tur onar)*
<!-- PRE-FLIGHT-CONTRACT:END -->

<!-- PRE-SEAL-CONFLICT-AUDIT:BEGIN -->
## ⚠️ Ön-Mühürleme Çakışma, Tekrar ve Sıralı Plan Ezme Analizi (Pre-Seal Conflict Audit)
- **Genel Sınıflandırma:** `SHARED_SURFACE_OVERWRITE` (Kritik: `0` · Uyarı: `1`)

| Seviye | Sınıflandırma | Hedef | Tespit & İlgili Kaynak | Önerilen Eylem |
|---|---|---|---|---|
| 🟡 WARNING | `SHARED_SURFACE_OVERWRITE` | `.agent/rules/knowledge-base-management.md` | Bekleyen `docs/plans/council_plan_token-cost-tracking_20261125_105503.md` planı da `.agent/rules/knowledge-base-management.md` dosyasını `[MODIFY]` ediyor; sıralı geliştirme sırasında kod ezme riski var. | İkinci plan geliştirilirken `docs/plans/council_plan_token-cost-tracking_20261125_105503.md` içindeki değişiklikler korunarak birleştirilmelidir. |
<!-- PRE-SEAL-CONFLICT-AUDIT:END -->

## 11. 🚨 Ditching & Emergency Exit (Plan Geri Dönüş ve Acil Durum Tablosu)

| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |
|---|---|---|
| `test_rule_gates.py` `E7`/`E8` tablo drift hatası | `AGENTS.md` veya `development-workflow.md` tablosu `rules_gates.py` çıktısıyla birebir eşleşmiyor | `python .agent/skills/musgoku/scripts/rules_gates.py --emit-table` çıktısını her iki dosyaya yeniden uygula |
| `check_token_budget.py --enforce` fail | Skill'lere eklenen KB kancaları bütçeyi aştı | Kancaları tek satırlık referansa (`knowledge-base-management.md` §1) sıkıştır |
| `check_kb.py` eski KB kayıtlarında yanlış pozitif | `git diff` yerine tüm dosya tarandı | `validate_kb` içinde içerik taramasını yalnız `git diff --unified=0` eklenen (`+`) satırlara kilitle |
| `test_assurance_ledger.py` fail | `lesson()` içine eklenen `Meta:` satırı mevcut assert'ü kırdı | Mevcut test beklentilerini incele; başlık/bölüm sırasını bozmadan `Meta:` satırını `### Problem` üstüne yerleştir ve testi güncelle |
| Acil tam geri dönüş | Beklenmeyen dağıtım veya sözleşme kırılması | `git diff` ile yalnız ilgili dosyaları geri al (`git checkout -- ...`); yeni dosyaları (`check_kb.py`, `test_check_kb.py`) kaldır |
