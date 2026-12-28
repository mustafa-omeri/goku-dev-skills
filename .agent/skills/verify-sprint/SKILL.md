---
name: verify-sprint
description: Aktif sprint hedeflerini, kabul kriterlerini, plan kanıtlarını ve 5 katmanlı dilimi doğrulayan denetim orkestratörü. Tetikleyiciler: "/verify-sprint", "/verify-sprint --plan", "verify sprint", "[VERIFY-SPRINT]", "sprinti doğrula", "sprint bitti mi", "planı doğrula". Tetiklenmez: tüm proje retrospektifi `verify-prd`'ye, son kod değişiklikleri `verify-last`'a aittir. Tam sözlük: .agent/rules/skill-trigger-routing.md
---

# Verify Sprint (Mezo / Aktif & Son Sprint Denetim Orkestratörü)

Bu yetenek, projenin **aktif sprinti** (`SPRINT_PLAN.md`) ve hemen öncesinde tamamlanan sprint sınırındaki kartları denetler. Amaç; sprint hedeflerinin, kart kabul kriterlerinin (Gherkin AC) ve 5 katmanlı dikey dilimin eksiksiz olduğunu kanıtlamak ve sprinti güvenle kapatmaktır.

---

## Ne Zaman Kullanılır?

- **🔒 Sprint Sonu Otomatik `/verify-sprint` & Birleşik Kapanış Menüsü (Sprint-Done Prompt):** Her sprint bittiğinde (sprintteki son kart `Yapıldı` sütununa ulaştığında) ajan uzun soru yerine **numaralı tek-tuş menüsü** sunar: `[1]` önce `/verify-sprint`, yeşilse hemen `/commitx` *(Önerilen)* · `[2]` yalnız `/commitx` · `[3]` yalnız `/verify-sprint` · `[4]` bekle; kullanıcı `1` veya `3` dediğinde `sprint_auditor.py` protokolünü yürütür (`1` seçildiyse sıfır bulguda doğrudan `/commitx` ile yayını tamamlar).
- Kullanıcı *"bu sprint bitti mi"*, *"sprinti doğrula"*, *"/verify-sprint"* veya *"sprint kabul denetimi"* dediğinde.
- Bir sprintteki kartlar `Yapılıyor`'dan `Yapıldı`'ya taşınmadan hemen önce.
- `RELEASE_PLAN.md` hazırlanırken ve sprint kapanış devri yapılırken.

---

## Deterministik CLI Denetim Kapısı

Sprint kabul ve 5 katman bütünlüğü prompt tahminine bırakılmaz; aşağıdaki kapı ile mekanik olarak taranır:
```powershell
python .agent/skills/verify-sprint/scripts/sprint_auditor.py
# Etki-odaklı API & ekran smoke testleriyle birlikte (önerilen sprint kapanışı):
python .agent/skills/verify-sprint/scripts/sprint_auditor.py --smoke --smoke-mode live --json
# Tekil plan dokümanı görev aktarımı & kod kanıt doğrulaması (/verify-sprint --plan <dosya>):
python .agent/skills/musgoku/scripts/verify_plan_execution.py --plan docs/plans/<plan>.md --strict
```

---

## 5 Aşamalı Sprint Denetim ve Bulgu İşleme Protokolü

### 1. Kart Kabul Kriterleri (Gherkin AC) Doğrulaması
- `SPRINT_PLAN.md` ve `KANBAN.md` içindeki aktif kartların `docs/specs/<kart-id>.feature` dosyalarını tara.
- Her senaryonun (`Given / When / Then`) karşılığı olan entegrasyon/uçtan uca testin yeşil olduğunu doğrula.
- Gherkin dosyası veya testi olmayan kartlar `Yapıldı` sütununa taşınamaz.

### 2. Kart Başına 5 Katmanlı Dikey Dilim & Canlı Kopukluk Denetimi
Sprint kapsamındaki her özellik için 5 katmanı doğrula (ayrıca `sprint_auditor.py` artık `fa_scan` + `SupabaseBaasAnalyzer` ile `STALE_VIEW_REFERENCE`, `VIEW_COLUMN_MISMATCH`, `RPC_AUTH_OWNERSHIP_GAP`, `ORPHAN_EVENT_PRODUCER`, `ROLE_MAPPER_DRIFT`, `UNMOUNTED_COMPONENT`, `LOCALSTORAGE_PHANTOM_PERSISTENCE` bulgularını mekanik olarak yakalar; birim testleri yeşil olsa dahi bunlardan biri varsa sprint `ENGELLENDİ` döner):
1. **DB / Migration:** Gerekli migration dosyası yazıldı ve uygulandı mı?
2. **Backend / View / RPC:** SQL view veya endpoint tipi hazır mı?
3. **API & Tip Entegrasyonu:** İstemci hook ve TypeScript tipleri bağlandı mı?
4. **UI & Kullanıcı Etkileşimi:** Arayüz bileşeni canlı veriyle çalışıyor mu?
5. **Yönetim / Giriş Formu:** Verinin sisteme giriş yolu tamamlandı mı?
*Katmanlardan biri eksikse kart `Yapıldı` olamaz; `YARIM (Eksik Katman)` işaretlenir.*

