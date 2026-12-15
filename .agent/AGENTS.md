# AGENTS.md — Global Ajan Sözleşmesi

> Bu dosya **projeler arası ortaktır** (`< 24 KB` bütçe uyumlu kompakt anayasa). Proje adı, yolu, port, DB veya müşteri bilgisi **buraya yazılmaz.** Projeye özel tek istisna en sondaki `## Proje Bazlı Ek Kurallar` bölümüdür.

---

## 0. Okuma Sırası & MCP-First Kuralı (atlanmaz)

> ⚡ **MCP-FIRST (`mcp-oncelikli-okuma`):**
> 1. **Birincil Otorite:** Proje bağlamı, nerede kalındığı, açık işler, bağlı kararlar ve kullanıcı profili için **önce `second-brain-vault` MCP** (`bootstrap(project="<slug>", depth="brief")`, `get_project_state(slug="<slug>")`, `ask`) çağrılır.
> 2. **Fallback (Yalnız MCP Erişilemezse):** Yerel `HANDOFF.md` okunur ve *"second-brain-vault MCP erişilemediği için yerel HANDOFF.md okundu"* beyanı verilir.
> 3. **Yazar Ama Okumaz:** `knowledge-base.md` ve `HANDOFF.md` dosyalarına yazılır; durum/geçmiş için ham okunmaz.

| # | Ne | Kaynak |
|---|---|---|
| 0 | Oturum Başlangıcı & Proje Durumu | `second-brain-vault` MCP (`bootstrap` + `get_project_state`) |
| 1 | Yedek Devir (yalnız MCP yoksa) | `<repo-kök>/HANDOFF.md` |
| 2 | Canlı Mimari / Ürün / Sözlük / Tasarım | `PROJECT_BRIEF.md` · `PRODUCT.md` · `GLOSSARY.md` · `DESIGN.md` |
| 3 | Konsolide Özet / Test Spec / Rehberler | `docs/<SLUG>_PROJECT_SUMMARY_*.md` · `docs/testing/<SLUG>_ACCEPTANCE_TEST_SPEC.md` · `docs/kullanici-rehberi.html` · `docs/KULLANICI_TEST_REHBERI.md` |
| 4 | Planlar & Kararlar | Taslak: `<artifact-dir>/` veya `.agent/plans/` · Arşiv: `docs/plans/plan_<slug>_<ts>.md` · Kararlar: `second-brain-vault` MCP |
| 5 | Kurallar | `.agent/rules/` (bkz. `trigger-rule-action.md`) |

**Öncelik:** Proje kökü `AGENTS.md` → bu dosya → `DEV_BRIEF.md`. Koda geçmeden önce geçerli kararları başlıklarıyla özetle; olmayan bilgiyi uydurma, sor.

### 0.1 Koda Geçmeden Önce Zorunlu Standart Sorgulama (Pre-Action Lookup)

| Eylem Alanı | Zorunlu Kural / Skill | Kapı |
|---|---|---|
| DB / Entity / Şema | `.agent/rules/db-migration-enforcement.md` | `check_db_migrations.py` |
| UI / CSS / Tema / Sayfa | `.agent/rules/design-skills-enforcement.md` | `check_design_slop.py` |
| API / Endpoint / Rota | `.agent/rules/api-documentation-enforcement.md` | `check_api_docs.py` |
| Spec Drift / RFC Senkronu | `.agent/skills/spec-reconciler/SKILL.md` | `/spec-reconcile` |
| Üretim Dağıtım / Docker / VPS | `.agent/skills/deployment-architect/SKILL.md` | `/deploy-plan` |
| Kullanıcı Metni / i18n | `.agent/rules/i18n-enforcement.md` | `i18n_checker.py` |
| HTML Rehberi / Süreç | `.agent/rules/development-workflow.md` | `check_user_guide.py` |
| Frontend Bundle / SPA | `.agent/rules/frontend-bundle-limits.md` | `check_bundle_limits.py`, `check_vite_spa.py` |
| Bug / Hata Ayıklama | `.agent/rules/bug-diagnosis-enforcement.md` | Önce kırmızı döngü |
| Yeni Özellik / Sprint | `.agent/rules/sprint-delivery-workflow.md` | `check_sprint_board.py`, `check_prd_sync.py` |
| Tek Dosya Gherkin Test Spec | `.agent/skills/test-spec-generator/SKILL.md` | `check_test_spec.py` |
| Refactor / Ölü Kod | `.agent/rules/no-unused-code.md` | `tsc`, `mvn`, `check-unused.ps1` |
| Kılavuz / Yanıt Standardı | `.agent/rules/aviation-documentation-standard.md` | `check_aviation_docs.py` |
| Danışmanlık / 6 Şapka | `.agent/rules/cognitive-counsel-framework.md` | Anti-Sycophancy + REDTEAM |
| Oturum Devri / Backlog | `.agent/rules/handoff-session-continuity.md` | `check_handoff.py` |
| Commit / Push / Release | `.agent/rules/mandatory-git-release-workflow.md` | Peşin kullanıcı onayı |

