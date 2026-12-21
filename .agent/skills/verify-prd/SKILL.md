---
name: verify-prd
description: Tüm proje ve PRD genelinde retrospektif kabul denetimi ve sahte bitti avcılığı orkestratörü; tamamlanan tüm özelliklerin beş katmanlı dikey dilimini, mock kalıntılarını ve şartname uyumunu doğrular. Tetikleyiciler: "/verify-prd", "/prd-verify", "verify prd", "[VERIFY-PRD]", "tüm projeyi denetle", "audit all features", "full project verification". Tetiklenmez: tek bir sprint denetimi `verify-sprint`'e, anlık kod değişiklikleri `verify-last`'a aittir. Tam sözlük: .agent/rules/skill-trigger-routing.md
---

# Verify PRD (Makro / Tüm Proje & Retrospektif Denetim Orkestratörü)

Bu yetenek, projenin geçmişten bugüne `SPRINT_PLAN.md`, `KANBAN.md` veya `HANDOFF.md` içinde "BİTTİ / TAMAMLANDI" olarak kaydedilmiş **tüm özelliklerini baştan sona** tarar. Amaç; otomasyon testlerinin yeşil olmasına aldanarak gözden kaçan **Sahte Bitti (Phantom Done)** durumlarını, unutulmuş mock veri kalıntılarını ve doküman-kod sapmalarını (Spec Drift) ortaya çıkarmaktır.

> 💡 **Sınır Notu:** Henüz geliştirilmemiş, dışarıdan verilen yeni/taslak bir PRD'yi 6 Şapkalı Konsey ve Borda oylamasıyla değerlendirmek için [`review-prd`](../review-prd/SKILL.md) (`/review-prd`) kullanılır.

---

## Ne Zaman Kullanılır?

- Kullanıcı *"öncesinde tüm projeyi incele, bitti görünen işlerin gerçekten bittiğinden emin ol"*, *"/verify-prd"* veya *"/prd-verify"* dediğinde.
- Büyük bir sürüm (release / major milestone) öncesinde genel ürün kabul testi yapılırken.
- Birden fazla sprint tamamlandıktan sonra mimari borç ve eksik katman taraması gerektiğinde.

---

## Aşama 0 — PRD Varlık, Second Brain MCP & Güncellik Ön-Kapısı (Otomatik Keşif & Senkron)

`/verify-prd` başlamadan önce projenin şartname, hafıza ve yetenek haritası zemini mekanik olarak kurulur:
1. **Second Brain MCP Ön-Kontrolü:** `.mcp.json` içinde `second-brain-vault` tanımlıysa önce `bootstrap`, `get_project_state`, `get_project_prd` ve `consult_plan` çağrılır (erişilemezse açık hata beyanıyla yerel fallback). Bilinçli ertelenmiş fazlar (`deferred_prd_phases`) sahte "eksik" bulgusu olarak işaretlenmez; `.agent/plans/sb-consult-plan.json` yoksa `SECOND_BRAIN_CONTEXT_MISSING` danışma sinyali üretilir.
2. **PRD Yoksa Üret:** `PRODUCT.md`, `docs/*prd*.md` veya `docs/plans/user-added/` altında şartname yoksa [`summarize_project.py`](../project-summary/scripts/summarize_project.py) (`--mode prd`) otomatik çağrılır; tüm proje (`fa_scan` + `app-map.graph.json` + modüller + `PROJECT_BRIEF.md` + `README.md`) taranarak `PRODUCT.md` ve `docs/CAPABILITY_MAP.md` sentezlenir.
3. **PRD Varsa Güncellik & Drift Kontrolü:** `check_capability_map.py --sync` + `check_prd_sync.py --strict --auto-since` + Graph IR (`Flow ID` / route / endpoint) kıyaslaması çalışır; bayat veya eksik kalan bölümler önce `summarize_project.py --sync-prd` ile eşitlenir, ardından denetime devam edilir.

---

## Deterministik CLI Denetim Kapısı (T0 İlk Adım)

