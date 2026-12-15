---
name: Sprint Delivery Workflow
description: Sprint plani, MVP kapsami, Gherkin kabul kriteri, kanban tasi ve release plani olusturma duzeni. Sureci tanimlayan sabit dosya adlari, kart alanlari ve kapisi zorunlu kilar.
sinif: OLCULEBILIR
kapi:
  - yigin: "Sprint / kanban / MVP"
    komut: "python .agent/skills/musgoku/scripts/check_sprint_board.py"
  - yigin: "Dokümantasyon / İnteraktif Özellik HTML Rehberi"
    komut: "python .agent/skills/musgoku/scripts/check_user_guide.py"
  - yigin: "Ürün Şartnamesi / PRD Senkronu"
    komut: "python .agent/skills/musgoku/scripts/check_prd_sync.py"
---

# ⛔ KESİN KURAL: Sprint → Gherkin → Kanban → Release

> **Bu kural "zorunlu" yazıyor ve kapısı var.** Yani uyduğunu iddia ettiğin
> her şey `check_sprint_board.py` çıkış koduyla kanıtlanır. Kanıtın yoksa
> beyan etme.

---

## 0. Neden bu kural ayrı

Bu setin 2026-10-13 tespiti: 11 kural "zorunlu / asla / istisnasız" yazıyordu,
**kapısı yoktu**. Ajan "uyguladım" diyor, kimse ölçmüyor. Aynı hata
` t(key, 'Türkçe')`nın kural katmanındaki hali.

Bu kuralın ikinci amacı **determinizm**: aynı kuralı okuyan iki ajan aynı işi
**farklı biçimde yapmamalı**. Bunu açıklama satırı değil, aşağıdaki sabit sözleşme
ve kapı sağlar. Sözleşmeye uymayan ajan "yaptım" diyemez.

---

## 1. Dosya sözleşmesi (sabit adlar)

| Dosya | Nerede | Dağıtımda |
|---|---|---|
| `SPRINT_PLAN.md` | proje kökü | **dağıtılmaz** — proje-özel durum |
| `KANBAN.md` | proje kökü | **dağıtılmaz** |
| `RELEASE_PLAN.md` | proje kökü | **dağıtılmaz** |
| `docs/specs/<kart-id>.feature` | `docs/specs/` dizini | **dağıtılmaz** |
| `KULLANICI_TEST_REHBERI.md` | `docs/KULLANICI_TEST_REHBERI.md` (Birincil) veya proje kökü (Geriye Dönük Uyumluluk) | **dağıtılmaz** — proje-özel durum (şablon: `templates/KULLANICI_TEST_REHBERI.template.md`) |
| `docs/kullanici-rehberi.html` (veya `docs/user-guide.html`) | `docs/` dizini | **dağıtılmaz** — proje-özel interaktif özellik ve kullanım rehberi (şablon: `templates/KULLANICI_REHBERI.template.html`) |

⛔ Bu adları değiştirme veya çoğulize etme (`SPRINT_PLANS.md`). `KULLANICI_TEST_REHBERI.md` için `docs/KULLANICI_TEST_REHBERI.md` (birincil ve önerilen) veya proje kökü (geriye dönük uyumluluk) geçerlidir; kapı her iki konumu da tanır. Ad değişirse kapı susar ve kural ölü kalır.

### Şablon nasıl kullanılır

Şablonlar **nereye konulacağını ve hangi alanların bulunacağını** gösterir;
içeriği sen doldurursun:

[`.agent/templates/SPRINT_PLAN.template.md`](../templates/SPRINT_PLAN.template.md) ·
[`.agent/templates/KANBAN.template.md`](../templates/KANBAN.template.md) ·
[`.agent/templates/RELEASE_PLAN.template.md`](../templates/RELEASE_PLAN.template.md) ·
[`.agent/templates/KULLANICI_TEST_REHBERI.template.md`](../templates/KULLANICI_TEST_REHBERI.template.md) ·
[`.agent/templates/PLAN.template.md`](../templates/PLAN.template.md)

⛔ **Şablonu olduğu gibi kopyalayıp boş bırakma.** Projeye göre uyarla:

| Karar | Neden senin |
|---|---|
| Sprint hedefi, tarih, kart id'leri | Projenin gerçek işi senin bilgin |
| `kapi:` komutları | Hangi kapı bu projede çalışıyor, projeden anlaşılır |
| Gherkin metni, `test:` adımları | Gerçek çıktıyı sen biliyorsun |
| Kart sayısı ve öncelik | Projenin o anki durumu |

