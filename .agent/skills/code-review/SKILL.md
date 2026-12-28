---
name: code-review
description: İki eksenli kod inceleme disiplini: Standartlar (Martin Fowler smell kataloğu) ve Şartname (gereksinim ve kapsam uygunluğu) eksenlerinde paralel alt ajan denetimi yürütür. Tetikleyiciler: "kod inceleme", "code review", "smell tara", "review code", "standards review", "spec review". Tetiklenmez: otonom commit ve release adımları `git-release-workflow` kapsamındadır. Tam sözlük: .agent/rules/skill-trigger-routing.md
---

# Code Review (İki Eksenli Kod İnceleme)

Sabit bir referans noktası (`HEAD` ile `main`, tag veya commit arası) arasındaki değişikliklerin iki bağımsız eksende incelenmesi:

1. **Standartlar (Standards):** Kod, bu deponun belgelenmiş kodlama kurallarına ve temel kod kokusu (code smell) standartlarına uyuyor mu?
2. **Şartname (Spec):** Kod, kaynak issue / spec / PRD dokümanının talep ettiği gereksinimleri eksiksiz ve sapmasız karşılıyor mu?

Her iki eksen, birbirlerinin bağlamını kirletmemek adına **paralel alt ajanlar (sub-agents)** olarak çalıştırılır ve sonuçları yan yana raporlanır.

## Neden İki Ayrı Eksen?

Bir değişiklik bir ekseni başarıyla geçip diğerinden kalabilir:
- Tüm repo kurallarına ve smell kontrollerine uyan ama yanlış özelliği yapan kod → **Standartlar GEÇTİ, Şartname KALDI.**
- Kullanıcının istediği özelliği birebir yapan ama projeyi spagettiye çeviren kod → **Şartname GEÇTİ, Standartlar KALDI.**

Bu iki ekseni ayrı incelemek, bir eksenin diğerini maskelemesini kesin olarak önler.

## İnceleme Süreci

### 1. Referans Noktasını Sabitleyin & Deterministik Ön Triaj (`diff_triage.py`)
Kullanıcının belirttiği referans noktasını (`commit SHA`, dal adı, tag, `main`, `HEAD~3` vb.) alın. Belirtilmediyse sorun.
Diff komutunu hazırlayın: `git diff <ref>...HEAD` (merge-base karşılaştırması). Değişiklik listesini alın: `git log <ref>..HEAD --oneline`. Diff boşsa işlemi burada durdurun.
Büyük/çoklu dosya değişikliklerinde körlemesine okumadan önce deterministik ön triajı çalıştırın:
```bash
git diff <ref>...HEAD | python .agent/skills/code-review/scripts/diff_triage.py --stats
```
Bu araç boyut/karmaşıklık skorunu, i18n/test demetlerini (`bundles`), kapsam manifestini (`coverage_manifest`) ve eklenen satırlardaki sessiz zemin düşürmelerini (`@ts-ignore`, `eslint-disable`, `# noqa`, skipped test, stub) çıkarır (`references/transferred_code_review_skill.md`, `references/transferred_agent_skills.md`, `references/transferred_open_code_review.md`).

### 2. Şartname Kaynağını Belirleyin
1. Commit mesajlarındaki issue referansları (`#123`, `Closes #45`).
2. Kullanıcının doğrudan parametre olarak verdiği yol.
3. `docs/`, `docs/specs/`, `.scratch/` veya PRD dosyaları.
4. Hiçbiri yoksa kullanıcıya spec kaynağını sorun. Spec yoksa Şartname alt ajanı "Şartname bulunamadı" raporlar.

