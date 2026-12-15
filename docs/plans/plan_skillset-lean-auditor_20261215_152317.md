# Skillset Yalınlaştırma (Token Diyeti) + Hibrit Bağımsız Denetçi Mimarisi Uygulama Planı

> **Slug:** `skillset-lean-auditor` · **Görev ID:** `GSW-FEAT-032` · **Sprint:** `S2-33`
> **Anayasa / Kademe:** `consult_plan` → `active` · `Tier 0` · Bütçe: `$0` (pure Python 3.11+ stdlib + Node.js CLI; sıfır harici ücretli bağımlılık)
> **Birincil Kaynaklar:**
> - Lauren Tan (@poteto), *"All Code Is Slop (Except Mine)"* — https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine (doğrulandı) + `pstack` doğrulama rehberi
> - Anthropic Agent Skills progressive disclosure & 500-satır / 1024-karakter açıklaması standardı (web aramasıyla doğrulandı)
> - LLM-as-a-Judge self-preference / family bias araştırmaları (Panickssery et al. — programatik doğrulayıcılar LLM kör noktalarıyla korele değil)
> - Nous Research Hermes Agent (`SOUL.md`, `memories/`, `skills/`, `hermes cron`)
> - `docs/temps/makale-SpaceX-Loren.md` (yerel sohbet notları — içindeki S1–S10 maddeleri `dogrulama: bekliyor` olarak işaretlenir)
> **Kullanılan Skill / MCP:** `council` (`council_ranker.py`), `cognitive-counsel-framework` (`/6hat`), `karpathy-guidelines`, `test-spec-generator` · `second-brain-vault` MCP (`get_project_state`, `consult_plan`, `search`, `get_decision`, `verify_plan_completeness`), `sequential-thinking` MCP. *(Not: `context7` MCP mevcut oturum araç listesinde başlangıçta kilitli olduğu için çağrılamadı; yerine birincil web kaynakları doğrulandı.)*

---

## 1. Goal Description (Amaç & Kapsam)

İki hedef, tek mühendislik ilkesi: **Önce ölç, tek seferde tek şey değiştir, metin uyarısı yerine deterministik kilit kur.**

1. **Token Diyeti (Güç & Yetenek Kaybı Sıfır):** Her turda sistem promptuna giren sabit bağlamı (`.agent/AGENTS.md` + 53 skill açıklaması = ~31 KB) ve tetiklenen kural yükünü (`rules/` = ~265 KB) içerik kaybı olmadan düşürmek; çakışan tetikleyicileri temizlemek; 100+ ifadeli routing regresyon testiyle yetenek paritesini kilitlemek.
2. **3-Kademeli Hibrit Bağımsız Denetçi (`T0 → T1 → T2`) & `denetci` Skill'i:**
   - **T0 (0 LLM, <2 sn):** Deterministik Python kapıları (`run_all_gates`, `check_excuse_comments`, `check_token_budget`, `check_feature_map`) + **`second-brain-vault` 0-LLM MCP danışmanları** (`get_test_advisory`, `review_test_cases`, `verify_plan_completeness`, `consult_owner_twin`, `ask_decision`).
   - **T1 (Opt-in Farklı Aile AI):** Yalnız T0 sonrası yargı gerektiren maddelerde; kullanıcı `.env` içine `DENETCI_AI_API_KEY` eklediyse pure Python `urllib.request` ile çalışır, **ajan anahtar değerini asla görmez**.
   - **T2 (Fallback Temiz Alt Ajan):** Anahtar yoksa/hata verirse sıfır bağlamlı alt ajan (yalnız dosya yolları + T0 raporu + kabul kriteri; üretici özeti yasak).
3. **Tüm Projeler İçin Tip-Uyarlamalı `FEATURE_MAP.md`:** UI, Backend API ve CLI/Tooling projelerinde tek harita şablonu; `smoke-test`, `verify-sprint` ve **`test-spec-generator`** (`test_spec_scanner.py`) için birincil yüzey kaynağı.
4. **Hermes Bot (`SOUL.md`) + SecondBrain Literatür Öğrenme Hattı:** Haftalık/aylık tarama yapan Hermes botu yalnız `raw/literatur/` alanına ham özet bırakır; Kütüphaneci (GOKU) + insan onayıyla SecondBrain'de kalıcı ilke olur; `denetci` bunları MCP üzerinden tüm projelere sıfır tekrar maliyetiyle taşır.

### Ölçülen Başlangıç Durumu (Baseline — 2026-12-15)

| Metrik | Mevcut Değer | Hedef |
|---|---|---|
| Her-tur sabit bağlam (`AGENTS.md` + skill açıklamaları) | 31.1 KB (`17.1 KB` + `14.0 KB`) | ≤ 23 KB (−25%+) |
| `rules/*.md` toplamı | ~265 KB (22 dosya) | ≤ 180 KB (−30%+) |
| En büyük tek kural dosyası | 46 KB (`skill-trigger-routing.md`) | ≤ 12 KB (detaylar `references/rules/`) |
| Skill sayısı | 53 (9 ince wrapper dahil) | 45 (−9 wrapper + `denetci`) |
| Vurgu ifadeleri (`⛔ KESİN ZORUNLU MUTLAKA ASLA YASAK CRITICAL`) | 589 | ≤ 250 (beyaz liste korumalı) |
| Denetçi izolasyonu (`verify-sprint/prd`, `smoke-test`, `review-prd`) | 0 (kendi işini onaylıyor) | 6/6 skill `independent-verifier.md` protokolüne bağlı |

