---
name: Knowledge Base and Handoff Management
description: knowledge-base.md ve HANDOFF.md dosyalarının tek konumunu, içerik formatlarını, nelerin yazılıp nelerin yazılmayacağını ve kullanıcıya raporlama zorunluluğunu tanımlar.
sinif: OLCULEBILIR
son_gozden_gecirme: 2026-12-28
kapi:
  - yigin: "Bilgi Tabanı / knowledge-base.md doğrulama"
    komut: "python .agent/skills/musgoku/scripts/check_kb.py"
---

# 📚 Bilgi Tabanı ve Oturum Devri Yönetimi

## 0. İki dosya, iki iş — asla karıştırma

| Dosya | Tek konumu | Ne tutar | Ne tutmaz |
|---|---|---|---|
| `knowledge-base.md` | `<repo-kök>\knowledge-base.md` | Kalıcı hata çözümleri ve kalıcı kararlar | Oturum durumu, "sırada ne var" |
| `HANDOFF.md` | `<repo-kök>\HANDOFF.md` | Nerede kaldık, sıradaki iş, bu projede düşülen tuzaklar | Kararların gerekçesi |

Bu ayrım bozulursa aynı bilgi iki yerde yaşar ve biri bayatlar.
Karar gerekçesi `knowledge-base.md`'dedir; `HANDOFF.md` yalnız **yol gösterir.**

Bu iki dosya **repo kökü dışında hiçbir yere yazılmaz.**

---

## 1. `knowledge-base.md`

### Yazma kuralı

- Baştan sona **OKUMA.** Dosya büyüyebilir; token israfıdır. Aynı konuyu tekrar
  arıyorsan `grep`/`search` ile başlık satırlarına bak.