`/verify-prd` yalnız LLM göz okumasına bırakılmaz; önce aşağıdaki deterministik denetçi çalıştırılır:
```powershell
# Aşama 0 (PRD üret/güncelle + CAPABILITY_MAP eşitle) ve tüm denetimi koş:
python .agent/skills/verify-prd/scripts/verify_prd_auditor.py --root . --sync-prd --json
# Salt denetim (yazmadan):
python .agent/skills/verify-prd/scripts/verify_prd_auditor.py --root . --json
# Opsiyonel derleme/tip sağlığı ile:
python .agent/skills/verify-prd/scripts/verify_prd_auditor.py --root . --run-build --json
# Faz 6 Süper Prompt T0 kanıt özeti:
python .agent/skills/verify-prd/scripts/verify_prd_auditor.py --root . --super-prompt
```
- **Ne Yakar?** Tüm PRD dosyalarını (`PRODUCT.md`, `docs/**/*prd*.md`, `docs/plans/user-added/**/*.md`), Second Brain bağlamını (`.mcp.json` / `.agent/plans/sb-consult-plan.json`), açık iş mutabakatını (`plan_conflict_guard` ile `collisions`, `duplicates`, `OPEN_ITEM_LIKELY_DONE` ve `SHALLOW_SPEC_NEEDS_ENRICHMENT`), Graph IR (`docs/app-map.graph.json`, `docs/CAPABILITY_MAP.md`, `docs/diagrams/*.mmd`), `fa_scan` (Supabase SQL View/RPC/Outbox/Role/Flag paritesi, `UNMOUNTED_COMPONENT`, `LOCALSTORAGE_PHANTOM_PERSISTENCE`, `UI_WITHOUT_BACKEND`, `STUB_PAGE`, `BROKEN_ROUTE`, `RLS_SUPERUSER_TEST_ILLUSION`), `testunex-report.json` (`prd_bridge` + `coverage_and_drift` + `ui_ux_advisory`), PRD `FR-*`/`AC-*` izlenebilirliğini (`UNCOVERED_PRD_REQUIREMENT`, `traceability_coverage_pct`) ve 5 boyutlu sağlık sinyallerini (`dimensions`: `technology`, `optimization`, `architecture`, `usability`, `real_outcomes`) tarar.
- **Kural:** Birim testleri yeşil olsa dahi `verify_prd_auditor.py` `exit 1 (FAILED)` dönüyorsa proje "BİTTİ" ilan edilemez.

---

## 6 Aşamalı Tüm Proje Denetim ve Bulgu İşleme Protokolü

### 1. Şartname & Kapsam Taraması (Spec vs Kod)
- `docs/*-prd.md`, `PRODUCT.md` ve `HANDOFF.md` içindeki tüm fonksiyonel gereksinimleri (`FR`), User Story'leri (`US`) ve yol haritası (`PL`) maddelerini listele.
- **Kapsam Sapması (Spec Drift) & Kayıp-Öğe Koruması:** Kod tabanında geliştirilmiş ama dokümanda olmayan veya dokümanda "bitti" denip kodda karşılığı bulunmayan maddeleri tespit et. Büyük projelerde çoklu alt ajan tarama çıktıları ara dizinde toplanıp tamlık doğrulamasından geçirilir; mevcut bir modül/sembol kaynaktan silindiği kanıtlanmadan listeden düşürülmez (Bkz: [transferred_understand_anything.md](../project-summary/references/transferred_understand_anything.md)).

