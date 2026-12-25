#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for check_no_local_paths.py and archive_plan.sanitize_local_paths."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / ".agent" / "skills" / "musgoku" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import archive_plan  # noqa: E402
import check_no_local_paths  # noqa: E402


class TestNoLocalPathsGuard(unittest.TestCase):
    def test_detects_real_local_leaks(self):
        sample = "\n".join([
            r'"VAULT_ROOT": "C:\\MyBrainZarbulat\\MyBrainForDev"',
            r'"ALLOWED_DIRS": "C:\\devtools\\repo"',
            r"C:\Users\Jdoe\.gemini\antigravity-cli\brain\abc\plan.md",
            r"/Users/jdoe/.gemini/config/settings.json",
            r"/home/jdoe/workspace/secret",
            r"C:\tools\SecondBrainVaultMCP\dist\index.js",
        ])
        findings = check_no_local_paths.scan_text("sample.md", sample)
        rules = {f["rule"] for f in findings}
        self.assertIn("vault-folder", rules)
        self.assertIn("hardcoded-vault-root", rules)
        self.assertIn("hardcoded-allowed-dirs", rules)
        self.assertIn("user-profile-path", rules)
        self.assertIn("hardcoded-mcp-dist", rules)

    def test_allows_placeholders_and_api_routes(self):
        sample = "\n".join([
            '"VAULT_ROOT": "<PATH_TO_VAULT_ROOT>"',
            '"ALLOWED_DIRS": "<PATH_TO_REPO_ROOT>"',
            "<ARTIFACT_DIR>/plan.md",
            "<USER_HOME>/.gemini/config/plugins/goku-dev-skills",
            "C:\\Users\\<user>\\.gemini\\config",
            "file:/Users/me/Desktop/logo.png",
            "POST /api/v1/users/123/update",
        ])
        findings = check_no_local_paths.scan_text("safe.md", sample)
        self.assertEqual(findings, [])

    def test_detects_and_redacts_real_secrets_skips_placeholders(self):
        gh_tok = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
        aws_key = "AKIA" + "Q7W8E9R0T1Y2U3I4"
        db_url = "postgres://" + "appuser" + ":" + "S3cretPass!" + "@db.internal:5432/app"
        sample = "\n".join([
            f"GH={gh_tok}",
            f"AWS={aws_key}",
            f"DB={db_url}",
            "DB_SAFE=postgres://user:example_password@localhost:5432/app",
        ])
        findings = check_no_local_paths.scan_text("config.env", sample)
        rules = {f["rule"] for f in findings}
        self.assertIn("secret-github-token", rules)
        self.assertIn("secret-aws-key", rules)
        self.assertIn("secret-db-url", rules)
        self.assertEqual(len(findings), 3)
        for f in findings:
            self.assertIn("<REDACTED>", f["snippet"])
            self.assertNotIn(gh_tok, f["snippet"])
            self.assertNotIn("S3cretPass!", f["snippet"])


class TestArchivePlanSanitizer(unittest.TestCase):
    def test_sanitizes_artifact_and_gemini_paths(self):
        raw = (
            'plan="C:/Users/Jdoe/.gemini/antigravity-cli/brain/cf4c-1234/my_plan.md"\n'
            r'plugin="C:\Users\Jdoe\.gemini\config\plugins\goku-dev-skills"' "\n"
            'mac="/Users/jdoe/.gemini/antigravity/brain/xyz/walkthrough.md"\n'
            'rel="docs/plans/plan_safe.md"\n'
        )
        out = archive_plan.sanitize_local_paths(raw)
        self.assertIn('plan="<ARTIFACT_DIR>/my_plan.md"', out)
        self.assertIn('plugin="<USER_HOME>/.gemini/config\\plugins\\goku-dev-skills"', out)
        self.assertIn('mac="<ARTIFACT_DIR>/walkthrough.md"', out)
        self.assertIn('rel="docs/plans/plan_safe.md"', out)
        self.assertNotIn("Jdoe", out)
        self.assertNotIn("jdoe", out)


if __name__ == "__main__":
    unittest.main()
