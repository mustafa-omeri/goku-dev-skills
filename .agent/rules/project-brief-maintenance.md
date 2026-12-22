---
name: Project Brief Maintenance & Architecture Synchronization
description: Projenin canlı mimari ve teknoloji özetini (PROJECT_BRIEF.md) taze tutar; bağımlılık, DB ve karar değişikliklerinde senkronizasyonu zorunlu kılar.
sinif: OLCULEBILIR
kapi:
  - yigin: "Proje Mimarisi / Canlı Brief"
    komut: "python .agent/skills/musgoku/scripts/check_project_brief.py"
son_gozden_gecirme: 2026-12-22
---

# Canlı Proje Özeti ve Mimari Senkronizasyon (`PROJECT_BRIEF.md`)

> Tüm projelerde (frontend, backend, fullstack, CLI) geçerlidir.
> Konum: `<repo-kök>/PROJECT_BRIEF.md` (ilk kurulum: `.agent/templates/PROJECT_BRIEF.template.md`). `delivery.py` bu dosyayı ezmez.

## 1. Güncelleme Tetikleyicileri (6 Koşul)

| # | Koşul | Güncellenecek Bölüm |
|---|---|---|
| **1** | Bağımlılık / stack değişikliği (`package.json`, `pom.xml`, `requirements.txt`, major sürüm) | Frontmatter `frameworks:` + `§1 Teknoloji Yığını` |
| **2** | DB şeması / migration / RLS / enum / Prisma entity | Frontmatter `database:` + `§4 Veritabanı Modeli` |
| **3** | Altyapı / Edge Function (`Dockerfile`, `docker-compose.yml`, `supabase/functions/**`) | `§1 Altyapı` + `§2 Dizin Ağacı` |
| **4** | Kalıcı mimari karar (ADR), `knowledge-base.md` veya yeni doküman referansı | Frontmatter `related_docs:`/`depends_on:` + `§3` |
| **5** | Yeni modül / çekirdek servis / worker dizini | `§2 Dizin Ağacı & Modül Sorumlulukları` |
| **6** | Dev/Build/Test komutu, giriş noktası veya `.env.example` anahtarı (sır değeri yazılmaz) | `§2.1 Komut Haritası & Giriş Noktaları` |

## 2. Ne Zaman Güncellenmez? (Görev Paylaşımı)
- `PROJECT_BRIEF.md` bir Changelog veya Sprint Task listesi değildir; sıradan UI bileşeni, yardımcı fonksiyon, test veya bug fix için değiştirilmez.
- İş mantığı/hata/karar → `knowledge-base.md` · Canlı durum/işler → `HANDOFF.md` · Manuel test → `docs/KULLANICI_TEST_REHBERI.md` · İnteraktif playbook → `docs/kullanici-rehberi.html`.
- **Sahte "Stabil" Beyanı Yasağı:** Git diff'te manifest, infra/worker veya DB migration değişmişken devir raporunda `PROJECT_BRIEF.md: Değişiklik yok` demek kural ihlalidir.

## 3. Deterministik Kapı (`check_project_brief.py`)

| Kod | Tür | Açıklama |
|---|---|---|
| **E1** | Hata | Kökte `PROJECT_BRIEF.md` yok. |
| **E2** | Hata | Bozuk frontmatter veya eksik zorunlu alan (`title`, `type: project-brief`, `primary_language`). |
| **E3** | Hata | Manifest değişti, `PROJECT_BRIEF.md` güncellenmedi. |
| **E4** | Hata | DB/migration/model değişti, `PROJECT_BRIEF.md` güncellenmedi. |
| **E5** | Hata | `related_docs` içinde kırık dosya bağlantısı. |
| **E6** | Hata | Edge Function / `.env.example` / altyapı dosyası değişti, `PROJECT_BRIEF.md` güncellenmedi. |
| **E7** | Hata | Doldurulmamış şablon yer tutucusu (`[PROJE_ADI]`, `[YYYY-MM-DD]`). |
| **E8** | Hata | Gizli anahtar sızıntısı (`sk-...`, `ghp_...`, `AKIA...`). |
| **W1–W2** | Uyarı | Güncellenmemiş `updated` tarihi veya eksik standart mimari bölüm. |

- **Çift Yönlü Güvenlik Ağı:** `check_db_migrations.py` `E5` kapısı da DB değişikliğinde `PROJECT_BRIEF.md` senkronunu zorlar.

## Proje Bazlı Ek Kurallar

> Bu bölüm projeye özeldir. Altında yalnızca projenin özel mimari notları yazılır.
