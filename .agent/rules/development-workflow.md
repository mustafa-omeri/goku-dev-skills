---
name: MuSGoKu Development Workflow
description: Her geliştirme talebinde doğru sırada skill okuma, MCP kullanımı, kalite kontrolü, devir güncellemesi ve kullanıcı onayı adımlarını tanımlar.
sinif: SUREC
---

# 🔀 MuSGoKu Geliştirme İş Akışı

---

## Adım 0 — Oturum Köprüsü (⚡ MCP-First)

- ⭐ **Birincil / Zorunlu (Second Brain MCP):** Kod yazmadan, düzeltme yapmadan, test koşmadan veya *"sıradaki işler / nerede kaldık / açık işler"* sorularını yanıtlamadan önce `.mcp.json`'da tanımlı `second-brain-vault` MCP sunucusunu çağır:
  1. `bootstrap(project="<slug>", depth="brief")` — proje bağlamı, geliştirici profili, kural ve kanıtlı dersler.
  2. `get_project_state(slug="<slug>", depth="full")` — aktif durum, nerede kaldık, açık işler, tarihsel bağlam ve **Kesin Başlangıç Sırası** kararı.
  3. Mimari kural ve kilitli kararlar için `ask(question="...")` veya `get_decision(slug="...")`.
- ⚠️ **Yedek / Fallback (Yalnızca MCP Erişilemezse):** Yerel dosya okuma fallback'tir; **yalnızca `second-brain-vault` erişilemez olduğunda** repo kökündeki `HANDOFF.md` ve süreç dosyalarını oku. Ajan sessiz düşüş yapamaz, MCP hatasını belirtmelidir. MCP çalıştığında yerel görev/hafıza dosyaları (`HANDOFF.md`, `KANBAN.md`, `docs/plans/`, `knowledge-base.md`) ham okunmaz — yalnız yazılır (token tasarrufu: ~15.000 → ~1.500).
- Projenin iş kavramları ve ortak dili için varsa `GLOSSARY.md` dosyasını oku.
- Dosya yoksa veya boşsa kendin yaz.
- ⛔ **Mükerrer Görev Dosyası Yasağı (Anti-Task-File Proliferation):** `TASK.md`, `ACTIVE_TASK.md`, `TODO.md` gibi ad-hoc takip dosyaları AÇILMAZ. Kullanıcı talep etse dahi, tek kaynağın `HANDOFF.md` (§3 Sıradaki İşler & Aktif Görev) olduğu nazikçe ve güvenle beyan edilir.
- Ayrıntı: [handoff-session-continuity.md](./handoff-session-continuity.md) · [mcp-usage-enforcement.md](./mcp-usage-enforcement.md)

---

## Adım 1 — Talebi analiz et ve skill seç

Genel matris ve yönlendirme:
[`.agent\skills\musgoku\SKILL.md`](../skills/musgoku/SKILL.md)

Backend için ayrıntılı matris `references\` altındaki dosyaların içindedir.

---

## Adım 2 — Best practice ve hafıza doğrulaması (MCP)

| Durum | MCP |
|---|---|
| Oturum başlangıcı, nerede kaldık, aktif durum | `second-brain-vault` → `bootstrap` + `get_project_state` |
| Mimari kural, bağlayıcı karar, profil sorgusu | `second-brain-vault` → `ask` / `get_decision` / `get_profile` |
| Kütüphane API'si değişmiş olabilir | `context7` → `resolve-library-id` → `query-docs` |
| Karmaşık mimari karar, güvenlik sınırı | `sequential-thinking` |
| 2+ alternatifli mimari karar, kütüphane seçimi, teknoloji ikilemleri | `council` / `karpathy-guidelines` (3 Aşamalı Kör Hakemlik & Borda Skoru) |
| UI testi / ekran incelemesi | tarayıcı/ekran aracı (proje yapısına göre) |
| Dosya arama / proje keşfi (yedek) | dosya sistemi aracı |

Tetikleyici tablosu ve sınırlar: [mcp-usage-enforcement.md](./mcp-usage-enforcement.md)

---

## Adım 2.1 — Uygulama Planı, 3. Parti Açık Kaynak Araştırması ve Kullanıcı İnceleme/Onay Kapısı

> Tam detaylar (5 halka, §1.4 stratejik boyutlar, `--ui-preview` ve kardeş repo akışı): [`.agent/references/rules/development-workflow-details.md`](../references/rules/development-workflow-details.md)

⛔ **KESİN KURAL:** "Nasıl yapılacağı" planlanmadan DOĞRUDAN KODA BAŞLAMAK YASAKTIR. Serbest metinli ad-hoc plan yasaktır; `doc-coauthoring`, `musgoku`, `tdd` ve `sprint-delivery-workflow` otonom devreye girer.

1. **Uygulama Planı (Council Deliberation Threshold):** 2+ mimari alternatifte `council` (`Option A`, `Option B`, `Option C` + Borda; tek alternatifte trivial bypass). Plan şunları içerir: **5 Katmanlı Dikey Dilim** (DB → Backend → Client → UI → Loop Closure), **TDD Dikiş Noktaları (`seam`)**, **Gherkin Kabul Kriterleri**, **WIP ≤ 3 faz dökümü**, **E2E 5 Halka** ve **§1.4 Stratejik Boyutlar** (`Next-State`, `Gap Discovery`, `PRODUCT.md`/`DESIGN.md`, `FinOps`).
2. **Sessiz Mock Yasağı:** Gerçek DB/backend gerektiren işi bildirmeden `localStorage`/mock arkasına bağlamak ihlaldir; prototipte `// TODO: MOCK - NOT CONNECTED TO BACKEND` zorunludur.
3. **3. Parti & Açık Kaynak Önceliği:** MIT/Apache 2.0/BSD açık kaynak alternatifler önceliklidir.
4. **Tema/UX/Wireframe Planı:** UI işlerinde `DESIGN.md`, `theme-skeleton-matching.md`, `get_component.py`, 4 UX durumu, Zero-CLS Skeleton Screen UI, 3 cihaz ergonomisi ve Tier 1 `Before -> After` Wireframe (veya `--ui-preview` Tier 3 `UI-PREVIEW-LOCK`) tanımlanır.
5. **Pre-Edit Impact & Blast Radius:** Paylaşılan sembolü değiştirmeden önce `grep` ile tüm çağıranlar bulunur ve aynı işlemde güncellenir; bug fix'te önce kırmızı döngü kurulur.
6. **Açık Onay Kapısı:** Plan sunulup kullanıcıdan açık onay alınmadan Adım 3'e geçilmez.

