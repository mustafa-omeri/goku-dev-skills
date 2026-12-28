# knowledge-base.md Şablonu

> Bu dosya **yalnız repo kökünde** tutulur. Kurallar:
> `.agent/rules/knowledge-base-management.md`
>
> ⛔ Ajan bu dosyayı baştan sona **okumaz** (append yazar). Arama yapacaksa
> başlık satırlarına göz atar.

---

## Kullanım

Her kalıcı hata/onarım, karar, kullanıcı öneri/sıra sapması (`override`) ve denetim/smoke/güvenlik bulgu onarımı (`finding-fix`) için aşağıdaki 4 şablondan uygun olanı eklenir. Yeni kayıt **dosya sonuna append edilir** (en üste değil). Minor rötüşlerde `[KB-NO-CHANGE: gerekçe]` kullanılabilir.

### Zorunlu mini metadata

```markdown
- **Meta:** type=<fix|decision|override|finding-fix> · source=<user|agent|audit|external-agent> · scope=<project|global> · lock=<test|gate|none>
- **Kaynak:** <Kullanıcı Onayı | Ajan Analizi | /verify-sprint | /smoke-test | /check-security | Dış AI Ajan>
```

### 1. Hata / Onarım kaydı (`type=fix`)

```markdown
## <kısa başlık> (YYYY-MM-DD)

- **Meta:** type=fix · source=<user|agent|audit|external-agent> · scope=<project|global> · lock=<test|gate|none>
- **Kaynak:** <Kullanıcı Bildirimi | Ajan Analizi>

### Problem
<Neyi gördün: hata mesajı, ekran davranışı, build çıktısı>

### Root Cause
<Tek cümlede gerçek neden>

### Solution
<Kalıcı düzeltme. Geçici bandajı ayrı satırda belirt.>

### Files Changed
- path/one
```

### 2. Karar kaydı (`type=decision`)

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

### 3. Öneri / Sıra / Yaklaşım Sapması (`type=override`)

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

### 4. Bulgu Onarımı (`type=finding-fix`)

```markdown
## <bulgu sınıfı / başlık> (YYYY-MM-DD)

- **Meta:** type=finding-fix · source=<audit|external-agent> · scope=<project|global> · lock=<test|gate|none>
- **Kaynak:** </verify-sprint | /verify-last | /smoke-test | /check-security | /verify-prd | Dış AI Ajan>

### Problem
<Tespit edilen bulgu, dosya/katman ve etki>

### Root Cause
<Bulgunun kök nedeni>

### Solution
<Cerrahi onarım ve kalıcı kilit (test/gate)>

### QA Beklenti / Bulgu
Lock: `<test|gate|none>:<referans>` · Tekrar önleme: `<komut/kural>`
```

---

## Sınırlar

| Yaz | Yazma |
|---|---|
| Kural doğuracak karar | O an için çözülen geçici düzeltme |
| Alternatifleri **değerlendirilmiş** seçim | "Zorunda kaldım" — bu bir Root Cause'dur |
| Sonraki oturumu etkileyen gerekçe | Dosya/fonksiyon adı gibi uygulama detayı |
| İkinci kez ortaya çıkan hata | Günlük kayıt (`✅ eklendi`, `debug log koydum`) |

**"Değerlendirilen Alternatifler" boş bırakılamaz:**

- Düşündüysen → alternatif + somut gerekçe
- Düşünmediysen → `⚠️ Ajan bu alternatifi değerlendirmedi — <sebep>`
- Kaynakta tartışma yoksa → `Kaynakta tartışma yok, ajan uydurmadı`

---

## Kayıt örneği

_(Aşağıdaki örnek silinebilir.)_

## Vite derlemesi TS6133 ile kırıldı (2026-01-15)

### Problem
Production build `tsc -b && vite build` Exit Code 2 ile sonlandı.
Hata `TS6133: 'X' is declared but its value is never read` idi.

### Root Cause
Refactoring sırasında kullanılmayan değişken import'u kaldırılmamıştı.
`tsc --noEmit` çalıştırılmadığı için hata teslimden önce görülmedi.

### Solution
Kullanılmayan değişken ve import kaldırıldı. Bundan sonra "bitti" demeden
önce `npx tsc --noEmit` zorunlu kapı olarak eklendi.

### Files Changed
- src/features/<feature>/components/<Component>.tsx

---

## Bu dosyada olmaması gerekenler

- Oturum durumu, "sıradaki iş" → `HANDOFF.md`
- Vault kararları, proje mimarisi → `<vault>\projects\<slug>\`
- Şifre, belirteç, kişisel veri