Bir alanı dolduramıyorsan **"bilinmiyor" yaz veya kartı `Bekliyor`'da bırak.**
Boş bırakmak yerine kapının seni uyarmasını tercih et.

> Şablonlar `.agent/templates/` altında **dağıtılır**; her proje kendi
> kök dosyalarını kendisi açar. `npx goku-dev-skills init` plan dosyası
> **yaratmaz** — proje tercihine göre karar senindir.

---

---

## 2. Akış (her yeni sprint ve işte zorunlu sıra)

> Tam şablonlar, Audit Trail formatı ve Faz 0.1..0.4 detayları: [`.agent/references/rules/sprint-delivery-details.md`](../references/rules/sprint-delivery-details.md)

1. **Planla & Araştır (Antigravity IDE, Antigravity CLI, Claude Code, OpenCode):** `.agent/templates/PLAN.template.md` + `FAA AC 121-24C` standardıyla fiziksel `.md` plan (`Sohbet çıktısı plan yasak`), Gherkin (`Given/When/Then`), açık kaynak öncelikli 3. parti araştırma, Tema/Bileşen İskeleti, 5 Katman ve Council Deliberation.
2. **Onay Kapısı (`/seal-plan` vs `Proceed`):** Kullanıcı onayı olmadan koda başlanmaz.
   - **Mod A (`/seal-plan`):** Yalnız Faz 0 (`archive_plan.py --seal-handoff`, `plan_conflict_guard.py`, `HANDOFF.md` §3, `KANBAN.md`), koda dokunulmaz.
   - **Mod B (`Proceed`):** Faz 0 (`archive_plan.py`, `HANDOFF.md` §3, `SPRINT_PLAN.md`/`KANBAN.md`/`RELEASE_PLAN.md`, varsa `sync_sibling_handoff.py`) → Faz 1+ TDD Red Loop (FAIL kanıtı) → Green Loop → 5 Katman + Zero-CLS Skeleton Screen UI.
3. **Sprint Dışı İşler & Mid-Sprint Değişiklik:** Küçük dilimlerde de plan+onay zorunludur. Major kapsam değişikliğinde PRD + `SPRINT_PLAN.md`/`RELEASE_PLAN.md` (WIP ≤ 3) + `.feature` + TDD güncellenir.
4. **Sprint Sonu `/verify-sprint`:** Sprint bitiminde numaralı kapanış menüsü (`[1]` `/verify-sprint` + `/commitx` *(Önerilen)* · `[2]` `/commitx` · `[3]` `/verify-sprint` · `[4]` bekle) sunulur. `sprint_auditor.py --smoke --smoke-mode live` yeşil olmadan kapanış yapılmaz; bulgu varsa kart geri çekilir, otonom onarılır ve Audit Trail + PRD (`check_prd_sync.py`) güncellenir.

---

## 3. Kanban sözleşmesi

### 3.1 Sütunlar — tam olarak dört, adı değişmez

`Bekliyor` → `Yapılıyor` → `Sınırdı` → `Yapıldı`

Başka sütun (`Todo`, `Blocked`, `Done`) **yazılamaz** (E3). Kart geriye
`Bekliyor`'a dönebilir — ileri hareket sırası bozulmaz.

