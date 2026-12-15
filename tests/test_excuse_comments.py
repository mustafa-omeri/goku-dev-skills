#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bahane Yorumu ve Gerekçesiz Uyarı Susturma Kapısı Testleri (check_excuse_comments.py)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / ".agent" / "skills" / "musgoku" / "scripts" / "check_excuse_comments.py"


class ExcuseCommentsGateTests(unittest.TestCase):
    def test_script_exists(self) -> None:
        self.assertTrue(SCRIPT.is_file(), f"Eksik kapı scripti: {SCRIPT}")

    def test_catches_excuse_comments_and_unjustified_suppressions(self) -> None:
        self.assertTrue(SCRIPT.is_file())
        sys.path.insert(0, str(SCRIPT.parent))
        import check_excuse_comments as mod  # noqa: E402

        sample_diff = """diff --git a/src/app.ts b/src/app.ts
+++ b/src/app.ts
@@ -10,0 +11,6 @@
+const a = 1; // geçici çözüm, sonra bakarız
+const b = 2; // quick workaround for bug
+// @ts-ignore
+// eslint-disable-next-line
+const ok = 3; // shortcut: max 1000 kayıt, >1000'de queue'ya geç
+const normal = 4; // KDV oranı %20 mevzuatı gereği uygulanır
"""
        findings = mod.scan_diff_text(sample_diff)
        self.assertEqual(len(findings), 4, f"4 ihlal bekleniyordu, bulunan: {findings}")
        texts = " ".join(f["line"] for f in findings)
        self.assertNotIn("shortcut:", texts)
        self.assertNotIn("KDV", texts)

    def test_allows_shortcut_and_normal_turkish_utf8_comments(self) -> None:
        self.assertTrue(SCRIPT.is_file())
        sys.path.insert(0, str(SCRIPT.parent))
        import check_excuse_comments as mod  # noqa: E402

        clean_diff = """diff --git a/src/service.py b/src/service.py
+++ b/src/service.py
@@ -1,0 +2,4 @@
+# Türkçe UTF-8: çğıöşüİ karakterleri doğrulama için korunur
+# shortcut: tek süreç bellek içi cache, >5000 kullanıcıda Redis'e geç
+def hesapla(x: int) -> int:
+    return x * 2
"""
        findings = mod.scan_diff_text(clean_diff)
        self.assertEqual(findings, [], f"Temiz diff'te yanlış pozitif: {findings}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
