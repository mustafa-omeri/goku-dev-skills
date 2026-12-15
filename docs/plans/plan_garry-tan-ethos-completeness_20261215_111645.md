# Garry Tan ETHOS ("Boil the Ocean") Cerrahi Entegrasyonu Uygulama Planı
<!--
  Kaynak Şablon: .agent/templates/PLAN.template.md
  Kural: .agent/rules/development-workflow.md Adım 2.1 & 2.2 · .agent/rules/aviation-documentation-standard.md (FAA AC 121-24C + /caveman)
-->

> **Hedef Dal / Sürüm:** `main` / sonraki patch-minor (`v1.58.1` veya `v1.59.0`) · **Tarih:** `2026-12-15`  
> **Standart:** `FAA AC 121-24C Dokümantasyon Standardı + /caveman`  
> **Görevlendirilen Skill'ler:** `council`, `karpathy-guidelines`, `cognitive-counsel-framework` (`/6hat`), `tdd`, `musgoku`  
> **Kullanılan MCP'ler:** `second-brain-vault` (`bootstrap`, `get_project_state`, `consult_plan`, `verify_plan_completeness`), `sequential-thinking`  
> **İlgili KANBAN Kartı:** `GSW-FEAT-031` (Yeni Kart · WIP 1/3)  
> **Desteklenen Ortamlar:** `Antigravity IDE`, `Antigravity CLI (agy)`, `Claude Code (claude)`, `OpenCode (opencode)`, `Genel Terminal / CLI`

---

## 1. Goal Description (Amaç & Kapsam)

Garry Tan'ın `gstack` (`ETHOS.md` / `SOUL.md` — *"Boil the Ocean"*) metninin, `skillSetWorks` anayasasındaki **Plan-Before-Code**, **Surgical Changes**, **PO 80/20** ve **fazlı PRD (`G0..G4`)** güvenlik duvarlarını zedelemeden, yalnızca gerçek davranışı iyileştiren **2 net delta** ile cerrahi entegrasyonu hedeflenir:

1. **Onay Sonrası Tamamlanma İtişi (Anti-Lazy-Deferral):** Plan kullanıcı tarafından onaylandıktan sonra (veya tek atışlık `Tier 0` görevlerde) ajanın uzunluk/karmaşıklık bahanesiyle *"testleri sonraya bırakalım / kalan 5 dakikalık ucu siz bağlayın"* diyerek işi yarıda kesip topu kullanıcıya atmasının yasaklanması.
2. **Workaround Yerine Kalıcı Çözüm (Real Fix Over Workaround):** Kalıcı ve temiz çözüm erişilebilirken geçici yama (*workaround*) sunulmasının yasaklanması; bilinçli bir mimari kısıt/tavan gerektiğinde bunun mutlaka `karpathy-guidelines` §2'deki `// shortcut: <tavan>, <yükseltme tetikleyicisi>` sözleşmesiyle işaretlenmesi.

> **Önemli Bağlam:** `garrytan/gstack` deposu bu repoda **Scout #46** olarak zaten incelenmiş (`scout/plans/gstack.md`) ve 3 mühendislik deseni (Yıkıcı Komut Guard'ı, Çift-Model Review Paneli, Kanıt-PR) `.agent/skills/code-review/references/transferred_gstack.md` içine aktarılmıştır. Bu plan yeni bir skill veya yeni bir `transferred_*.md` dosyası açmadan mevcut yapıya cerrahi olarak bağlanır (**Zero-Bloat**).

### Kullanıcı Değer Önerisi & Kabul Kriterleri (Gherkin Senaryosu)
```gherkin
Feature: Onay Sonrası Tamamlanma İtişi ve Workaround Yasağı (Garry Tan ETHOS Süzgeci)

  Scenario: Onaylı icra yüzeyinde kuralın her oturumda aktif olması ve bütçe sınırında kalması
    Given skillSetWorks/.agent/AGENTS.md ve scripts/sync_agy_global.py güncellenmiş olmalıdır
    When herhangi bir proje oturumu başlatıldığında
    Then AGENTS.md §2.5 onaylı kapsam içinde tembel erteleme ve geçici workaround yasağını içermelidir
    And AGENTS.md dosya boyutu 24000 byte sert tavanının altında (< 17500 byte) kalmalıdır
    And scripts/sync_agy_global.py üretimi global rules/AGENTS.md aynı ilkeyi < 24000 byte sınırıyla taşımalıdır

  Scenario: Plan-Before-Code, fazlı PRD kilidi ve Surgical Changes koruması
    Given kural .agent/rules/development-workflow.md içinde Adım 3 (Geliştir) altına yerleştirilmiştir
    When geliştirici yeni bir özellik istediğinde
    Then Adım 2.1 (Plan-Before-Code) ve Adım 2.2 (Onay Kapısı) atlanamaz
    And ertelenen PRD fazları (G0..G4) "okyanusu kaynat" bahanesiyle tek seferde inşa edilemez
    And bilinçli kısayol gerektiğinde "// shortcut: <tavan>, <tetikleyici>" sözleşmesi geçerli kalır

  Scenario: Dağıtım, Scout ve Regresyon Paritesi
    Given tests/test_ethos_completeness.py paketi tests/run_all.py içine kayıtlıdır
    When python tests/run_all.py ve python .agent/skills/musgoku/scripts/run_all_gates.py --self-check çalıştırıldığında
    Then tüm sözleşme, scout, global plugin ve AGENTS.md parite testleri 0 hata ile geçmelidir

  Scenario: Hata, Bütçe Aşımı veya Dağıtım Drift'i Durumunda Güvenli Reddetme ve Geri Alma
    Given AGENTS.md 24000 byte tavanını aşarsa veya hedef projelerden birine delivery.py koşulmazsa
    When test_agy_global_plugin.py ve check_agents_parity.py çalıştırıldığında
    Then kapı kesin hata (exit != 0) döndürmeli ve yedekler/ veya git checkout ile tek adımda geri alınabilmelidir
```

### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar & Düşük Güvenli Varsayımlar
- **Hot-Zone `AGENTS.md` Güncellemesi & 5 Hedef Projeye Dağıtım (`[Council-Karar]` — Geri Dönüş: `easy` via `git` / `yedekler/`):** `.agent/AGENTS.md` global bölümü `+~220 byte` güncelleneceğinden `tests/check_agents_parity.py` yeşil kalması için `python delivery.py` ile 5 aktif hedef projeye (`ocia`, `ocai`, `FEProjectv1`, `remempin`, `kalansure`) dağıtım ve `python scripts/sync_agy_global.py` ile global Antigravity eklentisi senkronu gerekir. Onayınız olmadan dış projelere dağıtım çalıştırılmaz.
- **Second Brain `consult_plan` Playbook Notu (`[SB-Kapsam-Notu]`):** `consult_plan` bu meta-repo için genel `data-persistence` playbook'unu (`PostgreSQL`, `soft-delete`, `SQL migration`) döndürmüştür; `skillSetWorks` uygulama veritabanı içermeyen salt kural/skill dağıtım deposu olduğundan (`AGENTS.md` Proje Bazlı Ek Kurallar) veritabanı kapıları bu görevde **kapsam dışıdır**.

### 🧭 1.2 Mimari Karar Özeti (`[SB-Karar]` · `[Council-Karar]` · `[Varsayım]`)
| Alan / Soru | Alınan Karar | Kaynak Etiketi & Kanıt | Geri Dönüş Maliyeti |
|---|---|---|---|
| **Entegrasyon Yüzeyi** | **Option C — Anayasa Hot-Zone + İcra Akışı Çift Kilit** (`AGENTS.md` §2.5 + `development-workflow.md` Adım 3 + `karpathy-guidelines` §4 + `transferred_gstack.md` §5 + `sync_agy_global.py`) | `[Council-Karar]` (`council_ranker.py`: 1.00 / 3/3 oybirliği) | `easy` |
| **Ham "Boil the Ocean" Filtresi** | "Plan yerine bitmiş iş ver" ve kontrolsüz "okyanusu kaynat" reddedilir; yalnız **onaylı kapsam içi** 2 delta alınır | `[SB-Karar]` (`development-workflow.md` Adım 2.1 + `cognitive-counsel-framework` §1 PO) | `easy` |
| **Bilinçli Kısayol Çıkış Vanası** | Geçici tembel workaround yasaklanır; gerçek mimari tavan gerektiğinde mevcut `// shortcut: <tavan>, <tetikleyici>` kontratı korunur | `[SB-Karar]` (`karpathy-guidelines/SKILL.md` §2 + `transferred_ponytail.md`) | `easy` |
| **Yeni Skill / Komut Açılmaması** | Yeni `/FINISH` komutu veya wrapper skill açılmaz (Zero-Bloat & UX tabanı) | `[Council-Karar]` (`Option D` 3.67 ortalama ile elendi) | `easy` |

### ⏸️ 1.3 Kapsam Dışı Bırakılanlar, Bilinçli Teknik Borç & Ölçek Tetikleyicileri (`Seam` + `Trigger`)
| Ertelenen Özellik / Bilinçli Borç | Koruyucu Mimari Dikiş (`Seam`) | Yükseltme Eşiği (`Upgrade Trigger`) |
|---|---|---|
| Kod tabanında `// TODO: workaround` veya tetikleyicisiz `shortcut:` yakalayan yeni statik linter kapısı (`OLCULEBILIR`) | `run_all_gates.py` + `rules_gates.py` kural kapı kayıt arayüzü | Hedef projelerde 2+ sprint üst üste tetikleyicisiz `shortcut:` / sessiz workaround regresyonu gözlenirse |
| `cognitive-counsel-framework.md` §4 içi ek tekrar maddesi | `AGENTS.md` §2.5 (hot-zone) tek gerçek kaynak | Yalnız danışmanlık (kodsuz) oturumlarında tembel yarım cevap gözlenirse |

### 🎯 1.4 E2E Stratejik Değerlendirme (Hedef Kullanım, Best-Practice Eksikleri, Vizyon, Tema & Maliyet)

#### 1.4.1 Bundan Sonra Kullanım Kararı (Target Operating Model / Next-State)
- **Mevcut Durum (As-Is) -> Hedef Kullanım (To-Be):** Mevcut durumda `// shortcut:` yalnız `karpathy-guidelines` içinde pasif durmakta, onay sonrası icrada ajanın "kalanını sonraya bırakalım / workaround koyayım" demesini engelleyen tek cümlelik bir hot-zone kuralı bulunmamaktadır. Hedef durumda her oturumda `AGENTS.md` §2.5 ve global eklenti `rules/AGENTS.md` bunu otomatik yükler; `development-workflow.md` Adım 3 icra aşamasında zorunlu kılar; yeni komut öğrenmeye gerek kalmaz.
- **Eski Akış / Veri Geçişi & Kaldırma (Migration / Deprecation):** Eski hiçbir kural/komut silinmez; `transferred_gstack.md` v1 (3 desen) korunur ve §5 ile genişletilir. `delivery.py` hedef projelerdeki `.agent/` ağacını proje-özel bloğu koruyarak atomik günceller.

