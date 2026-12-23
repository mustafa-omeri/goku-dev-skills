#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GSW-FEAT-030 (S2-30) — E2E Stratejik Planlama Kapısı (check_e2e_strategic_plan_gate) Testleri."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / ".agent" / "skills" / "musgoku" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import archive_plan  # noqa: E402


COMPLETE_PLAN = """# Örnek Özellik Uygulama Planı

## 1. [Goal Description] (Amaç & Kapsam)
Yeni bildirim merkezi eklenir.

### 🎯 1.4 E2E Stratejik Değerlendirme (Hedef Kullanım, Best-Practice Eksikleri, Vizyon, Tema & Maliyet)
#### 1.4.1 Bundan Sonra Kullanım Kararı (Target Operating Model / Next-State)
- Mevcut durum: Dağınık toast mesajları.
- Hedef kullanım: Üst bardan açılan kalıcı bildirim kutusu; eski toast-only akış kaldırılır.

#### 1.4.2 Proaktif Best-Practice Eksik Tespiti (Gap Discovery)
| Eksik | Karar | Gerekçe |
|---|---|---|
| Rate limit & okundu bilgisi | Plana Dahil (Must-Have) | Spam koruması |

#### 1.4.3 Proje Vizyonu & Tema Uyumu (PRODUCT.md + DESIGN.md)
- Ürün vizyonuna uyumlu; DESIGN.md Living Surface tokenları korunur.

#### 1.4.4 Maliyet & Bütçe Değerlendirmesi (FinOps / Cost Impact)
- Ek altyapı maliyeti: $0 (mevcut PostgreSQL tablosu, 90 gün TTL).

## 9. Proposed Changes
#### [NEW] `src/notifications/center.ts`
"""

TIER0_PLAN = """# Küçük Bugfix Planı

## 1. [Goal Description]
Typo düzeltmesi.

### 🎯 1.4 E2E Stratejik Değerlendirme
Tier 0: Stratejik değerlendirme kapsam dışı (tek satır typo düzeltmesi).
"""

MISSING_PLAN = """# Özellik Planı

## 1. [Goal Description]
Yeni raporlama ekranı eklenir.

## 9. Proposed Changes
#### [NEW] `src/reports/page.tsx`
"""

PARTIAL_PLAN = """# Özellik Planı

### 🎯 1.4 E2E Stratejik Değerlendirme
#### 1.4.1 Bundan Sonra Kullanım Kararı (Next-State)
- Yeni kullanım akışı buradan başlar ve eski ekran yönlendirilir.

#### 1.4.2 Proaktif Best-Practice Eksik Tespiti
- Audit log plana dahil edildi (Must-Have).
"""

PLACEHOLDER_PLAN = """# Özellik Planı

### 🎯 1.4 E2E Stratejik Değerlendirme
- Hedef Kullanım (Next-State): <doldur: yeni kullanım>
- Best-Practice Eksikleri: <doldur: eksikler>
- Vizyon & Tema: <doldur: uyum>
- Maliyet / FinOps: <doldur: maliyet>
"""


class TestE2EStrategicPlanGate(unittest.TestCase):
    def test_tier0_bypass_clean(self) -> None:
        res = archive_plan.check_e2e_strategic_plan_gate(TIER0_PLAN)
        self.assertTrue(res["skipped"])
        self.assertEqual(res["warnings"], [])
        self.assertEqual(res["errors"], [])

    def test_complete_e2e_strategic_section_passes(self) -> None:
        res = archive_plan.check_e2e_strategic_plan_gate(COMPLETE_PLAN)
        self.assertFalse(res["skipped"])
        self.assertEqual(res["missing_axes"], [])
        self.assertEqual(res["warnings"], [])
        self.assertEqual(res["errors"], [])

    def test_missing_section_emits_warn(self) -> None:
        res = archive_plan.check_e2e_strategic_plan_gate(MISSING_PLAN)
        self.assertEqual(len(res["missing_axes"]), 4)
        self.assertEqual(res["errors"], [])
        self.assertEqual(len(res["warnings"]), 1)
        self.assertEqual(res["warnings"][0]["code"], "E2E-STRATEGY-MISSING")

    def test_partial_axes_reports_only_missing(self) -> None:
        res = archive_plan.check_e2e_strategic_plan_gate(PARTIAL_PLAN)
        self.assertEqual(set(res["missing_axes"]), {"vision_theme", "cost_impact"})
        self.assertEqual(len(res["warnings"]), 1)

    def test_unfilled_placeholder_detected(self) -> None:
        res = archive_plan.check_e2e_strategic_plan_gate(PLACEHOLDER_PLAN)
        self.assertEqual(len(res["warnings"]), 1)
        self.assertEqual(res["warnings"][0]["code"], "E2E-STRATEGY-MISSING")
        self.assertTrue(res.get("has_placeholders"))

    def test_strict_mode_and_cli_flags(self) -> None:
        res = archive_plan.check_e2e_strategic_plan_gate(MISSING_PLAN, strict=True)
        self.assertEqual(len(res["errors"]), 1)
        self.assertEqual(res["errors"][0]["code"], "E2E-STRATEGY-MISSING")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            plan_file = tmp_path / "draft.md"
            plan_file.write_text(MISSING_PLAN, encoding="utf-8")

            # --strict-e2e exit 1 ile bloklamalı
            proc_strict = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "archive_plan.py"),
                    "--plan",
                    str(plan_file),
                    "--slug",
                    "test-e2e",
                    "--root",
                    str(tmp_path),
                    "--strict-e2e",
                    "--allow-no-wireframe",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_strict.returncode, 1, proc_strict.stdout + proc_strict.stderr)
            self.assertIn("E2E-STRATEGY-MISSING", proc_strict.stdout + proc_strict.stderr)

            # --allow-no-e2e-strategy uyarıyı bastırıp exit 0 ile arşivlemeli
            proc_allow = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "archive_plan.py"),
                    "--plan",
                    str(plan_file),
                    "--slug",
                    "test-e2e-ok",
                    "--root",
                    str(tmp_path),
                    "--allow-no-e2e-strategy",
                    "--allow-no-wireframe",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_allow.returncode, 0, proc_allow.stdout + proc_allow.stderr)
            self.assertNotIn("E2E-STRATEGY-MISSING", proc_allow.stdout + proc_allow.stderr)


