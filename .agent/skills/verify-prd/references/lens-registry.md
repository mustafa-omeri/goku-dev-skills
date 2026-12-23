# Mercek Kaydı (Lens Registry) — Yakınsayan Güvence Döngüsü

> `assurance_ledger.py` madde ID'lerini (`L1.01`..`L7.xx`) doğrudan bu dosyadan okur (tek kaynak).
> Bug retro sonucunda yeni madde eklendiğinde `assurance_ledger.py plan` yalnız o yeni maddeyi delta olarak kuyruğa alır.
> `domain:` etiketleri SecondBrain `qa-ogrenme-motoru` alanlarıyla hizalıdır (`auth-login`, `rbac-tenant`, `crud-form`, `list-pagination`, `api-mutation`, `ui-ux-states`, `realtime-ws`, `media-upload`, `payment-webhook`, `public-seo-bot`).

<!-- lens-registry-version: 2026-12-23 -->

## L1 — Şartname Uyumu & Phantom Done (`verify_prd_auditor.py`)
- **L1.01** [domain:crud-form] 5 katmanlı dikey dilim eksiksiz (DB/şema → backend/RPC → istemci API/tip → UI → giriş formu/döngü kapanışı).
- **L1.02** [domain:api-mutation] Mock/hardcoded dizi, ölü buton, yetim bileşen veya yalnız `localStorage` kalıcılığı yok.
- **L1.03** [domain:crud-form] PRD `FR-*` / `AC-*` gereksinimlerinin kod ve test izlenebilirliği tam; sahte-bitti kart yok.
- **L1.04** [domain:ui-ux-states] `docs/KULLANICI_TEST_REHBERI.md` kritik akış adımlarını içeriyor.

## L2 — Niyet Uyumu: Eksik / Yetersiz / Yanlış (`docs/USER_INTENT.md`)
- **L2.01** [domain:crud-form] `USER_INTENT.md` §1 ana hedeflerinin tamamı canlı kodda ve kullanıcı akışında karşılanıyor; eksik yapı yok.
- **L2.02** [domain:crud-form] Var olan yapı talebi tam karşılıyor mu (yetersiz/sığ uygulama, yarım akış, eksik edge-case var mı)?
- **L2.03** [domain:api-mutation] Var olan yapı yanlış problemi çözüyor veya §2 kırmızı çizgiler / §3 istenmeyenler ile çelişiyor mu?
- **L2.04** [domain:ui-ux-states] §5 Hold/Ignore tablosundaki bilinçli reddedilen maddeler yanlışlıkla yeniden açılmıyor.

## L3 — Hata Modu & Gizli Bug (FMEA Kataloğu)
- **L3.01** [domain:crud-form] Sınır ve geçersiz girdi: min/max, boş string, unicode, negatif/sıfır, beklenmeyen tip/enum değerleri.
- **L3.02** [domain:api-mutation] Hata yolu ve kısmi başarısızlık: rollback/telafi, yarı yazılmış kayıt, kullanıcıya anlaşılır hata.
- **L3.03** [domain:api-mutation] Eşzamanlılık, çift tıklama ve idempotency: yarış durumu, duplicate submit, `Idempotency-Key` / optimistic lock.
- **L3.04** [domain:api-mutation] Retry ve timeout: sonsuz döngü yok, backoff/deadline tanımlı, idempotent olmayan işlem körü körüne retry edilmiyor.
- **L3.05** [domain:crud-form] Tarih, saat ve saat dilimi: UTC/yerel dönüşüm, yaz saati, ay sonu/artık yıl, sıralama/filtre sınırları.
- **L3.06** [domain:rbac-tenant] Yetki ve tenant sızıntısı: başka kullanıcının/şirketin verisine ID tahminle erişim (IDOR), eksik RLS veya rol kontrolü.
- **L3.07** [domain:list-pagination] Boş, null ve büyük veri: `undefined`/null dereference, 0 kayıt ve 10k+ kayıt davranışı, pagination.
- **L3.08** [domain:payment-webhook] Dış servis kesintisi ve webhook: 4xx/5xx/ağ kopması, imza doğrulama, tekrar gelen event (replay).
- **L3.09** [domain:crud-form] Migration ve geriye uyumluluk: eski şema/istemci ile geçiş, nullable kolon, veri kayıpsız geri dönüş.
- **L3.10** [domain:realtime-ws] Önbellek bayatlığı ve canlı senkron: mutasyon sonrası `invalidateQueries`/cache evict, reconnect/offline toparlanma.
- **L3.11** [domain:list-pagination] Kaynak limiti ve performans: döngü içi DB/API çağrısı (N+1), bellek/dosya boyutu limiti, eksik indeks.
- **L3.12** [domain:ui-ux-states] Gözlemlenebilirlik: hata sessizce yutulmuyor (`catch {}`), secret/PII loglanmıyor, teşhis edilebilir bağlam var.
- **L3.13** [domain:crud-form] Geri alınamaz işlem korumaları: silme/sıfırlama/toplu işlemde onay, soft-delete tutarlılığı, path/URL güvenliği.

