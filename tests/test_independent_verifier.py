#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bağımsız Hibrit Denetçi Protokolü, T1 Adaptör ve Denetçi Skill Testleri (GSW-FEAT-032)."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTOCOL = ROOT / ".agent" / "references" / "independent-verifier.md"
DENETCI_SKILL = ROOT / ".agent" / "skills" / "denetci" / "SKILL.md"
DENETCI_SOURCES = ROOT / ".agent" / "skills" / "denetci" / "references" / "kaynaklar.md"
EXTERNAL_AUDIT = ROOT / ".agent" / "skills" / "denetci" / "scripts" / "external_audit.py"
HERMES_TEMPLATE = ROOT / ".agent" / "templates" / "HERMES_LITERATURE_SOUL.template.md"
LINKED_SKILLS = [
    "verify-last", "verify-sprint", "verify-prd",
    "smoke-test", "review-prd", "code-review",
]


class IndependentVerifierTests(unittest.TestCase):
    def test_protocol_and_denetci_assets_exist(self) -> None:
        for p in (PROTOCOL, DENETCI_SKILL, DENETCI_SOURCES, EXTERNAL_AUDIT, HERMES_TEMPLATE):
            self.assertTrue(p.is_file(), f"Eksik dosya: {p}")

    def test_all_six_review_verify_skills_reference_protocol(self) -> None:
        for name in LINKED_SKILLS:
            sf = ROOT / ".agent" / "skills" / name / "SKILL.md"
            self.assertTrue(sf.is_file(), f"Skill bulunamadı: {name}")
            text = sf.read_text(encoding="utf-8")
            self.assertIn(
                "independent-verifier.md",
                text,
                f"{name}/SKILL.md ortak independent-verifier.md protokolüne bağlı değil",
            )

    def test_denetci_sources_has_verified_lauren_tan_and_pending_marker(self) -> None:
        self.assertTrue(DENETCI_SOURCES.is_file())
        text = DENETCI_SOURCES.read_text(encoding="utf-8")
        self.assertIn("ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine", text)
        self.assertIn("dogrulama: bekliyor", text)

    def test_hermes_template_enforces_raw_only_and_idempotency(self) -> None:
        self.assertTrue(HERMES_TEMPLATE.is_file())
        text = HERMES_TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("raw/literatur/", text)
        self.assertIn("url_sha256", text)
        self.assertIn("decisions/", text)

    def test_external_audit_fallback_and_secret_redaction(self) -> None:
        self.assertTrue(EXTERNAL_AUDIT.is_file())
        sys.path.insert(0, str(EXTERNAL_AUDIT.parent))
        import external_audit as ea  # noqa: E402

        # 1. Secret & PII redaction testi
        raw = "API_KEY=sk-1234567890abcdefghijklmnop\nBearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.aaa.bbb\nmail: test@example.com"
        redacted = ea.redact_secrets(raw)
        self.assertNotIn("sk-1234567890abcdefghijklmnop", redacted)
        self.assertNotIn("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9", redacted)
        self.assertNotIn("test@example.com", redacted)

        # 2. Anahtar yoksa deterministik FALLBACK_T2 (hata fırlatmaz)
        with tempfile.TemporaryDirectory() as td:
            res = ea.run_audit(
                root=Path(td),
                diff_text="diff --git a/x.py b/x.py\n+print('hi')\n",
                criteria="Test kriteri",
                env_override={},
                dry_run=False,
            )
            self.assertEqual(res["status"], "FALLBACK_T2")
            self.assertEqual(res["reason"], "NO_API_KEY")

        # 3. Anahtar varsa dry-run anahtarı asla sızdırmaz
        secret = "sk-test-super-secret-value-99999"
        with tempfile.TemporaryDirectory() as td:
            res = ea.run_audit(
                root=Path(td),
                diff_text="+const x = 1;",
                criteria="Kriter",
                env_override={"DENETCI_AI_API_KEY": secret, "DENETCI_AI_PROVIDER": "openai"},
                dry_run=True,
            )
            self.assertEqual(res["status"], "DRY_RUN_READY")
            self.assertNotIn(secret, str(res))


if __name__ == "__main__":
    unittest.main(verbosity=2)
