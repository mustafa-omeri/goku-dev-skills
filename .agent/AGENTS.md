# AGENTS.md — Global Ajan Sözleşmesi

> Projeler arası kompakt anayasa (`< 24 KB`). Proje-özel tek bölüm en alttaki `## Proje Bazlı Ek Kurallar`'dır.

## 0. Okuma Sırası & MCP-First
1. **Birincil (`mcp-oncelikli-okuma`, tanımlıysa):** Durum, işler, kararlar ve profil için önce `second-brain-vault` MCP (`bootstrap`, `get_project_state`, `ask`).
2. **Fallback (MCP yoksa/erişilemezse):** Lokal vault/kullanıcı yolu aramadan/yazdırmadan tek satır notla yerel `HANDOFF.md`/`KANBAN.md` okunur (`@kullanici`/`@ekip` filtresi). `.mcp.json` ve `DEV_BRIEF.md` `.gitignore` ile yerel kalır.
3. **Yazar Ama Okumaz:** `knowledge-base.md`/`HANDOFF.md` yazılır; durum için ham okunmaz.
4. **Kod Öncesi:** İlgili kuralı [`rules/trigger-rule-action.md`](rules/trigger-rule-action.md) üzerinden oku; bilinmeyeni uydurma, sor.

## 1. Yazma Hedefleri
- Hata/karar → `knowledge-base.md` (append) · Canlı durum → `HANDOFF.md` (`TASK.md`/`TODO.md` açma)
- Mimari/DB → `PROJECT_BRIEF.md`, `DB_MIGRATIONS.md` · Ürün/Terim/Tasarım/ADR → `PRODUCT.md`, `GLOSSARY.md`, `DESIGN.md`, `docs/adr/` · Rehber/Plan → `docs/KULLANICI_TEST_REHBERI.md`, `docs/kullanici-rehberi.html`, `docs/plans/`
- ⛔ Vault salt okunur; asla yazma.

## 2. Oturum Sonu Adımları
1. **Öz-Doğrulama:** `run_all_gates.py --self-check` koş; bulgu varsa maks 2 tur onar.
2. **Rehberler:** Anlamlı özellik sonrası `docs/KULLANICI_TEST_REHBERI.md` (`FAA AC 121-24C`) ve `docs/kullanici-rehberi.html` güncelle; minor rötüşte atla/beyan et.
3. **Yanıt Standardı:** `/caveman` + `FAA AC 121-24C` (telegrafik, dolgusuz).
4. **Sahte Bitti, Tembel Erteleme & Workaround Yasağı:** 5 Katman (DB→API→İstemci→UI+Skeleton→Döngü) kanıtlanmadan "BİTTİ" denmez; eksikse "YARIM" yaz. Onaylı kapsam/faz icrasında erteleme ve geçici *workaround* yasaktır (`Plan-Before-Code` & `Surgical Changes` korunur; tavan: `// shortcut: <tavan>, <tetikleyici>`). `/verify-sprint` ve `/verify-last` varsayılan **manueldir**; küçük iş/hotfix/`*.md` değişikliklerinde önerilmez/çağrılmaz.
5. **Senkron:** Değişiklik varsa `PROJECT_BRIEF.md`, `DB_MIGRATIONS.md`, `docs/APIs/`, PRD, `knowledge-base.md` (onaylı kullanıcı kararları dahil), `HANDOFF.md` güncelle; yürütülen planın `walkthrough.md` dosyasını `archive_plan.py --walkthrough --for-plan <plan>` ile `docs/plans/<plan>_walkthrough.md` olarak taşı.
6. **Devir & Kapanış:** Senkronu önce bitir (ayrı "HANDOFF güncelle" seçeneği açma), raporu bas; ağaç kirliyse commit+tag+**menü** sun (küçük/`*.md`: `[1]` `/commitx` · `[2]` bekle; sprint işi/özellik: `[1]` `/verify-sprint`|`/verify-last`+`/commitx` *(Önerilen)* · `[2]` `/commitx` · `[3]` yalnız verify · `[4]` bekle).

```markdown
### 📝 OTURUM DEVİR & BİLGİ TABANI GÜNCELLEMESİ
- **Rehberler:** [Güncellendi / kapsam dışı]
- **Katman & Denetim:** [5 Katman · /verify-sprint / kapsam dışı]
- **Canlı Belgeler:** [Güncellenenler / Değişiklik yok]
- **HANDOFF.md:** Metrik · Durum · Yeni karar/hata
- **Sıradaki İşler:** [1. ⏭️ ... / Açık iş yok]
- **MCP / Skill / Kural:** [Kullanılanlar / kullanılmadı]
```

## 3. Doğrulama Kapıları

