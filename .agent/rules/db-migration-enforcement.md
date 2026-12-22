---
name: Database Migration Enforcement
description: Veritabanı şema, tablo, kolon veya entity değişikliklerinde DB_MIGRATIONS.md dosyasının güncellenmesini, geriye uyumluluk ve rollback planını zorunlu kılar.
sinif: OLCULEBILIR
kapi:
  - yigin: "Backend / Veritabanı migration"
    komut: "python .agent/skills/musgoku/scripts/check_db_migrations.py"
son_gozden_gecirme: 2026-12-22
---

# Veritabanı Revizyon ve Migration Zorunluluğu

> Veritabanı / kalıcılık katmanı içeren tüm projelerde (SQL/NoSQL; Flyway, Liquibase, Prisma, Drizzle, Alembic, Supabase vb.) geçerlidir. Salt frontend projelerinde kapsam dışıdır.
> Şablon ve blok örneği: [db-migration-templates.md](../references/rules/db-migration-templates.md) · İlk kurulum: `.agent/templates/DB_MIGRATIONS.template.md`.

## 1. Tetikleyiciler & Dosya Konumu
- **Tetikleyici:** Tablo/koleksiyon/entity, kolon tipi/nullability/default, `DROP`/`DEPRECATE`, indeks/kısıt/`UNIQUE`/`FK`, enum, migration scripti, data migration/backfill, RPC/stored procedure veya RLS politikası değiştiğinde anında uygulanır.
- **Konum:** `<repo-kök>/DB_MIGRATIONS.md` (alternatif: `docs/database/DB_MIGRATIONS.md`). Append-only: eski revizyonlar silinmez, yeni blok `## 2. Revizyon Geçmişi` altına en üste eklenir. `## 1. Proje Veritabanı Özeti` içindeki son revizyon/tarih güncellenir.

## 2. Değişiklik Sırası (İkili Eşleme)
1. Etki analizi yap (etkilenen tablo/kolon, veri kaybı riski, `DEFAULT` gereksinimi).
2. Migration scriptini ve Entity/Model/DTO katmanını güncelle.
3. **`DB_MIGRATIONS.md` + `PROJECT_BRIEF.md` (Dual Mapping):** Yeni `[REV-YYYYMMDD-XX]` bloğunu ekle; `PROJECT_BRIEF.md` §4 ve frontmatter `database:` alanını eşzamanlı güncelle.
4. İkili kapıyı koş:
   ```bash
   python .agent/skills/musgoku/scripts/check_db_migrations.py
   python .agent/skills/musgoku/scripts/check_project_brief.py
   ```

## 3. Geriye Uyumluluk ve Güvenlik Değişmezleri (MUST)
- **Default'suz `NOT NULL` yasağı:** Dolu tabloya önce `NULL` izinli veya anlamlı `DEFAULT` ile kolon eklenir.
- **Expand / Contract:** Canlı kolon/tablo doğrudan silinemez veya yeniden adlandırılamaz (önce ekle + çift destekle + `@Deprecated`, sonraki sürümde kaldır).
- **Online indeksleme:** Büyük tablolarda `CONCURRENTLY` / `ONLINE` kullanılır.
- **Rollback şartı:** Her revizyon bloğu tersine çeviren DDL/DML komutunu taşır.
- **Soft-delete `UNIQUE` kısıtı:** Tam tablo `UNIQUE(email)` yasaktır.
  - PostgreSQL / SQL Server / SQLite / Prisma: Partial unique index (`WHERE status != 'DELETED'` veya `WHERE deleted_at IS NULL`).
  - MySQL / MariaDB (`NULL != NULL` nedeniyle): `deleted_token BIGINT NOT NULL DEFAULT 0` (aktif `0`, silinen `id`/epoch) ile `UNIQUE(email, deleted_token)`.
- **Kaskad soft-delete:** Seçenek A'da alt tabloya `deleted_by_parent BOOLEAN NOT NULL DEFAULT false` eklenir; Seçenek B'de aktif alt kayıt varken silme `409 Conflict` döner.

## 4. Kalite Kapısı (`check_db_migrations.py`)

| Kod | Tür | Açıklama |
|---|---|---|
| **E1** | Hata | DB bağımlılığı/model/migration var ama `DB_MIGRATIONS.md` yok. |
| **E2** | Hata | Diskteki migration scripti `DB_MIGRATIONS.md` içinde belgelenmemiş. |
| **E3** | Hata | `DB_MIGRATIONS.md` boş (<80 bayt) veya yetersiz. |
| **E4** | Hata | Git diff'te DB/migration değişti, `DB_MIGRATIONS.md` güncellenmedi. |
| **E5** | Hata | Git diff'te DB/migration değişti, `PROJECT_BRIEF.md` güncellenmedi (Dual Mapping). |
| **W1–W4** | Uyarı | Eksik entity referansı, standart dışı `### [REV-...]` başlığı, legacy baseline, çoklu dosya. |

- **Brownfield baseline:** Kural öncesi eski migration'lar için başlıkta `Başlangıç / Baseline: 001..045` beyanı yeterlidir; yeni/değişen her migration tek tek belgelenir.
- **İhlal:** `DB_MIGRATIONS.md` eksikse iş tamamlanmış sayılamaz; commit onayı istenmez.

## Proje Bazlı Ek Kurallar

> Global kurallar değiştirilmez; proje-özel kural yalnız bu başlık altına `### <Kural Başlığı>` olarak eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_