### Kabul Kriterleri (Gherkin — E2E Yaşam Döngüsü)

```gherkin
Feature: Token Diyeti, Hibrit Denetçi, FEATURE_MAP ve Literatür Hattı

  Scenario: Yetenek kaybı olmadan token diyeti (Pozitif)
    Given baseline token metrikleri "docs/reports/token-baseline.json" dosyasına kaydedilmiştir
    And 100+ TR/EN tetikleyici ve tüm slash alias'larını içeren routing fikstürü yeşildir
    When wrapper konsolidasyonu, progressive disclosure ve beyaz listeli vurgu budaması uygulanır
    Then her-tur sabit bağlam en az %25 ve kural gövdesi en az %30 azalır
    And routing regresyon testi %100 geçer
    And "python tests/run_all.py" ve "run_all_gates.py --self-check" exit 0 döner

  Scenario: T0 -> T1 -> T2 Hibrit Denetçi Akışı ve Kanıtsız Madde Reddi (Pozitif + Fallback)
    Given üretici ajan bir değişikliği tamamladığını beyan etmiştir
    When /verify-last veya /denetci denetle çalıştırılır
    Then önce T0 deterministik kapılar ve second-brain-vault 0-LLM kontrolleri çalışır
    And ".env" içinde "DENETCI_AI_API_KEY" tanımlıysa T1 pure-stdlib istemci yalnız belirsiz/yargı maddelerini değerlendirir ve anahtar değerini stdout/log/ajana sızdırmaz
    And anahtar tanımlı değilse veya 401/429/timeout dönerse sistem hata verip durmaz, otomatik T2 temiz bağlamlı alt ajana düşer ve fallback nedenini raporda yazar
    And kanıt paketi olmayan her madde "[KANITSIZ]" işaretlenir ve en fazla 7 bulgu basılır

  Scenario: Bahane yorumu ve gerekçesiz susturma mekanik olarak engellenir (Negatif)
    Given git diff'te yeni eklenen satırlarda "// geçici workaround" veya gerekçesiz "@ts-ignore" vardır
    When "check_excuse_comments.py" çalıştırılır
    Then komut exit 1 döner ve dosya:satır bilgisini yazar
    When aynı satır "// shortcut: max 1000 kayıt, >1000'de queue'ya geç" ile değiştirilir
    Then komut exit 0 döner

  Scenario: FEATURE_MAP test-spec-generator envanterini besler ve drift yakalanır (E2E)
    Given projede tip-uyarlamalı "FEATURE_MAP.md" mevcuttur
    When "test_spec_scanner.py" çalıştırılır
    Then haritadaki ekran/endpoint/CLI yüzeyleri envanter JSON'una işlenir
    And kodda yeni aktif rota/endpoint eklendiği halde "FEATURE_MAP.md" güncellenmemişse "check_feature_map.py" uyarı/hata verir

  Scenario: Hermes Literatür Botu Vault Anayasasını İhlal Etmez (Güvenlik & Idempotency)
    Given Hermes botu "HERMES_LITERATURE_SOUL.template.md" sözleşmesiyle çalışır
    When izleme listesinde aynı URL + tarih içeriği tekrar taranır
    Then idempotency anahtarı (url_sha256 + published_date) sayesinde mükerrer ham dosya üretilmez
    And bot yalnız "raw/literatur/" klasörüne yazar; "decisions/" veya "_STANDARTLAR/" altına yazma girişimi sözleşme gereği yasaktır
```

### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar & Düşük Güvenli Varsayımlar

| Tek Yönlü Kapı | Etki | Koruma |
|---|---|---|
| **G1:** 9 wrapper skill klasörünün silinmesi | `delivery.py` ile hedef projelere yansır (`v1.12.0` kararını tersine çevirir) | Önce özgün içerik hedef skill/`references/`a taşınır; 100+ ifadeli routing testi yeşil olmadan silinmez |
| **G2:** `delivery.py` ile hedef projelere gerçek dağıtım | 4+ dış projeye yazar | Önce `--verify` + `--dry-run`, gerçek koşu ayrı kullanıcı onayıyla |
| **G3:** `DENETCI_AI_API_KEY` kullanımı | Dış LLM sağlayıcısına kod diff özeti gönderilir (gizlilik/maliyet) | Varsayılan **kapalı** (opt-in); yalnız kullanıcı `.env`'e anahtar koyarsa aktif; sır/PII redaction filtresi + maks diff karakter limiti (`12 KB`) uygulanır |
| **G4:** Hermes botunun canlı cron'a alınması (kardeş repo `secondBrain` / Hermes) | Otomatik periyodik web taraması + `raw/` yazımı | Bu planda yalnız **şablon + sözleşme** üretilir; gerçek Hermes daemon kurulumu ayrı onaylı kardeş görevdir |

**[Varsayım-1]** `docs/temps/makale-SpaceX-Loren.md` içindeki S1–S10 maddeleri (Aralık 2026 tarihli Anthropic referansları) bir AI sohbetinden kopyalanmıştır. `denetci/references/kaynaklar.md` dosyasına `dogrulama: bekliyor` etiketiyle girer; Hermes/Tara birincil sayfada doğrulayana kadar bağlayıcı dayanak sayılmaz.

