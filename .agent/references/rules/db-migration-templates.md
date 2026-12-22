# Veritabanı Migration Revizyon Bloğu Şablonu (Referans)

> Bu dosya `db-migration-enforcement.md` kuralının talep üzerine (on-demand) okunan şablon örneğidir.
> İlk kurulumda doğrudan `.agent/templates/DB_MIGRATIONS.template.md` şablonu kopyalanır.

## Zorunlu Revizyon Bloğu Formatı

```markdown
### [REV-YYYYMMDD-XX] <Kısa Başlık / Revizyon Özeti>
- **Tarih:** YYYY-MM-DD
- **Yazar / Ajan:** [Ajan veya Geliştirici Adı]
- **İşlem Türü:** [CREATE_TABLE | ADD_COLUMN | ALTER_COLUMN | DROP_COLUMN | ADD_INDEX | ADD_CONSTRAINT | DATA_MIGRATION]
- **İlgili Tablo(lar):** `tablo_adi`
- **Etkilenen Entity / Model Sınıfı:** `com.example.entity.User`
- **Migration Dosyası / Script:** `src/main/resources/db/migration/V1_2__add_status.sql`

#### Değişiklik Detay Tablosu
| Tablo | Kolon / İndeks | İşlem Türü | Eski Tip / Durum | Yeni Tip / Durum | Nullable | Default | Açıklama |
|---|---|---|---|---|---|---|---|
| `users` | `status` | ADD | - | `VARCHAR(32)` | Hayır | `'ACTIVE'` | Hesap durum bayrağı |

#### Geriye Uyumluluk ve Breaking Change Analizi
- **Mevcut Veriye Etkisi:** Mevcut kayıtlara 'ACTIVE' değeri atanacaktır, kesinti riski yoktur.
- **Breaking Change Var mı?:** Hayır.
- **Veri Dönüştürme / Backfill Gereksinimi:** Gerekmiyor.

#### Geri Alma (Rollback) Planı
```sql
ALTER TABLE users DROP COLUMN status;
```
```
