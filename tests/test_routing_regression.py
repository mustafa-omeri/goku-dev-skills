#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Skill Routing Regresyon Bekçisi (116 TR/EN tetikleyici & slash alias).

Konsolidasyon öncesi ve sonrası hiçbir tetikleyicinin sahipsiz kalmadığını doğrular.
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / ".agent" / "skills"
FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "routing_cases.json"

sys.path.insert(0, str(SKILLS_DIR / "musgoku" / "scripts"))
from check_token_budget import parse_frontmatter_description  # noqa: E402


def load_descriptions() -> dict[str, str]:
    result: dict[str, str] = {}
    for sd in sorted(d for d in SKILLS_DIR.iterdir() if d.is_dir()):
        sf = sd / "SKILL.md"
        if sf.is_file():
            result[sd.name] = parse_frontmatter_description(sf.read_text(encoding="utf-8"))
    return result


class RoutingRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.descriptions = load_descriptions()
        cls.fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

    def test_fixture_has_over_100_cases(self) -> None:
        self.assertGreaterEqual(len(self.fixture["cases"]), 100)

    def test_every_phrase_matches_canonical_skill_description(self) -> None:
        misses = []
        for item in self.fixture["cases"]:
            phrase = item["phrase"]
            canonical = item["canonical"]
            desc = self.descriptions.get(canonical, "")
            if not desc:
                misses.append(f"{phrase} -> kanonik skill bulunamadı: {canonical}")
                continue
            if phrase.lower() not in desc.lower():
                misses.append(
                    f"'{phrase}' ifadesi kanonik skill '{canonical}' description'ında bulunamadı"
                )
        self.assertEqual(misses, [], "\n".join(misses))

    def test_all_slash_commands_exist_in_some_skill(self) -> None:
        slash_cases = [c for c in self.fixture["cases"] if c["phrase"].startswith("/")]
        self.assertGreaterEqual(len(slash_cases), 15)
        for item in slash_cases:
            cmd = item["phrase"].lower()
            owners = [
                name for name, desc in self.descriptions.items()
                if re.search(rf'(?:^|["\'\s,(]){re.escape(cmd)}(?:$|["\'\s,).])', desc.lower())
            ]
            self.assertIn(
                item["canonical"],
                owners,
                f"Slash komutu {item['phrase']} kanonik hedef {item['canonical']} içinde değil (sahipler: {owners})",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