- ✅ Her kalıcı hata çözümü, karar, **öneri/sıra sapması (`override`)** ve **denetim/smoke/güvenlik bulgu onarımı (`finding-fix`)** dosya sonuna **append** edilir (en üste değil).
- ✅ **Kullanıcı Kararı Kaydı (Onaylı Tercihler):** Kullanıcının doğrudan belirttiği veya ajanın önerisi üzerine kullanıcının onayladığı proje/süreç kararları (kod değişikliği olmasa dahi) `Kaynak: Kullanıcı Onayı` etiketiyle `knowledge-base.md`'ye **append** edilir.
- ✅ **Öneri/Sıra Sapması (`override`):** Ajanın önerdiğinden farklı sıra, öncelik veya yaklaşım seçildiğinde (`1→2→3` yerine `3→1` vb.) `type=override · source=user` ile kaydedilir.
- ✅ **Dış Ajan Bulgusu (`external-agent`):** Başka bir AI kod ajanından gelen bulgunun kabul/eleme gerekçesi `source=external-agent` ile kaydedilir.
- Minor rötüş veya dokümantasyon typo'larında kayıt zorunlu değildir; `check_kb.py` **`E2`** hatasını bastırmak için **mevcut oturumun** `HANDOFF.md` diff'ine somut sebepli `[KB-NO-CHANGE: <somut sebep>]` yazılır (eski satırlar ve `gerekçe` placeholder'ı sayılmaz).
- Aynı hatayı/kararı ikinci kez bulursan **tekrar yazma**; kurala/skill'e terfi öner (`check_kb.py` `W4`).
- Vault'a hiçbir şey yazma.

### Zorunlu Mini Metadata Satırı

Her yeni `## <başlık> (YYYY-MM-DD)` kaydının hemen altına şu iki satır eklenir:

```markdown
- **Meta:** type=<fix|decision|override|finding-fix> · source=<user|agent|audit|external-agent> · scope=<project|global> · lock=<test|gate|none>
- **Kaynak:** <Kullanıcı Onayı | Ajan Analizi | /verify-sprint | /smoke-test | /check-security | Dış AI Ajan>
```

### 4 Kayıt Tipi Formatı

#### 1) Hata / Onarım kaydı (`type=fix`)

```markdown
## <kısa başlık> (YYYY-MM-DD)

- **Meta:** type=fix · source=<user|agent|audit|external-agent> · scope=<project|global> · lock=<test|gate|none>
- **Kaynak:** <Kullanıcı Bildirimi | Ajan Analizi | ...>

### Problem
<Neyi gördün: hata mesajı, ekran davranışı, build çıktısı>

### Root Cause
<Tek cümlede gerçek neden. "Zorunda kaldım" yazma — bu Root Cause değildir.>

### Solution
<Adım adım düzeltme. Kalıcı düzeltme ile geçici bandajı ayır.>

### Files Changed
- path/one
- path/two
```

#### 2) Karar kaydı (`type=decision`)

```markdown
## <karar adı> (YYYY-MM-DD)

- **Meta:** type=decision · source=<user|agent|audit|external-agent> · scope=<project|global> · lock=<test|gate|none>
- **Kaynak:** Kullanıcı Onayı | Ajan Analizi

### Karar
<Ne yapıldı, tek cümle>

### Karar Gerekçesi
<Sonraki oturumu etkileyen neden>

### Değerlendirilen Alternatifler
- <alternatif> — <somut neden seçilmedi>

### Files Changed
- path/one
```

#### 3) Öneri / Sıra / Yaklaşım Sapması (`type=override`)

```markdown
## <sapma başlığı> (YYYY-MM-DD)

- **Meta:** type=override · source=user · scope=<project|global> · lock=none
- **Kaynak:** Kullanıcı Onayı

### Ajan Önerisi
<Önerilen sıra, mimari veya yaklaşım>

### Kullanıcı Seçimi / Sırası
<Uygulanan gerçek sıra veya yaklaşım>

### Gerekçe
<Sonraki oturumda aynı öneriyi tekrarlamamak için temel neden>

### Değerlendirilen Alternatifler
- <ajanın önerdiği sıra/yaklaşım> — <neden seçilmedi>
```

#### 4) Denetim / Bulgu Onarımı (`type=finding-fix`)

```markdown
## <bulgu sınıfı / başlık> (YYYY-MM-DD)

- **Meta:** type=finding-fix · source=<audit|external-agent> · scope=<project|global> · lock=<test|gate|none>
- **Kaynak:** </verify-sprint | /verify-last | /smoke-test | /check-security | /verify-prd | Dış AI Ajan>

### Problem
<Tespit edilen bulgu, dosya/katman ve etki>

### Root Cause
<Bulgunun kök nedeni>

### Solution
<Uygulanan cerrahi onarım ve kalıcı kilit (test/gate)>

### QA Beklenti / Bulgu
Lock: `<test|gate|none>:<referans>` · Tekrar önleme: `<komut/kural>`
```

### Neler yazılmaz

| Yaz | Yazma |
|---|---|
| Kural doğuracak karar (enum, katman sınırı, kütüphane, convention) | O an için çözülen geçici düzeltme |
| Alternatifleri **değerlendirilmiş** seçim | "Zorunda kaldım" — bu bir Root Cause'dur |
| Gerekçesi sonraki oturumu etkileyecek karar | Dosya/fonksiyon adı gibi uygulama detayı |
| Aynı konuda ikinci kez ortaya çıkan hata | Günlük kayıt (`✅ X eklendi`, `🔍 debug log koydum`) |

Günlük kayıt terfi kanıtını yapay olarak şişirir ve dosyayı gürültüye çevirir.

### "Değerlendirilen Alternatifler" boş bırakılamaz

- Gerçekten düşündüysen → alternatif + **somut** gerekçe
- Düşünmediysen → `⚠️ Ajan bu alternatifi değerlendirmedi — <sebep>`
- Kaynakta tartışma yoksa → `Kaynakta tartışma yok, ajan uydurmadı`

---

## 2. `HANDOFF.md`

### Güncelleme zamanı

- Her görev/sürüm/slice bitiminde
- Oturum kapanırken
- Commit onayı **istenmeden hemen önce**

### Zorunlu bölümler

| Bölüm | İçerik |
|---|---|
| Başlık bloğu | Tarih, ajan adı, ilgili PRD/KB dosyası |
| §0 Önce bunu oku | Bu projede **gerçekten yaşanmış** tuzaklar, kural + somut neden + doğru yol |
| §1 Bu oturumda yapılanlar | Backend / frontend / dokümantasyon / test ayrık satırları |
| §2 Sağlık durumu | Kırılgan dosyalar, sahte geçen test riski, dikkat gerektiren noktalar |
| §3 Buradan devam et | Hemen koşturulacak doğrulama komutları + **numaralı** sıradaki işler |
| §4 Bu projede düşülen hatalar | Yeni ders/tuzak (yoksa "yeni yok") |
| §4 Bu projede alınan kararlar | Yeni karar başlığı + `knowledge-base.md` referansı (yoksa "yeni yok") |
| §6 Ortam bilgisi | Port, DB, test hesapları, komutlar — **yalnız gerçekten doğrulanmış** değerler |

### §3 Sıradaki iş — kuralları

- Her iş **numaralı** olur; önceki işin durumu açıkça yazılır.
- Her iş tek cümleyle yazılır ve **hemen başlanabilir** olmalıdır.
- **Eğer açık iş kalmadıysa bunu açıkça yaz:** `Açık iş yok — proje tamamlandı.`
  Boş bırakma, "belki bir şey vardır" deme.
- Sıra numarası olmayan "sıradaki iş" yazımı geçersiz sayılır.

### §0 tuzakları — yazım kuralı

- Yalnız **oturum sırasında bizzat karşılaşılan ve gözlenen** somut hatalar yazılır.
- Tahminle, "muhtemelen şöyle olur" diye tuzak **uydurulmaz.**
- Biçim: `| # | Kural | Somut neden / ne yaşandı | Doğru yol |`
- Bu bölüm `DEV_BRIEF.md` veya vault'un kopyası değildir; **yalnız bu proje.**

### Kalıcılık

Tarih, ajan adı ve ortam değerleri güncellenir. Silinen bir §0 maddesi ancak
o tuzak artık geçerli değilse ve gerekçesi yazılmışsa kaldırılır.

---

## 3. Şeffaf raporlama zorunluluğu

Bu güncellemeler arka planda gizli yapılamaz. Commit onayı istemeden **hemen önce**
yanıtta ayrı bir blok halinde göster:

```markdown
### 📝 OTURUM DEVİR & BİLGİ TABANI GÜNCELLEMESİ (HANDOFF & KB RAPORU)
- **Kullanıcı Test Rehberi:** [docs/KULLANICI_TEST_REHBERI.md güncellendi mi? Eklenen test senaryoları/adımları veya "Güncelleme gerekmedi (Minor rötüş / mevcut senaryolar geçerli)"]
- **Katman Bütünlüğü (Full-Stack Slice):** [5 Katman doğrulandı mı? (DB, View/RPC, API, UI, Admin/Giriş Formu) veya "Salt UI/İstemci (DB bağımlılığı yok)" veya "YARIM (Eksik: ...)"]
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
```

Bu blok gösterilmeden commit onayı istemek veya görevi "tamamlandı" ilan etmek
yasaktır.

### 3.1 Rapor Çıktı Tetikleme Politikası (Enable/Disable Mekanizması)

Rapor bloğunun ne zaman üretileceği token maliyeti ve bağlam optimizasyonu için
ayarlanabilir bir politika ile yönetilir. Ayrıntılı kılavuz: `readme-help.md`.

| # | Tetikleyici Durum | Varsayılan | Davranış |
|---|---|:---:|---|
| 1 | `REPORT_ON_CODE_CHANGES` (Ara kod yazımı/refactor) | ❌ `disabled` | Ara adımlarda rapor basılmaz (token tasarrufu) |
| 2 | `REPORT_ON_INTERMEDIATE_TESTS` (Ara test/build) | ❌ `disabled` | Yalnızca komutun gerçek çıktısı raporlanır |
| 3 | `REPORT_ON_CONVERSATION` (Soru-cevap/diyalog) | ❌ `disabled` | Yalnızca teknik diyalog yürütülür |
| 4 | `REPORT_ON_TASK_COMPLETION` (Görev bitimi & commit öncesi) | ✅ `enabled` | Tek seferlik şeffaf devir kanıtı basılır |
| 5 | `REPORT_ON_SESSION_CLOSE` (Oturum kapanışı/devri) | ✅ `enabled` | Oturum köprüsü için basılır |

> **Yapılandırma:** Kullanıcı bu ayarları `AGENTS.md` → `## Proje Bazlı Ek Kurallar`
> altında değiştirebilir. Belirtilmemişse varsayılan `[disabled, disabled, disabled, enabled, enabled]` geçerlidir.

---

## 4. Vault sınırı

Harici geliştirici hafızası (`<vault>`) salt okunurdur, **asla doğrudan yazılmaz.**

- `raw\` · `projects\` · `global\` · `sources\` · `entities\` ·
  `concepts\` · `profile\` · `log.md` — hepsi Kütüphaneci'nin katmanıdır.
- Karar dosyası yazma · oturum raporu bırakma · hiçbir wiki dosyasını düzenleme.
- Kütüphaneci senin proje kökündeki `knowledge-base.md` kayıtlarını okur ve kalıcı
  kararları ilgili arşiv katmanına **o** taşır.

---

## Proje Bazlı Ek Kurallar

> **Kural Ekleme ve Mükerrerlik İlkesi:**
> 1. Yukarıdaki global kurallar projeler arası standarttır ve değiştirilmez.
> 2. Projeye özgü bir istisna veya ek bilgi tabanı kuralı gerekirse, önce yukarıdaki global kurallarla mükerrerlik denetimi yapılır. Aynı konuyu karşılayan kural varsa eklenmez.
> 3. Yeni kural yalnızca bu başlığın altına `### <Kural Başlığı>` olarak eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_