<!-- GATE-TABLE:BEGIN -->
| Yığın | Zorunlu komut | Ayrıntı |
|---|---|---|
| Backend / API dokümantasyonu | `python .agent/skills/musgoku/scripts/check_api_docs.py` | [`api-documentation-enforcement.md`](rules/api-documentation-enforcement.md) |
| Dokümantasyon / Kılavuz ve Yanıt Standardı (FAA AC 121-24C) | `python .agent/skills/musgoku/scripts/check_aviation_docs.py` | [`aviation-documentation-standard.md`](rules/aviation-documentation-standard.md) |
| Backend / Veritabanı migration | `python .agent/skills/musgoku/scripts/check_db_migrations.py` | [`db-migration-enforcement.md`](rules/db-migration-enforcement.md) |
| Tasarım / sözleşme ve DESIGN.md uyumu | `python .agent/skills/musgoku/scripts/check_design_contract.py` | [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) |
| Tasarım / skill sahipliği | `python .agent/skills/musgoku/scripts/check_design_skills.py` | [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) |
| Tasarım / zanaat tabanı ve anti-slop | `python .agent/skills/musgoku/scripts/check_design_slop.py` | [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) |
| Tasarım / tema kontrastı ve WCAG uyumu | `python .agent/skills/musgoku/scripts/check_theme_contrast.py` | [`design-skills-enforcement.md`](rules/design-skills-enforcement.md) |
| Frontend / bundle bütçesi | `python .agent/skills/musgoku/scripts/check_bundle_limits.py` | [`frontend-bundle-limits.md`](rules/frontend-bundle-limits.md) |
| Proje Yönetimi / Oturum Devri ve Görev Panosu | `python .agent/skills/musgoku/scripts/check_handoff.py` | [`handoff-session-continuity.md`](rules/handoff-session-continuity.md) |
| Güvenlik / Lokal Path ve Kişisel MCP Sızıntısı | `python .agent/skills/musgoku/scripts/check_no_local_paths.py` | [`handoff-session-continuity.md`](rules/handoff-session-continuity.md) |
| Frontend / i18n | `python .agent/skills/i18n-localization/scripts/i18n_checker.py` | [`i18n-enforcement.md`](rules/i18n-enforcement.md) |
| Bilgi Tabanı / knowledge-base.md doğrulama | `python .agent/skills/musgoku/scripts/check_kb.py` | [`knowledge-base-management.md`](rules/knowledge-base-management.md) |
| TypeScript / React | `npx tsc --noEmit` | [`no-unused-code.md`](rules/no-unused-code.md) |
| Java / Spring derleme | `mvn clean test-compile` | [`no-unused-code.md`](rules/no-unused-code.md) |
| Java / kullanılmayan kod | `pwsh -NoProfile -File .agent/skills/musgoku/scripts/check-unused.ps1` | [`no-unused-code.md`](rules/no-unused-code.md) |
| Proje Mimarisi / Canlı Brief | `python .agent/skills/musgoku/scripts/check_project_brief.py` | [`project-brief-maintenance.md`](rules/project-brief-maintenance.md) |
| Skill sözleşmesi / tetikleyici sözlüğü | `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest test_skill_contracts` | [`skill-trigger-routing.md`](rules/skill-trigger-routing.md) |
| Skillset token ve context bütçesi | `python .agent/skills/musgoku/scripts/check_token_budget.py --enforce` | [`skill-trigger-routing.md`](rules/skill-trigger-routing.md) |
| Sprint / kanban / MVP | `python .agent/skills/musgoku/scripts/check_sprint_board.py` | [`sprint-delivery-workflow.md`](rules/sprint-delivery-workflow.md) |
| Dokümantasyon / İnteraktif Özellik HTML Rehberi | `python .agent/skills/musgoku/scripts/check_user_guide.py` | [`sprint-delivery-workflow.md`](rules/sprint-delivery-workflow.md) |
| Ürün Şartnamesi / PRD Senkronu | `python .agent/skills/musgoku/scripts/check_prd_sync.py --strict --auto-since` | [`sprint-delivery-workflow.md`](rules/sprint-delivery-workflow.md) |
| Canlı Yetenek Haritası (CAPABILITY_MAP) | `python .agent/skills/test-spec-generator/scripts/check_capability_map.py` | [`sprint-delivery-workflow.md`](rules/sprint-delivery-workflow.md) |
| Frontend / Vite SPA | `python .agent/skills/musgoku/scripts/check_vite_spa.py` | [`vite-spa-enforcement.md`](rules/vite-spa-enforcement.md) |
<!-- GATE-TABLE:END -->

### 3.2 Ölçülemeyen kurallar