---

## Adım 2.2 — Çoklu Araç Plan Modu (`/plan` — Antigravity IDE, Antigravity CLI, Claude Code, OpenCode, Genel CLI) ve Proceed İcra Protokolü

1. **Fiziksel `.md` Plan & FAA AC 121-24C:** Plan **ASLA yalnız sohbet çıktısı olarak** bırakılmaz; `.agent/templates/PLAN.template.md` + `FAA AC 121-24C` standardıyla `<artifact-dir>/` (IDE/CLI) veya `.agent/plans/` içine yazılır (`check_aviation_docs.py`). Tier 1+ işlerde `consult_plan` + `verify_plan_completeness` çalıştırılır (Vault'a yazılmaz, ADR/Playbook adayları `knowledge-base.md`'ye işlenir).
2. **2-Modlu Onay (`/seal-plan` vs `Proceed`):**
   - **Mod A (`/seal-plan`, `"mühürle"`, `"bunları plana dahil et"`, `"todo olarak ekle"`, `"sıraya al"`):** Yalnız Faz 0 (`archive_plan.py --plan <plan> --slug <slug> --seal-handoff`) çalışır; `docs/plans/` + `HANDOFF.md` §3 + `KANBAN.md` mühürlenir, **koda dokunulmaz**.
   - **Mod B (`Proceed` / `"onaylıyorum"` / `"başla"`):** Önce **Faz 0** (`archive_plan.py`, `HANDOFF.md` §3, `KANBAN.md`, varsa `sync_sibling_handoff.py` — farklı dizinde `ASK_USER_PREFER_SIBLING_AGENT`), sonra sırasıyla **Faz 1** (Gherkin + KANBAN `Yapılıyor`), **Faz 2** (Red Loop — seam testi FAIL), **Faz 3** (Green Loop — minimal PASS), **Faz 4** (5 katman + Skeleton UI) ve **Faz 5** (`python .agent/skills/musgoku/scripts/run_all_gates.py --self-check` maks 2 tur onarım, PRD/API docs/`HANDOFF.md` senkronu, `archive_plan.py --walkthrough`).

---

## Adım 3 — Geliştir

