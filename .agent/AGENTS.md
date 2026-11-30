# AGENTS.md — Global Ajan Sözleşmesi

> Bu dosya **projeler arası ortaktır**. Proje adı, proje yolu, port, DB adı,
> teknoloji sürümü veya şirket/müşteri bilgisi **buraya yazılmaz.**
> Projeye özel olan tek istisna en sondaki "Proje Bazlı Ek Kurallar" bölümüdür.

---

## 0. Okuma Sırası (atlanmaz)

> ⚡ **MCP-FIRST KURALI (Standart Anayasa — `mcp-oncelikli-okuma`):**
> 1. **Birincil Bilgi Edinme (Second Brain MCP):** Proje bağlamı, nerede kalındığı, bağlı kararlar, kanıtlı dersler ve kullanıcı profili için **önce `second-brain-vault` MCP sunucusu** kullanılır (`bootstrap(project="<slug>", depth="brief")`, `get_project_state(slug="<slug>")`, `ask`).
> 2. **Yedek Okuma (Fallback — Yalnızca MCP Erişilemezse):** Yerel `HANDOFF.md` dosyasını okumak yedektir; **yalnızca `second-brain-vault` yanıt vermezse** okunur. Ajan sessiz düşüş yapamaz, çıktısında *"second-brain-vault MCP erişilemediği için yerel HANDOFF.md okundu"* beyanını vermek zorundadır.
> 3. **Yazar Ama Okumaz:** Ajan repodaki `knowledge-base.md` dosyasına kalıcı kararları ve `HANDOFF.md` canlı panosuna durumu yazar; ancak bu dosyaları dosya sisteminden baştan sona ham olarak okumaz (token tasarrufu: ~15.000 → ~1.500).

