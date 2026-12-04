#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for verify-sprint sprint_auditor.py at its public seam."""
import json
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

HERE = Path(__file__).resolve().parent
SCRIPTS_DIR = HERE.parent
sys.path.insert(0, str(SCRIPTS_DIR))


def _load_auditor():
    import sprint_auditor  # noqa: E402
    return sprint_auditor


class SprintAuditorSeamTests(unittest.TestCase):
    """Tests sprint_auditor audit logic, findings generation, and audit trail formatting."""

    def test_01_no_sprint_board_returns_skipped(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res = auditor.audit_sprint(root)
            self.assertEqual(res["status"], "SKIPPED")
            self.assertFalse(res["has_findings"])
            self.assertEqual(len(res["findings"]), 0)

    def test_02_detects_missing_gherkin_and_missing_user_test_findings(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SPRINT_PLAN.md").write_text(
                "## Sprint 12\n**Hedef**: Test Hedef\n**MVP Kapsam**: S12-28\n**Kapsam Dışı**: Yok\n",
                encoding="utf-8",
            )
            (root / "docs").mkdir(parents=True)
            (root / "docs" / "KULLANICI_TEST_REHBERI.md").write_text("# Test Rehberi\n", encoding="utf-8")
            (root / "docs" / "kullanici-rehberi.html").write_text(
                "<aside class='app-sidebar'></aside><div id='features-container'></div>",
                encoding="utf-8",
            )
            # KANBAN has S12-28 in Yapıldı, but docs/specs/S12-28.feature is missing, and test is placeholder
            (root / "KANBAN.md").write_text(
                "## Bekliyor\n\n## Yapılıyor\n\n## Sınırdı\n\n## Yapıldı\n\n"
                "### S12-28 · Bildirim Gönderimi\n"
                "| alan | değer |\n"
                "|---|---|\n"
                "| durum | Yapıldı |\n"
                "| oncelik | P1 |\n"
                "| sprint | S12 |\n"
                "| gherkin | docs/specs/S12-28.feature#bildirim |\n"
                "| kapi | pytest tests/test_notifications.py |\n"
                "| test | todo |\n"
                "| risk | orta |\n",
                encoding="utf-8",
            )
            res = auditor.audit_sprint(root)
            self.assertEqual(res["status"], "FAILED")
            self.assertTrue(res["has_findings"])
            self.assertGreaterEqual(len(res["findings"]), 1)
            f = res["findings"][0]
            self.assertEqual(f["card_id"], "S12-28")
            # Should flag missing gherkin and placeholder user test
            finding_types = [issue["type"] for issue in f["issues"]]
            self.assertIn("MISSING_GHERKIN", finding_types)
            self.assertIn("INVALID_USER_TEST", finding_types)

    def test_03_passes_clean_sprint_with_zero_findings(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SPRINT_PLAN.md").write_text(
                "## Sprint 12\n**Hedef**: Test Hedef\n**MVP Kapsam**: S12-28\n**Kapsam Dışı**: Yok\n",
                encoding="utf-8",
            )
            (root / "docs" / "specs").mkdir(parents=True)
            (root / "docs" / "specs" / "S12-28.feature").write_text(
                "# language: tr\n"
                "Feature: Bildirim\n\n"
                "  Scenario: Bildirim basarili\n"
                "    Given kullanici sisteme giris yapar\n"
                "    When bildirim gonderir\n"
                "    Then bildirim basariyla iletilir\n",
                encoding="utf-8",
            )
            (root / "docs").mkdir(parents=True, exist_ok=True)
            (root / "docs" / "KULLANICI_TEST_REHBERI.md").write_text(
                "# Test Rehberi\n## S12-28 Bildirim Testi\n1. Bildirim butonuna bas.\n2. Toast mesajını gözle doğrula.\n",
                encoding="utf-8",
            )
            (root / "docs" / "kullanici-rehberi.html").write_text(
                "<aside class='app-sidebar'></aside><div id='features-container'></div>",
                encoding="utf-8",
            )
            (root / "KANBAN.md").write_text(
                "## Bekliyor\n\n## Yapılıyor\n\n## Sınırdı\n\n## Yapıldı\n\n"
                "### S12-28 · Bildirim Gönderimi\n"
                "| alan | değer |\n"
                "|---|---|\n"
                "| durum | Yapıldı |\n"
                "| oncelik | P1 |\n"
                "| sprint | S12 |\n"
                "| gherkin | docs/specs/S12-28.feature#bildirim-basarili |\n"
                "| kapi | pytest tests/test_notifications.py |\n"
                "| test | Kullanıcı bildirim butonuna basar ve toast mesajını görür |\n"
                "| risk | orta |\n",
                encoding="utf-8",
            )
            res = auditor.audit_sprint(root)
            self.assertEqual(res["status"], "PASSED")
            self.assertFalse(res["has_findings"])
            self.assertEqual(len(res["findings"]), 0)

    def test_04_format_audit_trail_entry(self):
        auditor = _load_auditor()
        entry = auditor.format_audit_trail_entry(
            card_id="S12-28",
            title="Bildirim Gönderimi",
            sprint="12",
            initial_status="Geliştirme tamamlandı, ilk birim testleri yeşil (PASS)",
            findings="docs/specs/S12-28.feature eksik, kullanıcı test adımı placeholder idi",
            fix_applied="Gherkin senaryosu yazıldı ve kullanıcı test adımı somutlaştırıldı",
            tests_run="pytest tests/test_notifications.py",
            recheck_status="Sıfır bulgu (Zero Findings), kart Yapıldı sütununa taşındı ve sprint onaylandı",
        )
        self.assertIn("S12-28", entry)
        self.assertIn("Sprint Doğrulama & Cerrahi Onarım İzlenebilirlik Kaydı", entry)
        self.assertIn("İlk Geliştirme Durumu", entry)
        self.assertIn("/verify-sprint Denetim Bulgusu", entry)
        self.assertIn("Planlanan ve Uygulanan Onarım", entry)
        self.assertIn("Onarım Doğrulama Testleri", entry)
        self.assertIn("İkinci Denetim Sonucu", entry)

    def test_05_detects_missing_html_guide_finding(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SPRINT_PLAN.md").write_text("## Sprint 12\n**Hedef**: Test\n", encoding="utf-8")
            (root / "docs").mkdir(parents=True)
            (root / "docs" / "KULLANICI_TEST_REHBERI.md").write_text("# Test Rehberi\n", encoding="utf-8")
            (root / "KANBAN.md").write_text("## Yapıldı\n", encoding="utf-8")
            res = auditor.audit_sprint(root)
            self.assertEqual(res["status"], "FAILED")
            self.assertTrue(any(f["card_id"] == "HTML_GUIDE" for f in res["findings"]))

    def test_06_blocks_sprint_when_code_has_silent_disconnect_even_if_kanban_is_clean(self):
        auditor = _load_auditor()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                '{"name": "mini", "dependencies": {"react": "^18.0.0", "@supabase/supabase-js": "^2.45.0"}}\n',
                encoding="utf-8",
            )
            (root / "SPRINT_PLAN.md").write_text(
                "## Sprint 12\n**Hedef**: Test Hedef\n**MVP Kapsam**: S12-28\n**Kapsam Dışı**: Yok\n",
                encoding="utf-8",
            )
            (root / "docs" / "specs").mkdir(parents=True)
            (root / "docs" / "specs" / "S12-28.feature").write_text(
                "# language: tr\nFeature: Vitrin\n  Scenario: Vitrin\n    Given acik\n    When yuklenir\n    Then gorunur\n",
                encoding="utf-8",
            )
            (root / "docs" / "KULLANICI_TEST_REHBERI.md").write_text("# Test Rehberi\n", encoding="utf-8")
            (root / "docs" / "kullanici-rehberi.html").write_text(
                "<aside class='app-sidebar'></aside><div id='features-container'></div>",
                encoding="utf-8",
            )
            (root / "KANBAN.md").write_text(
                "## Bekliyor\n\n## Yapılıyor\n\n## Sınırdı\n\n## Yapıldı\n\n"
                "### S12-28 · Vitrin\n"
                "| alan | değer |\n|---|---|\n"
                "| durum | Yapıldı |\n| oncelik | P1 |\n| sprint | S12 |\n"
                "| gherkin | docs/specs/S12-28.feature#vitrin |\n"
                "| kapi | pnpm test |\n"
                "| test | Kullanıcı / açar -> kart görür |\n"
                "| risk | orta |\n",
                encoding="utf-8",
            )
            mig = root / "supabase" / "migrations"
            mig.mkdir(parents=True)
            (mig / "063_v_published.sql").write_text("CREATE VIEW public.v_published AS SELECT id FROM public.contents;\n", encoding="utf-8")
            (mig / "069_v1_views.sql").write_text("CREATE VIEW public.v1_published AS SELECT id, content_type FROM public.contents;\n", encoding="utf-8")
            src = root / "src"
            src.mkdir(parents=True)
            (src / "api.ts").write_text("export const f = () => supabase.from('v_published').select('id, content_type');\n", encoding="utf-8")
            (src / "App.tsx").write_text("export function App() { return <div />; }\n", encoding="utf-8")

            res = auditor.audit_sprint(root)
            self.assertEqual(res["status"], "FAILED")
            slice_findings = [f for f in res["findings"] if f["card_id"] == "SLICE_AUDIT"]
            self.assertTrue(slice_findings, f"Expected SLICE_AUDIT finding, got: {res['findings']}")
            issue_types = {iss["type"] for iss in slice_findings[0]["issues"]}
            self.assertIn("STALE_VIEW_REFERENCE", issue_types)
            self.assertIn("VIEW_COLUMN_MISMATCH", issue_types)


if __name__ == "__main__":
    unittest.main()
