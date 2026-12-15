# Skill Trigger Routing — Detay Referansı (Kombinasyon, Ayrım Ağacı & Triyaj Matrisi)

Ana sözlük: [`.agent/rules/skill-trigger-routing.md`](../../rules/skill-trigger-routing.md).

## 0. Otonom Bağlamsal Tetikleme Kuralları (Detay)
Kullanıcı anahtar kelime yazmasa da bağlam gerektirdiğinde şu skill'ler otonom devreye girer:
- **Arayüz / UI / CSS (`.tsx`, `.jsx`, `.css`, form, modal):** `frontend-design` + `ui-ux-pro-max` + `ui-styling`
- **Mimari karar / 2+ alternatif:** `karpathy-guidelines` (`/council` + `council_ranker.py`)
- **Hata / log / "çalışmıyor":** `diagnosing-bugs` (önce kırmızı döngü)
- **Yeni servis / endpoint / iş mantığı:** `tdd` + `musgoku` (+ kapanışta `run_all_gates.py --self-check`)
- **Refactoring / karmaşıklık:** `karpathy-guidelines` + `codebase-design`
- **Landing / robots.txt / SEO:** `seo-growth`
- **Auth / RBAC / Token / PII:** `security-audit`
- **Planlama / `/plan` / `/seal-plan` / `Proceed`:** `seal-plan` + `tdd` + `sprint-delivery-workflow` + `musgoku` + `karpathy-guidelines` + `aviation-documentation-standard` (fiziksel `.md` plan + `plan_conflict_guard.py`)
- **Eksik/stub sayfa / 404 / yetim API:** `feature-architect`
- **Dış PRD değerlendirme:** `review-prd`
- **Ana ekran yanıtı / kılavuz / runbook:** `karpathy-guidelines` (`/caveman`) + `aviation-documentation-standard`
- **Yeni paket / API dokümantasyonu:** `context7` MCP · **3+ adımlı mimari plan:** `sequential-thinking` MCP

## B. Kombinasyon Senaryoları
| İstek | Skill Zinciri | Sıra |
|---|---|---|
| Sayfa güzelleştirme | `ui-ux-pro-max` → `frontend-design` → `ui-styling` | yön → estetik → kod |
| Yeni dashboard | `ui-ux-pro-max` → `design-system` → `frontend-design` → `ui-styling` | palet → token → estetik → kod |
| Marka sitesi | `brand` → `design-system` → `frontend-design` → `ui-styling` | kimlik → token → estetik → kod |
| Pitch deck | `slides` → `design-system` → `theme-factory` | içerik → render → renk |
| Kampanya görseli | `design` → `banner-design` → `brand` | brief → görsel → marka |
| Ürün lansmanı & SEO | `seo-growth` → `brand` → `doc-coauthoring` | GTM/SEO → marka → spec |
| Yeni özellik planı | `doc-coauthoring` → `musgoku` | kapsam → mimari |
| Mimari alternatif | `karpathy-guidelines` (`/council`) → `doc-coauthoring` | Borda → ADR |
| Yayına alma | `prelaunch-audit` → `deployment-architect` → `production-docker-architect` → `git-release-workflow` | denetim → plan → imaj → release |
| Fikir seçimi | `my-idea` → `doc-coauthoring` → `sprint-delivery-workflow` → `tdd` → `musgoku` | skor → spec → kart → TDD |
| Stub/eksik tamamlama | `feature-architect` → `tdd` → `musgoku` → `ui-polish` | tarama → onay → 5 katman |

## C. Ayrım Karar Ağacı
| Belirsizlik | Karar |
|---|---|
| Doğrulama seviyesi? | Son diff/commit → `verify-last` · Aktif sprint → `verify-sprint` · Tüm PRD → `verify-prd` |
| Eksik mi, bitti mi, fikir mi? | Prospektif stub/404 → `feature-architect` · Retrospektif denetim → `verify-prd` · Fikir havuzu → `my-idea` |
| Poster vs Banner vs Web UI | Ölçüsüz `.png/.pdf` → `canvas-design` · Sabit px → `banner-design` · Web → `frontend-design` + `ui-ux-pro-max` |
| Palet vs Token vs Tailwind | Hazır tema → `theme-factory` · Özel palet → `ui-ux-pro-max` · Token → `design-system` · Kod → `ui-styling` |
| Sunum vs Belge | HTML deck → `slides` + `design-system` · Markdown spec/PRD → `doc-coauthoring` |
| SEO vs Brand | Meta/schema/GEO/GTM/CRO → `seo-growth` · Ton/kimlik/logo → `brand` |
| Güvenlik vs Kod İnceleme | Zafiyet/RBAC/XSS/secret → `security-audit` · Smell/şartname → `code-review` |
| Tur vs UI | Adım adım spotlight/coachmark → `onboarding-tour` · Sayfa/form → `frontend-design` |

## D.1 Doğrulama Sonrası Bulgu Triyaj Matrisi
| Bulgu | Öncelik | Onarım Becerisi | Protokol |
|---|---|---|---|
| Sahte bitti / mock kalıntısı | P0 | `diagnosing-bugs` | Kırmızı test → mock sil → gerçek API/RPC |
| Eksik 5 katman (View/RPC/Hook/Admin) | P1 | `tdd` + `musgoku` | Seam'de kırmızı test → minimal 5 katman |
| DB/şema/RLS eksikliği | P0 | `db-migration-enforcement` + `musgoku` | Migration + `DB_MIGRATIONS.md` + `PROJECT_BRIEF.md` |
| Skeleton / kontrast / AI-slop | P1 | `ui-polish` + `frontend-design` | Kaset skeleton + WCAG 2.2 AA |
| Spec drift | P2 | `doc-coauthoring` / `spec-reconciler` | PRD & HTML rehber senkronu |
| Kalite kapısı / build / smoke FAIL | P0 | `diagnosing-bugs` + `tdd` | Belge ise auto-heal; kod/smoke ise kırmızı→yeşil |

## E. Sözleşme Kuralları (`SkillDescriptionContract`)
- `description` 25–70 kelime, TR+EN tetikleyici, `Tetikleyiciler:`, `Tetiklenmez:`, `.agent/rules/skill-trigger-routing.md` atfı; araç/proje adı yok.
- Doğrulama: `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest test_skill_contracts`.
