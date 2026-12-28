---
name: MuSGoKu Development Workflow
description: Geliştirme taleplerinde skill seçimi, MCP doğrulama, plan-onay, TDD, kapsam-duyarlı kapılar ve oturum devri adımlarını tanımlar.
sinif: SUREC
gecerlilik: Her geliştirme, planlama ve teslim akışında.
son_gozden_gecirme: 2026-12-15
---

# MuSGoKu Geliştirme İş Akışı

> Detaylar (5 halka, §1.4 boyutları, `--ui-preview`, rehber şablonları, VFRLP, onay tablosu): [`references/rules/development-workflow-details.md`](../references/rules/development-workflow-details.md).

## Adım 0 — Oturum Köprüsü (Ekip-Dostu MCP-First)
- Ortamda tanımlı ve erişilebilirse önce `second-brain-vault` MCP çağrılır: `bootstrap(project="<slug>", depth="brief")`, `get_project_state(slug="<slug>", depth="full")`, kararlar için `ask`/`get_decision`.
- MCP kurulu değilse veya erişilemezse lokal vault/kullanıcı yolu aramadan/yazdırmadan tek satır not düşülerek yerel `HANDOFF.md` / `KANBAN.md` okunur (görev sorgularında varsa `@kullanici` / `@ekip` filtresi). MCP çalışırken bu dosyalar ham okunmaz — yalnız yazılır.
- `TASK.md`/`TODO.md` gibi mükerrer görev dosyaları açılmaz; tek görev panosu `HANDOFF.md` §3'tür ([handoff-session-continuity.md](./handoff-session-continuity.md)).

## Adım 1–2 — Skill Seçimi & MCP Doğrulama
- Yönlendirici: [`skills/musgoku/SKILL.md`](../skills/musgoku/SKILL.md) · Sözlük: [`skill-trigger-routing.md`](./skill-trigger-routing.md).
- MCP matrisi: hafıza/karar → `second-brain-vault`, yeni API/paket → `context7`, 3+ adımlı karar → `sequential-thinking`, 2+ alternatif → `karpathy-guidelines` (`/council`) ([mcp-usage-enforcement.md](./mcp-usage-enforcement.md)).

## Adım 2.1 — Uygulama Planı & Onay Kapısı
Planlanmadan doğrudan koda başlanmaz; serbest metinli ad-hoc plan yerine `doc-coauthoring`, `musgoku`, `tdd` ve `sprint-delivery-workflow` devreye girer:
1. **Council Deliberation Threshold:** 2+ mimari alternatifte `council` (`Option A`, `Option B`, `Option C` + Borda; tek alternatifte bypass). Plan **5 Katmanlı Dikey Dilim**, **TDD Dikiş Noktaları (`seam`)**, **Gherkin Kabul Kriterleri**, **WIP ≤ 3**, **E2E 5 Halka** ve **§1.4 Stratejik Boyutları** içerir.
2. **Sessiz Mock Yasağı:** Gerçek DB/API gerektiren iş bildirmeden mock'a bağlanmaz (`// TODO: MOCK - NOT CONNECTED TO BACKEND` zorunludur).
3. **Açık Kaynak & UI/Blast Radius:** MIT/Apache 2.0/BSD öncelikli; UI işlerinde `DESIGN.md`, `theme-skeleton-matching.md`, `get_component.py`, 4 UX durumu, Zero-CLS Skeleton, `Before -> After` Wireframe (`--ui-preview`); paylaşılan sembolde ön `grep` etki analizi yapılır.
4. **Açık Onay:** Kullanıcı onayı olmadan Adım 3'e geçilmez.