GHERKIN_VALID_PLAN = """# Özellik Planı
```gherkin
Feature: Bildirim merkezi
  Scenario: Yeni bildirim görüntüleme
    Given Kullanıcı oturum açmıştır
    When Bildirim ikonuna tıklar
    Then Okunmamış bildirim listesi görünür
```
"""

GHERKIN_PARTIAL_PLAN = """# Özellik Planı
```gherkin
Feature: Bildirim merkezi
  Scenario: Yeni bildirim görüntüleme
```
"""

GHERKIN_PLACEHOLDER_PLAN = """# Özellik Planı
```gherkin
Feature: <doldur: Özellik Adı>
  Scenario: <doldur: Senaryo>
    Given <doldur: durum>
    When <doldur: eylem>
    Then <doldur: sonuç>
```
"""

GHERKIN_BYPASS_PLAN = """# Salt Doküman Planı
Gherkin kapsam dışı (yalnız doküman güncellemesi).
"""


class TestGherkinPlanGate(unittest.TestCase):
    def test_valid_gherkin_passes(self) -> None:
        res = archive_plan.check_gherkin_plan_gate(GHERKIN_VALID_PLAN)
        self.assertFalse(res["skipped"])
        self.assertEqual(res["missing_parts"], [])
        self.assertFalse(res["has_placeholders"])
        self.assertEqual(res["warnings"], [])
        self.assertEqual(res["errors"], [])

    def test_bypass_clean(self) -> None:
        res = archive_plan.check_gherkin_plan_gate(GHERKIN_BYPASS_PLAN)
        self.assertTrue(res["skipped"])
        self.assertEqual(res["warnings"], [])

    def test_missing_and_partial_and_placeholder(self) -> None:
        missing = archive_plan.check_gherkin_plan_gate(MISSING_PLAN)
        self.assertEqual(len(missing["missing_parts"]), 5)
        self.assertEqual(missing["warnings"][0]["code"], "GHERKIN-MISSING")

        partial = archive_plan.check_gherkin_plan_gate(GHERKIN_PARTIAL_PLAN)
        self.assertEqual(set(partial["missing_parts"]), {"Given", "When", "Then"})

        ph = archive_plan.check_gherkin_plan_gate(GHERKIN_PLACEHOLDER_PLAN)
        self.assertTrue(ph["has_placeholders"])
        self.assertEqual(ph["warnings"][0]["code"], "GHERKIN-MISSING")

    def test_cli_strict_and_allow_flags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            plan_file = tmp_path / "draft.md"
            plan_file.write_text(MISSING_PLAN, encoding="utf-8")

            proc_strict = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "archive_plan.py"),
                    "--plan", str(plan_file),
                    "--slug", "test-gh",
                    "--root", str(tmp_path),
                    "--strict-gherkin",
                    "--allow-no-wireframe",
                    "--allow-no-e2e-strategy",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc_strict.returncode, 1, proc_strict.stdout + proc_strict.stderr)
            self.assertIn("GHERKIN-MISSING", proc_strict.stdout + proc_strict.stderr)

            proc_allow = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "archive_plan.py"),
                    "--plan", str(plan_file),
                    "--slug", "test-gh-ok",
                    "--root", str(tmp_path),
                    "--allow-no-gherkin",
                    "--allow-no-wireframe",
                    "--allow-no-e2e-strategy",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc_allow.returncode, 0, proc_allow.stdout + proc_allow.stderr)
            self.assertNotIn("GHERKIN-MISSING", proc_allow.stdout + proc_allow.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