1. İlgili skill'leri oku ve kurallarına uy.
2. ⛔ **TDD Kırmızı → Yeşil Döngüsü (Red-Green-Refactor):** Yeni iş mantığı, servis, endpoint, yardımcı fonksiyon veya veri dönüşümü geliştirirken doğrudan üretim kodunu yazmak YASAKTIR (`tdd` skill'i devreye girer):
   - **Aşama 1 (Kırmızı Test):** Önceden belirlenen dikiş noktasında (`seam`) başarısız olan test yazılır ve testin kırmızıya düştüğü çalıştırılarak kanıtlanır. Dahili/private metotlar mock'lanmaz; genel arayüzün davranışı test edilir.
   - **Aşama 2 (Minimal Geçiş Kodu):** Yalnızca o testi yeşile çevirecek kadar minimal üretim kodu yazılır (spekülatif kod veya geleceğe dönük hayali yapılar eklenmez).
   - **Aşama 3 (Yeşil Doğrulama):** Test çalıştırılır ve yeşile döndüğü kanıtlanır. Döngü başına tek dikey dilim (tracer bullet) ilerlenir.
3. Kodu yaz — DRY, guard clauses, erken return, tip güvenliği.
4. Frontend projesi ise i18n anahtarlarını **her iki dil dosyasına** ekle.
5. Backend, Next.js API, FastAPI, Express/NestJS veya Supabase Edge Function endpoint'i eklendi/güncellendiyse `docs/APIs/` dokümantasyonunu aynı değişiklikte güncelle (`check_api_docs.py` yeşil olmalı).
6. Veritabanı şeması, tablo, kolon veya entity revizyonu yapıldıysa `DB_MIGRATIONS.md` dosyasını VE canlı mimari belgesi olan `PROJECT_BRIEF.md` (Veritabanı Modeli / Şema) dosyasını eşzamanlı (İkili Eşleme - Dual Mapping) güncelle.
7. Yeni paket/bağımlılık (`package.json`, `pom.xml`, `requirements.txt`), yeni altyapı bileşeni veya sunucusuz işlev (Edge Function, worker, Lambda) eklendiyse `PROJECT_BRIEF.md` dosyasını aynı değişiklikte güncelle.
8. Projede PRD (`PRODUCT.md` / `docs/**/*prd*.md`) varsa ve yeni özellik, kapsam değişikliği veya sprint/plan teslimatı yapıldıysa PRD'yi aynı oturumda güncelle (`check_prd_sync.py` yeşil olmalı; kapsam dışı dahili refactor'da `HANDOFF.md` içine `[PRD-NO-CHANGE: gerekçe]` yaz).
9. Mevcut kodun akışını ve iş mantığını bozma; refactor'ı ayrı adımda yap (`code-review` ve `codebase-design` ilkeleriyle).
10. Frontend projesinde yeni veya güncellenen bir arayüz (sayfa, dashboard, form, tablo, bileşen) üretiliyorsa; `frontend-design`, `ui-ux-pro-max` ve (Tailwind ise) `ui-styling` kurallarına uymak zorunludur. Tekdüze "AI-slop" arayüzler testler geçse dahi teslim edilemez (bkz. `sprint-delivery-workflow.md` §6.1).
11. ⛔ **Onaylı Kapsamda Tam İcra & Workaround Yasağı (Post-Approval Completeness):** Adım 2.1/2.2 onayı alındıktan sonra (veya tek atışlık `Tier 0` görevlerde) ajan, uzunluk veya karmaşıklık bahanesiyle işi yarıda bırakıp *"testleri/kalan ucu sonraya bırakalım, siz bağlayın"* diyemez; onaylı dilimi test ve dokümantasyonuyla tek seferde kapatır. Kalıcı çözüm erişilebilirken geçici yama (*workaround*) önerilmez; bilinçli mimari kısayol zorunluysa mutlaka `// shortcut: <tavan>, <yükseltme tetikleyicisi>` sözleşmesiyle işaretlenir (`karpathy-guidelines` §2 & §4). Bu ilke yalnızca **onaylı aktif kapsam/faz** içinde geçerlidir; Plan-Before-Code kapısını, `Surgical Changes` sınırını ve fazlı PRD kilitlerini (`G0..G4`) asla aşamaz.

---

## Adım 4 — Kalite kapıları

Kapılar `.agent\AGENTS.md` §3'ün kaynağıdır; buradaki tablo **üretilir** ve
bayatlığı `rules_gates.py` hata olarak raporlar. Kaynak: kural dosyalarının
front matter `sinif:` / `kapi:` alanları.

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
| Frontend / i18n | `python .agent/skills/i18n-localization/scripts/i18n_checker.py` | [`i18n-enforcement.md`](./i18n-enforcement.md) |
| TypeScript / React | `npx tsc --noEmit` | [`no-unused-code.md`](./no-unused-code.md) |
| Java / Spring derleme | `mvn clean test-compile` | [`no-unused-code.md`](./no-unused-code.md) |
| Java / kullanılmayan kod | `pwsh -NoProfile -File .agent/skills/musgoku/scripts/check-unused.ps1` | [`no-unused-code.md`](./no-unused-code.md) |
| Proje Mimarisi / Canlı Brief | `python .agent/skills/musgoku/scripts/check_project_brief.py` | [`project-brief-maintenance.md`](./project-brief-maintenance.md) |
| Skill sözleşmesi / tetikleyici sözlüğü | `cd .agent/skills/ui-ux-pro-max/scripts/tests && python -m unittest test_skill_contracts` | [`skill-trigger-routing.md`](./skill-trigger-routing.md) |
| Sprint / kanban / MVP | `python .agent/skills/musgoku/scripts/check_sprint_board.py` | [`sprint-delivery-workflow.md`](./sprint-delivery-workflow.md) |
| Dokümantasyon / İnteraktif Özellik HTML Rehberi | `python .agent/skills/musgoku/scripts/check_user_guide.py` | [`sprint-delivery-workflow.md`](./sprint-delivery-workflow.md) |
| Ürün Şartnamesi / PRD Senkronu | `python .agent/skills/musgoku/scripts/check_prd_sync.py` | [`sprint-delivery-workflow.md`](./sprint-delivery-workflow.md) |
| Frontend / Vite SPA | `python .agent/skills/musgoku/scripts/check_vite_spa.py` | [`vite-spa-enforcement.md`](./vite-spa-enforcement.md) |
<!-- GATE-TABLE:END -->

