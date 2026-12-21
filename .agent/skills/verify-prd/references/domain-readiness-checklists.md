# `/verify-prd` Referans: Domain Hazırlık Kontrol Listeleri (Sığ Madde Zenginleştirme)

> Bu referans, `/verify-prd` Aşama 3.5 içinde `verify_prd_auditor.py` tarafından `SHALLOW_SPEC_NEEDS_ENRICHMENT` olarak işaretlenen tek satırlık / sığ açık maddeleri (örn. *"Login eklenecek"*) **proje vizyonuna ve ölçeğine uygun** UI/UX, feature ve altyapı alt-maddelerine dönüştürmek için kullanılır.
>
> **Kapsam Sınırı:** Yalnız mevcut PRD / `HANDOFF.md` / `KANBAN.md` açık listesinde yer alan maddeleri derinleştir. Projede istenmemiş yeni ürünler uydurma; çok boyutlu 6 şapkalı ürün stratejisi gerekiyorsa `/feature-architect` çalıştır.

---

## 1. Kimlik Doğrulama (`auth` — Login, Register, Oturum, Şifre)

Tetikleyici: `login`, `giriş`, `kayıt`, `register`, `signup`, `auth`, `oturum`, `şifre`, `parola`.

| Kontrol Kodu | Eksikse Sorulacak / Eklenecek Alt Gereksinim | UI/UX / Altyapı Notu |
|---|---|---|
| `password_policy` | Minimum uzunluk, karmaşıklık kuralı, güvenli hash (`argon2`/`bcrypt`), zayıf şifre reddi | Şifre göster/gizle ikonu + anlık güç göstergesi |
| `forgot_password_reset` | "Şifremi unuttum" akışı, tek kullanımlık + süreli reset token, başarı/hata dönüşü | `/forgot-password` & `/reset-password` ekranları + token süresi doldu mesajı |
| `email_and_username_login` | Tek giriş alanında e-posta **ve/veya** kullanıcı adı desteği (`identifier`), normalizasyon (lowercase/trim) | Proje vizyonu yalnız e-posta ise bunu açıkça karara bağla |
| `smtp_or_mail_provider` | Doğrulama ve şifre sıfırlama e-postaları için SMTP veya servis sağlayıcı (`Resend`, `SES`, `Postmark`, `SendGrid`, `Nodemailer`) + ortam değişkenleri | Geliştirme (local log/Mailpit) vs üretim (SMTP/SPF/DKIM) ayrımı |
| `rate_limiting` | Giriş, kayıt ve reset uç noktalarında rate-limit / brute-force kilitleme (`429`) | Kullanıcı hesap varlığını sızdırmayan genel hata mesajı (anti-enumeration) |
| `session_or_token_lifecycle` | Session/JWT TTL, refresh token rotasyonu, güvenli cookie (`HttpOnly`/`Secure`/`SameSite`), logout ve iptal | Oturum süresi dolduğunda mevcut rotayı koruyarak yeniden giriş |
| `auth_ui_states_and_errors` | Loading/skeleton, inline validasyon, boş durum, sunucu hatası, 375px mobil uyum, `autocomplete` ve klavye/a11y | Submit sırasında çift tıklama koruması (`disabled` + spinner) |

---

## 2. Ödeme & Abonelik (`payment`)

Tetikleyici: `ödeme`, `payment`, `checkout`, `fatura`, `invoice`, `abonelik`, `subscription`, `stripe`, `iyzico`.

| Kontrol Kodu | Alt Gereksinim |
|---|---|
| `idempotency` | Çift tahsilatı önleyen `Idempotency-Key` ve benzersiz sipariş referansı |
| `webhook_verification` | Sağlayıcı webhook imza doğrulaması ve replay koruması |
| `refund_cancel_flow` | İptal, iade, başarısız ödeme ve beklemede (pending) durum makinesi |
| `receipt_invoice` | Makbuz/fatura kaydı, e-posta gönderimi ve kullanıcı geçmiş ekranı |
| `error_recovery_ui` | Kart reddi, zaman aşımı ve tekrar dene akışı + net kullanıcı mesajı |

---

## 3. Dosya & Medya Yükleme (`upload`)

Tetikleyici: `yükle`, `upload`, `dosya`, `görsel`, `avatar`, `attachment`, `ek dosya`.

| Kontrol Kodu | Alt Gereksinim |
|---|---|
| `mime_size_validation` | İzin verilen MIME/uzantı listesi (sunucu + istemci) ve maksimum dosya boyutu |
| `storage_and_access_control` | Depolama hedefi (S3/Supabase Storage/local), imzalı URL, sahiplik/RBAC kontrolü |
| `progress_and_error_ui` | Yükleme ilerleme göstergesi, önizleme, boyut/format hatası ve iptal |
| `orphan_cleanup` | Silinen/yarım kalan yüklemelerin temizliği ve güvenli dosya adı üretimi |

---

## 4. Bildirim & E-posta Gönderimi (`notification`)

Tetikleyici: `bildirim`, `notification`, `sms`, `push`, `mail gönder`, `e-posta gönder`, `newsletter`.

| Kontrol Kodu | Alt Gereksinim |
|---|---|
| `provider_smtp_config` | Kanal sağlayıcısı (SMTP/Resend/SES/FCM/Twilio), secret yönetimi ve sağlık kontrolü |
| `user_preferences` | Kullanıcının kanal bazlı açma/kapatma ve abonelikten çıkma (opt-out) tercihi |
| `retry_queue` | Başarısız gönderimlerde retry/backoff, dead-letter kaydı ve gönderim logu (outbox) |
| `template_i18n` | Şablon yönetimi, değişken doğrulama ve çoklu dil (i18n) desteği |

---

## 5. Önerilen Revize Çıktı Formatı

Bir madde `SHALLOW_SPEC_NEEDS_ENRICHMENT` döndüğünde **mevcut dosyayı doğrudan ezmek yerine** onay için şu kısa taslak sunulur:

```markdown
- **Ham Madde:** `[ID]` — *"[orijinal kısa madde]"* (`kaynak`)
- **Eksik Kritik Boyutlar (`domain`):** `boyut_1`, `boyut_2`, ...
- **Proje Vizyonuna Uygun Önerilen Revizyon:**
  - Feature: ...
  - UI/UX: ...
  - Altyapı / Bağımlılık (SMTP, env, migration, rate-limit vb.): ...
  - Doğrulama / Kabul Kriteri (Gherkin/Test): ...
- **Onay Sonrası:** PRD + `HANDOFF.md` §3 + `KANBAN.md` kartına işlenir (derin ürün konseyi gerekiyorsa `/feature-architect`).
```