#### 1.4.2 Proaktif Best-Practice Eksik Tespiti (Gap Discovery)
| Tespit Edilen Eksik / Kör Nokta | Karar | Gerekçe / Bağlantı |
|---|---|---|
| **Global Plugin Paritesi (`sync_agy_global.py`):** Lokal `.agent/` bulunmayan projeler yalnız `build_compact_global_agents_md` okur; yalnızca `.agent/AGENTS.md` güncellenirse global eklenti kullanıcıları kuralı kaçırır | `Plana Dahil (Must-Have)` | `scripts/sync_agy_global.py` §3 `TDD & 5-Layer Vertical Slice` maddesine 1 cümlelik senkron eklenir |
| **False Positive Boil Guard:** Kuralda "onaylı kapsam içi" ibaresi yoksa ajan plan onayını atlayıp kapsam dışına taşabilir | `Plana Dahil (Must-Have)` | Her 4 kural/skill yüzeyinde *"onaylı kapsam/faz içinde; Plan-Before-Code & Surgical Changes korunur"* kilidi yer alır |
| **Otomatik `workaround` / `shortcut` AST Kapısı** | `Ertelendi (Seam+Trigger)` | Mevcut davranışsal iyileştirmeyi gereksiz karmaşıklaştırmamak için §1.3 tetikleyicisine bağlandı |
| **Yeni `/FINISH` Slash Komutu (Opt-in)** | `Reddedildi` | Konseyde #4 (3.67) olarak elendi; temel kalite disiplini opt-in komut olamaz ve Plan-Before-Code baypas riski taşır |

#### 1.4.3 Proje Vizyonu & Tema Uyumu (`PRODUCT.md` + `DESIGN.md`)
- **Vizyon Uyumu:** `skillSetWorks`'ün ana amacı projeler arası sıfır-şişkinlik, yüksek determinizmli ajan disiplini dağıtmaktır. Bu değişiklik 0 yeni skill, 0 yeni dosya (test hariç) ve ~220 byte maliyetle tüm hedef projelerde teslim kalitesini artırır.
- **Tema & Tasarım Dili Bütünlüğü:** `Tier 0 / UI Kapsam Dışı` (Salt kural/skill/CLI meta-reposu).

