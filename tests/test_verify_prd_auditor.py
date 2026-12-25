#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD seam tests for deterministic verify-prd auditor (verify_prd_auditor.py)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

REPO_ROOT = Path(__file__).resolve().parent.parent
VERIFY_PRD_SCRIPTS = REPO_ROOT / ".agent" / "skills" / "verify-prd" / "scripts"
if str(VERIFY_PRD_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(VERIFY_PRD_SCRIPTS))


def _load_auditor():
    import verify_prd_auditor  # noqa: E402
    return verify_prd_auditor


class VerifyPrdAuditorTests(unittest.TestCase):
    def test_detects_uncovered_prd_ac_and_phased_scope_drift_and_disconnects(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                '{"name": "demo", "dependencies": {"react": "^18.0.0", "@supabase/supabase-js": "^2.45.0"}}\n',
                encoding="utf-8",
            )
            prd_dir = root / "docs" / "plans" / "user-added"
            prd_dir.mkdir(parents=True)
            (prd_dir / "KalanSure - PRD v3.0 Ek Belgesi.md").write_text(
                "# PRD v3.0\n"
                "Felsefe: şema geniş, inşa dar — G0 sonrası G1, G2, G3, G4 kapıları feature flag ile açılır.\n"
                "- AC-103: Kişisel hediye sahiplenme yalnız davetli kullanıcıya açık.\n"
                "- AC-105: Onaylanan içerik outbox_events üzerinden dağıtılır.\n"
                "- AC-106: Kapalı feature flag rotaları 404 döner.\n",
                encoding="utf-8",
            )
            mig_dir = root / "supabase" / "migrations"
            mig_dir.mkdir(parents=True)
            (mig_dir / "063_v_published.sql").write_text(
                "CREATE VIEW public.v_published AS SELECT id, slug FROM public.contents;\n",
                encoding="utf-8",
            )
            (mig_dir / "069_v1_views.sql").write_text(
                "CREATE VIEW public.v1_published AS SELECT id, slug, content_type FROM public.contents;\n",
                encoding="utf-8",
            )
            src = root / "src"
            src.mkdir(parents=True)
            (src / "api.ts").write_text(
                "export const getItem = () => supabase.from('v_published').select('id, content_type');\n",
                encoding="utf-8",
            )
            (src / "App.tsx").write_text(
                "export function App() { return <Routes><Route path='/' element={<div />} /></Routes>; }\n",
                encoding="utf-8",
            )

            res = auditor.audit_prd(root)
            self.assertEqual(res["status"], "FAILED")
            codes = {f["code"] for f in res["findings"]}
            self.assertIn("UNCOVERED_PRD_REQUIREMENT", codes)
            self.assertIn("VIEW_COLUMN_MISMATCH", codes)
            self.assertIn("STALE_VIEW_REFERENCE", codes)
            self.assertGreaterEqual(len(res["prd_requirements"]), 3)
            self.assertTrue(res["phased_rollout_detected"])

    def test_clean_repo_with_covered_prd_passes(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok", "dependencies": {"react": "^18.0.0"}}\n', encoding="utf-8")
            (root / "PRODUCT.md").write_text("# Ürün\n- AC-001: Ana sayfa açılır.\n", encoding="utf-8")
            (root / "docs" / "testing").mkdir(parents=True)
            (root / "docs" / "testing" / "OK_ACCEPTANCE_TEST_SPEC.md").write_text(
                "# Spec\n- AC-001: Ana sayfa doğrulanır.\n",
                encoding="utf-8",
            )
            src = root / "src"
            src.mkdir(parents=True)
            (src / "HomePage.tsx").write_text("export function HomePage() { return <div>Home</div>; }\n", encoding="utf-8")
            (src / "App.tsx").write_text(
                "import { HomePage } from './HomePage';\n"
                "export function App() { return <Routes><Route path='/' element={<HomePage />} /></Routes>; }\n",
                encoding="utf-8",
            )

            res = auditor.audit_prd(root)
            self.assertEqual(res["status"], "PASSED", f"Unexpected findings: {res['findings']}")
            self.assertEqual(res["metrics"]["traceability_coverage_pct"], 100.0)
            self.assertFalse(res["metrics"]["has_user_test_guide"])
            self.assertEqual(set(res["dimensions"].keys()), set(auditor.DIMENSION_ORDER))
            self.assertEqual(res["dimensions"]["real_outcomes"]["status"], "HEALTHY")
            self.assertEqual(res["dimensions"]["usability"]["status"], "AT_RISK")
            self.assertEqual(res["dimensions"]["usability"]["findings"][0]["code"], "MISSING_USER_TEST_GUIDE")

    def test_ignores_plan_prd_files_and_string_fastapi_false_positives(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "cli-tool"}\n', encoding="utf-8")
            (root / "docs" / "plans").mkdir(parents=True)
            (root / "docs" / "plans" / "plan_prd-sync_20261217.md").write_text("# Plan\n- FR-999: Plan notu\n", encoding="utf-8")
            (root / "scripts").mkdir(parents=True)
            (root / "scripts" / "helper.py").write_text('NOTE = "FastAPI ve APIRouter ornegi"\n', encoding="utf-8")

            res = auditor.audit_prd(root)
            self.assertEqual(res["prd_files"], [])
            self.assertEqual(res["stack_profile"]["backend"], [])
            self.assertEqual(res["findings"], [])

    def test_super_prompt_context_and_five_dimensions_markdown(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok", "dependencies": {"react": "^18.0.0"}}\n', encoding="utf-8")
            (root / "PRODUCT.md").write_text("# Ürün\n- AC-001: Ana sayfa açılır.\n- AC-002: Rapor döner.\n", encoding="utf-8")
            (root / "docs").mkdir(parents=True)
            (root / "docs" / "KULLANICI_TEST_REHBERI.md").write_text("# Test Rehberi\n1. Ana sayfayı aç.\n", encoding="utf-8")
            (root / "HANDOFF.md").write_text("- AC-001 doğrulandı.\n", encoding="utf-8")
            src = root / "src"
            src.mkdir(parents=True)
            (src / "App.tsx").write_text("export function App() { return <div>OK</div>; }\n", encoding="utf-8")

            res = auditor.audit_prd(root)
            self.assertEqual(res["status"], "FAILED")
            self.assertEqual(res["metrics"]["traceability_coverage_pct"], 50.0)
            self.assertTrue(res["metrics"]["has_user_test_guide"])
            self.assertEqual(res["dimensions"]["real_outcomes"]["status"], "BROKEN")
            self.assertIn("teknoloji, optimizasyon, mimari", res["super_prompt_context"]["prompt"].lower())

            md = auditor.format_super_prompt_markdown(res)
            self.assertIn("Teknoloji & Stack Sağlığı", md)
            self.assertIn("Optimizasyon & Performans", md)
            self.assertIn("Mimari & Kod Sağlığı", md)
            self.assertIn("Kullanım Pratiği & Operasyon", md)
            self.assertIn("Gerçek Sonuç Dönmesi", md)

            # Verify SKILL.md & rubric contract
            skill_md = (REPO_ROOT / ".agent" / "skills" / "verify-prd" / "SKILL.md").read_text(encoding="utf-8")
            rubric_md = (REPO_ROOT / ".agent" / "skills" / "verify-prd" / "references" / "super-prompt-rubric.md").read_text(encoding="utf-8")
            self.assertIn("super-prompt-rubric.md", skill_md)
            self.assertIn("domain-readiness-checklists.md", skill_md)
            self.assertIn("Süper Prompt", skill_md)
            self.assertIn("Kapsayıcı Aksiyon Menüsü", skill_md)
            self.assertIn("Gerçek Sonuç Dönmesi", rubric_md)

    def test_detects_second_brain_mcp_and_deferred_phases(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok", "dependencies": {"react": "^18.0.0"}}\n', encoding="utf-8")
            (root / ".mcp.json").write_text('{"mcpServers": {"second-brain-vault": {}}}\n', encoding="utf-8")
            plans_dir = root / ".agent" / "plans"
            plans_dir.mkdir(parents=True)
            (plans_dir / "sb-consult-plan.json").write_text(
                '{"charter_status": "present", "deferred_prd_phases": ["Faz 2: Harici Redis Cluster"], "explicit_approval_required": []}\n',
                encoding="utf-8",
            )
            (root / "PRODUCT.md").write_text(
                "# Ürün\n- AC-001: Ana sayfa açılır.\n- AC-201: Harici Redis Cluster ile dağıtık cache.\n",
                encoding="utf-8",
            )
            (root / "HANDOFF.md").write_text("- AC-001 doğrulandı.\n", encoding="utf-8")
            src = root / "src"
            src.mkdir(parents=True)
            (src / "App.tsx").write_text("export function App() { return <div>OK</div>; }\n", encoding="utf-8")

            res = auditor.audit_prd(root)
            self.assertEqual(res["status"], "PASSED", f"Deferred requirement should not fail: {res['findings']}")
            self.assertTrue(res["second_brain"]["mcp_configured"])
            self.assertTrue(res["second_brain"]["consult_plan_found"])
            self.assertEqual(res["metrics"]["traceability_coverage_pct"], 100.0)
            adv_codes = {a["code"] for a in res["advisory_findings"]}
            self.assertIn("DEFERRED_PRD_REQUIREMENT", adv_codes)

    def test_second_brain_missing_consult_plan_emits_advisory(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok"}\n', encoding="utf-8")
            (root / ".mcp.json").write_text('{"mcpServers": {"second-brain-vault": {}}}\n', encoding="utf-8")

            res = auditor.audit_prd(root)
            self.assertTrue(res["second_brain"]["mcp_configured"])
            self.assertFalse(res["second_brain"]["consult_plan_found"])
            adv_codes = {a["code"] for a in res["advisory_findings"]}
            self.assertIn("SECOND_BRAIN_CONTEXT_MISSING", adv_codes)

    def test_reuses_plan_conflict_guard_for_queue_collisions_and_duplicates(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok"}\n', encoding="utf-8")
            plans = root / "docs" / "plans"
            plans.mkdir(parents=True)
            (plans / "plan_a.md").write_text(
                "# Auth Plan A\n\n#### [NEW] src/auth/login.ts\nLogin ekle.\n",
                encoding="utf-8",
            )
            (plans / "plan_b.md").write_text(
                "# Auth Plan B\n\n#### [NEW] src/auth/login.ts\nAlternatif login.\n",
                encoding="utf-8",
            )
            (root / "KANBAN.md").write_text(
                "## Bekliyor\n"
                "### AUTH-01 Kullanıcı giriş ekranı `src/auth/login.ts`\n"
                "### AUTH-02 Kullanıcı giriş ekranı `src/auth/login.ts`\n",
                encoding="utf-8",
            )

            res = auditor.audit_prd(root)
            col_types = {c["type"] for c in res["backlog_audit"]["collisions"]}
            self.assertIn("DOUBLE_NEW_COLLISION", col_types)
            self.assertGreaterEqual(len(res["backlog_audit"]["duplicates"]), 1)
            adv_codes = {a["code"] for a in res["advisory_findings"]}
            self.assertIn("BACKLOG_PLAN_COLLISION", adv_codes)
            self.assertIn("BACKLOG_SEMANTIC_DUPLICATE", adv_codes)

    def test_flags_open_item_likely_already_done(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok", "dependencies": {"react": "^18.0.0"}}\n', encoding="utf-8")
            src = root / "src" / "pages"
            src.mkdir(parents=True)
            (src / "LoginPage.tsx").write_text("export function LoginPage() { return <div>Login</div>; }\n", encoding="utf-8")
            (root / "src" / "App.tsx").write_text(
                "import { LoginPage } from './pages/LoginPage';\n"
                "export function App() { return <Routes><Route path='/login' element={<LoginPage />} /></Routes>; }\n",
                encoding="utf-8",
            )
            (root / "HANDOFF.md").write_text(
                "## 3. Görev Panosu\n"
                "| ID | Açıklama | Durum |\n"
                "|---|---|---|\n"
                "| AUTH-01 | `src/pages/LoginPage.tsx` sayfası eklenecek | ⬜ Bekliyor |\n",
                encoding="utf-8",
            )

            res = auditor.audit_prd(root)
            likely = res["backlog_audit"]["likely_done"]
            self.assertEqual(len(likely), 1)
            self.assertEqual(likely[0]["id"], "AUTH-01")
            self.assertIn("file:src/pages/LoginPage.tsx", likely[0]["evidence"])
            adv_codes = {a["code"] for a in res["advisory_findings"]}
            self.assertIn("OPEN_ITEM_LIKELY_DONE", adv_codes)

    def test_flags_shallow_login_spec_with_best_practice_gaps(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok"}\n', encoding="utf-8")
            (root / "PRODUCT.md").write_text(
                "# Ürün\n- [ ] AUTH-01: Login eklenecek\n",
                encoding="utf-8",
            )

            res = auditor.audit_prd(root)
            self.assertGreaterEqual(len(res["shallow_specs"]), 1)
            auth_sh = next(s for s in res["shallow_specs"] if s["domain"] == "auth")
            missing = set(auth_sh["missing_checks"])
            for expected in (
                "password_policy",
                "forgot_password_reset",
                "email_and_username_login",
                "smtp_or_mail_provider",
                "auth_ui_states_and_errors",
            ):
                self.assertIn(expected, missing)
            md = auditor.format_super_prompt_markdown(res)
            self.assertIn("Second Brain MCP:", md)
            self.assertIn("Açık İş Mutabakatı:", md)

    def test_detects_local_path_leak_as_blocking_finding(self):
        import subprocess  # noqa: PLC0415

        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "package.json").write_text('{"name": "ok"}\n', encoding="utf-8")
            key_name = "VAULT" + "_ROOT"
            fake_path = "C:" + "\\\\" + "Users" + "\\\\" + "Jdoe" + "\\\\" + "vault"
            (root / ".mcp.json").write_text(
                '{"mcpServers":{"x":{"env":{"' + key_name + '":"' + fake_path + '"}}}}\n',
                encoding="utf-8",
            )
            subprocess.run(["git", "add", ".mcp.json"], cwd=root, check=True)

            res = auditor.audit_prd(root)
            self.assertEqual(res["status"], "FAILED")
            codes = {f["code"] for f in res["findings"]}
            self.assertIn("LOCAL_PATH_OR_MCP_LEAK", codes)
            self.assertGreaterEqual(res["metrics"]["local_path_leak_count"], 1)

    def test_audits_archived_plans_drift_blocking_and_gap_advisory(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok"}\n', encoding="utf-8")
            plans = root / "docs" / "plans"
            plans.mkdir(parents=True)
            # Pending plan (no phantom done) -> advisory only
            (plans / "plan_pending.md").write_text(
                "# Pending\n| PRJ-TASK-010 | Bekliyor | Yapılıyor | S1-01 |\n#### [NEW] `src/pending.py`\n",
                encoding="utf-8",
            )
            (root / "HANDOFF.md").write_text("| PRJ-TASK-010 | ⬜ Bekliyor | pending |\n", encoding="utf-8")
            (root / "KANBAN.md").write_text("### S1-01 · PRJ-TASK-010\n| durum | Bekliyor |\n", encoding="utf-8")

            res_pending = auditor.audit_prd(root)
            self.assertEqual(res_pending["findings"], [])
            self.assertIn("PLAN_EXECUTION_GAP", {a["code"] for a in res_pending["advisory_findings"]})
            self.assertEqual(res_pending["metrics"]["plan_drift_count"], 0)

            # Now claim done while file is still missing -> blocking PLAN_STATUS_DRIFT
            (root / "HANDOFF.md").write_text("| PRJ-TASK-010 | ✅ BİTTİ | pending |\n", encoding="utf-8")
            res_drift = auditor.audit_prd(root)
            self.assertEqual(res_drift["status"], "FAILED")
            self.assertIn("PLAN_STATUS_DRIFT", {f["code"] for f in res_drift["findings"]})
            md = auditor.format_super_prompt_markdown(res_drift)
            self.assertIn("Gizlilik & Plan Kanıtı:", md)

    def test_generic_junit_report_failure_and_ingest_ledger_and_skip_plans(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok"}\n', encoding="utf-8")
            (root / "src").mkdir()
            (root / "src" / "index.ts").write_text("export const x = 1;\n", encoding="utf-8")
            plans = root / "docs" / "plans"
            plans.mkdir(parents=True)
            (plans / "plan_x.md").write_text("#### [NEW] `src/absent.ts`\n", encoding="utf-8")
            junit = root / "junit.xml"
            junit.write_text(
                '<?xml version="1.0"?><testsuite tests="5" failures="2" errors="0"></testsuite>\n',
                encoding="utf-8",
            )

            res = auditor.audit_prd(root, test_report=junit, skip_plans=True, ingest_ledger=True)
            self.assertEqual(res["status"], "FAILED")
            self.assertEqual(res["plan_execution"]["checked"], False)
            self.assertIn("RUNTIME_TEST_FAILED", {f["code"] for f in res["findings"]})
            self.assertEqual(res["metrics"]["runtime_tests_failed_count"], 2)
            self.assertTrue((root / "docs" / "assurance" / "ledger.json").is_file())
            self.assertIn("ingested", res["ledger"])


if __name__ == "__main__":
    unittest.main()
