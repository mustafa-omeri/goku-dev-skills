---
name: Trigger Rule Action
description: Eylem alanına göre yalnızca ilgili kural dosyasını okutan yönlendirme kapısı (toplu kural yüklemeyi önler).
sinif: SUREC
gecerlilik: Her yeni görevde hangi kuralın okunacağını seçmek için.
son_gozden_gecirme: 2026-12-15
---

# Trigger Rule Action (Kapsam-Duyarlı Kural Yönlendirici)

Görevin etki alanına uyan **yalnız ilgili satırdaki kuralı** oku; tüm `rules/` klasörünü toplu okuma (token israfını önler).

| Eylem Alanı | Okunacak Kural |
|---|---|
| Oturum başı / devir / görev panosu | [handoff-session-continuity.md](./handoff-session-continuity.md) · [knowledge-base-management.md](./knowledge-base-management.md) |
| Skill seçimi & tetikleyici | [skill-trigger-routing.md](./skill-trigger-routing.md) · [always-read-skills.md](./always-read-skills.md) |
| Geliştirme & planlama akışı | [development-workflow.md](./development-workflow.md) · [mcp-usage-enforcement.md](./mcp-usage-enforcement.md) |
| Hata ayıklama / bug fix | [bug-diagnosis-enforcement.md](./bug-diagnosis-enforcement.md) |
| Sprint / Kanban / PRD / Release | [sprint-delivery-workflow.md](./sprint-delivery-workflow.md) |
| Mimari / 6 Şapka danışmanlık | [cognitive-counsel-framework.md](./cognitive-counsel-framework.md) |
| Kod kalitesi / ölü kod / uzun komut | [no-unused-code.md](./no-unused-code.md) · [no-silent-wait.md](./no-silent-wait.md) |
| Git commit / tag / push | [no-unauthorized-commit.md](./no-unauthorized-commit.md) · [mandatory-git-release-workflow.md](./mandatory-git-release-workflow.md) |
| UI / Tasarım / CSS / Tema | [design-skills-enforcement.md](./design-skills-enforcement.md) |
| Frontend (Vite, bundle, i18n) | [vite-spa-enforcement.md](./vite-spa-enforcement.md) · [frontend-bundle-limits.md](./frontend-bundle-limits.md) · [i18n-enforcement.md](./i18n-enforcement.md) |
| Backend (API, DB şema, brief) | [api-documentation-enforcement.md](./api-documentation-enforcement.md) · [db-migration-enforcement.md](./db-migration-enforcement.md) · [project-brief-maintenance.md](./project-brief-maintenance.md) |
| Kılavuz / kullanım rehberi | [aviation-documentation-standard.md](./aviation-documentation-standard.md) |

## Proje Bazlı Ek Kurallar

> Proje özelinde ek yönlendirme kuralı yalnız bu başlık altına eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_
