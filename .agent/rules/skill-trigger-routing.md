---
name: Skill Trigger Routing
description: Hangi anahtar kelime hangi skill'i açar; pozitif/negatif tetikleyici sözlüğü ve slash komut yönlendirme haritası.
sinif: OLCULEBILIR
gecerlilik: Her yeni görev ve slash komutu yönlendirmesinde (tekil sahip koruması için).
son_gozden_gecirme: 2026-12-15
kapi:
  - yigin: "Skill sözleşmesi / tetikleyici sözlüğü"
    komut: "cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest test_skill_contracts"
  - yigin: "Skillset token ve context bütçesi"
    komut: "python .agent/skills/musgoku/scripts/check_token_budget.py --enforce"
---

# Skill Tetikleyici Sözlüğü

Anahtar kelime ve slash komutu → skill eşlemesinin tek kaynağıdır. Görevin bağlamı uyuyorsa kullanıcı anahtar kelime yazmasa da ilgili skill otonom açılır ve yanıtta belirtilir.
Detaylı kombinasyon senaryoları, ayrım karar ağacı, triyaj matrisi ve sözleşme kuralları: [`references/rules/skill-trigger-routing-details.md`](../references/rules/skill-trigger-routing-details.md). Tasarım fiilleri: [`references/rules/design-verbs-routing.md`](../references/rules/design-verbs-routing.md).

## A. Pozitif Tetikleyiciler (Kelime / Slash → Skill)

### A1. Tasarım ve UI
| Tetikleyici (TR / EN) | Skill | Yol |
|---|---|---|
| tasarım incele, ux kuralı, kontrast, grafik tipi / review design, accessibility audit, gsap | `ui-ux-pro-max` | `skills/ui-ux-pro-max/SKILL.md` |
| arayüz yap, sayfa tasarla, landing page / build a component, web UI | `frontend-design` | `skills/frontend-design/SKILL.md` |
| `/ui-polish`, `--skeleton`, arayüz parlat, tema kilitle / polish ui, skeleton | `ui-polish` | `skills/ui-polish/SKILL.md` |
| poster, afiş, manifesto, `.png/.pdf` / poster, visual art | `canvas-design` | `skills/canvas-design/SKILL.md` |
| banner, kapak, reklam görseli, facebook cover, linkedin banner / ad creative, hero image | `banner-design` | `skills/banner-design/SKILL.md` |
| logo brief, kartvizit, kurumsal kimlik, CIP / corporate identity | `design` | `skills/design/SKILL.md` |
| hazır tema, palet öner, tema uygula / apply a theme, preset theme | `theme-factory` | `skills/theme-factory/SKILL.md` |
| design token, css değişkeni, slayt üret / design tokens, render deck | `design-system` | `skills/design-system/SKILL.md` |
| tailwind, shadcn, dark mode, responsive / tailwind config, accessible dialog | `ui-styling` | `skills/ui-styling/SKILL.md` |
| mock görsel, gerçekçi resim, avatar / mock images, realistic avatars | `mock-asset-provider` | `skills/mock-asset-provider/SKILL.md` |
| ürün turu, onboarding turu, ipucu balonu / product tour, guided tour | `onboarding-tour` | `skills/onboarding-tour/SKILL.md` |
| diyagram, mimari şema, C4, ER, sequence, sankey / diagram, architecture diagram | `diagram-design` | `skills/diagram-design/SKILL.md` |
| IDE arayüzü, split pane, komut paleti / ide-like ui, command palette | `web-ide-ux-architect` | `skills/web-ide-ux-architect/SKILL.md` |

### A2. Marka, Sunum, Doküman, SEO
| Tetikleyici (TR / EN) | Skill | Yol |
|---|---|---|
| marka, marka tonu, görsel kimlik, marka kılavuzu / brand voice, brand guidelines | `brand` | `skills/brand/SKILL.md` |
| sunum, deck, pitch deck, slayt metni / presentation, slide content | `slides` | `skills/slides/SKILL.md` |
| doküman yaz, spec çıkar, proposal, karar dokümanı, RFC / write a doc, technical spec | `doc-coauthoring` | `skills/doc-coauthoring/SKILL.md` |
| `/seo-apply`, seo, teknik seo, geo, schema markup, sitemap, gtm / seo optimization, product launch | `seo-growth` | `skills/seo-growth/SKILL.md` |
| kullanım kılavuzu, runbook, how-to / user manual, safety card | `aviation-documentation-standard` | `rules/aviation-documentation-standard.md` |

### A3. Kod, Mimari ve Geliştirme
| Tetikleyici (TR / EN) | Skill | Yol |
|---|---|---|
| `/gs-update`, `/goku-skills-update`, API yaz, endpoint ekle, refactor / add endpoint, create entity | `musgoku` | `skills/musgoku/SKILL.md` |
| react performans, re-render, waterfall, compound component / react best practices | `react-best-practices` | `skills/react-best-practices/SKILL.md` |
| i18n, çeviri ekle, locale, eksik anahtar / translate, multi-language, hardcoded text | `i18n-localization` | `skills/i18n-localization/SKILL.md` |
| tdd, test güdümlü, önce test yaz / test driven development, red green refactor | `tdd` | `skills/tdd/SKILL.md` |
| kod mimarisi, derin modül, seam, silme testi / codebase design, architectural seam | `codebase-design` | `skills/codebase-design/SKILL.md` |
| domain model, terimler sözlüğü, glossary, ADR / ubiquitous language, adr decision | `domain-modeling` | `skills/domain-modeling/SKILL.md` |
| `/council`, `/caveman`, `/grill-me`, beni sorgula, stres testi, basitleştir, varsayım ne, llm council / simplify this, prose compression, grill me | `karpathy-guidelines` | `skills/karpathy-guidelines/SKILL.md` |
| `/PO`, `/ARCH`, `/UX`, `/SEO`, `/GRW`, `/QA`, `/6HAT`, `/TIGHT`, `/DIG`, `/PUSHBACK`, red team | `cognitive-counsel-framework` | `rules/cognitive-counsel-framework.md` |