## L4 — Güvenlik & Yetki (`security-audit`)
- **L4.01** [domain:auth-login] Kimlik doğrulama, oturum/token ömrü, rate-limit ve brute-force korumaları yerinde.
- **L4.02** [domain:rbac-tenant] Her mutasyon ve okuma ucunda server-side yetkilendirme ve kaynak sahipliği doğrulanıyor.
- **L4.03** [domain:media-upload] Girdi temizleme, injection (SQL/XSS/komut/path traversal), dosya MIME/boyut ve secret sızıntı taraması temiz.

## L5 — Rakip / Sınıf Kıyası (Hold Filtreli)
- **L5.01** [domain:crud-form] Aynı sınıftaki referans çözümlere göre temel beklenti (table-stakes) eksikleri listelenmiş; §5 Hold/Ignore maddeleri elenmiş.
- **L5.02** [domain:ui-ux-states] Ürünün farklılaştığı çekirdek değer akışında sürtünme veya zayıf nokta yok; kanıtlanmamış üstünlük iddiası yok.

## L6 — Operasyon & Prod Hazırlığı (`prelaunch-audit`)
- **L6.01** [domain:public-seo-bot] Env/config doğrulama, fail-closed varsayılanlar, health check ve rollback adımları tanımlı.
- **L6.02** [domain:public-seo-bot] Yasal/gizlilik (KVKK/GDPR) ve public uçlarda SEO/bot güvenliği doğrulanmış.

## L7 — UX Durumları (`ui-ux-pro-max`)
- **L7.01** [domain:ui-ux-states] Loading (skeleton, Zero-CLS), empty, error ve success durumları tüm ekranlarda tam.
- **L7.02** [domain:ui-ux-states] 375px mobil uyum, klavye navigasyonu, kontrast (WCAG AA) ve i18n eksiksiz.

---

## Gözden Geçiren Alt Ajan Prompt Şablonu (Temiz Bağlam)

**Verilecek girdiler:**
- Yüzey ID'si, risk katmanı (Tier) ve incelenecek dosya yolları.
- Atanan mercek maddeleri (yalnız kuyruktaki `item_id` listesi).
- `docs/USER_INTENT.md` (özellikle §1–§3 ve §5 Hold/Ignore).
- Defterdeki `KNOWN` / `WAIVED` / `HOLD` parmak izleri (aynı maddeyi tekrar raporlamaması için).

**Verilmeyecek girdiler:**
- Üreticinin "bence tamam" özeti veya beklenen sonuç ipucu.
- Önceki koşunun reddedilmiş/tartışılmış sohbet geçmişi.

**Çıktı sözleşmesi (kırpmasız JSON):**
```json
{
  "cells": [
    {"surface": "FLOW-AUTH", "item": "L3.03", "result": "clean|finding|na"}
  ],
  "findings": [
    {
      "class": "api-mutation/double-submit",
      "item": "L3.03",
      "severity": "CRITICAL|HIGH|MEDIUM|LOW",
      "location": "src/pay/form.tsx:42",
      "excerpt": "const onSubmit = () => api.post('/pay', data);",
      "summary": "Mutasyon idempotency anahtarı göndermiyor ve buton pending kilitlenmiyor."
    }
  ]
}
```
> Her bulgu için en az 2 satır dosyada doğrulanır; doğrulanmayan kayıt `[KANITSIZ]` sayılır ve deftere girmez.
