# Walkthrough — Otonom Öz-Doğrulama Refleksi (`--self-check`) & Plan Ön-Uçuş Kapanış Sözleşmesi

> **Plan Referansı:** `docs/plans/plan_autonomous-self-check-verify-last_20261130_113701.md`  
> **Kanban Kartı:** `S2-27` (`GSW-FEAT-029`, `GSW-ARCH-006`) · **Tarih:** `2026-11-30`

## Yapılan Değişiklikler

1. **Birleşik Öz-Doğrulama Motoru (`.agent/skills/musgoku/scripts/run_all_gates.py`):**
   - `detect_changed_scope(root)`: `git status --porcelain -uall` üzerinden `doc_only`, `ts_changed`, `java_changed`, `ui_changed`, `db_changed`, `api_changed`, `app_code_changed` ve `code_file_count` bayraklarını deterministik hesaplar.
   - `_run_diff_triage_gate()` ve `_run_tsc_gate()`: `--self-check` modunda `diff_triage.py` zemin korumasını (`tests/`/`docs/`/`.agent/` fixture'larını hariç tutarak) ve kapsam-duyarlı `npx tsc --noEmit` kontrolünü çalıştırır; `doc_only` değişikliklerde `tsc`, `mvn` ve `smoke_runner` kapılarını `SKIPPED` bırakır.
   - `REMEDIATION_HINTS` & `doubt_isolation_recommended`: Başarısız her kapıya `root_cause_category`, `target_skill` ve `remediation_hint` ekler; `code_file_count >= 8` olduğunda bağımsız inceleme (`Doubt Isolation`) önerir.
2. **Plan Ön-Uçuş Kapanış Sözleşmesi (`.agent/skills/musgoku/scripts/archive_plan.py`):**
   - `derive_verification_contract()` ve `_inject_verification_contract()` eklendi; plan arşivlenirken dokunulan katmanlardan zorunlu senkron hedefleri ve `--self-check` kapanış komutu plana idempotent olarak işlenir.
3. **Kural, Şablon ve Skill Refleks Senkronu:**
   - `.agent/templates/PLAN.template.md`, `.agent/rules/development-workflow.md` (`Proceed` Faz 5 sessiz öz-doğrulama + maks 2 tur içeride onarım), `.agent/AGENTS.md`, `.agent/rules/skill-trigger-routing.md`, `.agent/skills/verify-last/SKILL.md`, `.agent/skills/musgoku/SKILL.md`, `.agent/skills/commitx/SKILL.md` ve `scripts/generate_skills_catalog.py` -> `.agent/skills-catalog.html` güncellendi.
4. **TDD Testleri ve Yaşatma Belgeleri:**
   - `tests/test_self_check_gates.py` (6 seam testi: önce `6 ERROR` kırmızı kanıt, ardından `6/6 OK` yeşil) yazıldı ve `tests/run_all.py` orkestratörüne eklendi.
   - `docs/specs/S2-27.feature`, `KANBAN.md`, `SPRINT_PLAN.md`, `RELEASE_PLAN.md`, `PROJECT_BRIEF.md`, `knowledge-base.md`, `docs/KULLANICI_TEST_REHBERI.md` (§3.57) ve `HANDOFF.md` güncellendi.

## Test ve Doğrulama Sonuçları

- `python tests/test_self_check_gates.py`: **6/6 OK**
- `python .agent/skills/musgoku/scripts/run_all_gates.py --self-check`: **12 PASS · 8 SKIP · 0 FAIL (Toplam 20 kapı)**
- `python .agent/skills/musgoku/scripts/rules_gates.py --strict`: **22 kural · 12 ölçülebilir · [OK]**
- `python tests/run_all.py`: **40/41 paket PASS** (yalnız `Check AGENTS Parity` hedef 4 projeye henüz `delivery.py` dağıtımı yapılmadığı için dağıtım gerektiğini bildirdi).