### 2. 5 Katmanlı Dikey Dilim Retrospektifi (Full-Stack Vertical Slice)
Tüm özelliklerin şu 5 katmandan eksiksiz geçtiğini doğrula:
1. **DB / Şema / Migration:** Tablo, kolon, indeks ve RLS politikaları veritabanında var mı? Soft-delete tablolarında Global Query Filter (`@SQLRestriction` / `@SoftDelete` / Prisma `$extends` + Native SQL alt sorgu `status != 'DELETED'` filtresi), Partial Unique Index (`WHERE status != 'DELETED'`) ve Kaskad (`deleted_by_parent` veya `409 Conflict`) kuralları uygulanmış mı?
2. **Backend / View / RPC / SQL:** Gerçek view veya endpoint'te arayüzün beklediği tüm kolonlar mevcut mu? (Kolon yoksa `undefined` döner ve bileşen sessizce hiç çizilmez). Tüm mutasyonlar `PUT/DELETE/PATCH` kullanmadan fiil tabanlı `POST` (`/cancel`, `/archive`, `/update`), `Idempotency-Key` / `@Version` (Optimistic Lock) ve `@CacheEvict` ile mi çalışıyor (`check_api_docs.py` `E4/W3`)?
3. **İstemci API & Tip:** Servis, React Query / hook ve TypeScript arayüzü backend ile tam uyumlu mu? Frontend servislerinde `httpClient.put/delete/patch` yasağına (`check_api_docs.py` `E5`) ve mutasyon sonrası `invalidateQueries` / `revalidateTag` kuralına uyulmuş mu?
4. **Kullanıcı Arayüzü & Etkileşim:** Bileşen veriyi doğru render ediyor mu? Boş durum (empty state) ve hata yönetimi var mı?
5. **Yönetim / Giriş Formu (Döngü Kapanışı):** Bu veri sisteme nereden giriyor? (Admin formu veya kullanıcı gönderim ekranı olmadan özellik tamamlanmış sayılamaz).
*Katmanlardan biri eksikse asla 'BİTTİ' sayılamaz; durum açıkça **'YARIM (Eksik Katman: ...)'** olarak ilan edilir.*

