# USER_INTENT.md — {{PROJE_ADI}} ("Ben Ne İstiyorum?")

> **Amaç:** Kullanıcının bu projeden ne beklediğini tek yerde, yaşayan ve güncellenebilir şekilde tutmak.
> **Bağlı SSOT:** Second Brain `profile/owner-intent.md` · [`PRODUCT.md`](../PRODUCT.md) · [`PROJECT_BRIEF.md`](../PROJECT_BRIEF.md)
> **Son Güncelleme:** {{TARIH}}

## 1. Ana Hedef
- [Projenin çözdüğü temel problem ve beklenen değer]
- [Ölçülebilir başarı kriteri 1]
- [Ölçülebilir başarı kriteri 2]

## 2. Kırmızı Çizgiler (Değişmez İlkeler)
- **Doğrulamadan "bitti" deme:** Komut/test çıktısı yoksa iddia geçersizdir.
- **Açık bulgu bırakmama:** Denetimde çıkan ve repo içinde çözülebilir her bulgu kapatılır; kullanıcı kararıyla ertelenenler §5 Hold/Ignore tablosuna yazılır.
- **Sıfır-sızıntı & onay kilidi:** Gizli sırlar koda/rapora yazılmaz; onaysız commit/push veya yıkıcı işlem yapılmaz.

## 3. İstenmeyenler (Anti-Goals)
- [Projede kasıtlı olarak istenmeyen özellik, karmaşıklık veya tasarım yönü]

## 4. Güncelleme Protokolü
- Kullanıcı yeni hedef, öncelik, kısıt veya memnuniyetsizlik belirttiğinde bu dosya aynı oturumda güncellenir (`Son Güncelleme` tarihi + ilgili madde).
- `/verify-prd`, `/assure`, `/verify-sprint` ve `/denetci` oturumlarında bu hedeflere göre sapma kontrolü yapılır.

## 5. Hold / Ignore (Bilinçli Reddedilenler)
> Rakip kıyaslamasında (L5) veya denetimde önerilen ancak bilinçli olarak istenmeyen maddeler. Buradaki ID'ler sonraki taramalarda tekrar bulgu olarak açılmaz.

| ID | Öneri | Karar (`HOLD`/`IGNORE`) | Gerekçe | Tarih | Yeniden değerlendirme |
|---|---|---|---|---|---|
| HOLD-001 | [Örnek rakip özelliği] | HOLD | [Neden istenmiyor] | {{TARIH}} | [Major sürüm / ihtiyaç] |

## 6. Kritik Akışlar & Risk Katmanı (Tier-1: para / veri / auth / yasal)
> `assurance_ledger.py init` bu tabloyu okuyarak yüzeyleri Tier-1 / Tier-2 / Tier-3 olarak sınıflandırır.

| Akış / Yüzey ID | Tier | Risk Gerekçesi | Dosya / Dizin Glob'ları |
|---|---|---|---|
| FLOW-AUTH | 1 | Kimlik doğrulama ve yetki sınırı | `src/auth/**`, `src/middleware/**` |
| FLOW-CORE | 2 | Ana kullanıcı akışı | `src/**` |