### 🧭 1.2 Mimari Karar Özeti (`[SB-Karar]` · `[SB-Çatışma]` · `[Varsayım]`)

| ID | Durum | Karar & Dikiş Noktası (`Seam`) | Dayanak |
|---|---|---|---|
| `charter.zero_dep` | `[SB-Karar]` | `skillSetWorks` bütçesi `$0`: pure Python 3.11+ stdlib (`urllib.request`). T1 adaptörü sıfır harici paket kullanır (`AuditProviderPort`). | `consult_plan` (Charter `Tier 0`) |
| `secrets.no_agent_read` | `[SB-Karar]` | Kod ajanı gizli anahtar değerini **asla görmez/okumaz/loglamaz**. `external_audit.py` env'den kendi sürecinde okur. | `projects/_STANDARTLAR/decisions/gizli-bilgi-sifreli-saklanir.md` |
| `vault.collector_raw_only` | `[SB-Karar]` | Hermes literatür botu yalnız `raw/literatur/` alanına yazar; `decisions/`/`_STANDARTLAR/` yazımı Kütüphaneci (GOKU) + insan onayına aittir (`LiteratureIngestPort`). | `projects/_STANDARTLAR/decisions/tasima-kutuphanecinin-isidir.md` |
| `skills.wrapper_vs_alias` | `[SB-Çatışma]` | `v1.12.0` (`56ab70f`) "10 ensemble'ı first-class skill yap" ↔ `AGENTS.md` "ince wrapper yerine alias tanımla". Council K1 kararıyla **Option A (alias + konsolidasyon)** seçildi → kullanıcı onayıyla `knowledge-base.md`'ye supersede kaydı işlenir. | `AGENTS.md` §Proje Kuralları + Council K1 |
| `kb.read_hierarchy` | `[SB-Karar]` | `denetci` literatür ve karar okumasında önce `second-brain-vault` MCP, yalnız erişilemezse yerel `references/kaynaklar.md` kullanır. | `mcp-oncelikli-okuma` |
| `jobs.idempotency` | `[SB-Karar]` | Hermes literatür tarayıcısı `url_sha256 + published_date` idempotency anahtarı + `max_attempts=3` + bounded çıktı (`<= 4 KB/kaynak`) kullanır (`LiteratureJobRunner`). | `consult_plan` (`background-jobs-cache`) |

### ⏸️ 1.3 Kapsam Dışı, Bilinçli Teknik Borç & Ölçek Tetikleyicileri (`Seam` + `Trigger`)

| Ertelenen / Kapsam Dışı İş | Neden Şimdi Değil | Dikiş Noktası (`Seam`) | Ölçek / Geçiş Tetikleyicisi (`Trigger`) |
|---|---|---|---|
| Canlı Hermes daemon + cron kurulumu | Kardeş ortam (`secondBrain` / `~/.hermes/`) sahipliğinde | `templates/HERMES_LITERATURE_SOUL.template.md` + `raw/literatur/` kontratı | Bu plan onaylanıp teslim edilince `secondBrain` oturumunda aktive edilir |
| Çoklu T1 hakem paneli (2+ harici AI aynı anda) | Maliyet ve gecikme; tek farklı-aile yargıç + T0 yeterli | `AuditProviderPort` (tek sağlayıcı arayüzü) | T1 tek-model kaçırma oranı >%5 görülürse panel moduna geçilir |
| Otomatik kural budama (ajanın kuralları kendi silmesi) | Yanlışlıkla güvenlik sınırını silme riski (C8) | `denetci` salt-okunur rapor + kullanıcı tek-tek onayı | Asla tam otonom yapılmaz (kalıcı tek yönlü kapı) |
| Global `~/.agents/skills` (AWS, docx vb.) temizliği | Bu reponun kapsamı dışı | `denetci` Denetle modu raporunda "öneri" satırı | Kullanıcı global dizinde manuel uygular |
| `skillSetWorks` kanonik PRD dosyasının Vault'a eklenmesi (`consult_plan` `HIGH` uyarısı) | Bu planın asıl konusu değil; ayrı dokümantasyon işi | `PROJECT_BRIEF.md` canlı kaynak olarak kullanılıyor | Sonraki sprintte `PRODUCT.md` oluşturulup collector ile `raw/projects/skillSetWorks/` altına düşürülür |

### 🎯 1.4 E2E Stratejik Değerlendirme (Next-State, Best-Practice Eksikleri, Vizyon/Tema & Maliyet/FinOps)

