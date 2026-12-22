# API Dokümantasyonu — Şablon ve Örnekler (Referans)

> Bu dosya `api-documentation-enforcement.md` kuralının talep üzerine (on-demand) okunan şablon ve örnek deposudur.
> Bağlayıcı kurallar ve kapı kodları için ana kural dosyasını esas al.

## 1. Koruyucu Güncelleme & Modül Dokümanı Şablonu

````markdown
# <Module Name> API Documentation

## Son Değişiklikler

### <N>. <Endpoint/Feature Adı>

**Tarih:** YYYY-MM-DD
**Endpoint:** `POST /api/v1/<module>/<path>/<action>`

[Açıklama]

**Authorization:** ROL1, ROL2
**Query Parameters:**
- `param1` (optional): Açıklama
- `param2` (required): Açıklama

**Request Body:**
```json
{ "field1": "value1" }
```

**Response:**
```json
{
  "status": "success",
  "message": "İşlem başarılı",
  "timestamp": "...",
  "data": { },
  "meta": { }
}
```

**Error Responses:**
- 400: Doğrulama hatası
- 401: Unauthorized
- 403: Forbidden
- 404: Bulunamadı
- 409: Conflict (çakışma / aktif alt kayıt)
- 500: Sunucu hatası

## Overview
[Modül hakkında genel açıklama]

## Base URL
- Development: `<geliştirme adresi>`
- Production: `<üretim adresi>`

## Authentication
```
Authorization: Bearer <token>
```

## Endpoints
[Detaylı endpoint listesi]
````

## 2. OpenAPI / Swagger Örnekleri (Java / Spring Boot)

```java
@Tag(name = "<Module> Management", description = "...")

@Operation(summary = "...", description = "... rol kısıtı dahil")
@ApiResponses(value = {
    @ApiResponse(responseCode = "200", description = "..."),
    @ApiResponse(responseCode = "400", description = "Geçersiz parametre"),
    @ApiResponse(responseCode = "401", description = "Unauthorized"),
    @ApiResponse(responseCode = "403", description = "Forbidden"),
    @ApiResponse(responseCode = "409", description = "Conflict")
})
```

> Diğer yığınlarda (FastAPI, NestJS, Hono, Next.js) eşdeğer OpenAPI 3.0 şema üreticisi kullanılır.
> Swagger UI / şema yolları (`/swagger-ui.html`, `/v3/api-docs`) ortam yapılandırmasından gelir; sabit yazılmaz.

## 3. Breaking Change & Migration Guide Şablonu

````markdown
### <Endpoint Adı> - DEPRECATED

**Tarih:** YYYY-MM-DD
**Durum:** ⚠️ DEPRECATED — Bu endpoint YYYY-MM-DD tarihinde kaldırılacaktır.
**Yeni Endpoint:** `POST /api/v1/new-path`

## Migration Guide: <Feature Name>
**Tarih:** YYYY-MM-DD

1. **Endpoint:** Eski `POST /api/v1/old-endpoint` → Yeni `POST /api/v1/new-endpoint`
2. **Request Body:** `{ "oldField": "value" }` → `{ "newField": "value" }`
3. **Response:** `{ "oldResponse": "value" }` → `{ "newResponse": "value" }`
4. **Zaman Çizelgesi:** Deprecation Date `YYYY-MM-DD` · Removal Date `YYYY-MM-DD` (en az 3 ay sonra)
````

## 4. Detaylı Kontrol Listesi
- **Dokümantasyon:** Tarih, doğru endpoint (`POST`-only mutasyon), Authorization, geçerli JSON request/response, yeni alan açıklamaları, breaking change & migration guide.
- **Kod:** OpenAPI/Swagger annotation'ları güncel, yanıt tipleri uyumlu, hata yönetimi dokümante.
- **Test:** Test senaryoları ve entegrasyon testleri yanıt zarfını doğruluyor.
