# Grill-Me — Frontier & Sokratik Stres Testi Protokolü (`/grill-me`)

> Kaynak sentezi (cerrahi aktarım, 0 yeni skill):
> - `aihero.dev/skills-grill-me` (Frontier Round Batching, Grillable vs Ungrillable, Stateless vs Stateful, Passivity Failure Mode, Plan Mode OFF, Dumb Zone / Model Tiering)
> - `Jekudy/grillme-skill` (Assumptions Ledger `verified`/`unverified`, Risks→Questions, 19 Analitik Lens matrisi, Coverage Check)
> - `robmitt/grill-me-skill` (2–4 somut seçenekli `AskUserQuestion` + kod tabanı önceliği)

---

## 1. Ne Zaman Tetiklenir? (4 Yüksek Kaldıraçlı Giriş Noktası)

| Giriş Noktası | Tetiklenme Koşulu | Sağladığı Artı Değer |
|---|---|---|
| **1. Plan / Mimari Öncesi** | `/grill-me`, *"beni sorgula"*, *"planı stres testine sok"*, gevşek özellik isteği | Kod yazılmadan gizli varsayımları ve kırılma noktalarını yakalar. |
| **2. `my-idea` → PRD Geçişi** | Fikir havuzundan fikir seçildiğinde (PRD/sprint öncesi) | Ham fikri 1–3 turda keskinleştirir; yanlış/şişkin kapsamı eler. |
| **3. `doc-coauthoring` Stage 1** | PRD / RFC / teknik spec için bağlam toplama | Rastgele 10 soru yerine önkoşullu **Frontier** soruları + `Coverage Check`. |
| **4. UI/UX Belirsizliği (`Ungrillable`)** | *"Tek uzun form mu, 3 sayfa mı? Nasıl hissettirmeli?"* | Sonsuz metin tartışmasını kesip hızlı prototip/wireframe tetikler. |

**Çalışma Prensibi:**
- **Plan Mode OFF:** Keşif sırasında hemen plan yazmaya koşma; önce karar ağacını çöz.
- **Kod Tabanı Önceliği:** Dosya/kod okuyarak yanıtlanabilecek soruyu kullanıcıya asla sorma; kendin araştır.
- **Stateless vs Stateful:**
  - *Stateless (`/grill-me`):* Kod dışı karar, fikir stres testi → dosya yazmaz, sadece netlik üretir.
  - *Stateful (`domain-modeling` / `doc-coauthoring`):* Repo kararları → `GLOSSARY.md` ve `docs/adr/` altına işlenir.

---

## 2. Soru Sorma Disiplini (`Frontier Round Batching`)

1. **Tek Tek Süründürme:** Varsayılan olarak, önkoşulları çözülmüş **tüm bağımsız soruları (`frontier`) tek turda** sor. Bir sonraki turun soruları, bu turun yanıtlarına göre üretilir.
   - *İstisna:* Kullanıcı tek tek isterse veya konu yüksek hassasiyetli kişisel kararsa 1 soru/tur moduna geç.
2. **Somut Seçenekler:** Evet/Hayır yerine `2–4` gerçekçi çoktan seçmeli seçenek + serbest yanıt (`AskUserQuestion` varsa onunla).
3. **Passivity Failure Mode Koruması:** Kullanıcı art arda *"katılıyorum / tamam"* diyorsa oturum başarısızdır. Çelişki veya örtük varsayım yakaladığında nazikçe itiraz et (`push back`) ve *"neden?"* yerine *"bunu böyle düşünmene ne sebep oluyor?"* diye sor.
4. **Model & Bağlam Hijyeni (`Dumb Zone`):** Uzun mülakatlarda bağlam şişip soru kalitesi düşer; kapsamı alt parçalara böl. Mülakat aşamasında en yetenekli modeli tercih et.

---

## 3. Dalga Arası Ara Özet (`Assumptions Ledger`)

Her turdan (dalgadan) sonra en fazla 10–12 satırlık kısa sentez ver:

- **Facts:** Kesinleşen kararlar (3–5 madde)
- **Assumptions Ledger:** `[verified]` vs `[unverified]` varsayımlar
- **Risks → Questions:** Her kritik riski bir sonraki turun somut sorusuna dönüştür

---

## 4. Analitik Lens Havuzu (Konuya Göre 2–3 Seç)

| Kategori | Lens | Tetikleyici Soru |
|---|---|---|
| **Strategic** | Negative space | *"X'ten hiç bahsetmedin — bilinçli mi?"* |
| | Stakeholders | *"Başka kimi etkiler; haberleri var mı?"* |
| | Rejected alternatives | *"Y'yi neden eledin — bilinçli mi, alışkanlık mı?"* |
| | Opportunity cost | *"Bunu yaparken neyi erteliyorsun?"* |
| | Confidence level | *"Bu kanıtlanmış veri mi, varsayım mı?"* |
| **Systemic** | Dependencies | *"X çökerse başka ne kırılır?"* |
| | Cascade effects | *"Bu B'ye yol açar; B neye yol açar?"* |
| | Horizon conflict | *"3 ay sonra bu karar hâlâ çalışır mı?"* |
| | Feedback loops | *"Bu döngüyü ne sınırlıyor?"* |
| **Psychological** | Whose desire | *"Kimse görmese yine de yapar mıydın?"* |
| | Avoidance | *"X'i kısa geçtin; seni zorlayan ne?"* |
| | Secondary gain | *"Sorun çözülürse ne kaybedersin?"* |
| | Fantasy vs plan | *"Yarın sabah ilk somut adım ne?"* |
| | Historical pattern | *"Benzer durum daha önce nasıl bitti?"* |
| **Devil's Advocate** | Pre-mortem | *"6 ay sonra başarısız oldu. En olası sebep?"* |
| | Inversion | *"Kesin batırmak için ne yapardın?"* |
| | Kill criterion | *"Hangi metrikte 'bırakıyoruz' dersin?"* |
| | Minimal version | *"80% değeri veren en küçük dilim hangisi?"* |
| | Laddering | *"X istiyorsun; X'in arkasındaki kök ihtiyaç ne?"* |

*Önerilen eşleşme:* Ürün/özellik → `Stakeholders, Minimal version, Kill criterion, Confidence level` · Mimari/kod → `Dependencies, Cascade effects, Horizon conflict, Minimal version` · Planlama → `Opportunity cost, Dependencies, Rejected alternatives` · Araştırma → `Negative space, Laddering, Confidence level`.

---

## 5. `Ungrillable` Kesme Kuralı & `Coverage Check`

- **Ungrillable Tetikleyici:** Görsel hissiyat, akış ergonomi veya "daha iyi hangisi?" gibi konuşarak çözülemeyen sorularda tartışmayı **durdur** → tek atılabilir prototip/wireframe yap, geri dön.
- **Coverage Check (Kapanış Öncesi Zorunlu):** Final özetinden önce sor:
  *"Ana dallar kapandı. Konuşmadığımız / atladığımız bir başlık var mı?"*
  - Seçenekler: `Hepsi kapsandı, özeti ver` · `Eksik konu var` · `Bir başlıkta derinleşelim`.

---

## 6. Final Özet Formatı

```markdown
## Netleşen Çerçeve: [konu]
- **Kesin Gerçekler:** [...]
- **Alınan Kararlar:** [...]
- **Varsayımlar (`verified` / `unverified`):** [...]
- **Riskler → Önlemler:** [...]
- **Açık / Prototip Gerektiren (`ungrillable`) Konular:** [...]
- **Sonraki Adım:** [`/plan` · `doc-coauthoring` · `domain-modeling` · prototip]
```