## Adım 2.2 — Çoklu Araç Plan Modu (`/plan`, `/seal-plan`, `Proceed` — Antigravity IDE, Antigravity CLI, Claude Code, OpenCode)
- Plan **sohbet çıktısı olarak bırakılmaz**; `.agent/templates/PLAN.template.md` + `FAA AC 121-24C` ile `<artifact-dir>/` veya `.agent/plans/` içine fiziksel `.md` olarak yazılır (`consult_plan` + `verify_plan_completeness`, Vault'a yazılmaz).
- **Mod A (`/seal-plan`, `"mühürle"`, `"bunları plana dahil et"`, `"todo olarak ekle"`, `"sıraya al"`, `"backlog'a al"`):** Yalnız Faz 0 (`archive_plan.py --seal-handoff` → `docs/plans/`, `HANDOFF.md` §3, `KANBAN.md`); koda dokunulmaz.
- **Mod B (`Proceed` / `"onaylıyorum"`):** Faz 0 (mühür + gerekirse `sync_sibling_handoff.py`) → Faz 1 (Gherkin + KANBAN) → Faz 2 (Red Loop) → Faz 3 (Green Loop) → Faz 4 (5 katman + Skeleton) → Faz 5 (`run_all_gates.py --self-check` maks 2 tur + belge senkronu + her yürütülen plan için `archive_plan.py --plan <walkthrough.md> --walkthrough --for-plan <arşivli-plan>` → `docs/plans/<plan_stem>_walkthrough.md`).

## Adım 3 — Geliştir
1. İlgili skill'leri oku; yeni iş mantığında **TDD Kırmızı → Yeşil** (`seam` testi FAIL → minimal geçiş kodu → PASS) uygula.
2. DRY, guard clause, tip güvenliği; FE ise her iki dilde i18n; API değiştiyse `docs/APIs/` (`check_api_docs.py`); DB değiştiyse `DB_MIGRATIONS.md` + `PROJECT_BRIEF.md`; paket/altyapı değiştiyse `PROJECT_BRIEF.md`; özellik/plan tesliminde PRD (`check_prd_sync.py` veya `[PRD-NO-CHANGE: ...]`).
3. UI işlerinde `frontend-design` + `ui-ux-pro-max` (+ `ui-styling`) uygulanır; AI-slop teslim edilemez.
4. **Onaylı Kapsamda Tam İcra & Workaround Yasağı (Post-Approval Completeness):** Adım 2.1/2.2 onayı alındıktan sonra (veya tek atışlık `Tier 0` görevlerde) karmaşıklık bahanesiyle iş yarıda bırakılmaz; onaylı dilim test ve dokümantasyonuyla tek seferde kapatılır. Kalıcı çözüm erişilebilirken geçici *workaround* önerilmez; bilinçli kısayol mutlaka `// shortcut: <tavan>, <yükseltme tetikleyicisi>` ile işaretlenir (`check_excuse_comments.py`). Bu ilke yalnız onaylı aktif kapsam/faz içinde geçerlidir; Plan-Before-Code kapısını, `Surgical Changes` sınırını ve fazlı PRD kilitlerini (`G0..G4`) aşamaz.

## Adım 4 — Kalite Kapıları & Rehberler

Kapılar `.agent/AGENTS.md` §3'ün kaynağıdır (`rules_gates.py` ile üretilir):

<!-- GATE-TABLE:BEGIN -->
| Yığın | Zorunlu komut | Ayrıntı |
|---|---|---|
| Backend / API dokümantasyonu | `python .agent/skills/musgoku/scripts/check_api_docs.py` | [`api-documentation-enforcement.md`](./api-documentation-enforcement.md) |
| Dokümantasyon / Kılavuz ve Yanıt Standardı (FAA AC 121-24C) | `python .agent/skills/musgoku/scripts/check_aviation_docs.py` | [`aviation-documentation-standard.md`](./aviation-documentation-standard.md) |
| Backend / Veritabanı migration | `python .agent/skills/musgoku/scripts/check_db_migrations.py` | [`db-migration-enforcement.md`](./db-migration-enforcement.md) |
| Tasarım / sözleşme ve DESIGN.md uyumu | `python .agent/skills/musgoku/scripts/check_design_contract.py` | [`design-skills-enforcement.md`](./design-skills-enforcement.md) |
| Tasarım / skill sahipliği | `python .agent/skills/musgoku/scripts/check_design_skills.py` | [`design-skills-enforcement.md`](./design-skills-enforcement.md) |
| Tasarım / zanaat tabanı ve anti-slop | `python .agent/skills/musgoku/scripts/check_design_slop.py` | [`design-skills-enforcement.md`](./design-skills-enforcement.md) |
| Tasarım / tema kontrastı ve WCAG uyumu | `python .agent/skills/musgoku/scripts/check_theme_contrast.py` | [`design-skills-enforcement.md`](./design-skills-enforcement.md) |
| Frontend / bundle bütçesi | `python .agent/skills/musgoku/scripts/check_bundle_limits.py` | [`frontend-bundle-limits.md`](./frontend-bundle-limits.md) |
| Proje Yönetimi / Oturum Devri ve Görev Panosu | `python .agent/skills/musgoku/scripts/check_handoff.py` | [`handoff-session-continuity.md`](./handoff-session-continuity.md) |
| Güvenlik / Lokal Path ve Kişisel MCP Sızıntısı | `python .agent/skills/musgoku/scripts/check_no_local_paths.py` | [`handoff-session-continuity.md`](./handoff-session-continuity.md) |
| Frontend / i18n | `python .agent/skills/i18n-localization/scripts/i18n_checker.py` | [`i18n-enforcement.md`](./i18n-enforcement.md) |
| Bilgi Tabanı / knowledge-base.md doğrulama | `python .agent/skills/musgoku/scripts/check_kb.py` | [`knowledge-base-management.md`](./knowledge-base-management.md) |
| TypeScript / React | `npx tsc --noEmit` | [`no-unused-code.md`](./no-unused-code.md) |
| Java / Spring derleme | `mvn clean test-compile` | [`no-unused-code.md`](./no-unused-code.md) |
| Java / kullanılmayan kod | `pwsh -NoProfile -File .agent/skills/musgoku/scripts/check-unused.ps1` | [`no-unused-code.md`](./no-unused-code.md) |
| Proje Mimarisi / Canlı Brief | `python .agent/skills/musgoku/scripts/check_project_brief.py` | [`project-brief-maintenance.md`](./project-brief-maintenance.md) |
| Skill sözleşmesi / tetikleyici sözlüğü | `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest test_skill_contracts` | [`skill-trigger-routing.md`](./skill-trigger-routing.md) |
| Skillset token ve context bütçesi | `python .agent/skills/musgoku/scripts/check_token_budget.py --enforce` | [`skill-trigger-routing.md`](./skill-trigger-routing.md) |
| Sprint / kanban / MVP | `python .agent/skills/musgoku/scripts/check_sprint_board.py` | [`sprint-delivery-workflow.md`](./sprint-delivery-workflow.md) |
| Dokümantasyon / İnteraktif Özellik HTML Rehberi | `python .agent/skills/musgoku/scripts/check_user_guide.py` | [`sprint-delivery-workflow.md`](./sprint-delivery-workflow.md) |
| Ürün Şartnamesi / PRD Senkronu | `python .agent/skills/musgoku/scripts/check_prd_sync.py --strict --auto-since` | [`sprint-delivery-workflow.md`](./sprint-delivery-workflow.md) |
| Canlı Yetenek Haritası (CAPABILITY_MAP) | `python .agent/skills/test-spec-generator/scripts/check_capability_map.py` | [`sprint-delivery-workflow.md`](./sprint-delivery-workflow.md) |
| Frontend / Vite SPA | `python .agent/skills/musgoku/scripts/check_vite_spa.py` | [`vite-spa-enforcement.md`](./vite-spa-enforcement.md) |
<!-- GATE-TABLE:END -->

- **Kapsam-Duyarlılık:** Uygulama kodu (`src/**`, `app/**`, `api/**`) değiştiyse build/typecheck/test çalıştırılır; yalnız `.agent/**` veya `*.md` değiştiyse uygulama testleri atlanır ve devir raporunda beyan edilir.
- **Rehberler & VFRLP:** Anlamlı özelliklerde `docs/KULLANICI_TEST_REHBERI.md` (FAA AC 121-24C) ve `docs/kullanici-rehberi.html` (`check_user_guide.py`) güncellenir (minor rötüşte atlanır, beyan edilir). Doğrulama bulguları pasif bırakılmaz; `HANDOFF.md`/PRD'ye işlenir veya auto-heal/dilimli onarımla kapatılır (detay: `development-workflow-details.md` §3–§5).
- **Dosya boyutu sınırı:** Java 300 LOC · React/TSX 200 satır · `rules_gates.py --strict` → `[OK]`.

## Adım 5–6 — Devir, Bilgi Tabanı & Kullanıcı Onayı
1. Kalıcı hata/karar, **öneri/sıra sapması (`override`)** ve denetim/smoke/güvenlik bulgu onarımını (`finding-fix`) `Meta:` + `Kaynak:` satırlarıyla `knowledge-base.md`'ye append et (`check_kb.py`; minor rötüşte `[KB-NO-CHANGE: gerekçe]`), canlı durumu `HANDOFF.md`'ye işle; `### 📝 OTURUM DEVİR & BİLGİ TABANI GÜNCELLEMESİ` bloğunu bas. Tamamlanan işe "Sıradaki İş" başlığı konmaz.
2. Çalışma ağacı kirliyse önce `HANDOFF.md`/`KANBAN.md` senkronunu bitir, ardından `git status`, commit mesajı, semantik tag ve tek-tuş kapanış menüsünü sun ([no-unauthorized-commit.md](./no-unauthorized-commit.md) §1.0; ayrı `"HANDOFF güncelle"` seçeneği açma, sprint işlerinde `/verify-sprint` veya `/verify-last` öner).
3. Açık onay olmadan `git commit`/`tag`/`push` yapma ([no-unauthorized-commit.md](./no-unauthorized-commit.md)). Onay verilince `git-release-workflow` kesintisiz yürütülür.

## Proje Bazlı Ek Kurallar

> Global kurallar projeler arası ortaktır; proje özelinde kural yalnız bu başlık altına eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_