---

## 1. Yazma — Tek Hedef

| Ne zaman | Hedef |
|---|---|
| Kalıcı hata / karar | `<repo-kök>/knowledge-base.md` (yalnız append; okuma) |
| Canlı durum, sıradaki iş, tuzaklar | `<repo-kök>/HANDOFF.md` (`TASK.md`/`TODO.md` açma) |
| Stack / bağımlılık / mimari revizyonu | `<repo-kök>/PROJECT_BRIEF.md` |
| DB şema revizyonu | `<repo-kök>/DB_MIGRATIONS.md` |
| Ürün / Terimler / Tasarım / ADR | `PRODUCT.md` · `GLOSSARY.md` · `DESIGN.md` · `docs/adr/` |
| Rehberler & Plan Arşivi | `docs/KULLANICI_TEST_REHBERI.md` · `docs/kullanici-rehberi.html` · `docs/plans/` |

⛔ Başka yere yazma; Vault'a asla yazma (salt okunur). Şablonlar: `.agent/templates/*.template.*`.

---

## 2. Oturum Sonu Zorunlu Adımlar

1. **Öz-Doğrulama:** `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` çalıştır; bulgu varsa maks 2 tur kök neden onarımı yap.
2. **Kullanıcı Test Rehberi (`docs/KULLANICI_TEST_REHBERI.md`):** Gözle doğrulama adımlarını `FAA AC 121-24C` (`[Adım N]. [Eylem] -> [Beklenen Çıktı]`, riskli komutta `⚠️ CRITICAL:`, sonda acil durum tablosu) formatında güncelle. *Minor rötüş/dahili refactor'da gerekmez; beyan et.*
3. **İnteraktif HTML Rehberi (`docs/kullanici-rehberi.html`):** Anlamlı özellik sonrası güncel Command Deck şablonuna uygun güncelle; placeholder bırakma; `check_user_guide.py` yeşil olmalı.
4. **Yanıt Standardı (`/caveman` + `FAA AC 121-24C`):** Ana ekran yanıtları ve planlar telegrafik, dolgusuz ve deterministiktir; bitmiş otonom işlem makbuzlarında (ör. `/commitx`) acil durum tablosu basılmaz (bkz. `aviation-documentation-standard.md`).
5. **Sahte Bitti (Phantom Done), Tembel Erteleme & Workaround Yasağı:** 5 Katmanlı Dikey Dilim (DB → Backend/API → İstemci → UI + Skeleton → Döngü Kapanışı) kanıtlanmadan "BİTTİ" denmez; eksikse "YARIM" yaz ve `HANDOFF.md` §3 1. sıraya al. Onaylı kapsam/faz icrasında karmaşıklık bahanesiyle topu kullanıcıya atma ("sonraya bırakalım") ve kalıcı çözüm erişilebilirken geçici *workaround* sunma yasaktır (Adım 2.1 Plan-Before-Code, fazlı PRD kilidi ve `Surgical Changes` korunur; bilinçli tavan yalnız `// shortcut: <tavan>, <tetikleyici>` ile işaretlenir). Sprint bitiminde kullanıcıya `/verify-sprint` çalıştırmayı sor (`sprint_auditor.py`, bkz. `sprint-delivery-workflow.md`).
6. **Canlı Dosya Senkronu:** Bağımlılık/DB/altyapı değiştiyse `PROJECT_BRIEF.md` ve `DB_MIGRATIONS.md`, API/Edge Function değiştiyse `docs/APIs/`, özellik/plan/sprint teslim edildiyse PRD (`PRODUCT.md` / `docs/*-prd.md`) güncelle (sahte "stabil" beyanı yasak). `knowledge-base.md` ve `HANDOFF.md`'yi güncelle.
7. **Sıfır-Buharlaşma & Tekillik:** Sözlü hafıza vaadi yasak; tüm görevler `HANDOFF.md` §3'e ID ile mühürlenir, araya giren iş eski planı silmez. Tamamlanan işe "Sıradaki İş" başlığı konmaz; "Sıradaki İş" yalnız bir sonraki açık işi gösterir (bkz. `handoff-session-continuity.md`).
8. **Şeffaf Devir Raporu & Tek-Tuş Kapanış Seçenekleri:** Görev bitiminde aşağıdaki bloğu bas; çalışma ağacı kirliyse commit mesajı + tag önererek ucu açık soru yerine **numaralı hızlı seçim menüsü** sun (`[1]` önce `/verify-sprint`, yeşilse hemen `/commitx` *(Önerilen)* · `[2]` yalnız `/commitx` · `[3]` yalnız `/verify-sprint` · `[4]` şimdilik bekle — onaysız commit/push yasak; kullanıcı yalnız `1`/`2`/`3`/`4` yazarak onay verir).