- **Bundan Sonra Kullanım Kararı (`next_state`):** Plan tamamlandığında her yeni oturum ≤23 KB sabit bağlamla açılır; her kod tesliminde otomatik T0 (0-LLM deterministik + SecondBrain) koşar, yalnızca yargı gerektiren maddelerde opt-in T1 (`DENETCI_AI_API_KEY`) veya T2 temiz alt ajan devreye girer; yeni projelerde `FEATURE_MAP.md` tek yüzey haritası olarak açılır ve `test-spec-generator` + `smoke-test` + `verify-sprint` buradan beslenir.
- **Proaktif Best-Practice Eksik Tespiti (`best_practice_gaps`):** Mevcut sistemde 5 yapısal açık kapatılıyor: (1) üreten=denetleyen self-preference bias'ı, (2) kanıtsız "bitti" iddialarını reddeden şema eksikliği, (3) tek-yönlü kural şişmesini ölçen token/yaş kapısı eksikliği, (4) bahane/susturma yorumları için mekanik kilit eksikliği (Lauren Tan Ters Piramit), (5) tüm proje tipleri için makine-okunur yüzey haritası (`FEATURE_MAP.md`) eksikliği.
- **Proje Vizyonu & Tema Uyumu (`vision_theme`):** `skillSetWorks` hedef projelere tek gerçek kaynaktan araç-bağımsız, yüksek sinyal/düşük gürültülü ajan anayasası dağıtır; bu reform "sıfır şişkinlik, maksimum doğrulama gücü" vizyonunu doğrudan güçlendirir (UI/tema değişikliği kapsam dışı — meta-tooling CLI/MD deposu).
- **Maliyet & FinOps Etkisi (`cost_impact`):** Sabit oturum token yükü ≥%25, tetiklenen kural yükü ≥%30 düşer. T0 0-LLM (<2 sn) olduğu için rutin denetimler `$0` maliyetle biter; T1 tamamen opt-in, ≤12 KB özetle sınırlı ve ara-adım denetçisi yok (makale C4 +%89 maliyet tuzağı önlenir). Charter `$0` bağımlılık kuralı pure Python stdlib ile korunur.
- **Negatif & Sınır Akışları:** Boş/eksik `.env`, geçersiz API key (`401`), rate-limit (`429`), timeout, ulaşılamayan SecondBrain MCP, Türkçe UTF-8 (`çğıöşüİ`) yorumlar ve Windows path farkları deterministik fallback ile test edilir.

---

## 2. 🏛️ Council Deliberation (Borda) & 🧠 `/6hat` Değerlendirmesi

5 kritik karar alanı için 3 bağımsız hakem merceği (`R1: Token/Yalınlık`, `R2: Güvenlik/Anayasa/Zero-Regression`, `R3: Bakım/Tek Sahip`) ile `council_ranker.py` koşturuldu:

### 2.1 Borda Hakemlik Özeti (`council_ranker.py` çıktıları)

