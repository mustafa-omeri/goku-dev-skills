# Test Spec Run — Otonom TestSprite MCP Koşum, Triaj & Onarım Döngüsü (`/test-spec-run`)

`test-spec-generator` çıktılarını yeniden taramadan TestSprite MCP ile koşar, `FAIL` bulgularını kök neden sınıfına göre otonom onarır (`diagnosing-bugs` / `tdd`) ve kredi korumalı bounded re-run (`max_cycles = 2`) yürütür. `--no-fix` ile salt-rapor modunda çalışır.

## 7 Adımlı Kapalı Döngü
1. **Delta Kontrolü:** `python .agent/skills/test-spec-generator/scripts/test_spec_tracker.py status --state docs/testing/test-spec-state.json --json` (`NEW+STALE+FAIL+FLAKY == 0` ise dur).
2. **TestSprite Kota Kontrolü:** `testsprite_check_account_info` → limit dolduysa/Paused ise `python .agent/skills/smoke-test/scripts/smoke_runner.py --root . --scope sprint --mode live --testsprite-status exhausted --json`.
3. **Sunucu & Plan Çevirme:** UI (`5173`/`4173`) + backend sağlık kontrolü; `testsprite_bootstrap` / `testsprite_generate_frontend_test_plan`; ardından:
   ```powershell
   python .agent/skills/test-spec-generator/scripts/testsprite_bridge.py to-plan --spec docs/testing/<SLUG>_ACCEPTANCE_TEST_SPEC.md --state docs/testing/test-spec-state.json --plan testsprite_tests/testsprite_frontend_test_plan.json --json
   ```
4. **Koşum & Kayıt:** `testsprite_generate_code_and_execute` →
   ```powershell
   python .agent/skills/test-spec-generator/scripts/test_spec_tracker.py record --state docs/testing/test-spec-state.json --import-testsprite testsprite_tests/tmp/test_results.json --runner testsprite --evidence testsprite_tests/tmp/raw_report.md
   ```
5. **Triaj:**
   ```powershell
   python .agent/skills/test-spec-generator/scripts/testsprite_bridge.py triage --state docs/testing/test-spec-state.json --inventory docs/testing/test-inventory.json --report testsprite_tests/tmp/test_results.json --json
   ```
   Sınıflar: `ENV_AUTH_SEED`, `NON_UI_OBSERVABLE`, `FE_DEFECT`, `BE_PEER_DEFECT` (`BE_DEFECT`).
6. **Otonom Cerrahi Onarım (`--no-fix` yoksa):**
   - `ENV_AUTH_SEED` → `diagnosing-bugs` ile seed/RBAC/servis çözümü.
   - `FE_DEFECT` → kırmızı test → minimal düzeltme → yeşil + `tsc`/test.
   - `BE_PEER_DEFECT` → kardeş repo yazılabiliyorsa doğrudan onar + her iki `HANDOFF.md`/`knowledge-base.md` güncelle; erişim engeli varsa `python .agent/skills/musgoku/scripts/sync_sibling_handoff.py` ile aktar.
   - `NON_UI_OBSERVABLE` → TestSprite'a geri yollama; API/birim/Playwright-API testiyle doğrula ve `test_spec_tracker.py record --result SC-XXX=PASS` ile mühürle.
   - Kapanışta `python .agent/skills/verify-prd/scripts/verify_prd_auditor.py --root .` çalıştırılmadan tam kapsamlı yeşil ilan edilmez.
7. **Kredi Korumalı Re-Run (`max_cycles = 2`):** Yalnız onarılan `rerun_eligible_scenarios` alt kümesini `--scenarios` ile yeniden koş, `record` + `export-delta` ile raporla.
