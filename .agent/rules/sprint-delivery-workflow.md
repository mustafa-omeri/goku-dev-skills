---
name: Sprint Delivery Workflow
description: Sprint planı, MVP kapsamı, Gherkin kabul kriteri, Kanban panosu, Release planı ve PRD/rehber senkron kapılarını tanımlar.
sinif: OLCULEBILIR
gecerlilik: Sprint açılışı, kart takibi, Gherkin kabul kriterleri ve sprint kapanışında.
son_gozden_gecirme: 2026-12-15
kapi:
  - yigin: "Sprint / kanban / MVP"
    komut: "python .agent/skills/musgoku/scripts/check_sprint_board.py"
  - yigin: "Dokümantasyon / İnteraktif Özellik HTML Rehberi"
    komut: "python .agent/skills/musgoku/scripts/check_user_guide.py"
  - yigin: "Ürün Şartnamesi / PRD Senkronu"
    komut: "python .agent/skills/musgoku/scripts/check_prd_sync.py --strict --auto-since"
  - yigin: "Canlı Yetenek Haritası (CAPABILITY_MAP)"
    komut: "python .agent/skills/test-spec-generator/scripts/check_capability_map.py"
---

# Sprint → Gherkin → Kanban → Release

> Tam şablonlar, Audit Trail formatı, 3 katmanlı doğrulama ve kart/Gherkin örnekleri: [`references/rules/sprint-delivery-details.md`](../references/rules/sprint-delivery-details.md).

## 1. Sabit Dosya Sözleşmesi (Proje-Özel, Dağıtılmaz)
| Dosya | Konum |
|---|---|
| `SPRINT_PLAN.md`, `KANBAN.md`, `RELEASE_PLAN.md` | proje kökü (ad değiştirilmez/çoğulize edilmez) |
| `docs/specs/<kart-id>.feature` | Gherkin kabul kriteri |
| `docs/KULLANICI_TEST_REHBERI.md` & `docs/kullanici-rehberi.html` | kullanıcı test & interaktif özellik rehberi |

## 2. Akış (Antigravity IDE, Antigravity CLI, Claude Code, OpenCode)
1. **Planla:** `.agent/templates/PLAN.template.md` + `FAA AC 121-24C` ile fiziksel `.md` plan (sohbet çıktısı plan yasak), Gherkin, 5 Katman ve Council Deliberation.
2. **Onay (`/seal-plan` vs `Proceed`):** `/seal-plan` yalnız Faz 0 mühürler; `Proceed` Faz 0 → TDD Red Loop → Green Loop → 5 Katman + Zero-CLS Skeleton uygular.
3. **Sprint Sonu (`/verify-sprint`):** Numaralı kapanış menüsü (`[1]` `/verify-sprint` + `/commitx` *(Önerilen)* · `[2]` `/commitx` · `[3]` `/verify-sprint` · `[4]` bekle) sunulur. `sprint_auditor.py --smoke --smoke-mode live` yeşil olmadan kapanış yapılmaz; PRD (`check_prd_sync.py`) güncellenir.

## 3. Kanban, Gherkin, MVP & Release Kuralları
- **Sütunlar (değişmez, E3):** `Bekliyor` → `Yapılıyor` → `Sınırdı` → `Yapıldı` · **WIP limiti:** `Yapılıyor` ≤ 3 kart.
- **Kart başlığı & alanları:** `### S<sprint>-<no> · <tek cümle>` (global benzersiz ID, E4); `durum`, `oncelik` (`P1..P3`), `sprint`, `gherkin` (`docs/specs/<id>.feature#senaryo`, E7), `kapi` (E9), `test` (gözle doğrulama adımı, E8), `risk`.
- **Gherkin:** `Feature` + `Scenario` + `Given/When/Then`; veri toplayan işlerde HTTP kodu + DB + RLS doğrulanır.
- **MVP & Release:** `SPRINT_PLAN.md` `**MVP Kapsam**` ve `**Kapsam Dışı**` listelerini içerir (W3, W5); `RELEASE_PLAN.md` kapanmamış her kart ID'sini tutar (E10).
- **DoD (5 Katman & PRD):** DB → Backend/RPC → İstemci → UI/Skeleton → Döngü Kapanışı kanıtlanmadan `Yapıldı` olmaz; anlamlı teslimatta rehberler + PRD (`[PRD-NO-CHANGE: gerekçe]` istisnası) senkronlanır.

## 4. Kapı Çıktısı (`check_sprint_board.py`)
`0`: geçti (veya `SPRINT_PLAN.md` yok — kapsam dışı) · `1`: E1–E11 hatası · `2`: araç hatası.

## Proje Bazlı Ek Kurallar

> Sütun adı, kart alanı ve dosya adları proje blokunda değiştirilemez; diğer proje kuralları yalnız buraya eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_