**Kapısız iki ölçüm** (ölçülebilir değil, gözle bakılır):

| Ölçüm | Sınır |
|---|---|
| Dosya boyutu | Java 300 LOC · React/TSX 200 satır |
| Kural setinin kendisi | `python .agent/skills/musgoku/scripts/rules_gates.py --strict` → `[OK]` |

Ayrıntı: [no-unused-code.md](./no-unused-code.md) ·
[AGENTS.md §3](../AGENTS.md)

### Kapsam-Duyarlı Kapı Çalıştırma İlkesi (Scope-Aware Verification)

⛔ **Körlemesine Test Koşturma Yasağı:**
Yukarıdaki ölçülebilir kapı komutları (`npm run build`, `pnpm test`, `npx tsc`, `mvn clean compile`, `test:e2e`) **yalnızca ilgili etki alanındaki dosyalar değiştiğinde** çalıştırılır:

1. **Uygulama Kodu Değiştiğinde (`src/**`, `components/**`, `api/**`, `package.json`, `pom.xml` vb.):**
   - İlgili derleme (`build`), tip (`typecheck`), birim ve e2e test komutları **ZORUNLUDUR**.
2. **Yalnızca Ajan Kuralları veya Dokümantasyon Değiştiğinde (`.agent/**`, `*.md`, `docs/**`, `.gitignore`):**
   - Uygulama build'i (`npm run build`, `pnpm build`), testleri (`pnpm test`, `mvn test`) ve e2e testler **ÇALIŞTIRILMAZ (ATLANIR / SKIPPED)**. Kaynak kod değişmediği için testlerin kırılma riski yoktur; çalıştırmak gereksiz token, CPU ve zaman israfıdır.
   - Varsa yalnızca ilgili kural kapısı (`python .agent/skills/musgoku/scripts/rules_gates.py` vb.) çalıştırılır.
   - Devir raporunda dürüstçe beyan edilir: *"Uygulama Testleri: Kapsam dışı (Yalnızca .agent/ ve dokümantasyon değişti)"*.

---

## Adım 4.1 — Kullanıcı Test Edilebilirliği ve Test Rehberi (docs/KULLANICI_TEST_REHBERI.md)

1. **Her çıktı test edilebilir olmalı:** Her geliştirme, düzeltme veya sprint teslimatında
   çıktı kullanıcı tarafından test edilebilir olmalıdır.
2. **Rehber güncellemesi:** `docs/KULLANICI_TEST_REHBERI.md` dosyası yoksa
   `.agent/templates/KULLANICI_TEST_REHBERI.template.md` şablonundan oluşturulur; varsa
   bu adımda yapılan işin tarayıcıda veya konsolda nasıl adım adım test edileceği rehbere eklenir.
3. ⛔ **Otomasyon Yeşilliği Yanılgısına Düşme (Kritik Ders):**
   Otomasyon testlerinin (`pnpm test`, `typecheck`, `test:e2e`, `mvn test`) yeşil olması,
   kodun syntax ve birim düzeyinde çalıştığını kanıtlar; ancak kullanıcının kendi gözüyle
   tarayıcıda bu özellikleri adım adım nasıl doğrulayacağını göstermez.
   `docs/KULLANICI_TEST_REHBERI.md` güncellenmeden veya kullanıcıya adım adım test yöntemi
   sunulmadan teslimat tamamlanmış sayılamaz ve commit onayına geçilemez!
4. 💡 **İstisna (Minor Rötüş & Dahili Değişiklikler):**
   Mevcut kullanıcı akışını, ekran bileşenlerini veya kabul senaryolarını değiştirmeyen minor rötüşlar
   (CSS boşluk/renk ince ayarı, dahili refactoring, tip güvenliği/düzeltmesi, typo, kod içi yorum)
   için rehbere gereksiz satır eklenmez ve dosya işlemi yapılmaz.
   Bu durumda commit onayında ve devir raporunda:
   *"Kullanıcı Test Rehberi: Güncelleme gerekmedi (Minor rötüş / mevcut senaryolar geçerli)"*
   olarak beyan edilir ve gerekiyorsa rehberdeki hangi mevcut adımın geçerli olduğu belirtilir.
