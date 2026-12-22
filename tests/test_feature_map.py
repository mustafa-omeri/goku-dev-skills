#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tip-Uyarlamalı FEATURE_MAP Şablonu, Drift Kapısı ve test_spec_scanner Entegrasyon Testleri."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / ".agent" / "templates" / "FEATURE_MAP.template.md"
CHECKER = ROOT / ".agent" / "skills" / "musgoku" / "scripts" / "check_feature_map.py"
SCANNER = ROOT / ".agent" / "skills" / "test-spec-generator" / "scripts" / "test_spec_scanner.py"


class FeatureMapTests(unittest.TestCase):
    def test_template_and_checker_exist(self) -> None:
        self.assertTrue(TEMPLATE.is_file(), f"Eksik şablon: {TEMPLATE}")
        self.assertTrue(CHECKER.is_file(), f"Eksik kapı scripti: {CHECKER}")

    def test_template_supports_ui_api_and_cli_project_types(self) -> None:
        self.assertTrue(TEMPLATE.is_file())
        text = TEMPLATE.read_text(encoding="utf-8")
        for token in ("UI", "API", "CLI", "METHOD"):
            self.assertIn(token, text, f"FEATURE_MAP şablonunda '{token}' bölümü eksik")

    def test_checker_parses_and_detects_drift(self) -> None:
        self.assertTrue(CHECKER.is_file())
        sys.path.insert(0, str(CHECKER.parent))
        import check_feature_map as cfm  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "FEATURE_MAP.md").write_text(
                "# FEATURE_MAP\n\n## UI Yüzeyleri\n"
                "| ID | Rota | Aksiyonlar | Rol | Beklenen Sonuç |\n"
                "|---|---|---|---|---|\n"
                "| FM-UI-01 | `/login` | Giriş butonu | anon | Dashboard açılır |\n\n"
                "## API Uç Noktaları\n"
                "| ID | Endpoint | Rol | Sözleşme |\n"
                "|---|---|---|---|\n"
                "| FM-API-01 | `POST /api/auth/login` | anon | 200 JWT |\n",
                encoding="utf-8",
            )
            parsed = cfm.parse_feature_map(root / "FEATURE_MAP.md")
            self.assertIn("/login", parsed["routes"])
            self.assertIn("POST /api/auth/login", parsed["endpoints"])

            # Drift tespiti: kodda /settings var ama haritada yok
            drift = cfm.detect_drift(
                parsed,
                code_routes={"/login", "/settings"},
                code_endpoints={"POST /api/auth/login", "POST /api/users/export"},
            )
            self.assertIn("/settings", drift["missing_routes"])
            self.assertIn("POST /api/users/export", drift["missing_endpoints"])

    def test_test_spec_scanner_reads_feature_map(self) -> None:
        self.assertTrue(SCANNER.is_file())
        sys.path.insert(0, str(SCANNER.parent))
        import test_spec_scanner as scanner  # noqa: E402

        self.assertTrue(
            hasattr(scanner, "parse_feature_map_file"),
            "test_spec_scanner.py içinde parse_feature_map_file fonksiyonu eksik",
        )
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "FEATURE_MAP.md").write_text(
                "# FEATURE_MAP\n"
                "| FM-UI-01 | `/dashboard` | Filtre uygula | user | Liste yenilenir |\n"
                "| FM-API-01 | `GET /api/orders` | user | 200 Liste |\n"
                "| FM-CLI-01 | `cli export --csv` | admin | exit 0 CSV |\n",
                encoding="utf-8",
            )
            res = scanner.parse_feature_map_file(root / "FEATURE_MAP.md")
            self.assertIn("/dashboard", res["routes"])
            self.assertIn("GET /api/orders", res["endpoints"])
            self.assertIn("cli export --csv", res["cli_commands"])

    def test_checker_cli_scan_drift_flag(self) -> None:
        sys.path.insert(0, str(CHECKER.parent))
        import check_feature_map as cfm  # noqa: E402
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "FEATURE_MAP.md").write_text(
                "# FEATURE_MAP\n"
                "| FM-UI-01 | `/login` | Giriş | anon | Dashboard |\n",
                encoding="utf-8",
            )
            with patch.object(
                cfm,
                "scan_code_surfaces",
                return_value={"routes": {"/login", "/admin"}, "endpoints": set()},
            ):
                rc = cfm.main(["--root", str(root), "--scan-drift"])
                self.assertEqual(rc, 1)

            with patch.object(
                cfm,
                "scan_code_surfaces",
                return_value={"routes": {"/login"}, "endpoints": set()},
            ):
                rc = cfm.main(["--root", str(root), "--scan-drift"])
                self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