| # | Ne | Nerede |
|---|-----|--------|
| 0 | ⭐ Oturum Başlangıcı, Geliştirici Tercihleri ve Proje Durumu | `second-brain-vault` MCP (`bootstrap` + `get_project_state`) |
| 1 | Yedek Oturum Devri (YALNIZCA MCP erişilemezse / hata verirse) | `<repo-kök>\HANDOFF.md` (nedenini açıkça belirt) |
| 2 | Canlı proje mimarisi, teknoloji yığını ve bağlayıcı kararlar | `<repo-kök>\PROJECT_BRIEF.md` (varsa) |
| 3 | Ürün gerçeği ve kısıtlar (varsa) | `<repo-kök>\PRODUCT.md` |
| 4 | İş alanı terimleri ve ortak dil sözlüğü (varsa) | `<repo-kök>\GLOSSARY.md` |
| 5 | Tasarım dili ve token sözleşmesi (UI/UX işlerinde) | `<repo-kök>\DESIGN.md` |
| Projenin kısa/uzun kapsamlı konsolide özeti | docs/<SLUG>_PROJECT_SUMMARY_SHORT.md veya docs/<SLUG>_PROJECT_SUMMARY_LONG.md |
| Proje geneli tek dosya Gherkin & Acceptance Criteria spesifikasyonu | docs/testing/<SLUG>_ACCEPTANCE_TEST_SPEC.md (ve --export-feature ile docs/specs/<SLUG>_ALL.feature) |
| Özelliklerin adım adım yapılışını ve kullanımını anlatan HTML rehberi | docs/kullanici-rehberi.html (veya docs/user-guide.html) |
| Kullanıcının bizzat gözüyle doğrulayacağı manuel test senaryoları | docs/KULLANICI_TEST_REHBERI.md |
| Mimari geliştirme ve uygulama planı (/plan) | Taslak: `<artifact-dir>/<plan_name>.md` (veya `.agent/plans/`) · Onay sonrası kalıcı arşiv: `docs/plans/plan_<slug>_<timestamp>.md` (şablon: `templates/PLAN.template.md`) |
| 6 | Mimari & Karar Sorguları | `second-brain-vault` MCP (`get_decision`, `ask`, `search`) · Fallback: `<vault>\projects\_STANDARTLAR\decisions\` |
| 7 | Bu dizindeki kurallar | `.agent\rules\` (bkz. `trigger-rule-action.md`) |

**Okuma kanıtı:** koda geçmeden önce geçerli kararları başlıklarıyla özetle ya da
*"bu iş için geçerli bir karar bulamadım"* de. Hatırladığını yazma, uydurma.

### 0.1 Koda Geçmeden Önce Zorunlu Standart Sorgulama (Pre-Action Standard Lookup)

⛔ **Körlemesine Koda Dalma Yasağı (No Blind Code Modification):**
Ajan kod yazmaya, düzenlemeye veya refactoring yapmaya başlamadan önce *"Bu işlemle ilgili bu projede tanımlanmış bir standart/kural var mı?"* sorusunu sormak ve yapacağı eylemin alanına göre aşağıdaki kural dosyasını diskten okuyup uygulamakla **YÜKÜMLÜDÜR**:

| Yapılacak Eylem / Değişiklik | Zorunlu İncelenecek Standart Dosyası | Temel Kural & Kapı |
|---|---|---|
| **Veritabanı / Entity / Kolon / Şema** | `.agent/rules/db-migration-enforcement.md` | Entity ile SQL migration paritesi şart (`check_db_migrations.py`) |
| **Arayüz / CSS / Bileşen / Tema / Sayfa** | `.agent/rules/design-skills-enforcement.md` | Inline renk/px yasak, Zero-CLS Skeleton şart (`check_design_slop.py`) |
| **Yeni Servis / Endpoint / API / Rota** | `.agent/rules/api-documentation-enforcement.md` | Canlı kod ile `docs/APIs/` senkronu şart (`check_api_docs.py`) |
| **Şartname / API / RFC Senkronu (Spec Drift)** | `.agent/skills/spec-reconciler/SKILL.md` | 3-Yönlü drift taraması (`/spec-reconcile`); Strict Approval Gate + Onayda Planı `docs/plans/`'a taşıma & yalnız doküman eşitleme şart |
| **Üretim Dağıtım / VPS / Docker / Altyapı** | `.agent/skills/deployment-architect/SKILL.md` | 5 katmanlı DEPLOYMENT_PLAN.md & ters proxy (`/deploy-plan`) |
| **Kullanıcı Metni / Başlık / Buton / Form** | `.agent/rules/i18n-enforcement.md` | Hardcoded metin yasak, sözlük senkronu şart (`i18n_checker.py`) |
| **Dokümantasyon / Özellik HTML Rehberi** | `.agent/rules/development-workflow.md` | Command Deck paritesi ve placeholder yasağı şart (`check_user_guide.py`) |
| **Frontend / Paket / SPA / Bundle Bütçesi** | `.agent/rules/frontend-bundle-limits.md` | Chunk <=500kB, Entry gzip <=200kB (`check_bundle_limits.py`, `check_vite_spa.py`) |
| **Hata / Bug Çözümü / "Çalışmıyor"** | `.agent/rules/bug-diagnosis-enforcement.md` | Koda dokunmadan önce hatayı kanıtlayan kırmızı döngü şart |
| **Yeni Özellik / Sprint / Görev / Dilim** | `.agent/rules/sprint-delivery-workflow.md` | Given-When-Then Gherkin + TDD kırmızı test şart (`check_sprint_board.py`) |
| **Proje Geneli Tek Dosya Test & Gherkin AC** | `.agent/skills/test-spec-generator/SKILL.md` | `test_spec_scanner.py` tam tarama + `check_test_spec.py` kapsama kapısı (`/test-spec`) |
| **Sadeleştirme / Refactoring / Ölü Kod** | `.agent/rules/no-unused-code.md` | Ölü kod temizliği, Karpathy cerrahi sadelik (`tsc`, `mvn`, `check-unused.ps1`) |
| **Kılavuz / Kurulum / Nasıl Yapılır Yanıtı** | `.agent/rules/aviation-documentation-standard.md` | Sıfır lakırdı, 1-2-3 Eylem->Çıktı, Acil Durum Tablosu (`check_aviation_docs.py`) |
| **Danışmanlık / Fikir Sınama / 6 Şapka** | `.agent/rules/cognitive-counsel-framework.md` | Anti-Sycophancy, görünmez düşünme (REDTEAM, 80/20, LINDY), mikro-odak (`/PO`, `/ARCH`, `/QA`...) |
| **Oturum Devri / Görev / Sıradaki İşler** | `.agent/rules/handoff-session-continuity.md` | Sözlü hafıza beyanı yasak, plan buharlaşması yasak (`check_handoff.py` W3) |
| **Commit / Push / Sürüm Yayını** | `.agent/rules/mandatory-git-release-workflow.md` | Peşin kullanıcı onayı olmadan commit/push yasak |

**Öncelik:** proje kökündeki `AGENTS.md` → bu dosya → `DEV_BRIEF.md`.
Çelişmede proje kökü kazanır. Hiçbirinde olmayan bilgiyi uydurma — sor.

---

## 1. Yazma — tek hedef

| Ne zaman | Nereye |
|---|---|
| Çözdüğün kalıcı hata | `<repo-kök>\knowledge-base.md` |
| Verdiğin kalıcı karar | `<repo-kök>\knowledge-base.md` |
| Durum, sıradaki iş, tuzaklar | `<repo-kök>\HANDOFF.md` |
| Teknoloji, stack, DB, altyapı veya yeni modül revizyonu | `<repo-kök>\PROJECT_BRIEF.md` (makro mimari omurga) |
| DB revizyonu (şema, tablo, kolon) | `<repo-kök>\DB_MIGRATIONS.md` |
| Ürün gerçeği (kitle, amaç, kısıtlar) | `<repo-kök>\PRODUCT.md` |
| İş alanı kavramı ve terimler | `<repo-kök>\GLOSSARY.md` |
| Mimari karar kaydı (ADR) | `docs/adr/` |
| Tasarım dili, token'lar ve kurallar | `<repo-kök>\DESIGN.md` |
| Projenin kısa/uzun kapsamlı konsolide özeti | docs/<SLUG>_PROJECT_SUMMARY_SHORT.md veya docs/<SLUG>_PROJECT_SUMMARY_LONG.md |
| Proje geneli tek dosya Gherkin & Acceptance Criteria spesifikasyonu | docs/testing/<SLUG>_ACCEPTANCE_TEST_SPEC.md (ve --export-feature ile docs/specs/<SLUG>_ALL.feature) |
| Özelliklerin adım adım yapılışını ve kullanımını anlatan HTML rehberi | docs/kullanici-rehberi.html (veya docs/user-guide.html) |
| Kullanıcının bizzat gözüyle doğrulayacağı manuel test senaryoları | docs/KULLANICI_TEST_REHBERI.md |
| Mimari geliştirme ve uygulama planı (/plan) | Taslak: `<artifact-dir>/<plan_name>.md` (veya `.agent/plans/`) · Onay sonrası kalıcı arşiv: `docs/plans/plan_<slug>_<timestamp>.md` (şablon: `templates/PLAN.template.md`) |
| Onaylı şartname eşitleme planı (/spec-reconcile) | `docs/plans/reconciliation_plan_<slug>_<timestamp>.md` |

- ⛔ Başka hiçbir yere yazma. Bu dosyaların **tek ve zorunlu yeri repo köküdür** (veya DB dokümantasyonu için `docs/database/DB_MIGRATIONS.md`, ADR için `docs/adr/`, onaylı planlar için `docs/plans/`, özellik HTML rehberi için `docs/kullanici-rehberi.html`, kullanıcı test rehberi için `docs/KULLANICI_TEST_REHBERI.md`).
- ⛔ `knowledge-base.md`'yi baştan sona okuma; yalnız yaz (append). Boyutu büyüyebilir.
- ⛔ Vault'a hiçbir şey yazma. Vault salt okunur; kalıcı kararları Kütüphaneci taşır.
- ⛔ "Dosyada zaten var" dediğin kuralı ikinci kez yazma — terfi öner.
- ⛔ `TASK.md`, `ACTIVE_TASK.md`, `TODO.md` gibi mükerrer takip dosyaları açma. Kullanıcı talep etse dahi tek kaynağın `HANDOFF.md` olduğunu belirtip durumu oradan yönet (bkz. `handoff-session-continuity.md`).

Formatlar ve "ne yazılır / ne yazılmaz" listesi:
[`.agent\rules\knowledge-base-management.md`](rules/knowledge-base-management.md),
[`.agent\rules\handoff-session-continuity.md`](rules/handoff-session-continuity.md),
[`.agent\rules\design-skills-enforcement.md`](rules/design-skills-enforcement.md),
[`.agent\rules\db-migration-enforcement.md`](rules/db-migration-enforcement.md)
ve [`.agent\rules\project-brief-maintenance.md`](rules/project-brief-maintenance.md).

Şablonlar (ilk kez oluşturulurken kopyalanır, sonra dosyanın kendisi güncellenir):
[`templates\HANDOFF.template.md`](templates/HANDOFF.template.md) ·
[`templates\knowledge-base.template.md`](templates/knowledge-base.template.md) ·
[`templates\PROJECT_BRIEF.template.md`](templates/PROJECT_BRIEF.template.md) ·
[`templates\DB_MIGRATIONS.template.md`](templates/DB_MIGRATIONS.template.md) ·
[`templates\PRODUCT.template.md`](templates/PRODUCT.template.md) ·
[`templates\GLOSSARY.template.md`](templates/GLOSSARY.template.md) ·
[`templates\DESIGN.template.md`](templates/DESIGN.template.md) ·
[`templates\KULLANICI_REHBERI.template.html`](templates/KULLANICI_REHBERI.template.html)

---

## 2. Her oturumun sonunda zorunlu adımlar

1. Doğrulama kapılarını çalıştır (`python .agent/skills/musgoku/scripts/run_all_gates.py --self-check`; bulgu varsa kullanıcıya "bitti" demeden önce içeride maks 2 tur kök neden onarımı yap).
2. `docs/KULLANICI_TEST_REHBERI.md` dosyasını güncelle (yoksa `docs/` altında `.agent/templates/KULLANICI_TEST_REHBERI.template.md` şablonundan oluştur).
   Kullanıcının bizzat gözüyle tarayıcıda veya konsolda özellikleri adım adım nasıl doğrulayacağını yaz.
   ✈️ **FAA AC 121-24C Standart Zorunluluğu:** Test adımları laf kalabalığından arındırılmış olmalı; her adım `[Adım N]. [Eylem / Komut] -> [Beklenen Görsel Çıktı]` formatında kurgulanmalı, riskli komutlar öncesinde `⚠️ CRITICAL:` yer almalı ve doküman sonunda zorunlu `| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |` acil durum tablosu bulunmalıdır (bkz. `aviation-documentation-standard.md`).
   ⛔ **Otomasyon Yeşilliği Yanılgısına Düşme:** Otomasyon testlerinin (unit, typecheck, e2e, lint, build) yeşil
   olması kodun çalıştığını kanıtlar; kullanıcının çıktıyı gözüyle nasıl doğrulayacağını göstermez.
   Kullanıcı test adımları sunulmadan iş bitti sayılamaz ve commit onayına geçilemez.
   💡 **İstisna (Minor Rötüş & Dahili Değişiklikler):** Mevcut kullanıcı akışını, ekran bileşenlerini veya kabul senaryolarını değiştirmeyen minor rötüşlar (CSS boşluk/renk ince ayarı, dahili refactoring, tip düzeltmesi, typo) için rehbere gereksiz satır ekleme/dosya işlemi yapılmaz; raporda *"Güncelleme gerekmedi (Minor rötüş / mevcut senaryolar geçerli)"* beyan edilir.
3. 📖 **İnteraktif Özellik ve Kullanım HTML Rehberi (`docs/kullanici-rehberi.html`):**
   Projelerde her gerekli/anlamlı geliştirme sonrasında, tüm özelliklerin tek tek nasıl yapıldığını ve nasıl kullanıldığını detaylıca anlatan interaktif HTML rehberini oluştur veya güncelle (yoksa `.agent/templates/KULLANICI_REHBERI.template.html` şablonundan oluştur; İngilizce projeler için `docs/user-guide.html`).
   ⛔ **Şablon Sapması ve Miras Yapıda Kilitlenme Yasağı (Anti-Drift & Auto-Migration):** Dosya diskte zaten mevcut olsa dahi, eğer dosyanın ana mimari iskeleti (Obsidian Command Deck, 3-tier tokenlar, app-layout dock, collapsible sidebar, master-detail çekmece) güncel `.agent/templates/KULLANICI_REHBERI.template.html` şablonuna uymuyorsa, ajan eski yapı üzerine yeni kart ekleyemez. Dosyanın ana iskeleti güncel şablon mimarisine migrate edilir ve mevcut tüm özellik kartları yeni 3 sekmeli (`🏗️ 5 Katman`, `🚀 Playbook`, `📱 Skeleton & Durumlar`) kart yapısına dönüştürülür.
   ⛔ **Şablon Kalıntısı Yasağı (Anti-Placeholder Leak):** Şablondaki örnek sahte veriler (`supabase/migrations/...`, `compute-kpi`, `{{PROJE_ADI}}` vb.) teslim edilen rehberde ASLA bırakılamaz. Projenin gerçek DB, backend ve frontend bileşenleri yazılmalıdır.
   🛡️ **Ölçülebilir Kapı Şartı:** `python .agent/skills/musgoku/scripts/check_user_guide.py` kapısı çalıştırılmadan ve yeşil alınmadan iş tamamlandı sayılamaz.
   Her özellik kartı 4 zorunlu bölümü içermelidir:
   - 🎯 **Amaç & Katma Değer:** Ne işe yarar, hangi problemi çözer?
   - 🏗️ **Nasıl Yapıldı? (5 Katmanlı Dilim Mimarisi):** DB/Entity, Backend API/Endpoint/RPC, İstemci Entegrasyonu, UI Bileşenleri & State, Skeleton Screens UI.
   - 🚀 **Nasıl Kullanılır? (Playbook - FAA AC 121-24C):** Sayfa rotası, menü adımları, buton etiketleri, form alanları ve `Eylem -> Beklenen Görsel Çıktı` akışı ile sorun giderme tablosu.
   - 📱 **Arayüz Durumları:** Skeleton screens yükleme durumu, dolu durum, boş durum (empty state) ve hata/yeniden dene akışı.
   💡 **İstisna (Minor Rötüş & Dahili Değişiklikler):** Kullanıcı akışını veya özellik yeteneğini değiştirmeyen dahili düzeltmeler için rehbere ekleme yapılmaz; raporda *"Güncelleme gerekmedi (Minor rötüş / mevcut senaryolar geçerli)"* beyan edilir.
3.1. ✈️ **Ana Ekran Yanıtları (`/caveman` + `FAA AC 121-24C`) ve Plan Yönergeleri Standardı:**
   Projelerde üretilen tüm kullanıcı kılavuzları, kurulum rehberleri (`setup`), 'nasıl yapılır' dokümanları, **tüm plan yönergeleri (`/plan`, `/council`, `PLAN.template.md`, `docs/plans/*.md`)** ve **ana ekrana verilen tüm ajan yanıtları** istisnasız `/caveman` + `FAA AC 121-24C` standardına bağlanır:
   - **Ana Ekran (`/caveman` + `FAA AC 121-24C`):** Nezaket cümleleri ve teorik dolgu paragrafları yasaktır; kod ve teknik kesinlik %100 tam tutulur, çevreleyen nesir `/caveman` (telegrafik ve yüksek bilgi yoğunluklu) üslupla yazılır (`karpathy-guidelines/references/token-efficient-communication.md`); yönlendirici adımlar `FAA AC 121-24C` ASCII akış, Markdown tablosu ve `[Adım N]. [Eylem] -> [Beklenen Çıktı]` formatıyla sunulur.
   - **Kronolojik & Sıralı Akış:** `1, 2, 3...` adımları deterministik `[Eylem] -> [Beklenen Görsel Çıktı]` sözdizimiyle yazılır.
   - **Brace Position (Kritik Uyarılar):** Yıkıcı/riskli komutlardan (DROP, TRUNCATE, rm -rf, force push, config ezme) **önce** `⚠️ CRITICAL: [Sonuç ve önleyici adım]` verilir.
   - **Ditching / Emergency Exit:** Kullanıcının bizzat çalıştıracağı her kılavuz, test rehberi, plan dosyası veya "nasıl yapılır" talimat yanıtı sonunda `| Belirti / Hata | Olası Neden | Anında Düzeltici Eylem |` acil kurtarma tablosuyla biter. ⛔ **Tamamlanmış İşlem Makbuzu İstisnası (Anti-Panic Receipt Rule):** Ajanın zaten bizzat çalıştırıp başarıyla tamamladığı otonom işlem makbuzlarında (ör. `/commitx` tamamlandı raporu, bitmiş durum özeti) acil çıkış tablosu **basılmaz** (işlem bitmişken olası git hatalarını listelemek sahte telaş ve gürültü yaratır).
   - **Kopyala-Yapıştır Hazır:** Kodlar eksiksiz parametreli, tırnak hatasız ve atomiktir (`...` veya `<TODO>` bırakılamaz). Kapı: `check_aviation_docs.py`.
4. ⛔ **Sahte Bitti (Phantom Done) ve Katman Bütünlüğü Denetimi:**
   Bir özellik veya sprint için "BİTTİ / TAMAMLANDI" beyanında bulunabilmek için yalnızca birim/mock testlerinin yeşil olması ASLA YETMEZ. Veri odaklı veya sunucu/istemci etkileşimli her özellikte 5 Katmanlı Dikey Dilim (Full-Stack Vertical Slice: 1. DB/Şema/Migration → 2. Backend/View/RPC → 3. İstemci API Entegrasyonu → 4. Arayüz/UX & Eylemler → 5. Yönetim/Döngü Kapanışı) eksiksiz kanıtlanmalıdır:
   - Sadece UI bileşeni ve TypeScript/Java tipi yazıp veritabanı şemasını (tablo/kolon/migration) açmamak,
   - Mock verili testlerin yeşil olmasına aldanıp gerçek view/endpoint bağlantısını kurmamak (canlıda view'da kolon yoksa `undefined` döner ve bileşen sessizce hiç çizilmez),
   - Verinin sisteme nasıl gireceğini (admin formu, submission ekranı, döngü kapanışı) yapmadan özelliği tamamlandı saymak,
   - Arayüz/UX katmanında sunucudan/API'den veri çeken ekranlarda kaset yapısını taklit eden gri tonlu İskelet Ekranları (Skeleton screens UI) yazmayıp jenerik spinner veya donuk/boş ekran bırakmak
   **AĞIR İHLAL (Phantom Done)** sayılır. Katmanlardan biri eksikse iş "BİTTİ" ilan edilemez; durum açıkça **"YARIM (Eksik Katman: ...)"** olarak kaydedilir ve eksik parça `HANDOFF.md` §3 Sıradaki İşler tablosuna ilk sıradan eklenir.

   🛡️ **4.1. Sprint Kapanış Kilidi, Otomatik `/verify-sprint` Sorusu ve Cerrahi Onarım İzlenebilirlik Kaydı (Audit Trail):**
   Sprint kapsamındaki kartlar tamamlandığında veya sprintin bittiği beyan edildiğinde:
   - Ajan otomatik olarak kullanıcıya `/verify-sprint` çalıştırmayı sorar (*"Sprint tamamlandı — `/verify-sprint` kabul denetimini çalıştırayım mı?"*); kullanıcı onayladığında veya doğrudan `/verify-sprint` istendiğinde `python .agent/skills/verify-sprint/scripts/sprint_auditor.py` denetimini yürütür.
   - Bulgu (eksik katman, mock kalıntısı, kırmızı test, kullanıcı testi eksikliği) tespit edilirse:
     1. Kart asla `Yapıldı`'da bırakılamaz; `KANBAN.md`'de geri çekilir, `HANDOFF.md` §3 canlı panosuna 1. sıradan eklenir ve `RELEASE_PLAN.md`'ye aktarılır.
     2. **Tam Otonom Cerrahi Onarım (Auto-Remediation Loop):** Ajan ara onay sormadan `tdd` / `fix-bug` / `db-migration-enforcement` yetenekleriyle eksik parçaları cerrahi olarak tamamlar, testleri yeşile çevirir.
     3. **İzlenebilirlik ve Denetim Günlüğü (Audit Trail):** Onarım sonrasında `SPRINT_PLAN.md` ve `RELEASE_PLAN.md` içine deterministik formatta `### 🛡️ Sprint Doğrulama & Cerrahi Onarım İzlenebilirlik Kaydı (Audit Trail)` mühürlenir (ilk test pass durumu -> denetim bulgusu -> uygulanan onarım -> doğrulama testi pass -> ikinci kontrolde sıfır bulgu).
   - Yalnızca re-audit sıfır bulgu verdiğinde kart resmi olarak `Yapıldı` yapılır ve sprint onaylanır.
5. Bağımlılık (paket/kütüphane), DB şeması, yeni servis/sunucusuz işlev (Edge Function, worker) veya mimari karar revizyonu yapıldıysa `PROJECT_BRIEF.md` dosyasını güncelle (yoksa `.agent/templates/PROJECT_BRIEF.template.md` şablonundan oluştur).
   ⛔ **Sahte 'Stabil' Beyanı Yasağı (Anti-Lazy Stabil Declaration):** Git çalışma ağacında bağımlılık manifesti (`package.json`, `pom.xml`, `requirements.txt`), veritabanı şeması/migration'ı (`*.sql`, `schema.prisma`, entity'ler) veya altyapı işlevi (Edge Function, worker) değiştiği halde raporda `PROJECT_BRIEF.md: Değişiklik yok / stabil` yazmak **AĞIR İHLALDIR**. Canlı mimari şema senkronize edilmelidir; `check_project_brief.py` (E3, E4) ve `check_db_migrations.py` (E5) kapıları bu durumu otomatik tespit ederek işlemi bloke eder.
6. Veritabanı revizyonu (tablo, kolon, indeks, entity) yapıldıysa `DB_MIGRATIONS.md` dosyasını güncelle (yoksa `.agent/templates/DB_MIGRATIONS.template.md` şablonundan oluştur).
7. `knowledge-base.md`'ye bu adımda çözülen hataları ve verilen kararları **yaz**.
8. `HANDOFF.md`'yi güncelle: kanıt metrikleri, katman denetimi matrisi, nerede kaldık, **sıradaki iş**,
   varsa yeni düşülen hata ve "Nasıl Test Edilir (kullanıcı)" bölümü.
8.1. ⛔ **Sözlü Hafıza Beyanı Yasağı ve Sıfır-Buharlaşma İlkesi (Anti-Memory Illusion & Zero-Eviction Master Board):**
   - **Sözlü Hafıza Yasağı:** Ajan asla *"hafızamda"*, *"aklımda"*, *"merak etmeyin unutmam"* gibi soyut sözlü güvenceler veremez. LLM'lerin biyolojik hafızası yoktur; bağlam kaydığında tüm vaatler buharlaşır. Ajanın tek hafızası **diskteki dosyalardır**. Kullanıcı "unutmayacağını kanıtla" dediğinde, ajan tüm görevleri deterministik ID'lerle (`[DOM]-[TIP]-[NO]`) `HANDOFF.md` §3 canlı panosuna veya `SPRINT_PLAN.md`'ye mühürler ve kullanıcıya **dosya yolu ve satır aralığıyla** kanıt sunar (`file:///path/to/HANDOFF.md#L...`).
   - **Sıfır-Buharlaşma (Zero-Eviction):** Planlama (`/plan`, `/feature-architect` vb.) sonrasında onaylanan tüm maddeler eksiksiz olarak `HANDOFF.md` §3 canlı panosuna veya `📌 Gelecek Fazlar & Onaylı Master Plan Backlog` tablosuna kaydedilir. Araya acil kullanıcı istekleri veya yeni bug'lar girdiğinde:
     * `🎯 1. ⏭️ [Araya Giren Acil Görev]` en üst sıraya alınır.
     * Onaylı master planın kalan maddeleri **ASLA panodan silinemez, ezilemez veya buharlaştırılamaz**. Alt sıralara (`2. ⬜`, `3. ⬜`...) veya `📌 Gelecek Fazlar & Onaylı Master Plan Backlog` tablosuna ötelenir.
   - **"Nerede Kaldık?" Derin Kurtarma (⚡ Tek Otorite: `second-brain-vault` MCP):** Kullanıcı *"nerede kaldık?"*, *"durum ne?"*, *"sıradaki işler ne?"*, *"açık işler neler?"* dediğinde ajan repodaki `HANDOFF.md`, `KANBAN.md`, `SPRINT_PLAN.md`, `docs/plans/` veya `docs/KULLANICI_TEST_REHBERI.md` dosyalarını **OKUMAZ**! Doğrudan `second-brain-vault` MCP üzerinden `get_project_state(slug="<slug>", depth="full")` (ve gerekirse detay için `ask()` / `get_decision()`) çağırır; SecondBrain'in tarihsel bağlarıyla hesapladığı **Kesin Başlangıç Sırası** kararını ve tam listeyi tartışmasız şekilde uygular/sunar. Yalnızca `second-brain-vault` MCP erişilemezse (hata beyanıyla) yerel 3'lü tarama (`HANDOFF.md` §3 + `KANBAN.md` → `docs/plans/` → `docs/KULLANICI_TEST_REHBERI.md`) fallback olarak işletilir.
9. ⛔ **"Sıradaki İş" Terminoloji ve Tekillik İlkesi (Anti-Conflict Next Work Rule):**
   - **İcra Edilen İşe "Sıradaki İş" Başlığı Koyma Yasağı:** Oturumda veya yanıtta tamamlanan/geliştirilen adımları anlatırken ASLA `### Sıradaki İş: [İş]` başlığı kullanılamaz! Bu bölümler daima **"İcra Edilen Görev / Yapılan Geliştirme: [İş Tanımı]"** olmalıdır. Çünkü kullanıcı o işi henüz yapılmamış, sırada bekleyen iş zannederek çelişkiye düşer.
   - **Yanıt Boyunca Tek ve Tutarlı "Sıradaki İş" Beyanı:** Bir yanıtta "Sıradaki İş(ler)" ifadesi YALNIZCA VE YALNIZCA bir sonraki oturumda/adımda başlanacak açık işleri ifade eder. Yanıt içerisinde aynı veya çelişkili iki farklı "sıradaki iş" bilgisi yer alamaz.
   - **Devir Raporunda Tekillik:** Devir raporu bloğunda sıradaki işler tek bir maddede (`- **Sıradaki İşler (Canlı Görev Panosu):** 1. ⏭️ ..., 2. ⬜ ...`) sunulur; `HANDOFF.md` altında mükerrer `* Sıradaki İş:` açılmaz.
10. Kullanıcıya şeffaf rapor ver — aşağıdaki blok **zorunludur**.
11. Commit istenmedikçe `git commit` / `push` / `tag` **yapma**.
12. ⛔ **Zorunlu Commit Teklifi ve Defect Sonrası Pano Dönüşü (Anti-Omission & Zero-Amnesia):**
    - **Defect Sonrası Sıradaki İşe Dönüş:** Bir hata/defect giderildiğinde ajan pasif kalamaz ve kullanıcının *"sırada ne var?"* diye sormasını bekleyemez. `HANDOFF.md` §3 Canlı Görev Panosundaki sıradaki 1 numaralı açık işi (`🎯 1. ⏭️ [ID - İş Tanımı]`) raporun sonunda doğrudan hatırlatır.
    - **Zorunlu Commit Teklifi:** Çalışma ağacında doğrulanmış değişiklikler varsa (`git status --short` temiz değilse), commit aşamasını atlamak veya sormaktan kaçınmak yasaktır. Ajan mutlaka önerilen commit mesajını, yeni semantik tag'i ve kullanıcı test adımlarını sunarak kullanıcıya *"Commit/Push işlemini başlatayım mı?"* onay sorusunu yöneltir.

```markdown
### 📝 OTURUM DEVİR & BİLGİ TABANI GÜNCELLEMESİ (HANDOFF & KB RAPORU)
- **Kullanıcı Test Rehberi:** [docs/KULLANICI_TEST_REHBERI.md güncellendi mi? Eklenen test senaryoları/adımları veya "Güncelleme gerekmedi (Minor rötüş / mevcut senaryolar geçerli)"]
- **Özellik HTML Rehberi:** [docs/kullanici-rehberi.html güncellendi mi? Eklenen özellikler ve mimari/kullanım detayları veya "Güncelleme gerekmedi (Minor rötüş / mevcut senaryolar geçerli)"]
- **Katman Bütünlüğü (Full-Stack Slice):** [5 Katman doğrulandı mı? (DB, View/RPC, API, UI, Admin/Giriş Formu) veya "Salt UI/İstemci (DB bağımlılığı yok)" veya "YARIM (Eksik: ...)"]
- **Sprint Doğrulama & Onarım (Audit Trail):** [/verify-sprint ve sprint_auditor çalıştırıldı mı? Varsa çözülen bulgular ve izlenebilirlik kaydı veya "Bulgu yok / Kapsam dışı"]
- **PROJECT_BRIEF.md:** [Güncellendi mi? (Stack/DB/Karar revizyonu) veya "Değişiklik yok / stabil"]
- **knowledge-base.md:** [Eklenen hata/karar başlıkları ve kısa özeti (yoksa "yeni yok")]
- **DB Migrations:** [DB_MIGRATIONS.md güncellendi mi? Eklenen revizyonlar veya "DB değişikliği yok / kapsam dışı"]
- **HANDOFF.md:**
  * Güncellik Kanıtı: [Ölçülen gerçek sayılar — test, assert, derleme, chunk boyutları]
  * Nerede Kaldık: [Tamamlanan adım ve durum]
  * Bu Projede Düşülen Hatalar: [Yeni ders/tuzak veya "yeni yok"]
  * Bu Projede Alınan Kararlar: [Yeni karar veya "yeni yok"]
- **Sıradaki İşler (Canlı Görev Panosu):** [Varsa numaralı liste (1. ⏭️ ..., 2. ⬜ ...). Yalnızca mevcut sprint bittiyse PRD/Yol Haritasına göre sıradaki hedefi belirtin (örn. "Mevcut sprint tamamlandı. PRD'ye göre sıradaki: Sprint X"). YALNIZCA tüm PRD ve ürün fazları %100 bittiğinde "Açık iş yok — proje tamamlandı" yazılabilir.]
- **Kullanılan MCP:** [context7 / sequential-thinking — ne için kullanıldı veya "kullanılmadı"]
- **Aktif skill'ler:** [Okunan skill adları]
- **Uygulanan Standartlar (Rules):** [Bu oturumda koda dokunmadan önce incelenen kural dosyaları: ör. db-migration-enforcement.md, i18n-enforcement.md veya "Kapsam dışı"]
```

> 💡 **Rapor Çıktı Tetikleme Politikası:** Bu blok varsayılan olarak yalnızca **görev bitiminde (commit öncesi)**
> ve **oturum kapanışında** üretilir (`[disabled, disabled, disabled, enabled, enabled]`).
> Ara kodlama ve test adımlarında token tasarrufu için basılmaz. Ayarlar ve detaylar için: `readme-help.md`.

---

## 3. Doğrulama kapıları — "bitti" demeden önce

Bu bölümdeki her kural **üç sınıftan birindedir** ve sınıfı kural dosyasının
front matter'ında `sinif:` alanıyla **yazılıdır.** Ajan hangi kuralı
doğrulayabileceğini bu alandan görür:

| Sınıf | Anlamı | Doğrulama |
|---|---|---|
| `OLCULEBILIR` | Ölçülebilir | Aşağıdaki komut çalıştırılır, exit kodu okunur |
| `TUTUM` | Ölçülemez | Ajan beyanı; `knowledge-base.md`'ye yazılır |
| `SUREC` | Akış | Skill adımları izlenir; kapı yoktur |

⛔ **"zorunlu" yazan bir kural `OLCULEBILIR` değilse, onu uyguladığını
kanıtlayamazsın — sadece beyan edersin.** Bu ayrım gizli değildir.

### 3.1 Ölçülebilir kapılar

> ⛔ Bu tablo **elle yazılmaz.** Kaynak kural dosyalarının front matter'ıdır.
> `python .agent/skills/musgoku/scripts/rules_gates.py --emit-table` ile üretilir;
> bayatlık `rules_gates.py` tarafından **hata** olarak raporlanır.

<!-- GATE-TABLE:BEGIN -->
| Yığın | Zorunlu komut | Ayrıntı |
|---|---|---|
| Backend / API dokümantasyonu | `python .agent/skills/musgoku/scripts/check_api_docs.py` | [`api-documentation-enforcement.md`](rules/api-documentation-enforcement.md) |
| Dokümantasyon / Kılavuz ve Yanıt Standardı (FAA AC 121-24C) | `python .agent/skills/musgoku/scripts/check_aviation_docs.py` | [`aviation-documentation-standard.md`](rules/aviation-documentation-standard.md) |
| Backend / Veritabanı migration | `python .agent/skills/musgoku/scripts/check_db_migrations.py` | [`db-migration-enforcement.md`](rules/db-migration-enforcement.md) |
| Tasarım / sözleşme ve DESIGN.md uyumu | `python .agent/skills/musgoku/scripts/check_design_contract.py` | [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) |
| Tasarım / skill sahipliği | `python .agent/skills/musgoku/scripts/check_design_skills.py` | [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) |
| Tasarım / zanaat tabanı ve anti-slop | `python .agent/skills/musgoku/scripts/check_design_slop.py` | [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) |
| Tasarım / tema kontrastı ve WCAG uyumu | `python .agent/skills/musgoku/scripts/check_theme_contrast.py` | [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) |
| Frontend / bundle bütçesi | `python .agent/skills/musgoku/scripts/check_bundle_limits.py` | [`frontend-bundle-limits.md`](rules/frontend-bundle-limits.md) |
| Proje Yönetimi / Oturum Devri ve Görev Panosu | `python .agent/skills/musgoku/scripts/check_handoff.py` | [`handoff-session-continuity.md`](rules/handoff-session-continuity.md) |
| Frontend / i18n | `python .agent/skills/i18n-localization/scripts/i18n_checker.py` | [`i18n-enforcement.md`](rules/i18n-enforcement.md) |
| TypeScript / React | `npx tsc --noEmit` | [`no-unused-code.md`](rules/no-unused-code.md) |
| Java / Spring derleme | `mvn clean test-compile` | [`no-unused-code.md`](rules/no-unused-code.md) |
| Java / kullanılmayan kod | `pwsh -NoProfile -File .agent/skills/musgoku/scripts/check-unused.ps1` | [`no-unused-code.md`](rules/no-unused-code.md) |
| Proje Mimarisi / Canlı Brief | `python .agent/skills/musgoku/scripts/check_project_brief.py` | [`project-brief-maintenance.md`](rules/project-brief-maintenance.md) |
| Skill sözleşmesi / tetikleyici sözlüğü | `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest test_skill_contracts` | [`skill-trigger-routing.md`](rules/skill-trigger-routing.md) |
| Sprint / kanban / MVP | `python .agent/skills/musgoku/scripts/check_sprint_board.py` | [`sprint-delivery-workflow.md`](rules/sprint-delivery-workflow.md) |
| Dokümantasyon / İnteraktif Özellik HTML Rehberi | `python .agent/skills/musgoku/scripts/check_user_guide.py` | [`sprint-delivery-workflow.md`](rules/sprint-delivery-workflow.md) |
| Frontend / Vite SPA | `python .agent/skills/musgoku/scripts/check_vite_spa.py` | [`vite-spa-enforcement.md`](rules/vite-spa-enforcement.md) |
<!-- GATE-TABLE:END -->

Ek kapı (tek kural dosyasına bağlı değildir):

| Kapsam | Komut |
|---|---|
| Kural setinin kendisi | `python .agent/skills/musgoku/scripts/rules_gates.py --strict` → `[OK]` |

### 3.2 Ölçülemeyen kurallar

> ⛔ Bu tablo **elle yazılmaz.** `rules_gates.py --emit-attitude` ile üretilir.

| Kural | Sınıf |
|---|---|
| `bug-diagnosis-enforcement.md` | SUREC |
| `development-workflow.md` | SUREC |
| `mandatory-git-release-workflow.md` | SUREC |
| `no-unauthorized-commit.md` | SUREC |
| `trigger-rule-action.md` | SUREC |
| `always-read-skills.md` | TUTUM |
| `cognitive-counsel-framework.md` | TUTUM |
| `knowledge-base-management.md` | TUTUM |
| `mcp-usage-enforcement.md` | TUTUM |
| `no-silent-wait.md` | TUTUM |

### 3.3 Kapsam-Duyarlı Doğrulama İlkesi (Scope-Aware Verification)

⛔ **Körlemesine Test Koşturma Yasağı:**
Yukarıdaki ölçülebilir kapı komutları (`npm run build`, `npx tsc`, `mvn clean compile`, `pnpm test`, `test:e2e`) **yalnızca ilgili etki alanındaki dosyalar değiştiğinde** çalıştırılır:

1. **Uygulama Kodu Değiştiğinde (`src/**`, `components/**`, `api/**`, `package.json`, `pom.xml` vb.):**
   - İlgili derleme (`build`), tip (`typecheck`), birim ve e2e test komutları **ZORUNLUDUR**.
2. **Yalnızca Ajan Kuralları veya Dokümantasyon Değiştiğinde (`.agent/**`, `*.md`, `docs/**`, `.gitignore`):**
   - Uygulama build'i (`npm run build`, `pnpm build`), testleri (`pnpm test`, `mvn test`) ve e2e testler **ÇALIŞTIRILMAZ (ATLANIR / SKIPPED)**. Kaynak kod değişmediği için testlerin kırılma riski yoktur; çalıştırmak gereksiz token, CPU ve zaman israfıdır.
   - Varsa yalnızca ilgili kural kapısı (`python .agent/skills/musgoku/scripts/rules_gates.py` vb.) çalıştırılır.
   - Devir raporunda dürüstçe beyan edilir: *"Uygulama Testleri: Kapsam dışı (Yalnızca .agent/ ve dokümantasyon değişti)"*.

⛔ **Bir şeyi doğrulamadıysan "yaptım" deme.** Test/build çalıştırılmadıysa
"çalıştırılmadı" de. Uydurma kanıt, kanıtsız başarıdan kötüdür.

⛔ **Sessizce bekleme.** ~30 saniyeyi aşan her iş için önce tek satır yaz:
ne yapıyorum, en fazla kaç dakika sürecek. Bekleme döngüsü kurma; sunucu
başlatma asenkron olsun, bekleyerek değil **kısa sağlık kontrolü** yaparak ilerle.
Ayrıntı: [`rules/no-silent-wait.md`](rules/no-silent-wait.md).

---

## 4. Skill ve kural kullanımı

- Kod yazmadan önce `.agent/skills/` altındaki ilgili skill'i oku.
- Yönlendirme: [`.agent\skills\musgoku\SKILL.md`](skills/musgoku/SKILL.md)
- Kurallar dizini tek kaynaktır: [`.agent\rules/`](rules/) — `trigger-rule-action.md` hepsini bağlar.
- 💡 **Otonom Bağlamsal Tetikleme (Autonomous Activation):** Ajan, kullanıcının belirli bir sihirli kelimeyi (trigger) yazmasını **pasifçe beklemez.** Görevin bağlamı (UI değişikliği, 2+ alternatifli mimari ikilem, bug çözümü, SEO, güvenlik, görev planlama/parçalama, eksik/stub/404/yetim özellik tamamlama, **geliştirme/`Proceed` kapanışı ➔ sessiz `run_all_gates.py --self-check` ile sıfır bulgu öz-doğrulaması**, **sprintteki son kartın Yapıldı'ya taşınması veya sprint tamamlanması ➔ otomatik olarak kullanıcıya `/verify-sprint` çalıştırmayı sorma**) ilgili alana girdiği anda kullanıcı o kelimeyi unutsa dahi ilgili skill'i (`karpathy-guidelines` Council, `diagnosing-bugs`, tasarım üçlüsü, `seo-growth`, `security-audit`, `doc-coauthoring` + `musgoku` + `tdd`, `feature-architect`, `verify-last` çekirdeği, `verify-sprint`) devreye alır. (Bkz. [`rules/skill-trigger-routing.md`](rules/skill-trigger-routing.md) §0).
- Yeni iş mantığı, servis veya endpoint geliştirmede `tdd` (kırmızı → yeşil döngüsü); hata ayıklamada ise `bug-diagnosis-enforcement` (önce kırmızı geri bildirim döngüsü) tavizsiz uygulanır.
- 💡 **Çoklu Araç Plan Modu (`/plan`, `/council`, `/seal-plan`) ve Fiziksel `.md` Plan Dosyası Protokolü:** Kullanıcı **Antigravity IDE**, **Antigravity CLI (`agy`)**, **Claude Code (`claude`)**, **OpenCode (`opencode`)** veya genel terminal CLI ortamında `/plan` veya `/council` ile plan oluşturduğunda plan **ASLA yalnızca sohbet çıktısı olarak basılamaz**; her plan kendi fiziksel `.md` dosyasında (`<artifact-dir>/<plan_name>.md` veya `.agent/plans/<plan_name>.md`) ve **FAA AC 121-24C Dokümantasyon Standardı** ile `.agent/templates/PLAN.template.md` şablonuna göre üretilir. Ana ekrana yalnızca `/caveman` + `FAA AC 121-24C` özeti ve plan dosya bağlantısı sunulur. Plan sunulduktan sonra iki onay modu vardır: **1) `/seal-plan` (`"planı mühürle, kodlama yapma"`):** Yalnızca **Faz 0** çalıştırılır (`archive_plan.py --seal-handoff` ile `docs/plans/` arşivi + `HANDOFF.md` §3 `⬜ Bekliyor` + `KANBAN.md` `Bekliyor` + varsa `sync_sibling_handoff.py` ile kardeş `HANDOFF.md` ve süreçleri) ve tek satır kod yazılmadan durulur; kullanıcı istediği zaman (`"Sprint X'i başlat"`) tetikler. **2) `Proceed` (`"onayla ve başla"`):** Önce **Faz 0**, ardından kardeş repo varsa topolojiye göre yürütme sahipliği (aynı dizindeyse aynı kod ajanı ilerletebilir; farklı dizindeyse öncelik kardeş projenin kendi kod ajanınındır ve öncesinde kullanıcıya sorulur), dikiş noktasında **KIRMIZI (FAIL)** test kanıtı, minimal yeşil kod ve diğer katmanlar yürütülür (bkz. `development-workflow.md` Adım 2.2 ve `handoff-session-continuity.md`).
- Tasarım/UI taleplerinde `canvas-design` + `frontend-design` + `ui-ux-pro-max`
  birlikte okunur; hangi konunun sahibi olduğunu `design-skills-enforcement.md`
  §3 sahiplik haritasından doğrula.
- Skill seti güncelleme taleplerinde (`/goku-skills-update`, `/gs-update`, "Goku skill güncelle", "skill update", "GS update", "GS güncelle", "goku update", "skillset güncelle" vb.) `gs-update` / `musgoku` cerrahi güncelleme protokolü ([`references/skill-set-update.md`](skills/musgoku/references/skill-set-update.md)) işletilir: kullanıcıya kapsam (Mevcut Workspace vs Global Dağıtım vs Her İkisi) sorulur; `npx goku-dev-skills update` (veya `--remote` / `delivery.py`) çalıştırılır; proje kural bloğu korunur, kurulu olmayan skill'ler indirilmez.

---

## 5. Git kuralları

- ⛔ Kullanıcı açık onay vermeden `git commit` / `tag` / `push` **çalıştırma.**
- 💡 **Peşin Yetki (`commitx`, `commitle`):** Kullanıcı doğrudan eylem olarak `commitx` veya `commitle` yazdığında bu talep peşin açık onaydır; ajan ara onay (commit/push ayrımı) sormadan add, commit, tag ve push adımlarını tek seferde tamamlar.
- Onay sonrası tüm commit/release adımları `git-release-workflow` skill'iyle,
  **kesintisiz** yürütülür; her komut için ayrı onay istenmez.
- Ayrıntı: [`no-unauthorized-commit.md`](rules/no-unauthorized-commit.md),
  [`mandatory-git-release-workflow.md`](rules/mandatory-git-release-workflow.md).

---

## 6. Best practice doğrulaması (MCP)

| MCP | Ne zaman zorunlu |
|---|---|
| `context7` | Yeni paket ekliyorsan · sürüm farkı kararı · API ismi/parametresi yazıyorsan · hata mesajı docs ile ilgiliyse |
| `sequential-thinking` | 3+ adımlı plan · iki yaklaşım arasında seçim · güvenlik/yetki sınırı · belirsiz mimari karar |

Kullanmadıysan **"kullanmadım" de.** Ayrıntı ve sınır listesi:
[`mcp-usage-enforcement.md`](rules/mcp-usage-enforcement.md).

---

## 7. Tasarım kuralları

- Tasarım/UI/UX taleplerinde üç tasarım skill'i (`canvas-design`,
  `frontend-design`, `ui-ux-pro-max`) birlikte okunur ve yanıtta devrede
  oldukları belirtilir.
- Tasarım alanındaki 12 skill'in **sahiplik sınırı**
  [`rules\design-skills-enforcement.md`](rules/design-skills-enforcement.md) §3'te
  tanımlıdır. Bir konuyu iki skill sahiplenmez — çakışmada o tabloya bak.
- Generic/AI-slop çıktı kabul edilmez.
- **İskelet Ekranlar (Skeleton screens UI) Kesin Zorunluluktur:** Bir web sitesinde veya mobil uygulamada içerikler sunucudan yüklenirken gerçek verilerin yerine gösterilen, sayfanın genel yerleşimini (wireframe/kaset yapısını) taklit eden gri tonlu görsel taslakların (Skeleton screens) sunulması zorunludur. AI ajanları bu kuralı ASLA ATLAYAMAZ; veri yükleme durumlarında jenerik spinner veya boş ekran kullanılamaz (spinner yalnız form submit butonlarında geçerlidir). Ayrıntı: [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) §2.2.1.
- **Modal ve Popup Arka Plan Scroll Kilidi Kesin Zorunluluktur:** Popup, modal, sheet veya drawer açıldığında farenin tekerlek veya dokunmatik hareketiyle arka plan sayfasının da kayması (scroll chaining / background bleed) KESİNLİKLE YASAKTIR. Çift katmanlı koruma zorunludur: 1) Modal kaydırma konteynerinde CSS `overscroll-behavior: contain` (`overscroll-contain`) ve backdrop üzerinde `touch-action: none`; 2) Modal açıldığında sayfa gövdesini kilitleyen (`overflow: hidden`) ve scrollbar zıplamasını (layout shift) önleyen programatik body scroll lock (`useBodyScrollLock` / `scrollbar-gutter: stable`). Ayrıntı: [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) §2.4.1 & §2.6 A.16. `check_design_slop.py` (W5) ile mekanik olarak denetlenir.
- Ayrıntı: [`design-skills-enforcement.md`](rules/design-skills-enforcement.md).

---

## 8. Frontend kuralları (yalnız frontend projesinde geçerli)

- Vite SPA / React projelerinde Next.js konseptleri kullanılmaz.
  Ayrıntı: [`vite-spa-enforcement.md`](rules/vite-spa-enforcement.md).
- Bundle ve chunk bütçesi ihlal edilmez.
  Ayrıntı: [`frontend-bundle-limits.md`](rules/frontend-bundle-limits.md).
- UI metni hardcode yazılmaz.
  Ayrıntı: [`i18n-enforcement.md`](rules/i18n-enforcement.md).
- **Reaktif İki Yönlü Geri Besleme ve Sonsuz Re-Render Döngüsü Yasağı (Anti-Infinite-Loop & Effect Callback Stability):** Alt bileşenin `useEffect` içinde üst bileşene ait state setter callback'lerini tetiklemesi ve `useEffect` bağımlılık dizisine kararsız inline fonksiyon referansı geçirilmesi KESİNLİKLE YASAKTIR (`Warning: Maximum update depth exceeded`). Doğrudan setter referansı (`onXChange={setX}`), `useCallback` ile sabitleme veya bildirimi `useEffect` yerine event handler içinde tetikleme zorunludur. Ayrıntı: `react-best-practices` (`references/state-and-routing-antipatterns.md` §4).

---

## 9. Güvenlik sınırı

- Tıbbi/hukuki/finansal risk doğuracak konularda veya güvenlik açığını
  kapatacak kod değişikliklerinde gerekçeyi kullanıcıya açıkça bildir.
- Şifre, token, kişisel veri asla loglanmaz, asla kaynak koda gömülmez.

---

## 10. Bu dosyaya ve kural dosyalarına kural ekleme kuralı (agent için)

⛔ **Global kurallar (bu dosyanın 0–9. bölümleri ve `.agent/rules/*.md` dosyalarının ana içeriği) en üsttedir, projeler arası ortaktır ve değiştirilmez.**

Proje için yeni veya istisnai bir kural gerekiyorsa:

1. **Önce mükerrerlik kontrolü yap:** Bu dosyada veya `.agent\rules/` altında
   aynı amaca hizmet eden bir kural varsa **kesinlikle yenisini ekleme**;
   *"zaten var, şurada"* de ve mevcut kuralı uygula.
2. **Kural dosyasının en altına ekle:** Yalnızca ilgili kural dosyasının (veya bu dosyanın)
   **en altında** yer alan `## Proje Bazlı Ek Kurallar` başlığı altına `### <Kural Başlığı>` olarak ekle.
3. **Global hiyerarşiyi bozma:** Global bölümlerin yapısını, sırasını, numaralandırmasını
   veya üslubunu asla değiştirme.

---

## Proje Bazlı Ek Kurallar

> Bu bölüm **projeye özeldir** ve `.agent/` klasörüyle birlikte projeye dağıtılır.
> Altında yalnızca bu projenin kendi gereksinimi yazılır — genel kural değil.
> Bu bölüme yazarken §10'daki mükerrerlik kontrolü zorunludur.

### Bu proje için ek kurallar

_(Aşağıdakiler yalnız **skillSetWorks** deposuna aittir. Genel kural değildir;
eklenen kural zaten kapsamı karşılıyorsa §10 gereği yazılmaz.)_

### Scout ve Özel Araçlar Yerel Kalmalıdır (.gitignore Önceliği)

- `scout/` aracı ve altındaki tüm dosyalar (`scout/**`, planlar, katalog, sunucu, testler, `repos.json`) yalnızca yerel geliştirme, araştırma ve çalışma amaçlıdır.
- `.gitignore` dosyasında tanımlanan kurallara (`scout/`, `temp/`, `scratch/`, `tests/*scout*` vb.) KESİNLİKLE VE TAVİZSİZ riayet edilir.
- Ajan asla `git add -f` ile gitignore edilmiş scout dosyalarını zorla stage etmez; `scout/` dosyaları git index'inde tutulmaz, commit veya push döngüsüne sokulmaz.
- Scout işlemleri tamamen yerel (local-only) olarak yürütülür; repo commit ve push işlemleri yalnızca skillSetWorks'ün genel ajan kuralları ve skill dağıtım varlıklarını kapsar.

### Depo ne yapar, ne yapmaz

Bu depo **uygulama kodu içermez.** Yalnız projeler arası ortak ajan çalışma
kurallarını ve skill'leri üretir ve dağıtır. Buraya build çıktısı, uygulama
kodu, port, veritabanı adı veya proje mimarisi yazılmaz. Yazılacak tek şey ajan
kuralı, skill veya dağıtım tanımıdır.

### Tek gerçek kaynak ve dağıtım yönü

`skillSetWorks/.agent/` **tek gerçek kaynaktır.** Hedef projelerdeki `.agent/`
kopyaları türetilmiş çıktıdır. Bir kural ya da skill değişikliği:

1. **Burada** yapılır (`skillSetWorks/.agent/…`)
2. `python delivery.py --verify` ile hedeflerin eşit olduğu kanıtlanır
3. `python delivery.py` ile dağıtılır

⛔ Hedef projede `.agent/` altında yapılan değişiklik bir sonraki dağıtımda
**kaybolur** — çünkü dağıtım hedef ağacı önce siler. Bu yüzden hedef projede
`.agent/` içine elle yazma yapma; kural gerekiyorsa burada tanımla.
Hedefte korunması gereken tek şey `AGENTS.md → ## Proje Bazlı Ek Kurallar`
bölümüdür ve dağıtım onu otomatik korur.

### Değişiklik sonrası zorunlu doğrulama kapıları

```bash
# 1. Sözleşme + çekirdek test paketi (173 test)
cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"

# 2. pytest paketleri (ui-styling 64 · design-system 2 · brand 21)
cd ../../ui-styling/scripts && python -m pytest tests -q
cd ../../design-system/scripts && python -m pytest tests -q
cd ../../brand/scripts && python -m pytest tests -q
```

`pytest` gerekir (`pip install pytest pytest-cov pytest-mock`). Bu kapı
koşturulmadan "bitti" deme.

⛔ Test koşumu `__pycache__`, `.pytest_cache` ve `.coverage` klasörleri
bırakır. Bunlar dağıtıma **girmez** (`delivery.py` filtreler), ama kaynak
ağacında birikirse `tree_index` sayımlarını bozar. Yeni skill eklerken
`delivery.py` → `copy_tree` → `ignore_patterns` listesini gözden geçir.

### Git

Bu depo bir git deposu **değildir** (`git status` çalışmaz). Hedef projelerde
`.agent/` izleme durumu **projeden projeye değişir ve bilinçlidir**:

- `ocai`, `FEProjectv1` → `.agent/` izleniyor
- `bookmarkManagerProject` → `.gitignore` yalnız `AGENTS.md` + `rules/` +
  `templates/` izliyor (`.agent/skills/` hariç, gerekçe `.gitignore` yorumunda)
- `kalansure` → `.agent/` **tamamen** ignore'da

⛔ **Bu depodan git komutu çalıştırılmaz ve hedef projelerde commit yapılmaz.**
Commit kararı kullanıcının, proje başına ayrı ayrı verilir. `delivery.py`
zaten hiçbir git komutu çağırmaz.

### Yeni skill ekleme sırası

1. `skillSetWorks/.agent/skills/<yeni-skill>/` altına ekle
2. `rules/skill-trigger-routing.md` §A tablosuna satır ekle (yoksa
   `test_dictionary_exists_and_lists_every_skill` kırmızıya döner)
3. `SKILL.md` `description` alanını sözleşmeye göre yaz:
   25-70 kelime · `Tetikleyiciler:` · `Tetiklenmez:` · TR + EN örnek ·
   araç/proje adı yok · sözlük atfı zorunlu
4. `python scripts/generate_skills_catalog.py` çalıştırarak `.agent/skills-catalog.html` dosyasını güncelle
   (her yeni skill veya yapı eklendiğinde zorunlu; `test_skills_catalog.py` bayatlığı yakalar)
5. Yukarıdaki doğrulama kapılarını koştur (`python tests/run_all.py` ve sözleşme testleri)
6. `python delivery.py --dry-run` → hedefleri kontrol et
7. `python delivery.py` → dağıt
8. `delivery.md` §6 çalışma kaydını güncelle

### Ajan bulma tuzağı

Çalışma alanında bu repo dışında da `.agent/` klasörü olan
projeler bulunabilir. Bu depo yalnız `delivery.md` config'inde
listelenen yollara dağıtım yapar — diskte başka `.agent/` olması onları
kapsam dışı bırakmaz.