### 2.5. Sprint Etki-Odaklı API & Ekran Smoke Testi (`smoke-test` — Seçenek A+B)
- Sprint boyunca değişen veya eklenen tüm API uç noktaları ve tüketici UI ekranları üzerinde `smoke_runner.py --scope sprint --mode live` (ve `sprint_auditor.py --smoke`) çalıştırılır.
- TestSprite kredisi/limiti uygunsa delta paketi koşturulabilir; **kota limiti/Paused durumunda otomatik olarak Seçenek B yerel canlı E2E (HTTP API probe + Playwright / `chrome-devtools-mcp` UI smoke) zorunlu çalıştırılır**.
- Tespit edilen `API_SMOKE_500`, `UI_CONSOLE_ERROR`, `UI_BLANK_SCREEN` veya `BROKEN_DATA_PIPELINE` bulguları Aşama 5 otonom cerrahi onarım döngüsüne aktarılır.

### 2.6. Sprint İki Eksenli Kod İnceleme (`code-review` — Standartlar + Şartname)
- Sprint diff'i üzerinde deterministik ön-triaj çalıştırılır:
  ```powershell
  git diff <sprint-base>...HEAD | python .agent/skills/code-review/scripts/diff_triage.py --stats
  ```
- Yalnız `.agent/` veya `*.md` değiştiyse atlanır (`SKIPPED`); kod değiştiyse [`code-review/SKILL.md`](../code-review/SKILL.md) iki eksenli paralel alt ajan denetimi (**Standartlar / Fowler smell + sessiz zemin düşürme** vs **Şartname / Gherkin AC & scope creep**) sprint kapanışından önce zorunlu çalıştırılır.
- `🔴 [blocking]` bulgu veya `coverage_rate < 1.0` varsa kart `Yapıldı`'ya taşınamaz; bulgular Aşama 5 otonom cerrahi onarım döngüsüne aktarılır.

### 3. Kullanıcı Test Rehberi Adımları
- `docs/KULLANICI_TEST_REHBERI.md` kontrol edilir: Kart için kullanıcının tarayıcıda gözüyle doğrulayabileceği adımlar yazılmış mı?
- Kullanıcı test adımı sunulmadan kart kapatılamaz.

### 4. Pano & Plan Senkronizasyonu
- `KANBAN.md` WIP limiti (maksimum 3 kart) aşılmış mı?
- Kapanmayan açık kartlar `RELEASE_PLAN.md`'ye aktarılmış mı?
- `HANDOFF.md` §3 canlı görev panosu güncellenmiş mi?
- `docs/assurance/ledger.json` varsa `assurance_ledger.py diff`: `REGRESSED > 0` veya kilitsiz HIGH+ `FIXED` varsa sprint `ENGELLENDİ`.

### 5. Sprint Engellenme, Otonom Cerrahi Onarım ve İzlenebilirlik Protokolü (Zorunlu İcra Adımı)
⛔ **Engellenen Sprinti Raporda Bırakıp Çekilme Yasağı:** Denetim sonucunda bir kartın testi kırmızıysa veya katmanı eksikse sprint kapanışı `ENGELLENDİ` ilan edilir ve şu döngü tavizsiz işletilir:
1. **`KANBAN.md` Geri Çekme:** Eksik/başarısız kart asla `Yapıldı`'da bırakılamaz. Derhal `Yapılıyor` veya `Bekliyor` sütununa geri çekilir; durum `🔴 Kapatılamaz (YARIM)` olarak işaretlenir.
2. **`RELEASE_PLAN.md` Senkronu:** Sprint kapsamından çıkarılan veya ötelenen kartlar `RELEASE_PLAN.md` içindeki Ötelenen Kartlar bölümüne kaydedilir (`sprint-delivery-workflow.md` §2.4).
3. **`HANDOFF.md` §3 Canlı Görev Panosu:** Kapanmayan kartın eksik parçası, `HANDOFF.md` §3 tablosuna `1. ⏭️ [DOM]-US-XXX` formatıyla en üst sıradan kaydedilir.
4. **Tam Otonom Cerrahi Onarım Döngüsü (Auto-Remediation Loop - Seçenek A):**
   - Ajan ara onay sormadan bulguları cerrahi olarak çözer (`tdd` ile eksik katman inşası, `fix-bug` ile mock kalıntısı temizliği, `db-migration-enforcement` ile migration oluşturma).
   - Yeni doğrulama ve regresyon testlerini çalıştırıp yeşile (PASS) çevirir.