### A4. Hata, Denetim, Test, Yayın ve Operasyon
| Tetikleyici (TR / EN) | Skill | Yol |
|---|---|---|
| `/fix-bug`, hata ayıkla, bug çöz, neden çalışmıyor, kök neden / diagnose bug, root cause | `diagnosing-bugs` | `skills/diagnosing-bugs/SKILL.md` |
| `/code-review`, kod inceleme, smell tara / code review, standards review, spec review | `code-review` | `skills/code-review/SKILL.md` |
| `/check-security`, güvenlik denetimi, güvenlik açığı tara, pen test / security audit, vulnerability scan | `security-audit` | `skills/security-audit/SKILL.md` |
| `/commitx`, commitle, sürüm yayınla, push to remote / commit this, release | `git-release-workflow` | `skills/git-release-workflow/SKILL.md` |
| dockerfile, docker compose, prod imajı / multi-stage build, containerize | `production-docker-architect` | `skills/production-docker-architect/SKILL.md` |
| `/deploy-plan`, deployment planı, vps kurulumu, rollback planı / deploy plan | `deployment-architect` | `skills/deployment-architect/SKILL.md` |
| `/prelaunch`, `/prelaunch-update`, canlıya al, go live / prelaunch audit, go live checklist | `prelaunch-audit` | `skills/prelaunch-audit/SKILL.md` |
| `/tr-compliance`, türkiye mevzuatı, kvkk denetimi, yer sağlayıcı / turkish compliance | `tr-app-compliance` | `skills/tr-app-compliance/SKILL.md` |
| `/verify-last`, son işi doğrula, son geliştirmeleri denetle / verify recent changes | `verify-last` | `skills/verify-last/SKILL.md` |
| `/denetci`, sistemimi denetle, kurallarım şişti mi, skill mi ajan mı / audit my setup, check rule bloat | `denetci` | `skills/denetci/SKILL.md` |
| `/verify-sprint`, `/verify-sprint --plan`, sprinti doğrula, sprint bitti mi, planı doğrula / verify active sprint, verify plan | `verify-sprint` | `skills/verify-sprint/SKILL.md` |
| `/verify-prd`, `/prd-verify`, `/assure`, `/verify-prd deep`, `/verify-prd --deep`, tüm projeyi denetle, olası aksaklıklar, gizli hatalar, eksik/yetersiz/yanlış yapı, rakiplerden iyi mi / audit all features, failure modes, hidden bugs | `verify-prd` | `skills/verify-prd/SKILL.md` |
| `/review-prd`, prd incele, prd değerlendir / review prd, evaluate prd | `review-prd` | `skills/review-prd/SKILL.md` |
| `/seal-plan`, `/plan`, planı mühürle, mühürle, bunları plana dahil et, todo olarak ekle, sıraya al, backlog'a al / add to backlog | `seal-plan` | `skills/seal-plan/SKILL.md` |
| `/test-spec`, `/test-spec-run`, gherkin testleri çıkar, testleri koş / generate test spec, run test spec | `test-spec-generator` | `skills/test-spec-generator/SKILL.md` |
| `/smoke-test`, smoke test, etkilenen ekranları test et / run smoke test, api smoke test | `smoke-test` | `skills/smoke-test/SKILL.md` |
| `/spec-reconcile`, api dokümanlarını güncelle, rfc güncelle / reconcile specs | `spec-reconciler` | `skills/spec-reconciler/SKILL.md` |
| `/feature-architect`, eksik sayfaları tamamla, ürün konseyi / complete features, product council | `feature-architect` | `skills/feature-architect/SKILL.md` |
| `/project-summary`, `/proje-ozeti`, proje özeti çıkar / summarize project | `project-summary` | `skills/project-summary/SKILL.md` |
| fikirlerime bak, fikir havuzu, myidea / review ideas, idea backlog | `my-idea` | `skills/my-idea/SKILL.md` |
| gözlem kaydet, skill geliştir, süreç analizi / log observation, improve skill | `task-observer` | `skills/task-observer/SKILL.md` |

## D. Tetiklenmeme & Katalog
- Tek satır düzeltme, salt bilgi sorusu veya kullanıcının açıkça reddettiği durumda skill açılmaz; yanıtta belirtilir.
- İnteraktif katalog: `.agent/skills-catalog.html` (`python scripts/generate_skills_catalog.py`).

## Proje Bazlı Ek Kurallar

> Bu bölüm **projeye özeldir** ve `.agent/` klasörüyle birlikte projeye dağıtılır.

### Bu Proje İçin Ek Kurallar
_(Proje özelinde ek tetikleyici gerekiyorsa yalnız buraya eklenir.)_