### 3. Sahte Bitti (Phantom Done) & Mock Veri Avcılığı
- Kaynak kodda unutulmuş mock/dummy veri dizileri (`mockEvents`, `dummyItems`, hardcoded array'ler).
- Testlerin yeşil olmasına aldanıp gerçek API'ye bağlanmamış sahte fonksiyonlar.
- Arayüzde tıklanınca hiçbir işlem yapmayan ölü butonlar veya sahte linkler.
- Mount edilmemiş, import edilip kullanılmayan veya yalnızca testlerde render edilen yetim bileşenler (orphan components).

### 3.5. Açık İş Mutabakatı, Çakışma ve Sığ Madde Kontrolü (Onay Kapılı)
- **Gerçekte Bitmiş Açık İşler (`backlog_audit.likely_done`):** `HANDOFF.md §3`, `KANBAN.md` ve PRD checklist'inde açık duran ama dosya/endpoint/tablo kanıtı canlı kodda bulunan maddeleri listele. ⛔ **Onay olmadan otomatik `Yapıldı` yapma** (ters Phantom Done riski); kullanıcı onayıyla revize et.
- **Mükerrer / Çakışan Planlar (`backlog_audit.collisions` & `duplicates`):** `plan_conflict_guard` çıktısındaki `DOUBLE_NEW_COLLISION`, `SHARED_SURFACE_OVERWRITE` ve mükerrer `KANBAN.md` kartlarını birleştirme/sıralama önerisiyle raporla.
- **Sığ Açık Maddeler (`shallow_specs`):** Tek satırlık sığ maddeleri (örn. *"Login eklenecek"*) [domain-readiness-checklists.md](references/domain-readiness-checklists.md) ile UI/UX + feature + altyapı (SMTP, rate-limit, reset token vb.) alt-maddeleri olarak proje vizyonuna uygun öner; derin ürün konseyi gerekiyorsa `/feature-architect`'e yönlendir.

### 4. Kullanıcı Gözle Doğrulama & Test Rehberi Uyumu
- `docs/KULLANICI_TEST_REHBERI.md` (veya kökteki) dosyasını tara: Geçmiş sprintlerde bitti denmiş tüm kritik akışların kullanıcı tarafından tarayıcıda adım adım nasıl test edileceği yazılmış mı?

### 5. Deterministik Durum Kalıcılığı ve PRD Senkronizasyonu (Zorunlu İcra Adımı — VFRLP)
⛔ **Bulguları Yalnızca Ekrana Basıp Bırakma veya Doğrudan Koda Dalıp Bulguları Unutma Yasağı:** Denetim sonucunda eksik katman, mock kalıntısı, kırık kapı veya sapma tespit edildiğinde ajan yalnızca Markdown raporu üretmekle yetinemez; ayrıca kullanıcı onarımı onayladığında doğrudan koda dalıp 4-6. maddeleri sohbet geçmişinde unutmaya terk edemez. Şu **2 Fazlı Sıfır-Kayıplı Protokolü (`Faz 0: Dağıtım ➔ Faz 1..N: Dilimli Onarım`)** tavizsiz yürütür:

1. **FAZ 0.1 — PRD / Şartnameye 4 Bölümlü Tam İşleme (`## BULGULAR`):**
   - Projenin `PRODUCT.md`, `docs/*-prd.md` veya `docs/FEATURES.md` dosyasında tarih ve saat damgalı `## BULGULAR (DENETİM RAPORU — [YYYY-MM-DD HH:mm])` ana başlığı açılarak veya güncellenerek **yalnızca tablo değil, raporun 4 ana bölümünün tamamı** hiçbir bulgu kırpılmadan kalıcı olarak dokümana işlenir:
     * `### 1. Katman Bütünlüğü Matrisi (Full-Stack Slice Audit)`:
       `| Özellik / Modül (PRD / RFC) | 1. DB / Şema | 2. Backend / RPC | 3. İstemci API | 4. UI & Skeleton | 5. Döngü Kapanışı | Nihai Hüküm |`
     * `### 2. Tespit Edilen Sahte Bitti (Phantom Done), Yetim Bileşenler ve Kırık/Eksik Bağlantılar`
     * `### 3. Doküman-Kod Sapması (Spec Drift) & Test Rehberi Denetimi`
     * `### 4. Düzeltme & Tamamlama Eylem Planı (Action Items)` (`🔴 Kritik` ve `🟡 İyileştirme` alt başlıklarının tamamı)
2. **FAZ 0.2 — Sıfır-Kayıplı `HANDOFF.md` (§0 & §3) Dağıtımı:**
   - Tespit edilen tüm `🔴 Kritik` ve `🟡 İyileştirme` maddelerine deterministik `[DOM]-[TIP]-[NO]` (`[DOM]-BUG-XXX` veya `[DOM]-US-XXX`) kimliği verilir.
   - WIP limitini (maksimum 3) koruyarak ilk 3 kritik iş `🎯 Aktif Sprint / Anlık Görev Panosu` tablosuna (`1. ⏭️`, `2. ⬜`, `3. ⬜`), kalan **tüm** Kritik ve İyileştirme maddeleri ise hemen altındaki `📌 Gelecek Fazlar & Parking Lot / Sıradaki Dilimler (RTM)` tablosuna eksiksiz kaydedilir (`AGENTS.md` §2.4 ve `handoff-session-continuity.md` §2). Tek bir bulgu dahi dışarıda bırakılmaz.
   - Kodda saptanan sistemik yanılgılar ve mimari tuzaklar (örn: unmounted components, mock kalıntıları, bypass edilen tipler) `HANDOFF.md` §0 (Tuzaklar) ve `knowledge-base.md` dosyalarına işlenir.
3. **FAZ 0.3 — `KANBAN.md` Senkronu:**
   - Katmanı eksik olduğu halde `Yapıldı` işaretlenmiş kartlar derhal `Yapılıyor` veya `Bekliyor` sütununa geri çekilir; durum `🔴 Kapatılamaz (YARIM)` olarak güncellenir.
4. **FAZ 1..N — Dilimli Cerrahi Onarım (Sliced Remediation):**
   - Faz 0 dosya mühürlemesi tamamlandıktan sonra `.agent/rules/skill-trigger-routing.md` §D.1 (Post-Verification Remediation Matrix) kurallarına göre 3'erli WIP dilimleri halinde (`🔴 Kritik` 1..N ➔ `🟡 İyileştirme` 1..M sırasıyla) ilgili yetenekler (`fix-bug`, `tdd`, `db-migration-enforcement`, `ui-polish`, `doc-coauthoring`) devreye alınarak onarım yürütülür. Her dilim bittiğinde `HANDOFF.md` §3 panosu kaydırılır.

### 6. Final Aşaması — Zenginleştirilmiş Süper Prompt Koşumu (5 Boyutlu Derinlemesine İnceleme)
Her `/verify-prd` çalıştırması, Aşama 1–5 ve T0/T1/T2 doğrulamaları tamamlandıktan sonra **en sonda** aşağıdaki Süper Prompt'u [super-prompt-rubric.md](references/super-prompt-rubric.md) protokolüyle zenginleştirerek koşar:
> *"Projeyi dikkatlice inceleyip teknoloji, optimizasyon, mimari, kullanım pratiği ve gerçek sonuç dönmesi açısından dosya:satır kanıtlarıyla detaylıca incele."*

- Önce `verify_prd_auditor.py --root . --super-prompt` çıktısındaki `dimensions` ve `metrics` sinyallerini yükle.
- 5 eksenin her birini (`Teknoloji & Stack`, `Optimizasyon & Performans`, `Mimari & Kod Sağlığı`, `Kullanım Pratiği & Operasyon`, `Gerçek Sonuç Dönmesi`) doğrudan kod/komut kanıtıyla (`dosya:satır` veya test/build çıktısı) değerlendir; kanıtsız iddia üretme (`[KANITSIZ]` işaretle).
- Sonucu raporun `#### 7. Süper Prompt: 5 Boyutlu Derinlemesine Değerlendirme` bölümüne yaz ve en yüksek kaldıraçlı 3 iyileştirmeyi listele.
- **Kapanış Menüsü Kuralı:** `#### 6. Önerilen Cerrahi Müdahale ve Kapsayıcı Aksiyon Menüsü` çıktısında bulgular kısmi alt kümeye daraltılmaz; toplam `[X] Kritik + [Y] İyileştirme = [Z] Bulgu / [M] Cerrahi Müdahale` sayısı açıkça belirtilir ve tüm bulguların eksiksiz onarımı `[1]` önerilen seçenek olarak sunulur.

---

## Standart Çıktı Raporu

```markdown
### 🛡️ VERIFY-PRD: TÜM PROJE & RETROSPEKTİF DENETİM RAPORU

#### Özet Metrikler & Otomasyon Durumu
- **TypeScript Derleme (`tsc`):** [EXIT 0 / Hata Sayısı / Tip Baypasları]
- **SQL ↔ İstemci API/RPC Tutarlılığı:** [RPC eşleşme sayısı, doğrudan tablo yazımı ihlalleri]
- **Birim & Entegrasyon Testleri:** [X passed / Y failed]

#### 1. Katman Bütünlüğü Matrisi (Full-Stack Slice Audit)
| Özellik / Modül (PRD / RFC) | 1. DB / Şema | 2. Backend / RPC | 3. İstemci API | 4. UI & Skeleton | 5. Döngü Kapanışı | Nihai Hüküm |
|---|---|---|---|---|---|---|
| [Modül Adı] | ✅ Var | ❌ Yok | ✅ Var | ⚠️ Skeleton Yok | ❌ Form Yok | ⚠️ YARIM (View ve Form Eksik) |
| [Modül Adı] | ✅ Var | ✅ Var | ✅ Var | ✅ Var | ✅ Var | ✅ BİTTİ (Tam Dilim) |

#### 2. Tespit Edilen Sahte Bitti (Phantom Done), Yetim Bileşenler ve Kırık/Eksik Bağlantılar
- [Dosya Yolu:Satır]: [Mock veri, bağlanmamış fonksiyon veya yetim bileşen açıklaması]

#### 3. Doküman-Kod Sapması (Spec Drift) & Test Rehberi Denetimi
- Dokümanda olup kodda eksik kalanlar: ...
- Kodda olup dokümante edilmeyenler: ...
- `docs/KULLANICI_TEST_REHBERI.md` eksik adımları: ...

#### 3.5. Açık İş Mutabakatı, Çakışmalar & Sığ Madde Önerileri
- **Second Brain MCP:** [configured / consult_plan / ertelenen faz sayısı]
- **Bitmiş Olabilir (Onay Bekleyen `OPEN_ITEM_LIKELY_DONE`):** [ID + kanıt `file:/endpoint:` veya "Yok"]
- **Çakışan / Mükerrer İşler (`plan_conflict_guard`):** [DOUBLE_NEW_COLLISION / SHARED_SURFACE_OVERWRITE / DUPLICATE veya "Yok"]
- **Sığ Maddeler (`SHALLOW_SPEC_NEEDS_ENRICHMENT`):** [ID + eksik domain boyutları + önerilen alt-madde taslağı veya "Yok"]

#### 4. Düzeltme & Tamamlama Eylem Planı (Action Items)
- **🔴 Kritik (Katman Eksikleri, Kırık Test Ortamı & Sahte Bitti Düzeltmeleri):**
  1. [Kritik Eksik 1]: ...
  2. [Kritik Eksik 2]: ...
- **🟡 İyileştirme (Ayarlar, Mobil Bileşenler ve Doküman Senkronu):**
  1. [İyileştirme 1]: ...
  2. [İyileştirme 2]: ...

#### 5. Yapılan Sistem Durumu Güncellemeleri (Faz 0 Sıfır-Kayıplı Kalıcılık Kanıtı)
- **PRD / PRODUCT.md (`## BULGULAR - [Tarih/Saat]`):** Raporun 4 ana bölümü (Katman Matrisi, Sahte Bitti/Yetim Bileşenler, Spec Drift ve 🔴 Kritik + 🟡 İyileştirme Eylem Planı) eksiksiz işlendi.
- **HANDOFF.md (§0 & §3):** İlk 3 kritik iş Aktif Görev Panosuna, kalan tüm Kritik ve İyileştirme maddeleri RTM tablosuna `[DOM]-[TIP]-[NO]` formatıyla kaydedildi; yeni tuzaklar §0'a eklendi.
- **KANBAN.md:** [Geri çekilen veya YARIM işaretlenen kartlar veya "Değişiklik yok"].
- **knowledge-base.md:** [Eklenen yeni mimari tuzaklar veya "Yeni yok"].

#### 6. Önerilen Cerrahi Müdahale ve Kapsayıcı Aksiyon Menüsü
> Toplam Bulgu: **[X] Kritik + [Y] İyileştirme = [Z] Bulgu ([M] Cerrahi Müdahale)**
1. ⚡ **Tüm Bulguların Eksiksiz Onarımı (Faz 0 + Faz 1..N — Önerilen):** `🔴 Kritik` ve `🟡 İyileştirme` maddelerinin **tamamını** (`[Z]` bulgunun hepsini) `PRODUCT.md`/`HANDOFF.md`/`KANBAN.md` panosuna mühürleyip 3'erli WIP dilimleriyle (`diagnosing-bugs`, `tdd`, `db-migration-enforcement`, `ui-polish`, `doc-coauthoring`) eksiksiz çöz.
2. 🎯 **Önce Kritik Dilim (Faz 0 + İlk 3 Kritik):** Tüm `[Z]` bulguyu panoya mühürle, yalnızca ilk 3 `🔴 Kritik` maddeyi hemen onar ve kalanları RTM'de sırala.
3. 📋 **Görev Panosunda Bırak (Yalnız Faz 0 Kalıcılık):** Tüm `[Z]` bulguyu PRD `## BULGULAR`, `HANDOFF.md` ve `KANBAN.md` üzerinde kayıtlı tutarak mevcut oturumu devret.
4. ⏸️ **Bekle:** Değişiklik veya kalıcılık yazımı yapmadan raporu incele.

#### 7. Süper Prompt: 5 Boyutlu Derinlemesine Değerlendirme
| Eksen | Durum | T0 Sinyal | Birincil Kanıt (`dosya:satır` / komut) | Öncelikli Cerrahi Aksiyon |
|---|---|---|---|---|
| 1. Teknoloji & Stack | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt] | [Öneri] |
| 2. Optimizasyon & Performans | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt] | [Öneri] |
| 3. Mimari & Kod Sağlığı | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt] | [Öneri] |
| 4. Kullanım Pratiği & Operasyon | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt] | [Öneri] |
| 5. Gerçek Sonuç Dönmesi | [Sağlam/Riskli/Kırık] | [0 blok / X danışma] | [Kanıt] | [Öneri] |

- **Genel Gerçeklik Hükmü:** [Üretime Hazır / Koşullu Hazır / YARIM — tek cümle]
- **En Yüksek Kaldıraçlı 3 İyileştirme:** 1. ... · 2. ... · 3. ...
```

## Bağımsız Hibrit Denetim Protokolü
- T0 → T1 → T2 hibrit denetim, kanıt paketi ve `[KANITSIZ]` reddi: [../../references/independent-verifier.md](../../references/independent-verifier.md).
