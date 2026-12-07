#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Second Brain /plan bütünlük kapısı (P-SB) birim testleri (test_sb_consult_plan_gate.py)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import archive_plan  # noqa: E402


class TestSbConsultPlanGate(unittest.TestCase):
    def test_backward_compatible_without_consult_file_or_mcp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_p = root / "draft.md"
            plan_p.write_text("# Basit Plan\n\n## 1. [Goal Description]\nYazım hatası düzeltmesi.\n", encoding="utf-8")
            archived = archive_plan.archive_plan(plan_p, root, slug="typo", skip_conflict_check=True)
            self.assertTrue(archived.is_file())

    def test_missing_explicit_approval_block_raises_gate_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plans_dir = root / ".agent" / "plans"
            plans_dir.mkdir(parents=True)
            (plans_dir / "sb-consult-plan.json").write_text(
                json.dumps(
                    {
                        "explicit_approval_required": [
                            {"id": "auth.session_store", "question": "Session nasıl tutulacak?"}
                        ],
                        "deferred_prd_phases": [],
                    }
                ),
                encoding="utf-8",
            )
            plan_p = root / "draft.md"
            plan_p.write_text("# Login Planı\n\n## 1. [Goal Description]\nLogin ekranı.\n", encoding="utf-8")
            with self.assertRaises(archive_plan.PlanSecondBrainGateError) as ctx:
                archive_plan.archive_plan(plan_p, root, slug="login", skip_conflict_check=True)
            codes = {e["code"] for e in ctx.exception.report["errors"]}
            self.assertIn("MISSING_EXPLICIT_APPROVAL_BLOCK", codes)

    def test_deferred_phase_breach_blocked_unless_guarded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plans_dir = root / ".agent" / "plans"
            plans_dir.mkdir(parents=True)
            (plans_dir / "sb-consult-plan.json").write_text(
                json.dumps(
                    {
                        "explicit_approval_required": [{"id": "auth.token", "question": "JWT TTL?"}],
                        "deferred_prd_phases": ["Faz 2: Harici Redis Cluster"],
                    }
                ),
                encoding="utf-8",
            )
            bad_plan = root / "bad.md"
            bad_plan.write_text(
                "# Plan\n\n### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar\n- JWT TTL 15dk.\n\n"
                "## 4. Proposed Changes\n- Harici Redis Cluster kurulacak ve hemen canlıya alınacak.\n",
                encoding="utf-8",
            )
            with self.assertRaises(archive_plan.PlanSecondBrainGateError) as ctx:
                archive_plan.archive_plan(bad_plan, root, slug="bad", skip_conflict_check=True)
            codes = {e["code"] for e in ctx.exception.report["errors"]}
            self.assertIn("DEFERRED_PHASE_BREACH", codes)

            good_plan = root / "good.md"
            good_plan.write_text(
                "# Plan\n\n### 🚨 1.1 Açık Onay Gerektiren Tek Yönlü Kapılar\n- JWT TTL 15dk.\n\n"
                "### ⏸️ 1.3 Kapsam Dışı Bırakılanlar & Seam\n- Harici Redis Cluster Faz 2 için ertelendi (SessionStore).\n\n"
                "## 4. Proposed Changes\n- SessionStore için yerel DB adapteri yazılır (Harici Redis Cluster `fn_flag` ile kapalı).\n",
                encoding="utf-8",
            )
            archived = archive_plan.archive_plan(good_plan, root, slug="good", skip_conflict_check=True)
            self.assertTrue(archived.is_file())

    def test_missing_charter_emits_non_blocking_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plans_dir = root / ".agent" / "plans"
            plans_dir.mkdir(parents=True)
            (plans_dir / "sb-consult-plan.json").write_text(
                json.dumps(
                    {
                        "charter_status": "missing",
                        "explicit_approval_required": [],
                        "deferred_prd_phases": [],
                    }
                ),
                encoding="utf-8",
            )
            plan_p = root / "draft.md"
            plan_p.write_text("# Basit Plan\n\n## 1. [Goal Description]\nÖzellik.\n", encoding="utf-8")
            res = archive_plan.check_sb_consult_plan_gate(
                plan_p.read_text(encoding="utf-8"),
                root,
            )
            self.assertEqual(res["errors"], [])
            self.assertEqual([w["code"] for w in res["warnings"]], ["W_CHARTER_MISSING"])


if __name__ == "__main__":
    unittest.main()
