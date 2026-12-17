# AGENTS.md — Global Ajan Sözleşmesi

> Projeler arası kompakt anayasa (`< 24 KB`). Proje-özel tek bölüm en alttaki `## Proje Bazlı Ek Kurallar`'dır.

## 0. Okuma Sırası & MCP-First
1. **Birincil Otorite (`mcp-oncelikli-okuma`):** Proje durumu, açık işler, kararlar ve profil için önce `second-brain-vault` MCP (`bootstrap`, `get_project_state`, `ask`) çağrılır.
2. **Fallback (yalnız MCP erişilemezse):** Yerel `HANDOFF.md` okunur ve *"second-brain-vault MCP erişilemediği için yerel HANDOFF.md okundu"* beyan edilir.
3. **Yazar Ama Okumaz:** `knowledge-base.md` ve `HANDOFF.md` yazılır; geçmiş/durum için ham okunmaz.
4. **Koda Geçmeden Önce:** Eylem alanına uyan kuralı [`rules/trigger-rule-action.md`](rules/trigger-rule-action.md) üzerinden oku; olmayan bilgiyi uydurma, sor.

## 1. Yazma Hedefleri
- Kalıcı hata/karar → `<repo-kök>/knowledge-base.md` (append, okuma) · Canlı durum/işler → `<repo-kök>/HANDOFF.md` (`TASK.md`/`TODO.md` açma)
- Mimari/bağımlılık → `PROJECT_BRIEF.md` · DB şema → `DB_MIGRATIONS.md` · Ürün/Terim/Tasarım/ADR → `PRODUCT.md`, `GLOSSARY.md`, `DESIGN.md`, `docs/adr/` · Rehber/Plan → `docs/KULLANICI_TEST_REHBERI.md`, `docs/kullanici-rehberi.html`, `docs/plans/`
- ⛔ Vault'a asla doğrudan yazma (salt okunur).

## 2. Oturum Sonu Adımları
1. **Öz-Doğrulama:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` çalıştır; bulgu varsa maks 2 tur kök neden onarımı yap.
2. **Rehberler:** Anlamlı özellik sonrası `docs/KULLANICI_TEST_REHBERI.md` (`FAA AC 121-24C`) ve `docs/kullanici-rehberi.html` (`check_user_guide.py`) güncelle; minor rötüşte atla ve beyan et.
3. **Yanıt Standardı:** `/caveman` + `FAA AC 121-24C` (telegrafik, dolgusuz, deterministik).
4. **Sahte Bitti, Tembel Erteleme & Workaround Yasağı:** 5 Katmanlı Dikey Dilim (DB → Backend/API → İstemci → UI + Skeleton → Döngü Kapanışı) kanıtlanmadan "BİTTİ" denmez; eksikse "YARIM" yaz ve `HANDOFF.md` §3 1. sıraya al. Onaylı kapsam/faz icrasında karmaşıklık bahanesiyle topu kullanıcıya atma ("sonraya bırakalım") ve kalıcı çözüm erişilebilirken geçici *workaround* sunma yasaktır (Adım 2.1 Plan-Before-Code, fazlı PRD kilidi ve `Surgical Changes` korunur; bilinçli tavan yalnız `// shortcut: <tavan>, <tetikleyici>` ile işaretlenir). Sprint bitiminde `/verify-sprint` öner.
5. **Canlı Dosya Senkronu & Tekillik:** Değişiklik varsa `PROJECT_BRIEF.md`, `DB_MIGRATIONS.md`, `docs/APIs/`, PRD, `knowledge-base.md`, `HANDOFF.md` güncelle. Sözlü hafıza vaadi yasak; tamamlanan işe "Sıradaki İş" başlığı konmaz.
6. **Devir Raporu & Tek-Tuş Kapanış:** Aşağıdaki bloğu bas; çalışma ağacı kirliyse commit mesajı + tag + **numaralı hızlı seçim menüsü** sun (`[1]` `/verify-sprint` + yeşilse `/commitx` *(Önerilen)* · `[2]` `/commitx` · `[3]` `/verify-sprint` · `[4]` bekle — onaysız `git commit`/`push` yasak).

```markdown
### 📝 OTURUM DEVİR & BİLGİ TABANI GÜNCELLEMESİ (HANDOFF & KB RAPORU)
- **Kullanıcı Test / HTML Rehberi:** [Güncellendi veya "Minor rötüş / kapsam dışı"]
- **Katman Bütünlüğü & Denetim:** [5 Katman · /verify-sprint veya "Kapsam dışı"]
- **PROJECT_BRIEF / DB_MIGRATIONS / KB / PRD / API Docs:** [Güncellenenler veya "Değişiklik yok"]
- **HANDOFF.md:** Kanıt metrikleri · Nerede kaldık · Yeni hata/karar
- **Sıradaki İşler (Canlı Görev Panosu):** [1. ⏭️ ..., 2. ⬜ ... veya "Açık iş yok"]
- **MCP / Aktif Skill / Uygulanan Kurallar:** [Kullanılanlar veya "kullanılmadı"]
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
| Frontend / i18n | `python .agent/skills/i18n-localization/scripts/i18n_checker.py` | [`i18n-enforcement.md`](rules/i18n-enforcement.md) |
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
| `knowledge-base-management.md` | TUTUM |
| `mcp-usage-enforcement.md` | TUTUM |
| `no-silent-wait.md` | TUTUM |

Ek kapı: `python .agent/skills/musgoku/scripts/rules_gates.py --strict` → `[OK]`. Yalnız `.agent/` veya `*.md` değiştiyse uygulama build/testleri atlanır ve beyan edilir. ⛔ **Bir şeyi doğrulamadıysan "yaptım" deme.**

## 4. Skill, Plan, Git, MCP & Tasarım
- **Yönlendirme:** [`skills/musgoku/SKILL.md`](skills/musgoku/SKILL.md) · [`rules/skill-trigger-routing.md`](rules/skill-trigger-routing.md). Bağlam gerektirdiğinde (`karpathy-guidelines`, `diagnosing-bugs`, `tdd`, `feature-architect`, `security-audit`, `denetci`) ilgili skill otonom açılır.
- **Çoklu Araç Plan Modu (`/plan`, `/council`, `/seal-plan`):** **Antigravity IDE**, **Antigravity CLI**, **Claude Code** ve **OpenCode** ortamlarında plan fiziksel `.md` dosyasına (`<artifact-dir>/` veya `.agent/plans/`) yazılır.
- **Git (C8 Sert Sınır):** ⛔ Açık onay olmadan `git commit` / `tag` / `push` yapma. `commitx`/`commitle` onayı sonrası `git-release-workflow` kesintisiz yürütülür.
- **MCP:** `second-brain-vault` (hafıza/karar), `context7` (yeni API/paket), `sequential-thinking` (3+ adımlı mimari karar). Kullanmadıysan "kullanmadım" de.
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