| Karar Alanı | Kazanan (Borda #1) | Skor (Ort. Derece / 1.lik) | Elenen Alternatifler & Neden |
|---|---|---|---|
| **K1: Wrapper Konsolidasyonu** | **Option A:** 9 wrapper'ı sil, özgün içeriği `references/`a taşı, routing fikstürüyle kilitle (`53→45`) | **1.33** (2/3) | **C** (1.67, kısmi 5 sil/4 tut): çakışma ve çift açıklama kısmen kalır · **B** (3.00, stub tut): her-tur description token'ı hiç düşmez |
| **K2: Kod Yorumu / Yama Yasağı** | **Option B:** Mekanik bahane/susturma kapısı (`check_excuse_comments.py`) + `// shortcut:` istisnası | **1.00** (3/3) | **A** (2.33, %99 tam yasak): meşru "neden" yorumlarını öldürür, false-positive döngüsü token yakar · **C** (2.67, yalnız LLM uyarısı): deterministik kilit kurmaz (Ters Piramit ihlali) |
| **K3: Hibrit Bağımsız Denetçi** | **Option B:** 3-Kademeli Huni (`T0 Det+SecondBrain 0-LLM` → `T1 Opt-in DENETCI_AI_API_KEY` → `T2 Temiz Alt Ajan`) | **1.00** (3/3) | **C** (2.00, yalnız T0+T2): aynı-aile self-preference bias'ını kırma opsiyonu yok · **A** (3.00, zorunlu harici AI): Charter `$0` kuralını ihlal eder |
| **K4: `FEATURE_MAP.md` Kapsamı** | **Option A:** Tüm projelerde tip-uyarlamalı tek `FEATURE_MAP.md` + `test-spec-generator` girdisi | **1.00** (3/3) | **B** (2.33, yalnız UI): backend API ve CLI kör noktaları açık kalır · **C** (2.67, tip başına ayrı dosya): 3 şablon + 3 parser bakım yükü |
| **K5: Literatür Öğrenme Hattı** | **Option B:** Hermes cron bot (`SOUL.md` → `raw/literatur/`) + Kütüphaneci/İnsan onayı → SecondBrain MCP ← `denetci` (+ 30g uyarı & manuel `Tara`) | **1.00** (3/3) | **A** (2.00, yalnız manuel): sürekli güncel kalma kopar · **C** (3.00, otomatik `kaynaklar.md` edit): insan onaysız kural mutasyonu (Vault & C8 kırmızı çizgi ihlali) |

### 2.2 `/6hat` Bilişsel Süzgeç (K3 Hibrit Denetçi + K4 `FEATURE_MAP` + K5 Hermes)

| Şapka | Tespit & Plana Yansıması |
|---|---|
| **PO (Değer & 80/20)** | En büyük kazanç T0 + `FEATURE_MAP` + wrapper temizliğinde. Canlı Hermes kurulumunu kardeş göreve ayırarak bu sprintin kapsam kaymasını kestik. |
| **ARCH (Mimari & Seam)** | Pure stdlib `AuditProviderPort` (OpenAI/Anthropic/Gemini uyumlu tek HTTP adaptör), tip-uyarlamalı tek `FEATURE_MAP` şeması, Vault `raw/`-only sınırı temiz dikiş noktaları sağlar. |
| **UX (Geliştirici Deneyimi)** | `.env` yoksa sıfır sürtünme (sessizce T2'ye düşer); varsa tek satır `DENETCI_AI_API_KEY=...` ile aktif. Rapor en fazla 7 bulgu + tek seferde uygulanabilir düzeltme listesi. |
| **SEO / Discoverability** | `FEATURE_MAP.md` içindeki public rota/URL listesi `seo-growth` ve `prelaunch-audit` için de taranabilir URL envanteri sunar (çift tarama biter). |
| **GRW (Sürdürülebilirlik)** | Hermes → `raw/` → Kütüphaneci → SecondBrain hattı sayesinde yeni model/ajan araştırmaları bir kez öğrenilip tüm projelere (ocai, kalansure, testunex, skillSetWorks) yayılır. |
| **QA (Risk & Drift)** | **Red-Team bulgusu:** (1) `FEATURE_MAP.md` eskiyip drift olabilir → `check_feature_map.py` kodda yeni rota/endpoint varken harita güncellenmediyse uyarır. (2) T1 harici API'ye gizli veri sızabilir → `external_audit.py` gönderim öncesi regex ile secret/JWT/API key/email maskeler ve maks `12 KB` diff yollar. (3) K1 wrapper silimi harici otomasyonu bozabilir → 100+ ifadeli `test_routing_regression.py` + `check_agents_parity.py` yeşil olmadan silim yapılmaz. |

---

## 3. User Review Required

> [!IMPORTANT]
> **K1 — `v1.12.0` Kararının Tersine Çevrilmesi (`[SB-Çatışma]`):** 9 ince wrapper skill (`fix-bug`, `check-security`, `commitx`, `council`, `prelaunch`, `prelaunch-update`, `seo-apply`, `gs-update`, `test-spec-run`) hedef skill'lere (`references/` dahil) katlanıp silinecek (`53 → 45` skill). Tüm `/komut` tetikleyicileri hedef açıklamalarda kalacak ve 100+ testle kilitlenecek.

> [!WARNING]
> **K3 — Env Değişken Adı & Veri Gizliliği:** Örneklediğiniz `DENETCI-API-AI-KEY` yerine POSIX/dotenv uyumlu **`DENETCI_AI_API_KEY`** (+ opsiyonel `DENETCI_AI_PROVIDER`, `DENETCI_AI_MODEL`, `DENETCI_AI_BASE_URL`) kullanılacak. T1 yalnızca bu anahtar `.env`'de varsa çalışır; gönderilen diff özeti öncesi secret/PII maskelemesi yapılır ve anahtar değerini ajan asla görmez.

> [!CAUTION]
> **K5 — Kardeş Ortam Sahipliği (`secondBrain` / Hermes):** Vault anayasasına (`tasima-kutuphanecinin-isidir`) göre Hermes botu **yalnız `raw/literatur/` altına** yazacak, `decisions/` altına dokunmayacak. Bu planda `skillSetWorks` içinde şablon + sözleşme üretilir; gerçek Hermes cron'unun ayağa kaldırılması `secondBrain` / Hermes ortamında ayrı onaylı görev olarak açılır.

---

## 4. Open Questions

Önceki 5 sorunun tamamı `/council` + `/6hat` ile çözüldü. Yalnız 2 küçük teyit:

1. **K1 onayı:** `[SB-Çatışma]` nedeniyle 9 wrapper'ın konsolidasyonunu (`53 → 45`) ve `v1.12.0` kararının `knowledge-base.md`'de supersede edilmesini onaylıyor musunuz?
2. **Hermes kardeş görevi:** `secondBrain` / Hermes dizininde cron + `SOUL.md` kurulumu için `sync_sibling_handoff.py` ile kardeş görev kartı açalım mı, yoksa şimdilik yalnız `skillSetWorks` şablonunu üretip bırakalım mı?

*(Cevabınız "onay" + bu iki teyit olursa Faz 0'dan başlıyorum.)*

---

## 5. 📋 Sprint, HANDOFF & KANBAN Durumu

- **Yeni Görev ID:** `GSW-FEAT-032` (`S2-33`) — alt görevler `GSW-FEAT-032.1..5`.
- **WIP & Bayat Kayıt Kontrolü:** Vault'ta `GSW-GATE-003`, `GSW-ARCH-007` (WIP 2/3) ve tamamlanmış `GSW-FEAT-031` (ETHOS) altındaki bayat `ITEM-02..06` görünüyor. Faz 0'da `plan_conflict_guard.py` ile çakışma doğrulanacak, bayat kayıtlar sessizce ezilmeden raporlanıp temizlenecek.

### 5.1 🔗 Kardeş Uygulama (Cross-Repo) Etkisi

| Kardeş Hedef | Etki | Yürütme Sahipliği |
|---|---|---|
| `secondBrain` / `~/.hermes/` | Literatür İzci Bot (`SOUL.md` + haftalık cron → `raw/literatur/`) | Farklı dizin → `skillSetWorks` yalnız şablon üretir; gerçek kurulum kullanıcı onayıyla kardeş ajanda |
| `delivery.md` hedef projeleri (4+ repo) | Güncel `.agent/` dağıtımı + `FEATURE_MAP.md` şablonu | `delivery.py --dry-run` sonrası kullanıcı onayıyla |

### 5.2 🛡️ Ön-Mühürleme Çakışma Matrisi

| Dosya | Mevcut Sahiplik | Koruma |
|---|---|---|
| `.agent/AGENTS.md` §2.5, §2.8 | `GSW-FEAT-031` (ETHOS + Tek-Tuş Kapanış) | Birebir korunur; yalnız §0.1 ve gereksiz tekrarlar sadeleştirilir |
| `.agent/rules/development-workflow.md` §11 | `GSW-FEAT-031` | İçerik korunur, yalnız detay blokları `references/rules/`a taşınır |
| `.agent/skills/test-spec-generator/SKILL.md` | `v3` SecondBrain QA döngüsü | Bozulmaz; Aşama 1'e `FEATURE_MAP.md` okuma + `references/run-loop.md` eklenir |

---

## 6. 🏗️ Mimari Akış (Hibrit Denetçi + Literatür Öğrenme)

```mermaid
flowchart TD
    Dev["Üretici Ajan (Kod / Plan / Spec)"] --> T0["T0: 0-LLM Deterministik & SecondBrain Kapısı (<2s)"]
    subgraph T0_Detail["T0 Katmanı (0 Token)"]
        G1["run_all_gates.py --self-check"]
        G2["check_excuse_comments.py & check_token_budget.py"]
        G3["check_feature_map.py"]
        SB["second-brain-vault MCP: ask_decision / get_test_advisory / review_test_cases"]
    end
    T0 --> T0_Detail
    T0_Detail -->|"Kesin Hata (FAIL)"| Fix["Üreticiye Somut Düzeltme Listesi (0 LLM Harcandı)"]
    T0_Detail -->|"T0 Yeşil, Yargı Gereken Madde Var"| Env{"DENETCI_AI_API_KEY .env'de var mı?"}
    Env -->|"Evet (Opt-in)"| T1["T1: external_audit.py (Pure stdlib, Secret Redacted, <=12KB, Farklı Aile)"]
    Env -->|"Hayır / Hata (401/429/Timeout)"| T2["T2: Temiz Bağlamlı Alt Ajan (Yalnız Dosya Yolları + T0 Raporu)"]
    T1 --> Report["Kanıt Tablosu + <=7 Bulgu + [KANITSIZ] Reddi"]
    T2 --> Report

    subgraph Lit["Literatür Öğrenme Hattı (Asenkron)"]
        Hermes["Hermes Cron Bot (SOUL.md)"] -->|"Sadece raw/ + Idempotency"| Raw["Vault: raw/literatur/"]
        Raw -->|"ISTENIYOR.md / SIRA SENDE"| Lib["Kütüphaneci (GOKU) + İnsan Onayı"]
        Lib --> Vault["SecondBrain Karar & İlke Katmanı"]
    end
    Vault -.->|"MCP Okuma (Öncelik 1)"| Denetci["denetci Skill (Danış / Denetle / Tara)"]
```

---

## 8. 🧪 TDD Dikiş Noktaları (Seams) ve Sıralı İcra Fazları (FAA AC 121-24C)

### 📌 Faz 0: Onay Sonrası Mühürleme (Koda Dokunmadan)
1. `archive_plan.py --seal-handoff` → planı `docs/plans/plan_skillset-lean-auditor_<ts>.md` olarak arşivle, `HANDOFF.md` §3'e `GSW-FEAT-032` kaydet.
2. `plan_conflict_guard.py` çalıştır → bayat ETHOS kartlarını doğrula.

### 🔴 Faz 1: Baseline Ölçüm & Kırmızı Testler (Red Loop)
1. **[NEW] `check_token_budget.py`** yaz → `--baseline docs/reports/token-baseline.json` üret.
2. **[NEW] `tests/fixtures/routing_cases.json` + `tests/test_routing_regression.py`** (100+ TR/EN ifade, tüm slash alias'ları) → mevcut durumda **PASS** olmalı (yetenek kaybı sigortası).
3. **[NEW] Kırmızı testler (FAIL beklenir):**
   - `tests/test_token_budget.py` (hedef KB, skill sayısı, vurgu sınırı, beyaz liste koruması)
   - `tests/test_excuse_comments.py` (bahane/susturma yakalama + `// shortcut:` istisnası + Türkçe UTF-8)
   - `tests/test_independent_verifier.py` (6 verify/review skill'inin ortak protokole bağlılığı + `external_audit.py` mock/fallback/secret-redaction testleri)
   - `tests/test_feature_map.py` (UI/API/CLI şema doğrulama + drift tespiti + `test_spec_scanner` okuma)

### 🟢 Faz 2: Token Diyeti & Wrapper Konsolidasyonu (Her Adımda Routing Testi)
1. 9 wrapper skill'in özgün içeriğini hedef skill/`references/`a taşı → `test_routing_regression.py` PASS → wrapper klasörlerini sil (`53 → 45`), `doc-coauthoring` (`/verify-prd`) ve `frontend-design` (`/ui-polish`) çakışmalarını temizle.
2. Kural diyeti: `trigger-rule-action.md` (eylem-alanı → tek kural), 4 büyük kuralda progressive disclosure (`references/rules/*-details.md`), mükerrer 3 kuralda tek sahip, beyaz listeli vurgu budaması (`589 → ≤250`), kural front matter'ına `gecerlilik` + `son_gozden_gecirme`.
3. `check_token_budget.py` `rules_gates.py` GATE-TABLE'a ekle (`rules_gates.py --emit-table`).

### 🧩 Faz 3: 3-Kademeli Hibrit Denetçi, `FEATURE_MAP`, `denetci` Skill & Hermes Şablonu
1. **[NEW] `.agent/references/independent-verifier.md`** (T0 → T1 → T2 huni protokolü, kanıt paketi şeması, 2 tur sınır, ≤7 bulgu, tek yönlü kapılar) + 6 skill'in (`verify-last/sprint/prd`, `smoke-test`, `review-prd`, `code-review`) bağlanması.
2. **[NEW] `.agent/skills/musgoku/scripts/check_excuse_comments.py`** → `run_all_gates.py --self-check` entegrasyonu.
3. **[NEW] `.agent/skills/denetci/scripts/external_audit.py`** (pure stdlib `urllib.request`, `DENETCI_AI_API_KEY` + provider/model/base_url, secret/PII redaction, ≤12 KB limit, hata/yoklukta deterministik `FALLBACK_T2` JSON çıktısı) + `.env.example` güncellemesi.
4. **[NEW] `.agent/templates/FEATURE_MAP.template.md`** (UI / Backend API / CLI tip-uyarlamalı) + **`check_feature_map.py`** + `test_spec_scanner.py` & `smoke-test` entegrasyonu.
5. **[NEW] `.agent/skills/denetci/SKILL.md`** (Danış / Denetle / Tara — önce SecondBrain MCP, offline'da `references/kaynaklar.md`) + `references/kaynaklar.md` (Lauren Tan orijinal linki doğrulandı + S1–S10 `dogrulama: bekliyor`) + `.agent/templates/denetci-kayit.template.md`.
6. **[NEW] `.agent/templates/HERMES_LITERATURE_SOUL.template.md`** (Hermes `SOUL.md` + izleme listesi + `url_sha256` idempotency + katı `raw/literatur/` yazma sınırı).

### 🧹 Faz 4: Ölç (After), Öz-Doğrulama, İlk Bağımsız Denetim & Dağıtım
1. `check_token_budget.py --compare docs/reports/token-baseline.json` → before/after metrik tablosu.
2. `generate_skills_catalog.py`, `tests/run_all.py`, `run_all_gates.py --self-check`, `ui-ux-pro-max` unittest.
3. `denetci` ilk denetimini **bu repo üzerinde T0 + temiz alt ajanla** koşar → `denetci-kayit.md` ilk kayıt.
4. `delivery.py --verify` → `delivery.py --dry-run` (gerçek dağıtım + commit için onay).
5. `knowledge-base.md` (K1–K5 karar kaydı, `v1.12.0` supersede notu), `HANDOFF.md`, `docs/KULLANICI_TEST_REHBERI.md` güncellemesi + walkthrough artefaktı.

---

## 9. Proposed Changes (Dosya Değişiklik Listesi)

### 9.1 Ölçüm & Mekanik Kapılar
- **[NEW]** `.agent/skills/musgoku/scripts/check_token_budget.py`
- **[NEW]** `.agent/skills/musgoku/scripts/check_excuse_comments.py`
- **[NEW]** `.agent/skills/musgoku/scripts/check_feature_map.py`
- **[MODIFY]** `.agent/skills/musgoku/scripts/run_all_gates.py` (T0 kapılarının bağlanması)
- **[MODIFY]** `.agent/skills/musgoku/scripts/rules_gates.py` (kural yaşı/beyaz liste denetimi + GATE-TABLE)

### 9.2 Wrapper Konsolidasyonu & Kural Diyeti
- **[DELETE]** `.agent/skills/{fix-bug,check-security,commitx,council,prelaunch,prelaunch-update,seo-apply,gs-update,test-spec-run}/` (özgün içerikleri hedef skill `references/` klasörüne taşındıktan sonra)
- **[MODIFY]** `.agent/skills/{diagnosing-bugs,security-audit,git-release-workflow,karpathy-guidelines,prelaunch-audit,seo-growth,musgoku,test-spec-generator}/SKILL.md` + ilgili `references/`
- **[MODIFY]** `.agent/skills/{doc-coauthoring,frontend-design}/SKILL.md` (çakışan `/verify-prd` ve `/ui-polish` temizliği)
- **[MODIFY]** `.agent/rules/{trigger-rule-action,skill-trigger-routing,development-workflow,handoff-session-continuity,design-skills-enforcement,no-unauthorized-commit,always-read-skills,knowledge-base-management}.md` + `.agent/references/rules/*-details.md`
- **[MODIFY]** `.agent/AGENTS.md` (sadeleştirme + script üretimli GATE-TABLE)

### 9.3 Hibrit Denetçi, `FEATURE_MAP` & Hermes Şablonu
- **[NEW]** `.agent/references/independent-verifier.md`
- **[MODIFY]** `.agent/skills/{verify-last,verify-sprint,verify-prd,smoke-test,review-prd,code-review}/SKILL.md`
- **[NEW]** `.agent/skills/denetci/SKILL.md`
- **[NEW]** `.agent/skills/denetci/references/kaynaklar.md`
- **[NEW]** `.agent/skills/denetci/scripts/external_audit.py`
- **[NEW]** `.agent/templates/FEATURE_MAP.template.md`
- **[NEW]** `.agent/templates/denetci-kayit.template.md`
- **[NEW]** `.agent/templates/HERMES_LITERATURE_SOUL.template.md`
- **[MODIFY]** `.agent/skills/test-spec-generator/scripts/test_spec_scanner.py` (`FEATURE_MAP.md` parser desteği)
- **[NEW/MODIFY]** `.env.example` (`DENETCI_AI_*` şablonu)
- **[MODIFY]** `delivery.md`, `.agent/skills-catalog.html`

### 9.4 Testler
- **[NEW]** `tests/fixtures/routing_cases.json`
- **[NEW]** `tests/test_routing_regression.py`
- **[NEW]** `tests/test_token_budget.py`
- **[NEW]** `tests/test_excuse_comments.py`
- **[NEW]** `tests/test_independent_verifier.py`
- **[NEW]** `tests/test_feature_map.py`
- **[MODIFY]** `tests/test_skills_catalog.py`, `tests/check_agents_parity.py` (yeni skill sayısı `45` paritesi)

---

## 10. Verification Plan

### Automated Tests
```powershell
# 1. Faz 1 — bekçi yeşil, yeni kapılar kırmızı
python -m pytest tests/test_routing_regression.py                                                                # PASS
python -m pytest tests/test_token_budget.py tests/test_excuse_comments.py tests/test_independent_verifier.py tests/test_feature_map.py  # FAIL

# 2. Faz 2–3 — her alt değişiklikte regresyon koruması
python -m pytest tests/test_routing_regression.py
python tests/run_all.py

# 3. Faz 4 — tam doğrulama & bütçe karşılaştırma
python .agent/skills/musgoku/scripts/check_token_budget.py --compare docs/reports/token-baseline.json
python .agent/skills/musgoku/scripts/rules_gates.py --strict
python .agent/skills/musgoku/scripts/run_all_gates.py --self-check
cd .agent/skills/ui-ux-pro-max/scripts/tests; python -m unittest discover -p "test_*.py"
python delivery.py --verify; python delivery.py --dry-run
```

### Manual Verification (FAA AC 121-24C)
1. Yeni oturum aç → `/fix-bug`, `/commitx`, `/council` yaz → hedef skill'lerin (`diagnosing-bugs`, `git-release-workflow`, `karpathy-guidelines`) tetiklendiğini doğrula.
2. Diff'e `// geçici çözüm` ekle → `run_all_gates.py --self-check` → **FAIL**; `// shortcut: tavan, tetikleyici` ile **PASS**.
3. `.env` boşken `/verify-last` koş → T0 (deterministik + SecondBrain) ardından `FALLBACK_T2` ile temiz alt ajan raporunu gör.
4. `.env`'e geçerli `DENETCI_AI_API_KEY` koy → `python .agent/skills/denetci/scripts/external_audit.py --dry-run` → secret redaction çalıştığını ve anahtarın stdout'a basılmadığını doğrula.
5. `FEATURE_MAP.md` içeren bir test klasöründe `test_spec_scanner.py` çalıştır → haritadaki yüzeylerin envanter JSON'una girdiğini doğrula.
6. `/denetci denetle` → yalnız `denetci-kayit.md` değişmeli, başka dosya değil.

---

<!-- PRE-FLIGHT-CONTRACT:BEGIN -->
### 📌 Ön-Uçuş Kapanış Sözleşmesi (Pre-Flight Contract — Otomatik Türetildi)
- **Dokunulan Katmanlar:** `DOCS_RULES`
- **Zorunlu Senkron Hedefleri:** `HANDOFF.md`, `rules_gates.py --strict`
- **Kapsam İçi Otomatik Kontroller:** `diff_triage`
- **Kapanış Öz-Doğrulama Komutu:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` *(Bitti demeden önce sessiz koş; bulgu varsa içeride maks 2 tur onar)*
<!-- PRE-FLIGHT-CONTRACT:END -->

## 11. 🚨 Ditching & Emergency Exit

| Belirti/Hata | Olası Neden | Anında Düzeltici Eylem |
|---|---|---|
| Routing fikstürü bir alias'ta FAIL | Wrapper silimi sonrası hedef açıklamasında tetikleyici eksik | O wrapper'ı silme; hedef skill açıklamasını düzelt veya wrapper'ı geri al |
| Vurgu budaması kapı/davranış bozdu | C8 sert sınırı yanlışlıkla budandı | `git checkout -- <dosya>` ve dosyayı `check_token_budget.py` beyaz listesine ekle |
| `external_audit.py` timeout / 401 / 429 | Anahtar geçersiz veya ağ/kota engeli | Otomatik `FALLBACK_T2` temiz alt ajana düşer (akış kırılmaz) |
| ⚠️ CRITICAL: `delivery.py` hedef projede `Proje Bazlı Ek Kurallar` bozdu | Başlık ayracı uyuşmazlığı | Hedef projede `git restore AGENTS.md`; `check_agents_parity.py` ile düzelt |
| ⚠️ CRITICAL: Hermes botu `raw/` dışına yazma girişimi | Yanlış hedef dizin ayarı | Şablon/kural gereği yasak; yalnız `raw/literatur/` izinli |
