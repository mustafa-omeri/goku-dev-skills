#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Token Bütçesi, Tekil Slash Sahipliği ve C8 Beyaz Liste Koruması Testleri (GSW-FEAT-032)."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / ".agent" / "skills" / "musgoku" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from check_token_budget import (  # noqa: E402
    DEFAULT_LIMITS,
    collect_metrics,
    evaluate_limits,
    parse_frontmatter_description,
)

BASELINE_PATH = ROOT / "docs" / "reports" / "token-baseline.json"
WRAPPERS_REMOVED = {
    "fix-bug", "check-security", "commitx", "council",
    "prelaunch", "prelaunch-update", "seo-apply", "gs-update", "test-spec-run",
}


class TokenBudgetTests(unittest.TestCase):
    def test_baseline_file_exists(self) -> None:
        self.assertTrue(BASELINE_PATH.is_file(), "docs/reports/token-baseline.json eksik")
        data = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data.get("schema"), "token-budget@1")

    def test_all_budget_limits_and_c8_whitelist_pass(self) -> None:
        metrics = collect_metrics(ROOT)
        violations = evaluate_limits(metrics, DEFAULT_LIMITS)
        self.assertEqual(violations, [], "\n".join(violations))

    def test_nine_wrapper_skills_consolidated(self) -> None:
        skills_dir = ROOT / ".agent" / "skills"
        present = {d.name for d in skills_dir.iterdir() if d.is_dir() and (d / "SKILL.md").is_file()}
        leftover = sorted(present & WRAPPERS_REMOVED)
        self.assertEqual(leftover, [], f"Konsolide edilmemiş wrapper skill'ler: {leftover}")

    def test_no_conflicting_slash_commands_in_descriptions(self) -> None:
        skills_dir = ROOT / ".agent" / "skills"
        slash_owners: dict[str, list[str]] = {}
        for sd in sorted(d for d in skills_dir.iterdir() if d.is_dir()):
            sf = sd / "SKILL.md"
            if not sf.is_file():
                continue
            desc = parse_frontmatter_description(sf.read_text(encoding="utf-8"))
            # Sadece Tetikleyiciler bölümündeki slash komutlarını al
            trig_part = desc.split("Tetiklenmez:")[0]
            for cmd in set(re.findall(r'"(/[a-z0-9-]+)"', trig_part.lower())):
                slash_owners.setdefault(cmd, []).append(sd.name)
        conflicts = {k: v for k, v in slash_owners.items() if len(v) > 1}
        self.assertEqual(conflicts, {}, f"Çakışan slash komutları: {conflicts}")

    def test_plan_override_contract_present_in_agents_md(self) -> None:
        agents_text = (ROOT / ".agent" / "AGENTS.md").read_text(encoding="utf-8")
        for token in (
            "PLAN.template.md",
            "Gherkin",
            "/seal-plan",
            "Proceed",
            "consult_plan",
            "development-workflow.md",
        ):
            self.assertIn(token, agents_text, f".agent/AGENTS.md içinde '{token}' eksik (/plan override kırılmış)")
        seal_skill = (ROOT / ".agent" / "skills" / "seal-plan" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('"/plan"', parse_frontmatter_description(seal_skill))


if __name__ == "__main__":
    unittest.main(verbosity=2)
