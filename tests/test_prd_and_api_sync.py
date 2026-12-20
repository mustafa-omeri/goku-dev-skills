#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PRD senkron kapısı (check_prd_sync.py), çoklu-stack API kapısı (check_api_docs.py)
ve orkestratör (archive_plan.py / run_all_gates.py) TDD regresyon testleri.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parent.parent
MUSGOKU_SCRIPTS = ROOT / ".agent" / "skills" / "musgoku" / "scripts"
if str(MUSGOKU_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(MUSGOKU_SCRIPTS))

import archive_plan  # noqa: E402
import check_api_docs  # noqa: E402
import check_prd_sync  # noqa: E402
import run_all_gates  # noqa: E402


def _init_git(tmp: Path) -> None:
    subprocess.run(["git", "init"], cwd=str(tmp), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(tmp), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=str(tmp), capture_output=True, check=True)


def _commit_all(tmp: Path, msg: str = "init") -> None:
    subprocess.run(["git", "add", "."], cwd=str(tmp), capture_output=True, check=True)
    subprocess.run(["git", "commit", "-m", msg], cwd=str(tmp), capture_output=True, check=True)


def _codes(entries) -> set[str]:
    return {code for code, _target, _msg in entries}


class TestCheckPrdSync(unittest.TestCase):
    """check_prd_sync.py dikiş noktası testleri."""

    def test_skips_when_no_prd_exists(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "src").mkdir()
            (tmp / "src" / "app.ts").write_text("export const x = 1;\n", encoding="utf-8")
            _commit_all(tmp)
            (tmp / "src" / "new_feature.ts").write_text("export const y = 2;\n", encoding="utf-8")

            errors, warnings, stats = check_prd_sync.check(tmp)
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])
            self.assertTrue(stats["skipped"])

    def test_project_summary_long_used_as_default_prd_when_no_canonical_prd(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            docs = tmp / "docs"
            docs.mkdir()
            summary_long = docs / "PROJECT_BRIEF_TESTUNEX_PROJECT_SUMMARY_LONG.md"
            summary_long.write_text("# Testunex Long Summary\nTarih: 2026-12-01\n", encoding="utf-8")
            (tmp / "src").mkdir()
            (tmp / "src" / "index.ts").write_text("export const a = 1;\n", encoding="utf-8")
            _commit_all(tmp)

            (tmp / "src" / "feature.ts").write_text("export const f = 2;\n", encoding="utf-8")

            errors, _warnings, stats = check_prd_sync.check(tmp)
            self.assertFalse(stats["skipped"])
            self.assertEqual(stats["prd_files"], ["docs/PROJECT_BRIEF_TESTUNEX_PROJECT_SUMMARY_LONG.md"])
            self.assertIn("E1", _codes(errors))

            # LONG özet güncellenince temiz geçmeli
            summary_long.write_text(
                "# Testunex Long Summary\nTarih: 2026-12-21\n- feature eklendi\n",
                encoding="utf-8",
            )
            errors2, warnings2, stats2 = check_prd_sync.check(tmp)
            self.assertEqual(errors2, [])
            self.assertEqual(warnings2, [])
            self.assertTrue(stats2["prd_updated"])

    def test_project_summary_long_ignored_when_canonical_prd_exists(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            (tmp / "PRODUCT.md").write_text("# Canonical PRD\nTarih: 2026-12-01\n", encoding="utf-8")
            docs = tmp / "docs"
            docs.mkdir()
            (docs / "PROJECT_BRIEF_TESTUNEX_PROJECT_SUMMARY_LONG.md").write_text(
                "# Long Summary\nTarih: 2026-12-01\n",
                encoding="utf-8",
            )
            discovered = [p.relative_to(tmp).as_posix() for p in check_prd_sync.discover_prd_files(tmp)]
            self.assertEqual(discovered, ["PRODUCT.md"])

    def test_e1_when_new_feature_file_added_without_prd_update(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "PRODUCT.md").write_text("# Demo PRD\nGüncelleme: 2026-12-01\n", encoding="utf-8")
            (tmp / "src").mkdir()
            (tmp / "src" / "index.ts").write_text("export const a = 1;\n", encoding="utf-8")
            _commit_all(tmp)

            (tmp / "src" / "reports.ts").write_text("export const buildReport = () => ({});\n", encoding="utf-8")

            errors, _warnings, stats = check_prd_sync.check(tmp)
            self.assertFalse(stats["skipped"])
            self.assertIn("E1", _codes(errors))

    def test_e1_when_kanban_card_moved_to_done_without_prd_update(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "PRODUCT.md").write_text("# Demo PRD\nGüncelleme: 2026-12-01\n", encoding="utf-8")
            (tmp / "KANBAN.md").write_text(
                "## Yapılıyor\n\n### S1-01 · Raporlama\n| durum | Yapılıyor |\n\n## Yapıldı\n",
                encoding="utf-8",
            )
            _commit_all(tmp)

            (tmp / "KANBAN.md").write_text(
                "## Yapılıyor\n\n## Yapıldı\n\n### S1-01 · Raporlama\n| durum | Yapıldı |\n",
                encoding="utf-8",
            )

            errors, _warnings, _stats = check_prd_sync.check(tmp)
            self.assertIn("E1", _codes(errors))

    def test_e1_when_new_plan_archived_without_prd_update(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "docs").mkdir()
            (tmp / "docs" / "core-prd.md").write_text("# Core PRD\nTarih: 2026-12-01\n", encoding="utf-8")
            _commit_all(tmp)

            (tmp / "docs" / "plans").mkdir(parents=True)
            (tmp / "docs" / "plans" / "plan_reporting_20261208.md").write_text("# Plan\n", encoding="utf-8")

            errors, _warnings, _stats = check_prd_sync.check(tmp)
            self.assertIn("E1", _codes(errors))

    def test_archived_plan_with_prd_in_name_is_not_treated_as_prd(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            plans = tmp / "docs" / "plans"
            plans.mkdir(parents=True)
            (plans / "plan_prd_sync_20261208.md").write_text("# Plan\n<doldur>\n", encoding="utf-8")
            _commit_all(tmp)

            errors, warnings, stats = check_prd_sync.check(tmp)
            self.assertTrue(stats["skipped"])
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

    def test_passes_when_prd_updated_alongside_feature(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "PRODUCT.md").write_text("# Demo PRD\nTarih: 2026-12-01\n", encoding="utf-8")
            (tmp / "src").mkdir()
            (tmp / "src" / "index.ts").write_text("export const a = 1;\n", encoding="utf-8")
            _commit_all(tmp)

            (tmp / "src" / "reports.ts").write_text("export const buildReport = () => ({});\n", encoding="utf-8")
            (tmp / "PRODUCT.md").write_text(
                "# Demo PRD\nTarih: 2026-12-08\n- FR-01: Raporlama eklendi.\n",
                encoding="utf-8",
            )

            errors, warnings, _stats = check_prd_sync.check(tmp)
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

    def test_passes_with_explicit_exemption_in_handoff(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "PRODUCT.md").write_text("# Demo PRD\nTarih: 2026-12-01\n", encoding="utf-8")
            (tmp / "HANDOFF.md").write_text("# HANDOFF\n", encoding="utf-8")
            _commit_all(tmp)

            (tmp / "src").mkdir()
            (tmp / "src" / "internal_helper.ts").write_text("export const h = 1;\n", encoding="utf-8")
            (tmp / "HANDOFF.md").write_text(
                "# HANDOFF\nNot: [PRD-NO-CHANGE: dahili yardımcı refactor]\n",
                encoding="utf-8",
            )

            errors, _warnings, _stats = check_prd_sync.check(tmp)
            self.assertEqual(errors, [])

    def test_no_false_positive_on_small_bugfix(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "PRODUCT.md").write_text("# Demo PRD\nTarih: 2026-12-01\n", encoding="utf-8")
            (tmp / "src").mkdir()
            (tmp / "src" / "button.tsx").write_text("export const B = () => <button/>;\n", encoding="utf-8")
            _commit_all(tmp)

            (tmp / "src" / "button.tsx").write_text("export const B = () => <button type='button'/>;\n", encoding="utf-8")

            errors, warnings, _stats = check_prd_sync.check(tmp)
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

    def test_w1_when_three_or_more_existing_code_files_modified_without_prd(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "PRODUCT.md").write_text("# Demo PRD\nTarih: 2026-12-01\n", encoding="utf-8")
            (tmp / "src").mkdir()
            for i in range(3):
                (tmp / "src" / f"mod_{i}.ts").write_text(f"export const v{i} = {i};\n", encoding="utf-8")
            _commit_all(tmp)

            for i in range(3):
                (tmp / "src" / f"mod_{i}.ts").write_text(f"export const v{i} = {i + 10};\n", encoding="utf-8")

            errors, warnings, _stats = check_prd_sync.check(tmp)
            self.assertEqual(errors, [])
            self.assertIn("W1", _codes(warnings))

            rc_strict = check_prd_sync.main(["--root", str(tmp), "--strict"])
            self.assertEqual(rc_strict, 1)

    def test_e2_when_prd_contains_template_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "PRODUCT.md").write_text("# [PROJE_ADI] PRD\n<doldur: vizyon>\n", encoding="utf-8")
            _commit_all(tmp)

            errors, _warnings, _stats = check_prd_sync.check(tmp)
            self.assertIn("E2", _codes(errors))

    def test_since_ref_catches_committed_prd_drift(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            (tmp / "PRODUCT.md").write_text("# Demo PRD\nTarih: 2026-12-01\n", encoding="utf-8")
            _commit_all(tmp, "init")

            (tmp / "src").mkdir()
            (tmp / "src" / "analytics.ts").write_text("export const track = () => true;\n", encoding="utf-8")
            _commit_all(tmp, "feat: add analytics")

            errors, _warnings, _stats = check_prd_sync.check(tmp, since="HEAD~1")
            self.assertIn("E1", _codes(errors))


class TestCheckApiDocsMultiStackAndDrift(unittest.TestCase):
    """check_api_docs.py çoklu-stack tarama ve E3 erken dönüş bug regresyon testleri."""

    def test_supabase_edge_function_detected_and_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            fn_dir = tmp / "supabase" / "functions" / "send-mail"
            fn_dir.mkdir(parents=True)
            (fn_dir / "index.ts").write_text(
                "Deno.serve(async (req) => { return new Response('ok'); });\n",
                encoding="utf-8",
            )
            _commit_all(tmp)

            errors, _warnings, stats = check_api_docs.check(tmp)
            self.assertGreaterEqual(stats["endpoints"], 1)
            self.assertIn("E2", _codes(errors))

            # Doküman ekleyip fonksiyonu güncelle -> E1/E2/E3 kalkmalı
            docs_dir = tmp / "docs" / "APIs"
            docs_dir.mkdir(parents=True)
            (docs_dir / "edge-functions.md").write_text(
                "POST /functions/v1/send-mail\n",
                encoding="utf-8",
            )
            (fn_dir / "index.ts").write_text(
                "Deno.serve(async (req) => { return new Response('sent'); });\n",
                encoding="utf-8",
            )
            errors2, _w2, _s2 = check_api_docs.check(tmp)
            self.assertEqual(errors2, [])

    def test_express_routes_detected_and_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            routes = tmp / "src" / "routes"
            routes.mkdir(parents=True)
            (routes / "orders.ts").write_text(
                "import { Router } from 'express';\n"
                "const router = Router();\n"
                "router.get('/api/v1/orders', () => {});\n"
                "router.post('/api/v1/orders', () => {});\n",
                encoding="utf-8",
            )
            docs = tmp / "docs" / "APIs"
            docs.mkdir(parents=True)
            (docs / "orders.md").write_text("GET /api/v1/orders\n", encoding="utf-8")
            _commit_all(tmp)

            errors, _w, stats = check_api_docs.check(tmp)
            self.assertEqual(stats["endpoints"], 2)
            self.assertIn("E1", _codes(errors))

    def test_nestjs_controller_detected_and_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            ctrl = tmp / "src" / "users"
            ctrl.mkdir(parents=True)
            (ctrl / "users.controller.ts").write_text(
                "@Controller('api/v1/users')\n"
                "export class UsersController {\n"
                "  @Get(':id')\n  findOne() {}\n"
                "  @Post('archive')\n  archive() {}\n"
                "}\n",
                encoding="utf-8",
            )
            docs = tmp / "docs" / "APIs"
            docs.mkdir(parents=True)
            (docs / "users.md").write_text("GET /api/v1/users/{id}\n", encoding="utf-8")
            _commit_all(tmp)

            errors, _w, stats = check_api_docs.check(tmp)
            self.assertEqual(stats["endpoints"], 2)
            self.assertIn("E1", _codes(errors))

    def test_nextjs_pages_router_detected(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            api = tmp / "pages" / "api"
            api.mkdir(parents=True)
            (api / "health.ts").write_text(
                "export default function handler(req, res) { res.status(200).json({ ok: true }); }\n",
                encoding="utf-8",
            )
            _commit_all(tmp)

            errors, _w, stats = check_api_docs.check(tmp)
            self.assertEqual(stats["endpoints"], 1)
            self.assertIn("E2", _codes(errors))

    def test_e3_runs_even_when_zero_endpoints_parsed(self) -> None:
        """Erken dönüş (satır 507) regresyon testi: regex endpoint bulamasa bile route diff E3 tetiklemeli."""
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            routes = tmp / "src" / "routes"
            routes.mkdir(parents=True)
            custom = routes / "custom.ts"
            custom.write_text("export const registerCustom = () => 'v1';\n", encoding="utf-8")
            _commit_all(tmp)

            custom.write_text("export const registerCustom = () => 'v2';\n", encoding="utf-8")

            errors, _w, _stats = check_api_docs.check(tmp)
            self.assertIn("E3", _codes(errors))

    def test_e3_catches_existing_documented_endpoint_modification(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            route_dir = tmp / "app" / "api" / "items"
            route_dir.mkdir(parents=True)
            route_file = route_dir / "route.ts"
            route_file.write_text("export async function GET() { return Response.json({ items: [] }); }\n", encoding="utf-8")
            docs = tmp / "docs" / "APIs"
            docs.mkdir(parents=True)
            (docs / "items.md").write_text("GET /api/items\n", encoding="utf-8")
            _commit_all(tmp)

            # Aynı GET endpoint'in response alanını değiştir, docs/APIs'e dokunma
            route_file.write_text(
                "export async function GET() { return Response.json({ items: [], total: 0 }); }\n",
                encoding="utf-8",
            )
            errors, _w, _stats = check_api_docs.check(tmp)
            self.assertIn("E3", _codes(errors))

    def test_since_ref_catches_committed_api_drift(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            fn_dir = tmp / "supabase" / "functions" / "sync-data"
            fn_dir.mkdir(parents=True)
            (fn_dir / "index.ts").write_text("Deno.serve(() => new Response('v1'));\n", encoding="utf-8")
            docs = tmp / "docs" / "APIs"
            docs.mkdir(parents=True)
            (docs / "edge.md").write_text("POST /functions/v1/sync-data\n", encoding="utf-8")
            _commit_all(tmp, "init")

            (fn_dir / "index.ts").write_text("Deno.serve(() => new Response('v2'));\n", encoding="utf-8")
            _commit_all(tmp, "feat: change edge payload")

            errors, _w, _stats = check_api_docs.check(tmp, since="HEAD~1")
            self.assertIn("E3", _codes(errors))

    def test_lowercase_docs_api_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            routes = tmp / "src" / "routes"
            routes.mkdir(parents=True)
            (routes / "orders.ts").write_text(
                "router.get('/api/v1/orders', () => {});\n",
                encoding="utf-8",
            )
            docs = tmp / "docs" / "api"
            docs.mkdir(parents=True)
            (docs / "orders.md").write_text("GET /api/v1/orders\n", encoding="utf-8")
            _commit_all(tmp)

            errors, _w, _stats = check_api_docs.check(tmp)
            self.assertEqual(errors, [])


class TestOrchestratorIntegration(unittest.TestCase):
    """archive_plan.py ve run_all_gates.py entegrasyon testleri."""

    def test_archive_plan_contract_includes_prd_and_supabase_edge_api(self) -> None:
        plan_md = (
            "# Edge Feature Plan\n\n"
            "## 9. Proposed Changes\n"
            "#### [NEW] `supabase/functions/notify-user/index.ts`\n"
            "#### [MODIFY] `src/components/NotifyPanel.tsx`\n"
        )
        contract = archive_plan.derive_verification_contract(plan_md)
        self.assertIn("API", contract["touched_layers"])
        self.assertIn("docs/APIs/", contract["required_syncs"])
        self.assertTrue(
            any("PRODUCT.md" in s or "PRD" in s for s in contract["required_syncs"]),
            f"PRD senkron hedefi eksik: {contract['required_syncs']}",
        )

    def test_run_all_gates_includes_prd_sync_gate(self) -> None:
        gate_scripts = [spec[1] for spec in run_all_gates.FAST_PYTHON_GATES]
        self.assertTrue(
            any("check_prd_sync.py" in s for s in gate_scripts),
            f"check_prd_sync.py FAST_PYTHON_GATES içinde yok: {gate_scripts}",
        )

        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            _init_git(tmp)
            scripts_dst = tmp / ".agent" / "skills" / "musgoku" / "scripts"
            scripts_dst.mkdir(parents=True)
            shutil.copy2(MUSGOKU_SCRIPTS / "check_prd_sync.py", scripts_dst / "check_prd_sync.py")
            (tmp / "PRODUCT.md").write_text("# Demo PRD\nTarih: 2026-12-01\n", encoding="utf-8")
            (tmp / "src").mkdir()
            (tmp / "src" / "base.ts").write_text("export const b = 1;\n", encoding="utf-8")
            _commit_all(tmp)

            (tmp / "src" / "feature_x.ts").write_text("export const x = 1;\n", encoding="utf-8")

            summary = run_all_gates.run_gates(tmp, self_check=True)
            prd_gate = next((r for r in summary["results"] if "prd" in r["name"].lower() and "senkron" in r["name"].lower()), None)
            self.assertIsNotNone(prd_gate, f"PRD Senkron kapısı sonuçlarda yok: {summary['results']}")
            self.assertEqual(prd_gate["status"], "FAIL")
            self.assertEqual(prd_gate["root_cause_category"], "DOC_SYNC")


if __name__ == "__main__":
    unittest.main(verbosity=2)
