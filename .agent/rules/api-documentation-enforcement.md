---
name: API Documentation Enforcement
description: Backend API değişikliklerinde docs/APIs altındaki dokümantasyonun güncellenmesini, Swagger/OpenAPI uyumunu, breaking change ve kalite kontrol kurallarını zorunlu kılar.
sinif: OLCULEBILIR
kapi:
  - yigin: "Backend / API dokümantasyonu"
    komut: "python .agent/skills/musgoku/scripts/check_api_docs.py"
son_gozden_gecirme: 2026-12-22
---

# API Dokümantasyonu Zorunluluğu

> API / endpoint / Edge Function barındıran tüm projelerde (Spring Boot, Next.js, Supabase Edge Functions, FastAPI/Flask, Express/Fastify/Hono, NestJS) geçerlidir. Salt statik frontend projelerinde kapsam dışıdır.
> Şablonlar, OpenAPI/Swagger örnekleri ve migration guide formatı: [api-doc-templates.md](../references/rules/api-doc-templates.md).

## 1. Dosya Yapısı
```
docs/APIs/
├── [module-name]-API-Docs.md          # küçük harfli, her modül için ayrı
├── unified-api-response-structure.md  # ortak yanıt zarfı
├── README.md
└── CHANGELOG.md
```
Dosya yoksa oluşturulur; atlanmaz.

## 2. Değişiklik Sırası (Koruyucu Güncelleme)
1. İlgili `docs/APIs/` dosyasını bul veya oluştur.
2. Kodu değiştir.
3. Aynı değişiklik içinde **yalnız değişen kısmı** koruyucu güncelle (mevcut detayları/örnekleri silme, tüm dosyayı yeniden yazma).
4. Doğrulama kapısını koş: `python .agent/skills/musgoku/scripts/check_api_docs.py`.

## 3. Zorunlu İçerik Sözleşmesi
- **Tarih damgası:** `YYYY-MM-DD`.
- **Metot kuralı (POST-Only mutasyon):** `GET /api/v1/...` veya fiil tabanlı `POST /api/v1/.../{id}/<action>`. **`PUT`, `DELETE`, `PATCH` yasaktır** (`check_api_docs.py` `E4`/`E5` kapısıyla reddeder).
- **Değişiklik açıklaması:** Ne/neden; soft-delete veya durum geçişinde hedef statü ve kaskad davranışı.
- **Auth & Eşzamanlılık:** Erişen roller, query/path parametreleri, varsa `Idempotency-Key` / `@Version`.
- **Örnekler:** Gerçek kodla uyumlu geçerli JSON request/response ve ortak yanıt zarfı (`status`, `message`, `timestamp`, `data`, `meta`). Silme/iptal/arşivlemede `reason`, `version` alanları.
- **Hata yanıtları:** `400`, `401`, `403`, `404`, **`409 Conflict`**, `500`.
- **OpenAPI 3.0 senkronu:** İstemciye dönen her alanın şeması tanımlı ve Markdown dokümanla senkron olur. UI/şema yolları (`/swagger-ui.html`, `/v3/api-docs`) ortam yapılandırmasından gelir; sabit gömülmez.
- **Breaking change & sürümleme:** Breaking change gizlenmez; deprecation bildirimi, migration guide ve major sürüm öneki (`/api/v2/`) zorunludur (bkz. [api-doc-templates.md](../references/rules/api-doc-templates.md)).

## 4. Kalite Kapısı & İhlal
- `check_api_docs.py` yeşil olmadan iş tamamlanmış sayılmaz ve commit onayı istenmez.
- Eksik doküman önce tamamlanır, kalıcı not gerekirse `knowledge-base.md`'ye işlenir.

## Proje Bazlı Ek Kurallar

> Global kurallar değiştirilmez; proje-özel kural yalnız bu başlık altına `### <Kural Başlığı>` olarak eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_
