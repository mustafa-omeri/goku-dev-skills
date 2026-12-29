# Walkthrough — `GSW-ART-001` (`S2-39`): Proje Artefakt Manifesti (`skillsetworks/artifact-manifest@1`)

> **Tarih:** `2026-12-29` · **Bağlı Plan:** `docs/plans/plan_artifact-manifest-contract_20261229_132721.md`

## Yapılan Değişiklikler
- **[NEW] `.agent/skills/feature-architect/scripts/fa_engine/artifact_manifest.py`:** Pure Python 3.11+ stdlib tek kaynak motoru (`schema_version: "skillsetworks/artifact-manifest@1"`, `project_root_name`, `generated_at`, `artifacts: list`, çıplak 16-hex `structure_hash`, Windows-safe `NamedTemporaryFile + os.replace`, `(role, path)` bazlı idempotent merge/upsert, path traversal/absolute/backslash/symlink kalkanı, deterministik `compute_kg_structure_hash`, `compute_snapshot_structure_hash`, `compute_app_map_structure_hash`).
- **[MODIFY] `.agent/skills/feature-architect/scripts/fa_scan.py`:** `--out-dir` proje kökü içindeyse `canonical_graph` + `context_snapshot` kayıtlarını manifest'e upsert eder; proje kökü dışındaysa güvenli `[SKIP]` notuyla atlar (dış mutlak yol sızdırmaz).
- **[MODIFY] `.agent/skills/test-spec-generator/scripts/test_spec_scanner.py`:** `emit_capability_artifacts()` sonunda `canonical_capability_map` (`path: "docs/CAPABILITY_MAP.md"`, `graph_path: "docs/app-map.graph.json"`, `producer: "test-spec-generator/check_capability_map.py"`) kaydını upsert eder (`same_hash` iken bile manifest yoksa oluşturur; varsa idempotent).
- **[NEW] `.agent/skills/musgoku/scripts/check_artifact_manifest.py`:** `E_MISSING_MANIFEST`, `E_INVALID_JSON`, `E_BAD_SCHEMA`, `E_PATH_ESCAPE`, `E_MISSING_ARTIFACT`, `E_HASH_MISMATCH` doğrulama kapısı (`--root`, `--check`, `--require-manifest`, `--json`).
- **[MODIFY] `.agent/skills/musgoku/scripts/run_all_gates.py`:** `Artefakt Manifesti (artifact-manifest@1)` kapısı ve remediation kaydı eklendi (manifest yoksa `SKIPPED`).
- **[MODIFY] `.agent/skills/feature-architect/SKILL.md` & `.agent/skills/review-prd/SKILL.md`:** Varsayılan örnek çıktılar `--out-dir docs/architecture` olarak güncellendi.
- **[NEW] `docs/specs/S2-39.feature`:** 6 Gherkin kabul senaryosu.
- **[NEW] `tests/test_artifact_manifest.py` & [MODIFY] `tests/run_all.py`:** 6 birim/güvenlik/entegrasyon testi eklendi (`Test Artifact Manifest`).

## Doğrulama & Test Sonuçları
- **TDD Kırmızı → Yeşil:** `tests/test_artifact_manifest.py` 6/6 FAIL → **6/6 PASS** (`1.365s`).
- **Graf & Yetenek Haritası Regresyonu:** `tests/test_graph_capability_pipeline.py` **8/8 PASS** (`2.123s`).
- **Birleşik Öz-Doğrulama:** `run_all_gates.py --self-check` → **15 geçti · 13 kapsam dışı/atlandı · 0 başarısız** (`[OK]`, yeni `Artefakt Manifesti` kapısı dahil).
- **Lokal Path & Token Bütçesi:** `check_no_local_paths.py` → `0` bulgu (1.452 tracked + yeni 5 untracked dosya); `check_token_budget.py --enforce` → `[OK]` (`30.426 B`, 45 skill, 22 kural).
- **UI/UX Sözleşme Testleri:** `ui-ux-pro-max` unittest discover → **231 test OK (skipped=26)**.
- **Önceden Var Olan (Bu İşin Dışındaki) Bulgular:**
  - `test_sprint_board.py`: `0` hata; önceden var olan `W3` uyarısı (`S2-38` `SPRINT_PLAN.md` eşlemesi). `S2-39` tamamen temiz (`done=45, open=0`).
  - `test_ethos_completeness.py`: `.agent/AGENTS.md` içinde `"numaralı hızlı seçim menüsü"` araması (bu oturumda `.agent/AGENTS.md` değiştirilmedi).
  - `test_project_brief.py`: 1 önceden var olan uyarı/kontrol (`PROJECT_BRIEF.md` değiştirilmedi).

## Sonraki İsteğe Bağlı Adım
- `skillSetWorks/.agent/` kaynağı güncellenip doğrulandı. Hedef projelere dağıtım (`python delivery.py --dry-run` / `python delivery.py`) ayrı onay gerektirir (`PLN-53016695`).