**WIP limiti:** `Yapılıyor` en fazla **3** kart. Aşarsa yeni kart başlatma,
önce bitir. (Kapı `--wip` ile değiştirilebilir; değişiklik KB'ye yazılır.)

### 3.2 Kart biçimi — tek kip

```markdown
### S1-03 · Kullanıcı test rehberi yazılsın
| alan | değer |
|---|---|
| durum | Yapıldı |
| oncelik | P1 |
| sprint | S1 |
| gherkin | docs/specs/S1-03.feature#rehber-nokta-basligi |
| kapi | python .agent/skills/musgoku/scripts/check_sprint_board.py |
| test | Kullanıcı KULLANICI_TEST_REHBERI.md açar, 3 numaralı adımı uygular, hangi çıktıyı neyle doğrulayacağını görür |
| risk | düşük |
```

| Alan | Kural |
|---|---|
| başlık | `### S<sprint>-<no> · <tek cümle>` — id ve başlık arası `·` |
| `durum` | bulunduğu sütunla **birebir aynı** olmalı |
| `oncelik` | `P1` · `P2` · `P3` |
| `sprint` | kartın ait olduğu sprint (`S2` = S2'ye taşındı) |
| `gherkin` | `docs/specs/<id>.feature[#SenaryoAdi]` — **başlamış kartta dosya gerçekten olmalı** |
| `kapi` | çalıştırılabilir komut; boş bırakılmaz (E9) |
| `test` | kullanıcının **gerçekten yapacağı** adım; `Yapıldı`'da boş/sablon olamaz (E8) |
| `risk` | `yüksek` · `orta` · `düşük` |

⛔ Kart id'si **global benzersizdir.** Aynı id iki yerde kullanılmaz (E4).
Taşınan kart id'sini **korur**, sadece `sprint` alanı değişir.

### 3.3 Gherkin metodolojisi — kesin karar

Kabul kriteri düz cümle değil, `.feature` dosyasıdır:

```gherkin
# language: tr
Feature: Kullanıcı test rehberi

  Scenario: Rehber nokta başlığı
    Given KULLANICI_TEST_REHBERI.md dağıtılmış .agent/ kökünde değil, proje kökünde
    When kullanıcı rehberi açar
    Then her çıktı için "nasıl test edilir" adımı bulunur
```

- `Feature` + `Scenario` zorunlu; en az bir `Given` / `When` / **`Then`** adımı.

### 3.4 Kurumsal Gereksinim & RTM Eşleşmesi (Requirements Traceability)

Kurumsal projelerde sprint kartları bağımsız ad-hoc işler değildir; PRD ve RTM matrisindeki gereksinimlere dayanır:

1. **Sprint Kartı Başlığı & Referans:**
   - Bir sprint kartı PRD'deki bir fonksiyonel gereksinimi (`FR`) veya yol haritasındaki bir parking lot (`PL`) maddesini karşılıyorsa, başlıkta veya açıklamada gereksinim ID'si açıkça belirtilir:
     `### S25-01 · KS-PL-001: Otomatik dış kaynak çekici edge function servisi`
2. **BDD / Gherkin Senaryo Numaralandırma Standardı:**
   - Gherkin senaryoları ilgili gereksinim ID'siyle izlenebilir formatta etiketlenir:
     `@[Gereksinim ID] - SC[Sıra No] : [Senaryo Başlığı]`
     Örnek: `@KS-FR-038.1-SC01: Anonim kullanıcının sayaç favorilemesi`
3. **İzlenebilirlik Matrisi Güncellemesi:**
   - Kart `Yapıldı` sütununa geçtiğinde, `HANDOFF.md` içindeki RTM tablosunda ilgili `FR` veya `PL` maddesinin durumu `✅ Done` veya `vX.Y.Z` sürümüne bağlanır. Gereksinim asla tablodan silinmez.
- **Tek davranış = tek `Scenario`.** "Ve" ile bağlanmış iki davranış iki
  `Scenario`'dur.
- `Then` adımı gözlenebilir olmalı: *"ekran açılır"* değil, *"hata mesajı görünür"*.
- ⛔ **Yüzeysel Gherkin Yasağı (No Shallow Gherkin):** Veri toplayan/üreten (form, bildirim, geri bildirim vb.) özelliklerde kabul kriteri yalnızca arayüzdeki toast/modal mesajıyla bitemez. Ağ yanıtı ve veritabanı kalıcılığı senaryoda açıkça yer almalıdır:
  ```gherkin
  Scenario: Düzeltme bildiriminin uçtan uca kaydedilmesi
    Given kullanıcı geçerli bildirim alanlarını doldurur
    When gönder butonuna tıklar
    Then ağ isteği HTTP 201 Created döner
    And veritabanında "content_corrections" tablosuna yeni kayıt eklenir
    And RLS kuralı gereği anonim kullanıcı bu kaydı SELECT ile okuyamaz
  ```
- Kartta `gherkin:` alanı dosya yolunu **ve** senaryo adını taşır
  (`#senaryo-adi`). Senaryo adı dosyada yoksa kapı kızar (E7).

Bu karar PRD standartlarıyla **tutarlıdır**; kapsam farkı yoktur
(oran Gherkin üretir, burada kapı denetler).

---

## 4. MVP kapsamı — "ne girer / ne girmez" yazılmadan sprint açılmaz

`SPRINT_PLAN.md` içinde iki liste **zorunlu**:

- `**MVP Kapsam**` — bu sprintte teslim edilecekler (kart ID'leriyle)
- `**Kapsam Dışı**` — bilinçli olarak dışarıda bırakılanlar

Bir kart ne birinde ne diğerinde geçmiyorsa uyarı alır (W3). Açık `KANBAN.md` kartları arasında aynı dosya/yüzey veya semantik tekrar varsa `W5` uyarısı verilir. Bu, "kapsam sürüklenmesi" ve mükerrer kart açılmasının en ucuz denetimidir.

---

## 5. Release planı — açık iş sessizce düşmez

`RELEASE_PLAN.md`, **kapanmamış her kartın id'sini** içermek zorundadır (E10).
Bir kart taşındıysa id'si korunur; kart "unutulursa" kapı kızar.

Bu kuralın amacı: **mevcut açık işleri ezmeden aksatmayan** ilerleme. Yeni bir
sprint açarken önceki `RELEASE_PLAN.md`'deki her madde ya tamamlanmış ya da
bilinçli olarak `sprint: S<n+1>` ile taşınmış olmalıdır. Üçüncü yol
(yok saymak) yoktur.

---

## 6. Kullanıcı tarafından test edilebilirlik

> 3 katmanlı doğrulama detayları ve 5 Katmanlı Dikey Dilim matrisi: [`.agent/references/rules/sprint-delivery-details.md`](../references/rules/sprint-delivery-details.md) §2

1. **Test Rehberi (`docs/KULLANICI_TEST_REHBERI.md` & `docs/kullanici-rehberi.html`):** Otomasyon yeşilliği tek başına yeterli değildir; her `Yapıldı` kartının `test:` alanı ölçülebilir sonuç ve kullanıcının gözle doğrulayacağı adımı içermelidir (`minor` CSS/refactor'da istisna beyan edilir). Veri toplayan işlerde 3 katmanlı (Görsel UX + Network `201/200` + DB kanıtı) doğrulama zorunludur.
2. **UI/UX Kalite & Anti-Slop (DoD):** UI işlerinde `frontend-design`/`ui-ux-pro-max`/`ui-styling` kurallarına uyulur; generic AI-slop ve eksik durumlar (empty/loading/error) `Yapıldı` sayılmaz.
3. **5 Katmanlı Dikey Dilim & Sahte Bitti Yasağı:** DB/Migration → Backend/View/RPC → İstemci/API → UI/UX + eylem RPC → Yönetim/Giriş Formu (Loop Closure) eksiksiz kanıtlanmadan kart `Yapıldı` olamaz (eksikse `YARIM` ilan edilip `HANDOFF.md` §3 ve `RELEASE_PLAN.md`'ye alınır).
4. **PRD Senkronizasyonu (`check_prd_sync.py`):** Özellik/migration eklenen veya kart kapatılan her teslimatta `PRODUCT.md`/`docs/*prd*.md` güncellenir (`minor` refactor'da `HANDOFF.md` içinde `[PRD-NO-CHANGE: <gerekçe>]` yazılır).

---

## 7. Kapı çıktısı ve exit kodu

| Kod | Anlam |
|---|---|
| `0` | kapı geçti · **veya** plan dosyası yok → kapsam dışı |
| `1` | E1-E11: kapı kırmızı — kart `Yapıldı` olamaz |
| `2` | araç hatası (dosya okunamadı) |

```bash
python .agent/skills/musgoku/scripts/check_sprint_board.py
python .agent/skills/musgoku/scripts/check_sprint_board.py --json
python .agent/skills/musgoku/scripts/check_sprint_board.py --wip 2
```

⛔ **Kapsam dışı çıktısı yeşildir ama iş yapılmış demek değildir.**
`SPRINT_PLAN.md` yoksa kapı hiçbir şey ölçmez. Bu ayrım `delivery.py` → `SKIP`
çıktısıyla aynı mantıktadır: "denetlenmedi" ile "denetlendi ve temiz" aynı
görünmemelidir.

---

## 8. Bu kural neyi **değil** yapar

- Kod yazmaz, test koşmaz, commit atmaz — bunlar
  [development-workflow.md](./development-workflow.md) ve
  [mandatory-git-release-workflow.md](./mandatory-git-release-workflow.md)'nin işidir.
- Tasarım/i18n/bundle kapılarının yerine geçmez; o kapılar ayrıca koşar.
- Hedef projenin kendi ajanına iş atamaz; yalnızca **bu depodaki** süreci
  tanımlar.

---

## Proje Bazlı Ek Kurallar

> ⛔ **Kural Ekleme ve Mükerrerlik İlkesi:**
> 1. Yukarıdaki global kurallar projeler arası standarttır ve değiştirilmez.
> 2. Projeye özgü bir sprint kuralı gerekirse (ör. 2 haftalık sprint, farklı
>    sütun adları), önce yukarıdaki global kurallarla mükerrerlik denetimi yapılır.
> 3. Yeni kural yalnızca bu başlığın altına `### <Kural Başlığı>` olarak eklenir.
> 4. Sütun adı, kart alanı veya dosya adı **proje blokunda değiştirilemez** —
>    kapı sabit adları okur. Değişiklik isteniyorsa kapı script'iyle birlikte
>    değişir ve `knowledge-base.md`'ye karar olarak yazılır.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_