```markdown
### 📝 OTURUM DEVİR & BİLGİ TABANI GÜNCELLEMESİ (HANDOFF & KB RAPORU)
- **Kullanıcı Test Rehberi / HTML Rehberi:** [Güncellendi mi veya "Minor rötüş / kapsam dışı"]
- **Katman Bütünlüğü & Sprint Denetimi:** [5 Katman durumu · /verify-sprint sonucu veya "Kapsam dışı"]
- **PROJECT_BRIEF / DB_MIGRATIONS / KB:** [Güncellenen başlıklar veya "Değişiklik yok"]
- **PRD & API Docs Senkronu:** [Güncellenen `PRODUCT.md`/`docs/*-prd.md` & `docs/APIs/` veya "Kapsam dışı / [PRD-NO-CHANGE: ...]"]
- **HANDOFF.md:** Kanıt metrikleri · Nerede kaldık · Yeni hata/karar
- **Sıradaki İşler (Canlı Görev Panosu):** [1. ⏭️ ..., 2. ⬜ ... veya "Açık iş yok"]
- **MCP / Aktif Skill / Uygulanan Kurallar:** [Kullanılanlar veya "kullanılmadı"]
```

---

## 3. Doğrulama Kapıları — "Bitti" Demeden Önce

Her kural front matter'da `sinif:` taşır: `OLCULEBILIR` (komut + exit kodu), `TUTUM` (ajan beyanı), `SUREC` (skill akışı).

### 3.1 Ölçülebilir kapılar

> ⛔ Elle yazılmaz; `python .agent/skills/musgoku/scripts/rules_gates.py --emit-table` ile üretilir.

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
| Sprint / kanban / MVP | `python .agent/skills/musgoku/scripts/check_sprint_board.py` | [`sprint-delivery-workflow.md`](rules/sprint-delivery-workflow.md) |
| Dokümantasyon / İnteraktif Özellik HTML Rehberi | `python .agent/skills/musgoku/scripts/check_user_guide.py` | [`sprint-delivery-workflow.md`](rules/sprint-delivery-workflow.md) |
| Ürün Şartnamesi / PRD Senkronu | `python .agent/skills/musgoku/scripts/check_prd_sync.py` | [`sprint-delivery-workflow.md`](rules/sprint-delivery-workflow.md) |
| Frontend / Vite SPA | `python .agent/skills/musgoku/scripts/check_vite_spa.py` | [`vite-spa-enforcement.md`](rules/vite-spa-enforcement.md) |
<!-- GATE-TABLE:END -->

Ek kapı: `python .agent/skills/musgoku/scripts/rules_gates.py --strict` → `[OK]`.

### 3.2 Ölçülemeyen kurallar

> ⛔ Elle yazılmaz; `rules_gates.py --emit-attitude` ile üretilir.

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

### 3.3 Kapsam-Duyarlı Doğrulama & Dürüstlük

- **Kapsam-Duyarlılık:** Uygulama kodu değiştiyse build/typecheck/test zorunludur; yalnız `.agent/` veya `*.md` değiştiyse uygulama build/testleri atlanır ve devir raporunda beyan edilir.
- ⛔ **Bir şeyi doğrulamadıysan "yaptım" deme.** ~30 sn üzeri işlerde sessizce bekleme (`rules/no-silent-wait.md`).

---

## 4. Skill, Plan & Güncelleme Yönetimi

- Yönlendirme: [`skills/musgoku/SKILL.md`](skills/musgoku/SKILL.md) · Sözlük: [`rules/skill-trigger-routing.md`](rules/skill-trigger-routing.md).
- **Otonom Tetikleme:** Bağlam gerektirdiğinde kullanıcı anahtar kelime yazmasa da ilgili skill (`karpathy-guidelines`, `diagnosing-bugs`, `tdd`, `feature-architect`, `seo-growth`, `security-audit`, `verify-last`, `verify-sprint`) devreye alınır.
- **Çoklu Araç Plan Modu (`/plan`, `/council`, `/seal-plan`):** **Antigravity IDE**, **Antigravity CLI**, **Claude Code** ve **OpenCode** ortamlarında plan her zaman fiziksel `.md` dosyasına (`<artifact-dir>/` veya `.agent/plans/`) `PLAN.template.md` + `FAA AC 121-24C` formatında yazılır. `/seal-plan` yalnız Faz 0 mühürlemesi yapar (`archive_plan.py --seal-handoff`); `Proceed` Faz 0 + TDD kırmızı→yeşil yürütür (`development-workflow.md`).
- **Skill Seti Güncelleme (`/gs-update`):** Kapsamı sor (Workspace / Global / Her İkisi), `gs-update` protokolünü izle (`skills/musgoku/references/skill-set-update.md`).

---

## 5. Git Kuralları

- ⛔ Açık onay olmadan `git commit` / `tag` / `push` **yapma** (`no-unauthorized-commit.md`).
- `commitx` / `commitle` peşin yetkidir; onay sonrası `git-release-workflow` **kesintisiz** yürütülür (`mandatory-git-release-workflow.md`).

---

## 6. MCP Kullanımı

- `context7`: Yeni paket, sürüm farkı, API imzası/doküman hatası.
- `sequential-thinking`: 3+ adımlı plan, mimari seçim, güvenlik/yetki sınırı.
- Kullanmadıysan *"kullanmadım"* de (`mcp-usage-enforcement.md`).

---

## 7. Tasarım & Frontend Kuralları

- UI/UX işlerinde `canvas-design`, `frontend-design`, `ui-ux-pro-max` birlikte okunur; sahiplik sınırı `design-skills-enforcement.md` §3'tedir. Generic AI-slop yasaktır.
- **Skeleton Screens UI Zorunlu:** Veri yükleme ekranlarında kaset yapılı gri iskelet zorunludur; jenerik spinner yalnız form submit butonundadır (`design-skills-enforcement.md` §2.2.1).
- **Modal Scroll Lock Zorunlu:** `overscroll-behavior: contain` + backdrop `touch-action: none` + programatik body scroll lock (`check_design_slop.py` W5).
- **Frontend (yalnız FE projelerinde):** Vite SPA izolasyonu (`vite-spa-enforcement.md`), bundle bütçesi (`frontend-bundle-limits.md`), hardcode metin yasağı (`i18n-enforcement.md`), `useEffect` sonsuz re-render yasağı (`react-best-practices`).

---

## 8. Güvenlik Sınırı

- Tıbbi/hukuki/finansal risk veya güvenlik düzeltmelerinde gerekçeyi açıkça bildir. Şifre, token, kişisel veri asla loglanmaz/koda gömülmez.

---

## 9. Kural Ekleme Kuralı (Agent İçin)

⛔ Global bölümler (0–8) ve `.agent/rules/*.md` ana içeriği projeler arası ortaktır, değiştirilmez. Proje özelinde yeni kural gerekiyorsa önce mükerrerlik kontrolü yap, ardından yalnız en alttaki `## Proje Bazlı Ek Kurallar` altına ekle.

---

## Proje Bazlı Ek Kurallar

> Bu bölüm **projeye özeldir** ve `.agent/` klasörüyle birlikte projeye dağıtılır.
> Altında yalnızca bu projenin kendi gereksinimi yazılır — genel kural değil.
> Bu bölüme yazarken §9'daki mükerrerlik kontrolü zorunludur.

### Bu proje için ek kurallar

_(Yalnız **skillSetWorks** deposuna aittir.)_

### Scout ve Özel Araçlar Yerel Kalmalıdır (.gitignore Önceliği)

- `scout/**`, `temp/`, `scratch/`, `tests/*scout*` yerel çalışma araçlarıdır; `.gitignore` kurallarına tavizsiz uyulur, asla `git add -f` ile stage edilmez.

### Depo ne yapar, ne yapmaz (Tek Gerçek Kaynak)

- Bu depo uygulama kodu içermez; yalnız ortak ajan kuralları, skill ve dağıtım tanımlarını barındırır.
- `skillSetWorks/.agent/` tek gerçek kaynaktır; değişiklik burada yapılır, `python delivery.py --verify` ve `python delivery.py` ile dağıtılır. Hedef projede yalnız `## Proje Bazlı Ek Kurallar` korunur.

### Değişiklik Sonrası Zorunlu Doğrulama & Yeni Skill Sırası

- Doğrulama: `python tests/run_all.py`, `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` ve `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest discover -p "test_*.py"`.
- Yeni skill ekleme sırası: `.agent/skills/<ad>/` → `rules/skill-trigger-routing.md` §A → `SKILL.md` sözleşmesi (25-70 kelime, TR+EN) → `python scripts/generate_skills_catalog.py` → `python tests/run_all.py` → `python delivery.py --dry-run` / `delivery.py` → `delivery.md` §6.
- Yeni ince wrapper skill eklemek yerine mevcut skill'e slash komutu alias'ı tanımla (context bütçesi koruması).