5. ⛔ **Veri Toplayan/Üreten Özelliklerde 3 Katmanlı Doğrulama Zorunluluğu:**
   Bir form, bildirim veya veri akışı teslim edildiğinde rehber ve test adımları yalnızca ekrandaki başarı mesajıyla (toast/modal) sınırlı kalamaz; şu 3 katmanı içermek **zorundadır**:
   - **Katman 1 (Görsel UX):** Form alanlarını doldur, gönder, başarı toast/bildirimini ve formun temizlendiğini gör.
   - **Katman 2 (Ağ / Network Doğrulaması):** Tarayıcı F12 Geliştirici Araçları → Network sekmesinde giden HTTP isteğinin (API / Supabase REST) `201 Created` veya `200 OK` döndüğünü ve giden payload'u doğrula.
   - **Katman 3 (Veritabanı Kalıcılık Doğrulaması):** Veritabanı sorgusuyla (`SELECT ... FROM ... ORDER BY created_at DESC LIMIT 1;`) veya Admin panelinde yeni satırın oluştuğunu kanıtla. DB kanıtı sunulmayan hiçbir veri toplama özelliği "DONE" kabul edilemez.
6. ⛔ **UI/UX Kalite Kapısı ve Anti-Slop Kontrolü:**
   Yeni veya güncellenen bir sayfa, tablo veya form teslim edilirken; tasarımın `frontend-design` ve `ui-ux-pro-max` standartlarını karşıladığı, tekdüze gri kutulardan kaçınıldığı, net görsel hiyerarşi ve durum rozetleri sağlandığı rehberde gözle doğrulanmalıdır. Gözle profesyonel görünmeyen arayüz tamamlanmış sayılamaz.
7. ⛔ **3 Cihaz Ergonomisi ve Adaptif Modal Doğrulaması (Responsive UX Verification):**
   Arayüz veya modal içeren her teslimatta, kullanıcının bizzat gözüyle test edebilmesi için `docs/KULLANICI_TEST_REHBERI.md` içine şu 3 senaryonun eklenmesi zorunludur:
   - **Mobil (375px/414px F12 Cihaz Simülasyonu):** Tek sütun akışı, başparmakla butonlara erişim, formların yatay taşmaması ve açılan modalın alttan gelen Bottom Sheet (Drawer) olarak açılıp parmakla kaydırılabilmesi.
   - **Tablet (768px – 1024px iPad Simülasyonu):** 2 sütunlu dengeli düzen veya split-view, dokunmatik buton aralıkları, katlanabilir sidebar.
   - **Masaüstü (> 1024px):** Çok sütunlu zengin yerleşim, ortalanmış modal dialog ve hover durumları.

8. ⛔ **Sahte Bitti (Phantom Done) ve Katman Bütünlüğü Denetimi:**
   Otomasyon veya mock testlerinin yeşil olmasına aldanarak teslimatı "Bitti" ilan etmek AĞIR İHLALDİR. 5 Katmanlı Dikey Dilim (1. DB Şeması & Migration, 2. View/RPC/Sorgu, 3. API & İstemci Entegrasyonu, 4. Arayüz & Eylem/İzleme, 5. Yönetim/Admin Giriş Formu) doğrulanmadan hiçbir veri tabanlı iş tamamlanamaz. Herhangi bir katman eksikse teslimat "YARIM (Eksik Katman: ...)" olarak raporlanır ve eksik parça `HANDOFF.md` §3 Sıradaki İşler tablosuna kaydedilir (bkz. `sprint-delivery-workflow.md` §6.2).

---

## Adım 4.2 — İnteraktif Özellik ve Kullanım HTML Rehberi (docs/kullanici-rehberi.html)

1. **Kalıcı ve Detaylı Özellik Dokümantasyonu:** Her gerekli ve anlamlı geliştirme sonrasında, geliştirilen veya revize edilen tüm özelliklerin mimari yapılışını ve adım adım kullanımını anlatan `docs/kullanici-rehberi.html` (veya İngilizce projelerde `docs/user-guide.html`) dosyası güncellenir (yoksa `.agent/templates/KULLANICI_REHBERI.template.html` şablonundan oluşturulur).
   ⛔ **Şablon Sapması ve Miras Yapıda Kilitlenme Yasağı (Anti-Drift & Auto-Migration Rule):** Dosya diskte zaten mevcut olsa dahi, eğer dosyanın ana mimari iskeleti (Obsidian Command Deck, 3-tier tokenlar, app-layout dock, collapsible sidebar, master-detail çekmece) güncel `.agent/templates/KULLANICI_REHBERI.template.html` şablonuna uymuyorsa, ajan eski yapı üzerine yeni kart ekleyemez. Dosyanın ana iskeleti güncel şablon mimarisine migrate edilir ve mevcut tüm özellik kartları yeni 3 sekmeli (`🏗️ 5 Katman`, `🚀 Playbook`, `📱 Skeleton & Durumlar`) kart yapısına dönüştürülür.
   ⛔ **Şablon Kalıntısı Yasağı (Anti-Placeholder Leak):** Şablondaki örnek sahte veriler (`supabase/migrations/...`, `compute-kpi`, `{{PROJE_ADI}}` vb.) teslim edilen rehberde ASLA bırakılamaz. Projenin gerçek DB, backend ve frontend bileşenleri yazılmalıdır.
   🛡️ **Zorunlu Kapı Doğrulaması:** `python .agent/skills/musgoku/scripts/check_user_guide.py` kapısı çalıştırılmadan ve yeşil alınmadan iş tamamlandı sayılamaz.
