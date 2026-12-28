---
name: seal-plan
description: Plan (/plan) sonrası PLAN.template.md, Gherkin ve 2-modlu onay akışını sahiplenir; planı kod yazmadan çakışma kalkanından geçirip backlog'a mühürler. Tetikleyiciler: "/seal-plan", "/plan", "seal plan", "planı mühürle", "mühürle", "todo olarak ekle", "sıraya al", "backlog'a al", "add to backlog". Tetiklenmez: hemen kodlama başlatan Proceed onayları musgoku kapsamındadır. Tam sözlük: .agent/rules/skill-trigger-routing.md
---

# Seal Plan — Kodlamadan Backlog'a Mühürleme Orkestratörü (`/seal-plan`)

Bu yetenek, `/plan` veya `/council` sonrası üretilen fiziksel `.md` planını **tek satır üretim kodu yazmadan** ön-mühürleme çakışma taramasından geçirir, `docs/plans/` altına arşivler ve `HANDOFF.md` + `KANBAN.md` + `SPRINT_PLAN.md` + `RELEASE_PLAN.md` (varsa kardeş proje süreçleri) backlog'una `⬜ Bekliyor` olarak mühürler.

## Bağlı Kurallar ve Araçlar

- **Kurallar:** `.agent/rules/development-workflow.md` (§2.2 Mod A), `.agent/rules/handoff-session-continuity.md`, `.agent/rules/sprint-delivery-workflow.md` (§2.1.1)
- **Ön-Mühürleme Çakışma Kalkanı:** `.agent/skills/musgoku/scripts/plan_conflict_guard.py`
- **Arşivleyici & Mühürleyici:** `.agent/skills/musgoku/scripts/archive_plan.py`
- **Kardeş Süreç Senkronu:** `.agent/skills/musgoku/scripts/sync_sibling_handoff.py`

## `/plan` Tetiklendiğinde (Plan Üretim Sözleşmesi)

Yerleşik araç `<PLAN>` şablonu tek başına kullanılmaz. Önce `.agent/rules/development-workflow.md` (Adım 2.1–2.2) ve `.agent/templates/PLAN.template.md` okunur (`second-brain-vault` varsa `consult_plan` + `verify_plan_completeness` çağrılır). Fiziksel `.md` planında **Gherkin (`Feature/Scenario/Given-When-Then`)**, **§1.4 E2E Stratejik Değerlendirme** (Tier 1+), **5 Katmanlı Dikey Dilim**, **TDD `seam`** ve **Faz 0..4** yer alır. Hem plan içinde hem sohbet kapanışında **2-Modlu Onay Menüsü** sunulur:
- **`[A]` `/seal-plan` (`"planı mühürle, kodlama yapma"`):** Aşağıdaki Mod A akışı (yalnız Faz 0; koda dokunulmaz).
- **`[B]` `Proceed` (`"onayla ve başla"`):** Faz 0 mühürleme → Faz 1 (TDD kırmızı) → Faz 2..5 kesintisiz yürütme.

## Zorunlu İcra Akışı (Mod A — Kodlama Yapma)

1. **Ön-Mühürleme Çakışma & Ezme Taraması (`plan_conflict_guard.py`):**
   - Canlı kodda tekrar (`ALREADY_DONE_EXACT` / `ENRICHED_SUPERSET` / `SIMPLIFIED_SUBSET_REGRESSION`) ve bekleyen sıralı planlar arası ezme (`DOUBLE_NEW_COLLISION` / `SHARED_SURFACE_OVERWRITE`) taraması yapılır:
   ```bash
   python .agent/skills/musgoku/scripts/plan_conflict_guard.py --root . --plan <plan-yolu>
   ```
   - `CRITICAL` bulguda dur; yalnızca kullanıcı açıkça onaylarsa `--allow-conflicts` ekle.
2. **Arşivleme ve `HANDOFF.md` §3 Mühürleme (`archive_plan.py --seal-handoff`):**
   ```bash
   python .agent/skills/musgoku/scripts/archive_plan.py --plan <plan-yolu> --slug <slug> --seal-handoff --sprint-label "<Sprint>"
   ```
   - UI planında kasıtlı wireframe istisnası gerekiyorsa `--allow-no-wireframe` ekle.
   - Gherkin eksikse (`[GHERKIN-MISSING]`) mühürlemeden önce plana `Feature/Scenario/Given-When-Then` bloğu ekle (`--strict-gherkin` bloklar; bilinçli istisna: `--allow-no-gherkin`).
   - Workspace altında `.agent/plans/sb-consult-plan.json` varsa `archive_plan.py` P-SB kapısını otomatik doğrular (`MISSING_EXPLICIT_APPROVAL_BLOCK` / `DEFERRED_PHASE_BREACH`); kasıtlı istisnada `--allow-sb-plan-warnings` kullan.
3. **Sprint Tahtası & Kardeş Proje Backlog Senkronu:**
   - Proje sprint açmışsa (`KANBAN.md` / `SPRINT_PLAN.md` / `RELEASE_PLAN.md`), yeni kartı `Bekliyor` sütununa (`durum: Bekliyor`) işle; `SPRINT_PLAN.md` ve `RELEASE_PLAN.md` eşlemesini tamamla.
   - Kardeş repo gereksinimi varsa:
   ```bash
   python .agent/skills/musgoku/scripts/sync_sibling_handoff.py --sibling-root <kardeş-yol> --source-root . --plan <arşivli-plan-yolu> --task-id <ID> --task-title "<Başlık>" --summary "<Özet>"
   ```
4. **Doğrulama ve Temiz Durma (Tek Satır Üretim Kodu Yazılmaz):**
   ```bash
   python .agent/skills/musgoku/scripts/check_handoff.py
   python .agent/skills/musgoku/scripts/check_sprint_board.py
   ```
   - `0` hata alındıktan sonra arşiv/pano dosya bağlantılarını raporla ve dur.
   - **KB Çıkış Kapısı:** Plan mühürlenirken kullanıcının belirlediği kapsam/öncelik/sıra sapması varsa `knowledge-base.md` dosyasına `Meta: type=<decision|override> · source=user · scope=project · lock=none` ve `Kaynak: Kullanıcı Onayı` ile append edilir.