### 3. Standartlar ve Fowler Kod Kokusu Tabanı (Smell Baseline)
Projedeki kurallara (`AGENTS.md`, `.agent/rules/`, `CONTRIBUTING.md`) ek olarak, Martin Fowler'ın *Refactoring* kitabındaki temel kod kokuları taranır:
- **Mysterious Name (Gizemli İsim):** Amacını ve içeriğini ele vermeyen isimlendirmeler.
- **Duplicated Code (Mükerrer Kod):** Aynı mantık şeklinin birden çok yerde tekrarlanması.
- **Feature Envy (Özellik Kıskançlığı):** Bir metodun kendi verisi yerine başka bir nesnenin verisine daha çok erişmesi.
- **Data Clumps (Veri Yığınları):** Sürekli birlikte gezen parametreler (ayrı bir tip olmayı bekleyen yapılar).
- **Primitive Obsession (İlkel Tip Saplantısı):** Kendi domain tipini hak eden kavramlar için string veya int kullanılması.
- **Repeated Switches (Tekrarlayan Switch/If Cascades):** Değişiklik boyunca tekrarlanan aynı tür switch veya if-else blokları.
- **Shotgun Surgery (Saçma Cerrahisi):** Tek bir mantıksal değişikliğin çok sayıda dosyada dağınık düzenlemelere yol açması.
- **Divergent Change (Iraksak Değişim):** Tek bir dosyanın birbirinden alakasız birden fazla gerekçeyle düzenlenmesi.
- **Speculative Generality (Spekülatif Genellik):** Şartnamede istenmeyen gelecek senaryoları için eklenen gereksiz kancalar ve soyutlamalar.
- **Message Chains (Mesaj Zincirleri):** `a.b().c().d()` şeklinde çağıranın bilmemesi gereken derin nesne gezinmeleri.
- **Middle Man (Aracı Nesne):** Yalnızca işi başka sınıfa devreden gereksiz aracı sınıflar/metotlar.
- **Refused Bequest (Reddedilen Miras):** Miras aldığı metotların çoğunu ezen veya boş bırakan alt sınıflar (kompozisyon tercih edilmelidir).

*Not: Deponun kendi açık dokümantasyonu her zaman smell tabanını ezer (override).*

### 4. İki Paralel Alt Ajanı Başlatın

**Standartlar Alt Ajanı:**
- Diff ve commit listesi verilir.
- Proje kural dosyaları ve yukarıdaki smell tabanı verilir.
- Görev: Her ihlali satır/dosya bazında listelemek, araçların zaten denetlediği (linter) konuları atlamak, 400 kelime altında özetlemek.

**Şartname Alt Ajanı:**
- Diff, commit listesi ve spec/PRD içeriği verilir.
- Görev: (a) Eksik veya yarım kalmış gereksinimler, (b) İstenmediği halde eklenen kapsam kaymaları (scope creep), (c) Yanlış uygulanmış kurallar. Her bulgu için şartnamedeki maddeyi alıntılamak.

### 5. Sonuçları Birleştirin (Aggregate) & Rejection Log
Bulguları `## Standartlar` ve `## Şartname` başlıkları altında yan yana sunun. İki eksenin bulgularını asla birbirine karıştırmayın veya tek bir puanlama yapmayın.

- **Nöbetçi Geliştirici Standartları (Ponytail Review Disiplini):**
  * **Diff-Dışı Çağrıcılar & 1-Hop Etki (Untouched Callers & Ripple):** Fonksiyon imzası veya davranışı değiştiğinde dokunulmamış tüm 1-hop çağıran/tüketici dosyalar (`git grep`) incelenir; özet/harita belgeleri güncel `HEAD` ile uyuşmuyorsa bayat referans yerine ham kaynak okunur (Bkz: [transferred_understand_anything.md](../project-summary/references/transferred_understand_anything.md)).
  * **Beklenen Yük (Expected Load) Varsayımı:** Raporun başında varsayılan yük belirtilir; ölçek/race-condition sorunları buna göre tartılır.
  * **4-Parçalı Somut Bulgu Zorunluluğu:** Soyut tavsiye ("consider...") yasaktır. Her bulgu: 1) `What this is` (ne yapıyor), 2) `Problem` (somut hata durumu), 3) `Fix` (küçük çalışan onarım), 4) `If we skip it` (atlanırsa canlıda ne olur) formatında yazılır.
  * **İşe Göre Bölme:** Fonksiyonlar keyfi satır sayısına göre değil, sadece bağımsız işlere göre (`by job`) bölünür.