| Kural | Sınıf |
|---|---|
| `bug-diagnosis-enforcement.md` | SUREC |
| `development-workflow.md` | SUREC |
| `mandatory-git-release-workflow.md` | SUREC |
| `no-unauthorized-commit.md` | SUREC |
| `trigger-rule-action.md` | SUREC |
| `always-read-skills.md` | TUTUM |
| `cognitive-counsel-framework.md` | TUTUM |
| `mcp-usage-enforcement.md` | TUTUM |
| `no-silent-wait.md` | TUTUM |

Ek kapı: `python .agent/skills/musgoku/scripts/rules_gates.py --strict` → `[OK]`. Yalnız `.agent/` veya `*.md` değiştiyse uygulama build/testleri atlanır ve beyan edilir. ⛔ **Bir şeyi doğrulamadıysan "yaptım" deme.**

## 4. Skill, Plan, Git, MCP & Tasarım
- **Yönlendirme:** [`skills/musgoku/SKILL.md`](skills/musgoku/SKILL.md) · [`rules/skill-trigger-routing.md`](rules/skill-trigger-routing.md). Bağlam gerektirdiğinde (`karpathy-guidelines`, `diagnosing-bugs`, `tdd`, `feature-architect`, `security-audit`, `denetci`) ilgili skill otonom açılır.
- **Plan Modu Override (`/plan`, `/council`, `/seal-plan` — Antigravity IDE, Antigravity CLI, Claude Code, OpenCode):** Yerleşik `<PLAN>` şablonunu tek başına kullanma; önce [`rules/development-workflow.md`](rules/development-workflow.md) (Adım 2.1–2.2) ve [`templates/PLAN.template.md`](templates/PLAN.template.md) oku (`consult_plan` dahil). Plan fiziksel `.md` (`<artifact-dir>/` veya `.agent/plans/`) olur; **Gherkin (`Given/When/Then`)**, **§1.4 Stratejik**, **5 Katman**, **TDD `seam`**, **Faz 0..4** içerir. Plan ve yanıt sonunda 2-Modlu Onay sun: `[A]` `/seal-plan` (mühürle, kodlama yapma) · `[B]` `Proceed` (onayla & başla).
- **Git (C8 Sert Sınır):** ⛔ Açık onay olmadan `git commit` / `tag` / `push` yapma. `commitx`/`commitle` onayı sonrası `git-release-workflow` kesintisiz yürütülür.
- **MCP:** `second-brain-vault` (tanımlıysa hafıza/karar), `context7` (yeni API/paket), `sequential-thinking` (3+ adımlı mimari karar). Kullanmadıysan "kullanmadım" de.
- **UI & Güvenlik:** Görev tipine uygun tasarım skill'i, Zero-CLS Skeleton, modal scroll lock (`overscroll-contain` + `touch-action: none` + body lock). Şifre/token/PII loglanmaz ve koda gömülmez.
- **Kural Ekleme:** Global bölümler (0–4) değiştirilmez; proje-özel kural yalnız `## Proje Bazlı Ek Kurallar` altına eklenir.

---

## Proje Bazlı Ek Kurallar

> Bu bölüm **projeye özeldir** ve `.agent/` klasörüyle birlikte projeye dağıtılır.

### Bu proje için ek kurallar

_(Yalnız **skillSetWorks** deposuna aittir.)_

### Scout ve Özel Araçlar Yerel Kalmalıdır (.gitignore Önceliği)
- `scout/**`, `temp/`, `scratch/`, `tests/*scout*` yerel çalışma araçlarıdır; `.gitignore` kurallarına uyulur, `git add -f` ile stage edilmez.

### Depo ne yapar, ne yapmaz (Tek Gerçek Kaynak)
- Bu depo uygulama kodu içermez; yalnız ortak ajan kuralları, skill ve dağıtım tanımlarını barındırır.
- `skillSetWorks/.agent/` tek gerçek kaynaktır; değişiklik burada yapılır, `python delivery.py --verify` ve `python delivery.py` ile dağıtılır. Hedef projede yalnız `## Proje Bazlı Ek Kurallar` korunur.

### Değişiklik Sonrası Doğrulama & Yeni Skill Sırası
- Doğrulama: `python tests/run_all.py`, `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` ve `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"`.
- Yeni skill sırası: `.agent/skills/<ad>/` → `rules/skill-trigger-routing.md` §A → `SKILL.md` sözleşmesi (25–70 kelime, TR+EN) → `python scripts/generate_skills_catalog.py` → `python tests/run_all.py` → `python delivery.py --dry-run` / `delivery.py` → `delivery.md` §6.
- Yeni ince wrapper skill eklemek yerine mevcut skill'e slash komutu alias'ı tanımla (context bütçesi koruması).
