#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD seam tests for verify_plan_execution.py (/verify-plan)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / ".agent" / "skills" / "musgoku" / "scripts"
SCRIPT_PATH = SCRIPTS_DIR / "verify_plan_execution.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class TestVerifyPlanExecution(unittest.TestCase):
    def _import_module(self):
        import verify_plan_execution  # noqa: PLC0415
        return verify_plan_execution

    def test_complete_plan_all_done_exit_zero(self):
        mod = self._import_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = _write(
                root / "docs" / "plans" / "plan_sample.md",
                """# Sample Plan

| Görev ID | Mevcut | Hedef | Kapsam |
|---|---|---|---|
| GSW-TASK-001 | Bekliyor | Yapıldı | S1-01 |

## Proposed Changes
#### [NEW] `src/items.py`
- `POST /api/v1/items`
#### [NEW] `supabase/migrations/20261225_items.sql`
#### [NEW] `tests/test_items.py`
""",
            )
            _write(root / "HANDOFF.md", "# HANDOFF\n| GSW-TASK-001 | ✅ Yapıldı | items |\n")
            _write(root / "KANBAN.md", "# KANBAN\n### S1-01 · GSW-TASK-001\n| durum | Yapıldı |\n")
            _write(root / "src" / "items.py", 'ROUTE = "/api/v1/items"\nMETHOD = "POST"\n')
            _write(root / "supabase" / "migrations" / "20261225_items.sql", "CREATE TABLE items (id int);\n")
            _write(root / "tests" / "test_items.py", "def test_ok(): pass\n")

            report = mod.verify_plan(root, plan)
            self.assertEqual(report["findings"], [])
            self.assertEqual(report["summary"]["missing"], 0)
            self.assertEqual(report["summary"]["partial"], 0)
            self.assertGreaterEqual(report["summary"]["done"], 4)

            res = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--root", str(root), "--plan", str(plan), "--strict", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["overall_status"], "BİTTİ")

    def test_missing_task_file_endpoint_migration_and_test(self):
        mod = self._import_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = _write(
                root / "docs" / "plans" / "plan_gap.md",
                """# Gap Plan

| Görev ID | Mevcut | Hedef | Kapsam |
|---|---|---|---|
| PRJ-FEAT-002 | Bekliyor | Yapılıyor | S1-02 |

## Proposed Changes
#### [NEW] `src/missing.py`
- `POST /api/v1/missing`
#### [MODIFY] `supabase/migrations/20261225_missing.sql`
#### [NEW] `tests/test_missing.py`
""",
            )
            _write(root / "HANDOFF.md", "# HANDOFF\n")
            _write(root / "KANBAN.md", "# KANBAN\n")

            report = mod.verify_plan(root, plan)
            codes = {f["code"] for f in report["findings"]}
            self.assertIn("TASK_MISSING_IN_HANDOFF", codes)
            self.assertIn("TASK_MISSING_IN_KANBAN", codes)
            self.assertIn("FILE_MISSING", codes)
            self.assertIn("ENDPOINT_MISSING", codes)
            self.assertIn("MIGRATION_MISSING", codes)
            self.assertIn("TEST_MISSING", codes)
            self.assertEqual(report["overall_status"], "EKSİK")

            res = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--root", str(root), "--plan", str(plan), "--strict", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(res.returncode, 1)

    def test_delete_target_semantics(self):
        mod = self._import_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = _write(
                root / "docs" / "plans" / "plan_del.md",
                "#### [DELETE] `old/legacy.py`\n",
            )
            _write(root / "HANDOFF.md", "# HANDOFF\n")
            old_file = _write(root / "old" / "legacy.py", "# still here\n")

            r_before = mod.verify_plan(root, plan)
            self.assertIn("DELETE_STILL_EXISTS", {f["code"] for f in r_before["findings"]})
            self.assertEqual(r_before["overall_status"], "EKSİK")

            old_file.unlink()
            r_after = mod.verify_plan(root, plan)
            self.assertEqual(r_after["findings"], [])
            self.assertEqual(r_after["overall_status"], "BİTTİ")

    def test_status_drift_when_handoff_claims_done_but_code_missing(self):
        mod = self._import_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = _write(
                root / "docs" / "plans" / "plan_drift.md",
                """# Drift Plan
| PRJ-TASK-009 | Bekliyor | Yapıldı | S2-01 |
#### [NEW] `src/feature.py`
#### [NEW] `tests/test_feature.py`
""",
            )
            _write(root / "HANDOFF.md", "| PRJ-TASK-009 | ✅ BİTTİ | feature |\n")
            _write(root / "KANBAN.md", "### S2-01 · PRJ-TASK-009\n| durum | Yapıldı |\n")
            _write(root / "src" / "feature.py", "x = 1\n")

            report = mod.verify_plan(root, plan)
            codes = {f["code"] for f in report["findings"]}
            self.assertIn("TEST_MISSING", codes)
            self.assertIn("STATUS_DRIFT", codes)
            self.assertEqual(report["overall_status"], "YARIM")

    def test_ignores_placeholders_and_writes_markdown_report(self):
        mod = self._import_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = _write(
                root / "docs" / "plans" / "plan_tpl.md",
                """# Template Plan
```gherkin
Feature: Example
  Scenario: Should ignore fenced examples
    Given PRJ-FAKE-999 and POST /api/v1/example exist
```
#### [NEW] `yol/yeni_dosya.ext`
#### [MODIFY] `<doldur: mevcut dosya>`
#### [NEW] `src/<slug>/real.py`
- `POST /api/v1/<resource>`
""",
            )
            _write(root / "HANDOFF.md", "# HANDOFF\n")
            out_md = root / "report.md"

            res = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    "--root", str(root),
                    "--plan", str(plan),
                    "--write-report", str(out_md),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue(out_md.is_file())
            md_text = out_md.read_text(encoding="utf-8")
            self.assertIn("BİTTİ", md_text)
            report = mod.verify_plan(root, plan)
            self.assertEqual(report["tasks"], [])
            self.assertEqual(report["files"], [])
            self.assertEqual(report["endpoints"], [])

    def test_detects_wildcard_free_endpoint_with_route_annotation(self):
        mod = self._import_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = _write(
                root / "docs" / "plans" / "plan_ep.md",
                "#### [NEW] `src/orders.ts`\n- `POST /api/v1/orders/cancel`\n",
            )
            _write(root / "HANDOFF.md", "# HANDOFF\n")
            _write(root / "src" / "orders.ts", "app.post('/api/v1/orders/cancel', handler);\n")

            report = mod.verify_plan(root, plan)
            self.assertEqual(report["findings"], [])
            self.assertEqual(report["endpoints"][0]["status"], "BİTTİ")
            self.assertIn("src/orders.ts", report["endpoints"][0]["evidence"])

    def test_cancelled_plan_returns_iptal_without_findings(self):
        mod = self._import_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = _write(
                root / "docs" / "plans" / "plan_old.md",
                "# Cancelled\n| GSW-FEAT-023 | Won't Do | Won't Do | S2-23 |\n#### [NEW] `src/never_built.py`\n",
            )
            _write(root / "HANDOFF.md", "| GSW-FEAT-023 | 🚫 İptal (Won't Do) | telemetri |\n")
            report = mod.verify_plan(root, plan)
            self.assertEqual(report["overall_status"], "İPTAL")
            self.assertTrue(report["cancelled"])
            self.assertEqual(report["findings"], [])

    def test_prose_endpoint_outside_contract_section_is_ignored(self):
        mod = self._import_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = _write(
                root / "docs" / "plans" / "plan_prose.md",
                "# Prose Plan\n## 1. Context\n- Örnek olarak POST /api/v1/users/update çağrılır.\n- Düz metin GET /api/v1/other/demo.\n",
            )
            _write(root / "HANDOFF.md", "# HANDOFF\n")
            report = mod.verify_plan(root, plan)
            self.assertEqual(report["endpoints"], [])
            self.assertEqual(report["findings"], [])

    def test_git_renamed_file_counts_as_done(self):
        mod = self._import_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "t@e.st"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            _write(root / "src" / "old_name.py", "def hello():\n    return 'world'\n")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "add old"], cwd=root, check=True)
            (root / "src" / "new_name.py").write_text("def hello():\n    return 'world'\n", encoding="utf-8")
            (root / "src" / "old_name.py").unlink()
            subprocess.run(["git", "add", "-A"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "rename to new"], cwd=root, check=True)

            plan = _write(root / "docs" / "plans" / "plan_ren.md", "#### [NEW] `src/old_name.py`\n")
            _write(root / "HANDOFF.md", "# HANDOFF\n")
            report = mod.verify_plan(root, plan)
            self.assertEqual(report["findings"], [])
            self.assertEqual(report["files"][0]["status"], "BİTTİ")
            self.assertIn("taşındı → src/new_name.py", report["files"][0]["evidence"])


if __name__ == "__main__":
    unittest.main()