- **Rejection Log (Bilinçli Tercih Kontrolü):** `HANDOFF.md`, `knowledge-base.md` ve `PROJECT_BRIEF.md` içinde belgelenmiş bilinçli mimari ödünler ve tavanı aşılmamış `shortcut: <tavan>, <tetikleyici>` yorumları "hata" olarak sunulmaz; `## Bilinçli Tercihler (Rejection Log)` tablosuna taşınır (Ayrıntı: `references/stop-conditions-and-rejections.md`). Yükseltme tetikleyicisi yazılmamış olanlar ise `no-trigger` çürüme riski olarak bayraklanır.
- **Kapsam Muhasebesi, Davranışsal Etki & Presumptive Blockers:**
  * Rapor sonunda `total_files`, `reviewed_files`, `skipped_files` (sebebiyle) ve `coverage_rate` belirtilir; `coverage_rate < 1.0` iken *"Sorun yok"* denemez (`references/transferred_open_code_review.md`).
  * Hata olmasa bile kullanıcı/çağrıcı iş akışını değiştiren değişiklikler (flag/arayüz/dosya silme) ayrı bir `## Davranışsal Etki` başlığında raporlanır.
  * Karmaşıklığı yalnız başka yere taşıyan refactoring, canonical yardımcı kopyası, sessiz fallback ve `diff_triage.py` tarafından yakalanan yeni susturma/stub ihlalleri **Presumptive Blocker** olarak ele alınır; yapısal çare önerilir ve kritik koşullar mutasyon testiyle sınanır (`references/transferred_agent_skills.md`, `references/transferred_code_review_skill.md`).
- **Geri Bildirim Alma Protokolü (`receiving-code-review`):** İnceleme bulguları uygulanırken performanslı övgü yasaktır; her madde kod tabanıyla doğrulanır, YAGNI veya teknik olarak hatalı öneriler teknik kanıtla geri itilir (`references/transferred_superpowers.md`).
- **STOP Koşulları:** Kod incelemesi sonrası refactoring veya onarım adımlarında gerçeklik beklentiyle uyuşmuyorsa (`Reality Mismatch`), alt ajan durur ve onay ister.
- **Standartlar vs Şartname İhtilaflarında Konsey Hakemliği (Council Deliberation):** Bir eksenin "standart dışı / smell" dediği ancak şartnamenin zorunlu kıldığı çelişkili durumlarda (örn. geriye dönük uyumluluk köprüleri, mecburi parametre yığınları), `council` / `karpathy-guidelines` (§5 Council Deliberation) kör hakemliği işletilerek bilinçli trade-off kararı üretilir ve `knowledge-base.md` (`Meta: type=<decision|finding-fix> · source=<agent|external-agent|user> · scope=project · lock=<test|gate|none>` + `Kaynak:`) / `docs/adr/` kaydına bağlanır. Dış/çapraz AI ajan bulgularının kabul/eleme gerekçesi `source=external-agent` ile kaydedilir.
- **Yıkıcı Komut Guard'ı & Çift-Model Panel:** Yıkıcı komutlar (force push, `reset --hard`, dal/dosya silme, DB drop/truncate) kullanıcı onayı olmadan çalıştırılmaz; yüksek riskli diff'ler tek okuma yerine çift-model paneliyle taranır ve PR "ne kontrol edildi" kanıt bloğu taşır (`references/transferred_gstack.md`).
- **Pragmatic Teslim Raporu & Kural-ID'li Bulgu:** Her kod değiştiren görev `Result / Changes / Verified / Not verified / Follow-ups` bloğuyla ve `[önem] dosya:satır KURAL-ID: <sorun>. Fix: <düzeltme>.` formatında tek-satır bulgularla kapanır (`references/transferred_pragmatic_programmer.md`).
- **Yanıt Sonu Şeffaflık İmzası:** Rapor sonunda 1-2 satırlık `Kontrol Edilmeyen / Kapsam Dışı:` ve `Kullanıcının Bilmesi Gereken Risk:` notu düşülür.

Raporu şu özetle bitirin: Her iki eksendeki toplam bulgu sayısı (`🔴 [blocking]`, `🟡 [important]`, `🟢 [nit]`), kapsam oranı (`coverage_rate`) ve her eksenin kendi içindeki en kritik sorunu.

## Bağımsız Hibrit Denetim Protokolü
- T0 (deterministik + SecondBrain) → T1 (opt-in `DENETCI_AI_API_KEY`) → T2 (temiz alt ajan), sahte alıntı kontrolü ve kanıt paketi: [../../references/independent-verifier.md](../../references/independent-verifier.md).
- SEO/GEO şartname denetimi eki: [references/transferred_claude_seo.md](references/transferred_claude_seo.md).
