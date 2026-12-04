#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Second Brain QA Danışmanı (E12, W3, W4) kapı doğrulama testleri (test_sb_advisory_gate.py)."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_test_spec as checker  # noqa: E402


VALID_SPEC_BASE = """# DEMO — Birleşik Kabul Kriterleri & Gherkin Test Spesifikasyonu

## 0. Test Ortamı, Mimari, Auth & Second Brain Danışma Özeti
- **Proje Slug:** `demo`

## 1. Uçtan Uca Kapsam, Risk & PASS İzlenebilirlik Matrisi
| Modül | Kaynak | Route / API | AC | Scenario | SB-QA Ref | Risk | Durum |
|---|---|---|---|---|---|---|---|
| Auth | PRD | `/login` | `AC-AUTH-01` | `SC-AUTH-01` | `SB-QA-01` | `P0` | `NEW` |

## 2. Modül Bazlı Acceptance Criteria & Gherkin Senaryoları
- **AC-AUTH-01:** Geçerli giriş 200 döner ve /dashboard rotasına yönlendirir.

```gherkin
Feature: Login (/login)
  @p0-critical @smoke @negative
  Scenario: SC-AUTH-01 Geçerli giriş ve hatalı parola 401
    Given Kullanıcı /login ekranındadır
    When geçerli veya hatalı şifre gönderir
    Then geçerli ise 200, hatalı ise 401 döner
```

## 3. Çapraz Sistem & E2E Senaryoları
- **E2E-01:** `SC-AUTH-01`

## 4. Kapsam Dışı, Varsayımlar & Kod-Doküman Çelişkileri
{section4}

## 5. Otomasyon Çalıştırma Komutları & Artımlı Takip
- `python check_test_spec.py --spec spec.md`
"""


SAMPLE_ADVISORY = {
    "schema": "sb-advisory@1",
    "project": "demo",
    "modules": [
        {
            "module": "auth",
            "expectations": [
                {
                    "id": "SB-QA-01",
                    "source_id": "ARCH-AUTH-01",
                    "priority": "MUST",
                    "dimension": "functional",
                    "title": "Başarılı giriş",
                    "detect_hints": ["200", "yonlendir"],
                },
                {
                    "id": "SB-QA-02",
                    "source_id": "ARCH-AUTH-03",
                    "priority": "MUST",
                    "dimension": "security",
                    "title": "Brute-force rate-limit 429",
                    "detect_hints": ["brute", "rate-limit", "429", "hesap kilit"],
                },
                {
                    "id": "SB-QA-03",
                    "source_id": "ARCH-AUTH-07",
                    "priority": "SHOULD",
                    "dimension": "security",
                    "title": "Çıkış geri tuşu koruması",
                    "detect_hints": ["logout", "geri tusu"],
                },
            ],
            "review": {
                "verdict": "STRONG",
                "richness_score": 92,
            },
        }
    ],
}


class SecondBrainAdvisoryGateTests(unittest.TestCase):
    def test_e12_fails_when_must_expectation_missing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spec = Path(td) / "DEMO_ACCEPTANCE_TEST_SPEC.md"
            spec.write_text(VALID_SPEC_BASE.format(section4="- Yok"), encoding="utf-8")
            res = checker.validate_test_spec(spec, sb_advisory=SAMPLE_ADVISORY)
            self.assertEqual(res["status"], "FAIL")
            codes = [e["code"] for e in res["errors"]]
            self.assertIn("E12_SB_MUST_UNCOVERED", codes)
            self.assertEqual(res["metrics"]["sb_must_total"], 2)
            self.assertEqual(res["metrics"]["sb_must_uncovered"], 1)

    def test_e12_passes_when_must_covered_by_hints_or_section4_justification(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spec_hint = Path(td) / "SPEC_HINT.md"
            spec_hint.write_text(
                VALID_SPEC_BASE.format(section4="- Yok") + "\n<!-- 429 brute-force koruması doğrulandı -->\n",
                encoding="utf-8",
            )
            res_hint = checker.validate_test_spec(spec_hint, sb_advisory=SAMPLE_ADVISORY)
            self.assertEqual(res_hint["status"], "PASS", res_hint)

            spec_sec4 = Path(td) / "SPEC_SEC4.md"
            spec_sec4.write_text(
                VALID_SPEC_BASE.format(section4="- `SB-QA-02` (`ARCH-AUTH-03`): Rate-limit Faz 2 Cloudflare WAF kapsamına ertelendi."),
                encoding="utf-8",
            )
            res_sec4 = checker.validate_test_spec(spec_sec4, sb_advisory=SAMPLE_ADVISORY)
            self.assertEqual(res_sec4["status"], "PASS", res_sec4)

    def test_w3_warns_only_when_second_brain_mcp_configured_without_advisory(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            spec = root / "docs" / "testing" / "DEMO_ACCEPTANCE_TEST_SPEC.md"
            spec.parent.mkdir(parents=True, exist_ok=True)
            spec.write_text(VALID_SPEC_BASE.format(section4="- Yok"), encoding="utf-8")

            # MCP yok -> W3 üretilmez (geriye tam uyumlu)
            res_no_mcp = checker.validate_test_spec(spec, project_root=root)
            self.assertEqual(res_no_mcp["status"], "PASS")
            self.assertNotIn("W3_SB_ADVISORY_MISSING", [w["code"] for w in res_no_mcp["warnings"]])

            # .mcp.json içinde second-brain-vault var -> W3 uyarısı üretilir
            (root / ".mcp.json").write_text(
                json.dumps({"mcpServers": {"second-brain-vault": {"command": "node"}}}),
                encoding="utf-8",
            )
            res_with_mcp = checker.validate_test_spec(spec, project_root=root)
            self.assertEqual(res_with_mcp["status"], "PASS")
            self.assertIn("W3_SB_ADVISORY_MISSING", [w["code"] for w in res_with_mcp["warnings"]])

    def test_w4_warns_when_review_richness_score_below_85(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spec = Path(td) / "DEMO_ACCEPTANCE_TEST_SPEC.md"
            spec.write_text(
                VALID_SPEC_BASE.format(section4="- `SB-QA-02`: ertelendi"),
                encoding="utf-8",
            )
            low_adv = json.loads(json.dumps(SAMPLE_ADVISORY))
            low_adv["modules"][0]["review"]["richness_score"] = 72
            res = checker.validate_test_spec(spec, sb_advisory=low_adv)
            self.assertEqual(res["status"], "PASS")
            self.assertIn("W4_SB_LOW_RICHNESS", [w["code"] for w in res["warnings"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