2. **Her Özellikte 4 Zorunlu Bölüm:**
   - **1. Ne İşe Yarar / Amaç:** İş değeri, hangi problemi çözdüğü ve kullanıcının ne kazandığı.
   - **2. Nasıl Yapıldı? (5 Katmanlı Dikey Dilim):**
     * *Veritabanı:* Tablo, kolon, migration veya entity detayları.
     * *Backend / API / RPC:* Endpoint metodu, URL, request/response yapısı, güvenlik filtreleri.
     * *İstemci Entegrasyonu:* Servis çağrısı, store/state yönetimi, query/cache.
     * *Arayüz / UI Bileşenleri:* Bileşen ağacı, form validasyonu, kullanıcı etkileşimleri.
     * *Skeleton Screens UI:* Veri yüklenirken gösterilen gri tonlu wireframe/kaset yapısı.
   - **3. Nasıl Kullanılır? (Adım Adım Kullanım Playbook'u):**
     * Sayfa veya ekran rotası (`/ornek-sayfa`).
     * Tıklanacak buton ve menülerin tam metinleri (örn. `"Yeni Ekle"` -> `"Kaydet"`).
     * Form alanlarına girilecek veriler ve doğrulama ipuçları.
     * Başarılı akış ve beklenen sonuç.
   - **4. Arayüz ve UX Durumları:**
     * Skeleton screens yükleme durumu.
     * Normal / dolu verili durum.
     * Boş durum (Empty state).
     * Hata ve yeniden dene (Error & Retry) durumu.
3. 💡 **İstisna (Minor Rötüş & Dahili Değişiklikler):**
   Mevcut kullanıcı akışını, ekran bileşenlerini veya kabul senaryolarını değiştirmeyen minor rötüşlar (CSS boşluk/renk ince ayarı, dahili refactoring, tip güvenliği/düzeltmesi, typo) için HTML rehberine satır eklenmez. Raporda *"Özellik HTML Rehberi: Güncelleme gerekmedi (Minor rötüş / mevcut senaryolar geçerli)"* beyan edilir.

---

## Adım 4.3 — Doğrulama Bulgularının Yönetimi ve Yaşam Döngüsü (VFRLP)

1. ⛔ **Bulguların Pasif Metin Olarak Bırakılması veya Doğrudan Koda Dalıp Bulguları Unutma Yasağı (Anti-Passive Audit & Zero-Loss Rule):**
   `/verify-prd`, `/verify-sprint`, `/verify-last` veya `/smoke-test` çalıştırıldığında tespit edilen eksik katmanlar, Sahte Bitti (Phantom Done) durumları, kırık testler, çalışma zamanı smoke bulguları (`API_SMOKE_500`, `UI_CONSOLE_ERROR`, `BROKEN_DATA_PIPELINE`), kalite kapısı hataları veya şartname sapmaları ASLA sadece sohbete Markdown çıktısı basılarak bırakılamaz! Aynı şekilde kullanıcı onarımı onayladığında ajan doğrudan koda dalıp 4-6. bulguları sohbet geçmişinde unutmaya terk edemez; önce **Faz 0 (Sıfır-Kayıplı Dosya Dağıtımı)**, ardından **Faz 1..N (Dilimli Cerrahi Onarım)** yürütülür. Endpoint/sprint sonu `/verify-last` ve `/verify-sprint` akışlarında `smoke_runner.py` (Seçenek A+B, TestSprite limitinde yerel canlı E2E fallback) bulgu yakaladığında ajan ara onay sormadan `fix-bug`/`tdd` ile hatayı düzeltip `0 bulgu` alana kadar tekrar doğrular.
2. 📖 **Tarih Damgalı 4 Bölümlü PRD Senkronizasyonu (`## BULGULAR` Audit Trail):**
   `/verify-prd` denetiminde projenin `PRODUCT.md`, `docs/*-prd.md` veya `docs/FEATURES.md` dokümanı altına `## BULGULAR (DENETİM RAPORU — [YYYY-MM-DD HH:mm])` ana başlığı açılarak yalnızca özet tablo değil, raporun **4 ana bölümünün tamamı** hiçbir madde kırpılmadan kalıcı olarak işlenir:
   - `### 1. Katman Bütünlüğü Matrisi (Full-Stack Slice Audit)`: `| Özellik / Modül (PRD / RFC) | 1. DB / Şema | 2. Backend / RPC | 3. İstemci API | 4. UI & Skeleton | 5. Döngü Kapanışı | Nihai Hüküm |`
   - `### 2. Tespit Edilen Sahte Bitti (Phantom Done), Yetim Bileşenler ve Kırık/Eksik Bağlantılar`
   - `### 3. Doküman-Kod Sapması (Spec Drift) & Test Rehberi Denetimi`
   - `### 4. Düzeltme & Tamamlama Eylem Planı (Action Items — 🔴 Kritik & 🟡 İyileştirme)`
   Böylece ürün şartnamesi ile gerçek kod durumu arasındaki tüm bulgular kalıcı olarak mühürlenir.
3. 🔄 **Sıfır-Kayıplı Durum Kalıcılığı (HANDOFF §0/§3, KANBAN & RELEASE):**
   - **`HANDOFF.md` §3 & RTM:** Tespit edilen tüm `🔴 Kritik` ve `🟡 İyileştirme` maddelerine deterministik `[DOM]-[TIP]-[NO]` (`[DOM]-BUG-XXX` / `[DOM]-US-XXX`) kimliği verilir. WIP limitini (maks 3) koruyarak ilk 3 kritik iş `🎯 Aktif Sprint / Anlık Görev Panosu`na (`1. ⏭️`, `2. ⬜`, `3. ⬜`), kalan **tüm** Kritik ve İyileştirme maddeleri ise hemen altındaki `📌 Gelecek Fazlar & Parking Lot / Sıradaki Dilimler (RTM)` tablosuna eksiksiz kaydedilir (`AGENTS.md` §2.4 & `handoff-session-continuity.md` §2). Yeni yakalanan sistemik hatalar `§0 Tuzaklar` ve `knowledge-base.md` dosyalarına işlenir.
   - **`KANBAN.md`:** Kabul kriteri yeşil olmayan veya katmanı eksik olan kartlar `Yapıldı` sütununda tutulamaz; derhal `Yapılıyor` veya `Bekliyor` sütununa geri çekilir ve durumu `🔴 Kapatılamaz (YARIM)` yapılır.
   - **`RELEASE_PLAN.md`:** Kapanmayan veya ötelenen kartlar sürüm planına aktarılır.
4. 🛠️ **Auto-heal (Otomatik Belge Senkronu):**
   Saf dokümantasyon senkron açıkları (DB şeması değiştiğinde `PROJECT_BRIEF.md` / `DB_MIGRATIONS.md`, API eklendiğinde `docs/APIs/`, kod değiştiğinde `HANDOFF.md` güncelliği) ajan tarafından ara onay sormadan otomatik tamamlanır (**Auto-heal**).
5. ⚡ **Dilimli Cerrahi Onarım ve Eylem Menüsü (Faz 1..N):**
   Raporun hemen altında kullanıcıya net iki seçenek sunulur:
   - **1. Anında Dilimli Cerrahi Onarım (Fix Now — Faz 1..N):** Faz 0 ile mühürlenen `🔴 Kritik` maddeleri (3'erli WIP dilimleriyle) ve ardından `🟡 İyileştirme` maddelerini ilgili cerrahi yeteneklerle (`fix-bug`, `tdd`, `db-migration-enforcement`, `ui-polish`, `doc-coauthoring`) sırayla çöz.
   - **2. Görev Panosunda Bırak (Plan Next):** Bulguları PRD `## BULGULAR` ve `HANDOFF.md` üzerinde planlı tutarak oturumu güvenle devret.
   - **3. Standartlar ve Şartname Çatışmasında Konsey Hakemliği:** Kod incelemesinde (`code-review`) veya retrospektif denetimlerde standart kurallar ile şartname gereksinimleri arasında bir mimari ihtilaf doğarsa, `council` hakemliği ile bilinçli ödünleşim (trade-off) sentezi üretilir ve `knowledge-base.md` / `docs/adr/` kaydına bağlanır.

---

## Adım 5 — Devir ve bilgi tabanı güncellemesi

1. `knowledge-base.md`'ye bu adımda alınan kararlar
   (`Karar / Gerekçe / Alternatifler`) ve çözülen hatalar
   (`Problem / Root Cause / Solution`) yaz.
2. `HANDOFF.md`'yi güncelle:
   §1 güncellik kanıtı · §2 nerede kaldık · §3 sıradaki iş ·
   §3.1 nasıl test edilir (kullanıcı) · §4 yeni ders · §5 yeni karar · §6 ortam bilgisi
3. Yanıtta `### 📝 OTURUM DEVİR & BİLGİ TABANI GÜNCELLEMESİ` bloğunu göster.
4. Açık iş kalmadıysa bunu açıkça yaz.
5. ⛔ **"Sıradaki İş" Terminoloji ve Tekillik İlkesi (Anti-Conflict Next Work Rule):**
   - **İcra Edilen İşe "Sıradaki İş" Başlığı Koyma Yasağı:** Oturumda veya yanıtta icra edilip tamamlanan çalışmalara ASLA `### Sıradaki İş: ...` başlığı verilemez. Başlık daima **"İcra Edilen Görev / Tamamlanan Geliştirme: [İş Tanımı]"** olmalıdır. Aksi halde kullanıcı o işin henüz yapılmadığını ve sırada beklediğini düşünerek çelişkiye düşer.
   - **Yanıt Boyunca Tek ve Tutarlı "Sıradaki İş" Beyanı:** Bir yanıtta "Sıradaki İş" veya "Sıradaki İşler" ifadesi YALNIZCA VE YALNIZCA bir sonraki oturumda/adımda başlanacak açık işleri ifade eder. Yanıt içerisinde aynı veya çelişkili iki farklı "sıradaki iş" bilgisi yer alamaz.
   - **Devir Raporunda Tekillik:** Devir raporu bloğunda sıradaki işler tek bir maddede (`- **Sıradaki İşler (Canlı Görev Panosu):** 1. ⏭️ ..., 2. ⬜ ...`) sunulur; `HANDOFF.md` altında mükerrer `* Sıradaki İş:` açılmaz.

Ayrıntı: [knowledge-base-management.md](./knowledge-base-management.md)

---

## Adım 6 — Kullanıcı onayı

- Değişiklikleri listele (`git status`).
- Önerilen commit mesajı ve yeni semantik tag'i göster.
- **Kullanıcı test adımlarını sun:** Kullanıcının teslimatı bizzat gözüyle test edebilmesi için
  `docs/KULLANICI_TEST_REHBERI.md` dosyasındaki ilgili adımları ve test komutlarını göster
  (minor rötüş ise güncelleme gerekmediğini ve geçerli mevcut senaryoyu belirt).
- ⛔ Onay olmadan commit yapma.
- ✅ Onay verilirse `git-release-workflow` skill'iyle **kesintisiz** yürüt.

### Onay ne demektir, ne demek değil

**Onay sayılanlar** (uygulamaya devam et):

| Yönlendirme | Etki |
|---|---|
| "devam" · "devam edelim" · "ekliyorum" · "yapıyorum" · "güncelliyorum" · "güncellemeye bağlıyorum" | İstenen işi **tümüyle** bitir, arada sorma |
| "commit yap" · "onaylıyorum" · "evet" · "commitleyebilirsin" | Commit + tag + push aşamasına geç |

**Onay sayılmayanlar:**

| İfade | Neden |
|---|---|
| "devam et" gibi genel ifadeler, **commit** için | Uygulamaya devam ≠ commit izni. Commit ayrıca sorulur. |
| "bir de şunu düzelt" | Yeni iş tanımı; önceki işin commit iznini içermez |

### Uygulama sırasında sorma

- Uygulama adımlarında her değişiklik için ayrı onay **sorulmaz**.
- Ancak **kapsam dışına çıkılacaksa**, bir karar geri alınacaksa veya
  projede kararlaşmış bir kural çiğnenecekse **önce sor**.
- `git commit` / `tag` / `push` bu istisnadır: **her zaman ayrıca onay gerekir.**

Ayrıntı: [no-unauthorized-commit.md](./no-unauthorized-commit.md) ·
[mandatory-git-release-workflow.md](./mandatory-git-release-workflow.md)

---

## Her zaman geçerli kurallar

1. Oturum köprüsü — `HANDOFF.md` okunmadan kod yazılmaz.
2. Tasarım/UI talebi → görev tipine göre birincil tasarım skill'i okunur (yalnız `/ui-polish`/redesign'da birlikte).
3. Frontend projesi → i18n ve bundle bütçesi kuralları atlanmaz.
4. Backend projesi → `mvn test-compile` ve API dokümantasyonu atlanmaz.
5. Mevcut kodun akışı ve iş mantığı bozulmadan revize edilir.
6. Entegrasyon testi kapatmak kural değildir; "test devre dışı bırakıldı" notunu
   `knowledge-base.md`'ye yaz ve geçici çözüm olarak işaretle.
7. "Sıradaki İş" terminolojisi tutarlılığı — yapılan işe "Sıradaki İş" başlığı verilmez; devir raporundaki sıradaki işler tekil ve kesin kaynaktır.

---

## Proje Bazlı Ek Kurallar

> ⛔ **Kural Ekleme ve Mükerrerlik İlkesi:**
> 1. Yukarıdaki global kurallar projeler arası standarttır ve değiştirilmez.
> 2. Projeye özgü bir geliştirme akışı kuralı gerekirse, önce yukarıdaki global kurallarla mükerrerlik denetimi yapılır.
> 3. Yeni kural yalnızca bu başlığın altına `### <Kural Başlığı>` olarak eklenir.

### Bu Proje İçin Ek Kurallar
_(Henüz bu projeye özel ek bir kural tanımlanmamıştır.)_