5. **Kalıcı İzlenebilirlik ve Denetim Kaydı (Verification & Remediation Audit Trail):**
   - Onarım tamamlandıktan sonra `SPRINT_PLAN.md` ve `RELEASE_PLAN.md` dosyalarına deterministik formatta denetim kaydı işlenir:
   ```markdown
   ### 🛡️ Sprint Doğrulama & Cerrahi Onarım İzlenebilirlik Kaydı (Audit Trail)
   - **Kart / Madde:** `[Kart ID]` · `[Madde Başlığı]` (Sprint: S[X], Madde: [Y])
   - **1. İlk Geliştirme Durumu:** ✅ Geliştirme tamamlandı, ilk birim/entegrasyon testleri yeşil (PASS).
   - **2. /verify-sprint Denetim Bulgusu:** ❌ [Tespit edilen spesifik bulgu, eksik katman veya şartname sapması].
   - **3. Planlanan ve Uygulanan Onarım:** 🛠️ [Yapılan cerrahi müdahale, açılan dosya/katman, kaldırılan mock].
   - **4. Onarım Doğrulama Testleri:** 🧪 [Çalıştırılan yeni/regresyon testleri ve komutları] -> ✅ PASS.
   - **5. İkinci Denetim Sonucu:** 🎯 Yeni `/verify-sprint` çalıştırıldı -> Sıfır bulgu (Zero Findings), kart resmen `Yapıldı` sütununa taşındı ve sprint onaylandı.
   ```
6. **İkinci Kontrol (Re-Audit) ve Kapanış:**
   - `python .agent/skills/verify-sprint/scripts/sprint_auditor.py` tekrar çalıştırılır.
   - Sıfır bulgu (Zero Findings) kanıtlandığında kart resmen `Yapıldı` yapılır ve sprint `ONAYLANDI` olarak kapatılır.
   - **KB Çıkış Kapısı:** Onarılan her kalıcı bulgu (sınıf başına tek kayıt) `knowledge-base.md` dosyasına `Meta: type=finding-fix · source=audit · scope=project · lock=<test|gate>` ve `Kaynak: /verify-sprint` satırlarıyla append edilir.

---

## Standart Çıktı Raporu

```markdown
### 📋 VERIFY-SPRINT: SPRİNT KABUL & BÜTÜNLÜK RAPORU

- **Sprint:** [Sprint Numarası / Hedefi]
- **Kart Durumu:** [X adet Yapıldı, Y adet Bekliyor / Kapatılamayan]
- **Kod İnceleme (`code-review`):** [Standartlar: ✅/❌ · Şartname: ✅/❌ · coverage_rate · blocking sayısı / kapsam dışı]

#### Kart Bazlı Katman Denetimi
| Kart ID | İş Başlığı | Gherkin Test | 5 Katman | Kullanıcı Testi | Sonuç |
|---|---|---|---|---|---|
| [ID] | [İş Başlığı] | ✅ Yeşil | ✅ 5/5 Tam | ✅ Yazıldı | ✅ Kapatılabilir |
| [ID] | [İş Başlığı] | ❌ Eksik | ⚠️ 3/5 (Form Yok) | ❌ Yok | 🔴 Kapatılamaz (YARIM) |

#### Sprint Kapanış Kararı: [ONAYLANDI / ENGELLENDİ]
- Engellenme gerekçesi (varsa): ...

#### Yapılan Sistem Durumu Güncellemeleri
- **KANBAN.md:** [Geri çekilen kartlar ve güncel sütun durumları]
- **RELEASE_PLAN.md:** [Ötelenen / sonraki sprinte aktarılan maddeler]
- **HANDOFF.md §3:** [Canlı panoya 1. sıradan eklenen blocker işler]

#### Önerilen Aksiyon & Onarım Menüsü
1. ⚡ **Engelleri Şimdi Çöz (Fix Blockers Now):** `tdd` veya `diagnosing-bugs` ile eksik katman veya Gherkin testini hemen tamamlayıp sprinti kapat.
2. 📋 **Kartları Devret & Sprinti Kapat (Defer & Close):** Kapanmayan kartları sonraki sprinte aktarılmış haliyle bırakıp devir raporuna geç.
```

## Bağımsız Hibrit Denetim & Yüzey Haritası
- Sprint bitiminde kullanıcıya otomatik olarak `/verify-sprint` çalıştırmayı sorar (numaralı tek-tuş kapanış menüsü).
- T0 → T1 → T2 hibrit denetim, temiz bağlamlı doğrulama ve kanıt paketi: [../../references/independent-verifier.md](../../references/independent-verifier.md).
- Gerçek kullanıcı akışı ve rota kapsamı için varsa kök `FEATURE_MAP.md` (`.agent/templates/FEATURE_MAP.template.md`) haritasını kullan.
