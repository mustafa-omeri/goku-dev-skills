#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_all_gates.py --self-check ve archive_plan.py Ön-Uçuş Kapanış Sözleşmesi TDD testleri."""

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
CODE_REVIEW_SCRIPTS = ROOT / ".agent" / "skills" / "code-review" / "scripts"

if str(MUSGOKU_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(MUSGOKU_SCRIPTS))

import archive_plan  # noqa: E402
import run_all_gates  # noqa: E402


def _init_git_repo(tmp_root: Path) -> None:
    subprocess.run(["git", "init"], cwd=str(tmp_root), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(tmp_root), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=str(tmp_root), capture_output=True, check=True)


def _git_commit_all(tmp_root: Path, message: str = "init") -> None:
    subprocess.run(["git", "add", "."], cwd=str(tmp_root), capture_output=True, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=str(tmp_root), capture_output=True, check=True)


def _copy_diff_triage(tmp_root: Path) -> None:
    target_dir = tmp_root / ".agent" / "skills" / "code-review" / "scripts"
    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(CODE_REVIEW_SCRIPTS / "diff_triage.py", target_dir / "diff_triage.py")


class TestSelfCheckGates(unittest.TestCase):
    """Birleşik --self-check motoru ve Ön-Uçuş Kapanış Sözleşmesi seam testleri."""

    def test_detect_changed_scope_classifies_layers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            _init_git_repo(tmp_root)
            (tmp_root / "package.json").write_text("{}", encoding="utf-8")
            (tmp_root / "src" / "components").mkdir(parents=True)
            (tmp_root / "src" / "api").mkdir(parents=True)
            (tmp_root / "supabase" / "migrations").mkdir(parents=True)
            (tmp_root / "src" / "components" / "Login.tsx").write_text("export const Login = () => null;\n", encoding="utf-8")
            (tmp_root / "src" / "api" / "authController.ts").write_text("export const auth = 1;\n", encoding="utf-8")
            (tmp_root / "supabase" / "migrations" / "001.sql").write_text("CREATE TABLE t(id int);\n", encoding="utf-8")
            _git_commit_all(tmp_root)

            (tmp_root / "src" / "components" / "Login.tsx").write_text("export const Login = () => <div/>;\n", encoding="utf-8")
            (tmp_root / "src" / "api" / "authController.ts").write_text("export const auth = 2;\n", encoding="utf-8")
            (tmp_root / "supabase" / "migrations" / "002.sql").write_text("ALTER TABLE t ADD c int;\n", encoding="utf-8")

            scope = run_all_gates.detect_changed_scope(tmp_root)
            self.assertFalse(scope["doc_only"])
            self.assertTrue(scope["ts_changed"])
            self.assertTrue(scope["ui_changed"])
            self.assertTrue(scope["api_changed"])
            self.assertTrue(scope["db_changed"])
            self.assertTrue(scope["app_code_changed"])
            self.assertEqual(scope["code_file_count"], 3)

    def test_detect_changed_scope_doc_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            _init_git_repo(tmp_root)
            (tmp_root / "docs").mkdir()
            (tmp_root / ".agent" / "rules").mkdir(parents=True)
            (tmp_root / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
            _git_commit_all(tmp_root)

            (tmp_root / "docs" / "guide.md").write_text("# Guide v2\n", encoding="utf-8")
            (tmp_root / ".agent" / "rules" / "sample.md").write_text("# Rule\n", encoding="utf-8")

            scope = run_all_gates.detect_changed_scope(tmp_root)
            self.assertTrue(scope["doc_only"])
            self.assertFalse(scope["app_code_changed"])
            self.assertFalse(scope["ts_changed"])
            self.assertEqual(scope["code_file_count"], 0)

    def test_self_check_catches_floor_violation_with_remediation_hint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            _init_git_repo(tmp_root)
            _copy_diff_triage(tmp_root)
            (tmp_root / "src").mkdir()
            app_ts = tmp_root / "src" / "app.ts"
            app_ts.write_text("export function run(x: string) { return x; }\n", encoding="utf-8")
            _git_commit_all(tmp_root)

            app_ts.write_text(
                "export function run(x: string) {\n"
                "  // @ts-ignore\n"
                "  if (!x) throw new Error('Not implemented');\n"
                "  return x;\n"
                "}\n",
                encoding="utf-8",
            )

            summary = run_all_gates.run_gates(tmp_root, self_check=True)
            diff_gate = next((r for r in summary["results"] if "diff_triage" in r["name"].lower() or "zemin" in r["name"].lower()), None)
            self.assertIsNotNone(diff_gate, f"diff_triage kapısı bulunamadı: {summary['results']}")
            self.assertEqual(diff_gate["status"], "FAIL")
            self.assertEqual(diff_gate["root_cause_category"], "FLOOR_VIOLATION")
            self.assertEqual(diff_gate["target_skill"], "fix-bug")
            self.assertTrue(diff_gate["remediation_hint"])

    def test_self_check_skips_heavy_gates_on_doc_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            _init_git_repo(tmp_root)
            _copy_diff_triage(tmp_root)
            (tmp_root / "tsconfig.json").write_text("{}", encoding="utf-8")
            (tmp_root / "pom.xml").write_text("<project/>", encoding="utf-8")
            (tmp_root / "docs").mkdir()
            (tmp_root / "docs" / "notes.md").write_text("# Notes\n", encoding="utf-8")
            _git_commit_all(tmp_root)

            (tmp_root / "docs" / "notes.md").write_text("# Notes updated\n", encoding="utf-8")

            summary = run_all_gates.run_gates(tmp_root, self_check=True)
            ts_gate = next((r for r in summary["results"] if "typescript" in r["name"].lower()), None)
            java_gate = next((r for r in summary["results"] if "test-compile" in r["name"].lower()), None)
            self.assertIsNotNone(ts_gate)
            self.assertIsNotNone(java_gate)
            self.assertEqual(ts_gate["status"], "SKIPPED")
            self.assertEqual(java_gate["status"], "SKIPPED")

    def test_self_check_remediation_and_doubt_isolation_threshold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            _init_git_repo(tmp_root)
            _copy_diff_triage(tmp_root)
            check_handoff_dst = tmp_root / ".agent" / "skills" / "musgoku" / "scripts"
            check_handoff_dst.mkdir(parents=True, exist_ok=True)
            shutil.copy2(MUSGOKU_SCRIPTS / "check_handoff.py", check_handoff_dst / "check_handoff.py")

            (tmp_root / "package.json").write_text("{}", encoding="utf-8")
            (tmp_root / "HANDOFF.md").write_text("# HANDOFF\n> **Son güncelleme:** 2026-11-30\n", encoding="utf-8")
            (tmp_root / "src").mkdir()
            for idx in range(8):
                (tmp_root / "src" / f"mod_{idx}.ts").write_text(f"export const v{idx} = {idx};\n", encoding="utf-8")
            _git_commit_all(tmp_root)

            for idx in range(8):
                (tmp_root / "src" / f"mod_{idx}.ts").write_text(f"export const v{idx} = {idx + 10};\n", encoding="utf-8")

            summary = run_all_gates.run_gates(tmp_root, self_check=True)
            self.assertTrue(summary["doubt_isolation_recommended"])
            handoff_gate = next((r for r in summary["results"] if "handoff" in r["name"].lower()), None)
            self.assertIsNotNone(handoff_gate)
            self.assertEqual(handoff_gate["status"], "FAIL")
            self.assertEqual(handoff_gate["root_cause_category"], "DOC_SYNC")
            self.assertEqual(handoff_gate["target_skill"], "auto-heal")
            self.assertTrue(handoff_gate["remediation_hint"])

    def test_archive_plan_injects_preflight_verification_contract(self) -> None:
        plan_md = (
            "# Demo Plan\n\n"
            "## 9. Proposed Changes\n"
            "#### [NEW] `supabase/migrations/20261130_add_audit.sql`\n"
            "#### [MODIFY] `src/api/AuditController.java`\n"
            "#### [MODIFY] `src/components/AuditTable.tsx`\n"
        )
        contract = archive_plan.derive_verification_contract(plan_md)
        self.assertIn("DB", contract["touched_layers"])
        self.assertIn("API", contract["touched_layers"])
        self.assertIn("UI", contract["touched_layers"])
        self.assertIn("DB_MIGRATIONS.md", contract["required_syncs"])
        self.assertIn("PROJECT_BRIEF.md", contract["required_syncs"])
        self.assertIn("docs/APIs/", contract["required_syncs"])
        self.assertIn("DESIGN.md", contract["required_syncs"])
        self.assertIn("--self-check", contract["closing_command"])

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            (tmp_root / "package.json").write_text("{}", encoding="utf-8")
            src_plan = tmp_root / "draft.md"
            src_plan.write_text(plan_md, encoding="utf-8")
            archived = archive_plan.archive_plan(src_plan, tmp_root, slug="demo-contract", allow_no_wireframe=True)
            archived_text = archived.read_text(encoding="utf-8")
            self.assertIn("Ön-Uçuş Kapanış Sözleşmesi", archived_text)
            self.assertIn("run_all_gates.py --self-check", archived_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