#### 1.4.4 Maliyet & Bütçe Değerlendirmesi (FinOps / Cost Impact)
| Maliyet Boyutu | Mevcut / Planlanan Etki | Bütçe / Charter Uyumu | Maliyet Eşiği (`Cost Trigger`) |
|---|---|---|---|
| **Altyapı / Cloud / Harici API** | `$0` (Pure Python stdlib + Markdown kural) | Charter `$0` tavanına %100 uyumlu | Yok |
| **Context / Token Bütçesi** | `AGENTS.md`: `16.420 B -> ~16.640 B` (`+~220 B`, ~55–65 statik/cache'li token) | `24.000 B` sert tavanının ~7,3 KB altında | `AGENTS.md >= 21.000 B` olduğunda konsolidasyon/budama tetiklenir |
| **Operasyon & Bakım Yükü** | Düşük — tek kaynak `.agent/`, `delivery.py` ve `sync_agy_global.py` ile otomatik dağıtım | Düşük | Yok |

---

## 2. 🏛️ 6 Şapka (`/6hat`) & LLM Council (`/council`) Hakemlik Sentezi

### 2.1 6 Şapka Analiz Matrisi (`/6hat`)

| Şapka | Odak | Tespit & Net Hüküm |
|---|---|---|
| **`PO` (Değer & Kapsam)** | 80/20, MVP, Faz Kilidi | Ham *"Boil the Ocean"* reddedilir; **onaylı kapsam içi** 2 delta (Anti-Lazy-Deferral + Real Fix) %80 etkiyi %1 maliyetle verir. Ertelenen PRD fazları (`G0..G4`) kesinlikle kilitli kalır. |
| **`ARCH` (Mimari & Bütçe)** | Katmanlama, Hot-Zone, Lindy | `Option A` (skill/referans) ve `Option B` (`cognitive-counsel` danışmanlık kuralı) normal kodlama anında açılmadığı için **Dead Letter Rule (Ölü Kural)** tuzağına düşer. Doğru mimari katman: `L1 Hot-Zone (AGENTS §2.5 + sync_agy_global)` → `L2 İcra (dev-workflow Adım 3)` → `L3 İlke/Kaynak (karpathy §4 + transferred_gstack §5)`. |
| **`UX` (Geliştirici Deneyimi)** | Bilişsel Yük, Sürtünme | `Option D` (`/FINISH`) en kötü UX'tir: geliştiriciye "tembellik etme" komutu ezberletir. `Option C` sıfır yeni komutla varsayılan doğru davranışı sunar. |
| **`SEO` (Semantik & Keşif)** | Kural Bulunabilirliği | Yeni ince wrapper skill veya routing girişi açılmadan mevcut `Sahte Bitti Yasağı` (§2.5) ve `Goal-Driven Execution` (§4) semantik çapalarına bağlanır; arama/tarama gürültüsü üretmez. |
| **`GRW` (Ekosistem Kaldıracı)** | Çoklu Proje Yayılımı | `delivery.py` (5 aktif proje) + `sync_agy_global.py` (global eklenti) sayesinde tek cerrahi düzenleme tüm çalışma alanlarında ajanı tekrar dürtme (*re-prompting*) turlarını azaltır. |
| **`QA` (Red-Team & Risk)** | Kırılma Senaryoları & Test | 3 kritik risk izole edildi: (1) *False Positive Boil* -> Kuralın Adım 2.1'den **sonra** Adım 3'e konması + *"onaylı kapsam içinde"* şartı, (2) *`// shortcut:` çatışması* -> çıkış vanası açık referanslı, (3) *Parity drift* -> `test_ethos_completeness.py` + `check_agents_parity.py` + `test_agy_global_plugin.py` mekanik kapısı. |

### 2.2 Kör Hakemlik (Stage 1–2) & `council_ranker.py` Borda Konsensüsü

3 bağımsız kör hakem alt ajan (**Reviewer Alpha**: Mimari & Zero-Bloat, **Reviewer Beta**: Ajan Davranışı & UX, **Reviewer Gamma**: QA & Red-Team) 4 anonim seçeneği yalnızca `ARTIFACT + CONTRACT` ile değerlendirmiş ve çıktıları deterministik `council_ranker.py` ile birleştirilmiştir:

| Sıra | Aday | Yaklaşım | Ortalama Derece | 1.lik Oyları | Elenme / Seçilme Gerekçesi |
|:---:|---|---|:---:|:---:|---|
| **#1** | **Option C (KAZANAN)** | `AGENTS.md` §2.5 (+~220 B) + `development-workflow.md` Adım 3 + `karpathy-guidelines` §4 + `transferred_gstack.md` §5 + `sync_agy_global.py` | **1.00** | **3 / 3** | Tek gerçek icra yüzeyini (~%80–90) yakalar, Adım 3 yerleşimiyle `Plan-Before-Code`'u yapısal korur, bütçenin <%1'ini kullanır. |
| **#2** | **Option B** | Option A + `cognitive-counsel-framework.md` §4 Madde 6 | `2.00` | `0 / 3` | Katman kayması: `cognitive-counsel-framework.md` §6 gereği danışmanlık/sohbet rehberidir ve `trigger-rule-action.md`'de yoktur; `Proceed` icrasında düşük tetiklenme (~%15–25). |
| **#3** | **Option A** | Yalnız `transferred_gstack.md` §5 + `karpathy-guidelines` §4 | `3.33` | `0 / 3` | **Dead Letter Rule (%85–95 ölü kalma riski):** Rutin geliştirmede açılmaz; kâğıt üzerinde kalır. |
| **#4** | **Option D** | `cognitive-counsel-framework.md` §5 + `skill-trigger-routing.md` yeni `/FINISH` komutu | `3.67` | `0 / 3` | **Anayasal baypas + UX anti-pattern:** `Plan-Before-Code` kapısında açık arka kapı açar; varsayılan akışta %0 etkilidir. |

- **Chairman Nihai Sentezi (Öz-Eleştiri Dahil):** İlk hızlı değerlendirmede `Option A` "en hafif" görünmüş, ancak 3 bağımsız kör hakemin tamamı `Option A` ve `Option B`'nin **ölü doküman** riskini kanıtlayarak `Option C` üzerinde oybirliğine varmıştır. **Option C**, 3 metinsel koruma kilidi (*onaylı kapsam içi*, *Adım 2.1 + Surgical Changes korunur*, *`// shortcut: <tavan>, <tetikleyici>` çıkış vanası*) ve `sync_agy_global.py` senkronu ile en yüksek cerrahi etki/maliyet oranını verir.

---

## 3. User Review Required (Kullanıcı İncelemesi & Kritik Kararlar)

> [!IMPORTANT]
> **Onay Gerektiren 2 Karar:**
> 1. **Kapsam & Mimari Seçim:** Konsey oybirliğiyle seçilen **Option C** (`.agent/AGENTS.md` §2.5 + `.agent/rules/development-workflow.md` Adım 3 + `.agent/skills/karpathy-guidelines/SKILL.md` §4 + `.agent/skills/code-review/references/transferred_gstack.md` §5 + `scripts/sync_agy_global.py` + `tests/test_ethos_completeness.py`) uygun mu?
> 2. **Hedef Projelere Dağıtım (`delivery.py` & `sync_agy_global.py`):** `.agent/AGENTS.md` değiştiğinde `check_agents_parity.py`'nin yeşil geçmesi için 5 aktif hedef projeye (`ocia`, `ocai`, `FEProjectv1`, `remempin`, `kalansure`) `python delivery.py` ve global eklentiye `python scripts/sync_agy_global.py` çalıştırılmasını onaylıyor musunuz?
>
> **2-Modlu Onay Seçenekleri (Yanıtınızla belirtin veya `/artifact` ile inceleyin):**
> - **Seçenek A — Mühürle & Sıraya Al (`/seal-plan` / `"planı mühürle, kodlama yapma"`):** Planı `docs/plans/` altına arşivler, `HANDOFF.md` §3 ve `KANBAN.md` `Bekliyor` olarak işler; **dosyalara dokunmadan durur**.
> - **Seçenek B — Onayla & Hemen Başla (`"onayla ve başla"` / `"uygula"`):** Faz 0 mühürlemesini yapıp hemen Faz 1 (TDD Kırmızı Test) ile uygulamaya geçer.

## 4. Open Questions (Açık Sorular)
- Yukarıdaki 2 karar maddesi dışında teknik açık soru bulunmamaktadır. (Not: `consult_plan` çıktısındaki `PRD_MISSING_OR_STALE` uyarısı `skillSetWorks` meta-reposu için Vault'ta kanonik PRD olmamasından kaynaklıdır; bu küçük cerrahi görev için engel değildir.)

---

## 5. 📋 Sprint, HANDOFF & KANBAN Durumu (Deterministik Görev Kimlikleri)

| Görev ID (`[DOM]-[TIP]-[NO]`) | Mevcut Durum | Hedef Durum (Onay Sonrası) | Kapsam / KANBAN Kartı |
|---|---|---|---|
| `GSW-FEAT-031` | `Bekliyor` | `Yapılıyor` (`HANDOFF.md` §3 + `KANBAN.md`) | `S2-32 / WIP 1/3 — Garry Tan ETHOS Cerrahi Entegrasyonu (Option C)` |

### 5.1 🔗 Kardeş Uygulama (Cross-Repo) Etkisi & Yürütme Sahipliği
- **Etkilenen Kardeş Uygulama, Yol & Topoloji:** Kod geliştirmesi tek repoda (`skillSetWorks/.agent/` + `scripts/` + `tests/`). Ancak `skillSetWorks` dağıtım reposu olduğundan, `.agent/AGENTS.md` global bölümü güncellendiğinde `python delivery.py` ile 5 aktif hedef projenin (`.agent/` klasörü, proje-özel blok korunarak) ve `python scripts/sync_agy_global.py` ile global eklentinin senkronize edilmesi gerekir (`check_agents_parity.py` gereksinimi). Hedef projelerin kaynak koduna (`src/`, `HANDOFF.md`, `docs/`) dokunulmaz.

### 5.2 🛡️ Ön-Mühürleme Çakışma, Tekrar ve Sıralı Plan Ezme Matrisi
| Hedef / Yüzey | Sınıflandırma | İlgili Canlı Dosya / Bekleyen Plan | Alınacak Önlem |
|---|---|---|---|
| `.agent/AGENTS.md` | `MODIFY_CLEAN` | Canlı anayasa (`16.420 B`) | Yalnız §2.5 genişletilir; proje-özel blok dokunulmaz |
| `.agent/rules/development-workflow.md` | `MODIFY_CLEAN` | Canlı iş akışı (`Adım 3`) | Yalnız Adım 3 sonuna Madde 11 eklenir; Adım 2.1/2.2 korunur |
| `.agent/skills/karpathy-guidelines/SKILL.md` | `MODIFY_CLEAN` | Canlı skill (`§4`) | Mevcut §2 `// shortcut:` kontratıyla köprülenir |
| `.agent/skills/code-review/references/transferred_gstack.md` | `MODIFY_CLEAN` | Scout #46 referansı (`repos.json` bağlı) | §5 eklenir; yeni `transferred_*.md` açılmaz |
| `scripts/sync_agy_global.py` | `MODIFY_CLEAN` | Global plugin üreticisi | `build_compact_global_agents_md` §3 içine 1 cümle eklenir |
| `tests/test_ethos_completeness.py` | `NEW_CLEAN` | Yeni regresyon testi | `tests/run_all.py` listesine eklenir |

### 5.3 🔒 PRD Faz / Kapı Kilidi & Özellik Bayrağı Sözleşmesi
- `Tek Faz / Bayrak Kısıtı Yok` (ek olarak eklenen kural metninde, hedef projelerdeki fazlı PRD'lerin (`G0..G4`) ertelenen fazlarının korunacağı açıkça garanti edilir).

---

## 6. 🏗️ 5 Katmanlı Dikey Dilim Mimarisi (Meta-Tooling Uyarlaması)

| Katman | Yapılacak İşlem / Değişiklik | İlgili Dosya |
|---|---|---|
| **1. Anayasa Hot-Zone (L1)** | `AGENTS.md` §2.5 içine onaylı kapsam içi tembel erteleme ve workaround yasağı (+~220 B) | `.agent/AGENTS.md` |
| **2. İcra Akışı Süreci (L2)** | `development-workflow.md` Adım 3 (Geliştir) içine Madde 11 (Plan-Before-Code sonrası yapısal kilit) | `.agent/rules/development-workflow.md` |
| **3. Skill & Kaynak Referans (L3)** | `karpathy-guidelines` §4 köprüsü + `transferred_gstack.md` §5 (ETHOS filtresi & Scout #46 izlenebilirliği) | `.agent/skills/karpathy-guidelines/SKILL.md`, `.agent/skills/code-review/references/transferred_gstack.md` |
| **4. Global Eklenti & Dağıtım (L4)** | `sync_agy_global.py` compact global router senkronu + `delivery.py` 5 proje paritesi | `scripts/sync_agy_global.py` |
| **5. Döngü Kapanışı & Test (L5)** | TDD Kırmızı→Yeşil sözleşme testi + `run_all.py` + `run_all_gates.py --self-check` + `knowledge-base.md` kalıcı karar | `tests/test_ethos_completeness.py`, `tests/run_all.py`, `knowledge-base.md`, `HANDOFF.md` |

---

## 7. 🎨 Tema ve Bileşen İskeleti Sözleşmesi
- `Tier 0: Salt Kural / CLI Meta-Repo — UI Kapsam Dışı`

---

## 8. 🧪 TDD Kırmızı-Yeşil Dikiş Noktaları (Seams) ve Sıralı İcra Fazları (FAA AC 121-24C)

### 📌 Faz 0: Onay Sonrası Mühürleme (Koda Dokunmadan Önce Zorunlu)
1. **[Adım 1 - Planı Arşivle & Çakışma Kalkanını Çalıştır]:** `python .agent/skills/musgoku/scripts/archive_plan.py --plan "<plan-yolu>" --slug garry-tan-ethos-completeness --allow-no-wireframe` -> **Beklenen Çıktı:** `plan_conflict_guard.py` yeşil geçer ve `[ARCHIVED] docs/plans/plan_garry-tan-ethos-completeness_<TS>.md` basılır.
2. **[Adım 2 - `HANDOFF.md` §3 ve `KANBAN.md` Güncelle]:** `GSW-FEAT-031` kartını arşivlenen plan referansıyla `HANDOFF.md` §3 ve `KANBAN.md` içine işle -> **Beklenen Çıktı:** `python .agent/skills/musgoku/scripts/check_handoff.py` `0 hata` döner.

### 🔴 Faz 1: Dikiş Noktası & Kırmızı Test (Red Loop)
1. **[Adım 1 - Sözleşme Regresyon Testini Yaz]:** `tests/test_ethos_completeness.py` dosyasını oluştur (kontrol edilen dikiş noktaları: `AGENTS.md` §2.5 ibaresi + `<24000 B` bütçe, `development-workflow.md` Adım 3 yerleşimi ve Adım 2.1 sonrası konum doğrulaması, `karpathy-guidelines` §4 `// shortcut:` köprüsü, `transferred_gstack.md` §5, `sync_agy_global.py` global router ibaresi) ve `python tests/test_ethos_completeness.py` çalıştır -> **Beklenen Çıktı:** Tüm yeni assertion'lar terminalde **KIRMIZI (FAIL)** döner.

### 🟢 Faz 2: Minimal Cerrahi Uygulama (Green Loop)
1. **[Adım 1 - L1/L2/L3/L4 Dosyalarını Cerrahi Güncelle]:** Bölüm 9'daki tam diff/eklemeleri `.agent/AGENTS.md`, `.agent/rules/development-workflow.md`, `.agent/skills/karpathy-guidelines/SKILL.md`, `.agent/skills/code-review/references/transferred_gstack.md` ve `scripts/sync_agy_global.py` dosyalarına uygula ve `tests/test_ethos_completeness.py`'yi `tests/run_all.py` listesine ekle -> **Beklenen Çıktı:** `python tests/test_ethos_completeness.py` **YEŞİL (OK)** döner.

### 🧩 Faz 3: Dağıtım, Global Plugin Senkronu & Parite Doğrulaması
⚠️ **CRITICAL:** Aşağıdaki dağıtım adımı 5 hedef projenin `.agent/` dizinini (yedek alarak ve proje-özel bloğu koruyarak) ve yerel global eklenti klasörünü günceller; önce `--dry-run` ile önizleme yapılır.
1. **[Adım 1 - Dry-Run & Dağıtım]:** `python delivery.py --dry-run` ardından onay dahilinde `python delivery.py` ve `python scripts/sync_agy_global.py` çalıştır -> **Beklenen Çıktı:** 5 projede `[OK]` parite + global eklenti `< 24.000 B` bütçe ile senkronize olur.
2. **[Adım 2 - Parite Doğrulaması]:** `python tests/check_agents_parity.py` ve `python scripts/sync_agy_global.py --check` çalıştır -> **Beklenen Çıktı:** `YENIDEN DAGITIM GEREKMIYOR` ve `[OK]` döner.

### 🧹 Faz 4: Tam Test Paketi, Öz-Doğrulama (`--self-check`) & Kapanış
1. **[Adım 1 - Tam Regresyon & Kapılar]:** `python tests/run_all.py`, `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` ve `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"` çalıştır -> **Beklenen Çıktı:** Tüm test ve kalite kapıları `0 başarısız` ile `[OK]` döner.
2. **[Adım 2 - Kalıcı Karar & Devir Kapanışı]:** Council kararını (Option C seçimi + elenen Option A/B/D gerekçeleri) `knowledge-base.md` dosyasına ekle, `HANDOFF.md`, `KANBAN.md`, `docs/KULLANICI_TEST_REHBERI.md` güncelle ve `walkthrough.md` özetini `archive_plan.py --walkthrough` ile arşivle -> **Beklenen Çıktı:** Oturum devir raporu tamamlanır ve commit/push onayı kullanıcıya sunulur.

---

## 9. Proposed Changes (Önerilen Dosya Değişiklikleri)

### L1 — Anayasa Hot-Zone & Global Router

#### [MODIFY] `.agent/AGENTS.md`
- **Konum:** §2 Madde 5 (*Sahte Bitti (Phantom Done) Yasağı*, satır 69).
- **Değişiklik (+~220 byte; toplam `~16.640 B < 24.000 B`):**
```markdown
5. **Sahte Bitti (Phantom Done), Tembel Erteleme & Workaround Yasağı:** 5 Katmanlı Dikey Dilim (DB → Backend/API → İstemci → UI + Skeleton → Döngü Kapanışı) kanıtlanmadan "BİTTİ" denmez; eksikse "YARIM" yaz ve `HANDOFF.md` §3 1. sıraya al. Onaylı kapsam/faz icrasında karmaşıklık bahanesiyle topu kullanıcıya atma ("sonraya bırakalım") ve kalıcı çözüm erişilebilirken geçici *workaround* sunma yasaktır (Adım 2.1 Plan-Before-Code, fazlı PRD kilidi ve `Surgical Changes` korunur; bilinçli tavan yalnız `// shortcut: <tavan>, <tetikleyici>` ile işaretlenir). Sprint bitiminde kullanıcıya `/verify-sprint` çalıştırmayı sor (`sprint_auditor.py`, bkz. `sprint-delivery-workflow.md`).
```

#### [MODIFY] `scripts/sync_agy_global.py`
- **Konum:** `build_compact_global_agents_md` -> `## 3. Core Non-Negotiable Principles` (satır 84).
- **Değişiklik (+~130 byte):**
```markdown
- **TDD, 5-Layer Vertical Slice & Post-Approval Completeness:** Write failing seam tests before implementation; verify DB/API/Client/UI/Loop-Closure completeness (never claim "done" on mock-only UI). Within approved scope, never lazily defer remaining work or ship a workaround when the real fix is within reach; mark intentional ceilings with `// shortcut: <ceiling>, <trigger>`.
```

---

### L2 — İcra İş Akışı (Plan-Before-Code Sonrası Yapısal Kilit)

#### [MODIFY] `.agent/rules/development-workflow.md`
- **Konum:** `## Adım 3 — Geliştir` listesinin sonu (Madde 10'dan sonra, satır 191 arkası).
- **Değişiklik (Madde 11):**
```markdown
11. ⛔ **Onaylı Kapsamda Tam İcra & Workaround Yasağı (Post-Approval Completeness):** Adım 2.1/2.2 onayı alındıktan sonra (veya tek atışlık `Tier 0` görevlerde) ajan, uzunluk veya karmaşıklık bahanesiyle işi yarıda bırakıp *"testleri/kalan ucu sonraya bırakalım, siz bağlayın"* diyemez; onaylı dilimi test ve dokümantasyonuyla tek seferde kapatır. Kalıcı çözüm erişilebilirken geçici yama (*workaround*) önerilmez; bilinçli mimari kısayol zorunluysa mutlaka `// shortcut: <tavan>, <yükseltme tetikleyicisi>` sözleşmesiyle işaretlenir (`karpathy-guidelines` §2 & §4). Bu ilke yalnızca **onaylı aktif kapsam/faz** içinde geçerlidir; Plan-Before-Code kapısını, `Surgical Changes` sınırını ve fazlı PRD kilitlerini (`G0..G4`) asla aşamaz.
```

---

### L3 — Skill İlkesi & Scout #46 Kaynak Referansı

#### [MODIFY] `.agent/skills/karpathy-guidelines/SKILL.md`
- **Konum:** `## 4. Goal-Driven Execution` sonu (satır 88 arkası).
- **Değişiklik:**
```markdown
**Post-Approval Completeness (Planlama ≠ İcra Dengesi):**
- Planlama aşamasında §2 (*Simplicity First*) ve §3 (*Surgical Changes*) ile kapsamı daralt; ancak **onaylı kapsamın icrasında** karmaşıklık veya uzunluk bahanesiyle yarım teslim / tembel erteleme (*"kalanını sonraya bırakalım"*) yapma.
- Kalıcı çözüm erişilebilirken geçici *workaround* sunma; bilinçli bir tavan seçilmesi gerekiyorsa mutlaka §2'deki `// shortcut: <tavan>, <yükseltme tetikleyicisi>` sözleşmesini kullan (`code-review/references/transferred_gstack.md` §5).
```

#### [MODIFY] `.agent/skills/code-review/references/transferred_gstack.md`
- **Konum:** Dosya sonu (§4 arkası, satır 30).
- **Değişiklik (§5 ekleme — mevcut `scout/repos.json` #46 bağını korur):**
```markdown
## 5. Onay Sonrası Tamamlanma Disiplini (`ETHOS.md` / "Boil the Ocean" Cerrahi Süzgeci)

- **Reddedilen Ham Kısımlar:** `gstack` `ETHOS.md` içindeki *"plan yerine doğrudan bitmiş ürün ver"* ve kontrolsüz *"okyanusu kaynat"* emirleri **alınmaz**; bunlar `development-workflow.md` Adım 2.1 (*Plan-Before-Code*), `karpathy-guidelines` §2–3 (*Simplicity First / Surgical Changes*) ve `PO` fazlı PRD kilidi (`G0..G4`) ile çelişir.
- **Alınan 2 Cerrahi İlke (Yalnız Onaylı Kapsam İçi):**
  1. **Tembel Erteleme Yasağı (Anti-Lazy-Deferral):** Onaylı dilimde 5 dakikalık açık uç bırakılmaz; test ve dokümantasyonuyla tam kapatılır.
  2. **Workaround Yerine Kalıcı Çözüm:** Gerçek çözüm erişilebilirken geçici yama sunulmaz; zorunlu tavan yalnız `// shortcut: <tavan>, <tetikleyici>` ile kayıtlanır.
- **Uygulama Yüzeyleri:** `.agent/AGENTS.md` §2.5 (hot-zone), `.agent/rules/development-workflow.md` Adım 3.11 (icra), `.agent/skills/karpathy-guidelines/SKILL.md` §4 (ilke) ve `scripts/sync_agy_global.py` (global plugin).
```

---

### L5 — TDD Regresyon Testi

#### [NEW] `tests/test_ethos_completeness.py`
- 5 katmanın (L1 `AGENTS.md` §2.5 + `<24000 B`, L2 `development-workflow.md` Adım 3.11 + Adım 2.1 sonrası konum, L3 `karpathy-guidelines` §4 + `transferred_gstack.md` §5, L4 `sync_agy_global.py` global router) varlığını ve koruma guard'larını (`Plan-Before-Code`, `Surgical Changes`, `// shortcut:`) doğrulayan `unittest` paketi.

#### [MODIFY] `tests/run_all.py`
- `TEST_SCRIPTS` listesine `("Test ETHOS Completeness", HERE / "test_ethos_completeness.py")` kaydını ekle.

---

## 10. Verification Plan (Doğrulama Planı)

### Automated Tests (Otomasyon Testleri)
```bash
# 1. Faz 1 Kırmızı Test (uygulama öncesi FAIL) & Faz 2 Yeşil Test (uygulama sonrası PASS)
python tests/test_ethos_completeness.py

# 2. Tam repo regresyon & denetim paketi (scout, cognitive, agy_global, parity dahil)
python tests/run_all.py

# 3. Birleşik kapsam-duyarlı öz-doğrulama kapısı
python .agent/skills/musgoku/scripts/run_all_gates.py --self-check

# 4. Skill sözleşme ve tetikleyici sözlüğü testleri
cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"

# 5. Dağıtım & Global Plugin parite kontrolü
python delivery.py --dry-run
python scripts/sync_agy_global.py --check
python tests/check_agents_parity.py
```

### Manual Verification (Kullanıcı Doğrulama Adımları — FAA AC 121-24C)
1. **[Adım 1 - Boyut & Diff Kontrolü]:** `git diff .agent/AGENTS.md` çıktısını incele -> **Beklenen Çıktı:** Yalnız §2.5 tek paragrafta ~220 byte artış görülür; proje-özel blok ve diğer bölümler dokunulmamıştır.
2. **[Adım 2 - Kural Çatışma Kontrolü]:** `.agent/rules/development-workflow.md` Adım 2.1 ve Adım 3.11'i yan yana kontrol et -> **Beklenen Çıktı:** `Plan-Before-Code` Adım 2.1'de mutlak korunur; Tam İcra & Workaround Yasağı yalnız onay sonrası Adım 3.11'de yer alır.
3. **[Adım 3 - Hedef Proje Paritesi]:** `python tests/check_agents_parity.py` çalıştır -> **Beklenen Çıktı:** Tüm aktif projeler `global bolum kaynakla ayni : True` ve `SONUC: YENIDEN DAGITIM GEREKMIYOR` verir.

---

<!-- PRE-FLIGHT-CONTRACT:BEGIN -->
### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract — Otomatik Türetildi)
- **Dokunulan Katmanlar:** `DOCS_RULES`
- **Zorunlu Senkron Hedefleri:** `HANDOFF.md`, `PRODUCT.md (veya docs/*-prd.md)`, `docs/KULLANICI_TEST_REHBERI.md`
- **Kapsam İçi Otomatik Kontroller:** `diff_triage`
- **Kapanış Öz-Doğrulama Komutu:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` *(Bitti demeden önce sessiz koş; bulgu varsa içeride maks 2 tur onar)*
<!-- PRE-FLIGHT-CONTRACT:END -->

## 11. 🚨 Ditching & Emergency Exit (Plan Geri Dönüş ve Acil Durum Tablosu)

| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |
|---|---|---|
| `test_agy_global_plugin.py` `24000 byte` bütçe hatası | `AGENTS.md` veya `sync_agy_global.py` şablonu gereğinden uzun yazıldı | Eklenen cümleyi `/caveman` ile 180 byte altına sıkıştır ve testi tekrar koş |
| `check_agents_parity.py` `YENIDEN DAGITIM GEREKIYOR` döner | `.agent/AGENTS.md` güncellendi ama `delivery.py` henüz çalıştırılmadı | `python delivery.py --dry-run` ile doğrula, ardından `python delivery.py` çalıştır |
| `test_scout_integration.py` kırılır | `transferred_gstack.md` başlık/bağlam formatı bozuldu veya yeni `transferred_*.md` açıldı | Yeni dosya açma; yalnız `transferred_gstack.md` sonuna §5 ekle ve `python tests/test_scout_integration.py` koş |
| `rules_gates.py --strict` `W1` / tablo bayatlığı hatası | Kural dosyasında `sinif:` front matter veya gate tablosu bozuldu | `python .agent/skills/musgoku/scripts/rules_gates.py --strict` çıktısını oku; gerekirse `--sync` yerine ilgili satırı onar |
| Dağıtım sonrası hedef projede geri alma ihtiyacı | Hedef projede beklenmeyen `.agent/` farkı | `skillSetWorks/yedekler/` altındaki tarihli yedeği geri yükle veya `git checkout -- .agent/` ile kaynağı geri al |
