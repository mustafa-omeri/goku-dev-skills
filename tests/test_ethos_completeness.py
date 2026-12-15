#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD Regresyon & Sözleşme Testi: Garry Tan ETHOS ("Boil the Ocean") Cerrahi Entegrasyonu (Option C).

GSW-FEAT-031 / S2-32:
- L1 Hot-Zone: .agent/AGENTS.md §2.5 (< 24.000 B sert bütçe dahilinde)
- L2 İcra Akışı: .agent/rules/development-workflow.md Adım 3.11 (Adım 2.1 Plan-Before-Code'dan SONRA)
- L3 Skill & Referans: karpathy-guidelines/SKILL.md §4 + code-review/references/transferred_gstack.md §5
- L4 Global & CLI Dağıtım: scripts/sync_agy_global.py + bin/cli.js (init, update ve sync-opencode AGENTS.md aktarımı)
"""

from __future__ import annotations

import shutil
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

ROOT = Path(__file__).resolve().parent.parent
AGENTS_MD = ROOT / ".agent" / "AGENTS.md"
DEV_WORKFLOW = ROOT / ".agent" / "rules" / "development-workflow.md"
KARPATHY_SKILL = ROOT / ".agent" / "skills" / "karpathy-guidelines" / "SKILL.md"
GSTACK_REF = ROOT / ".agent" / "skills" / "code-review" / "references" / "transferred_gstack.md"
SYNC_AGY = ROOT / "scripts" / "sync_agy_global.py"
CLI_JS = ROOT / "bin" / "cli.js"


class TestEthosPostApprovalCompleteness(unittest.TestCase):
    def test_l1_agents_md_hot_zone_and_budget(self):
        text = AGENTS_MD.read_text(encoding="utf-8")
        raw_bytes = len(text.encode("utf-8"))
        self.assertLess(raw_bytes, 24000, f".agent/AGENTS.md 24KB tavanını aştı: {raw_bytes} B")

        # §2.5 içinde onaylı icra tamamlanma itişi, workaround yasağı ve 3 koruma kilidi
        self.assertIn("Tembel Erteleme", text)
        self.assertIn("workaround", text.lower())
        self.assertIn("Onaylı kapsam/faz", text)
        self.assertIn("Plan-Before-Code", text)
        self.assertIn("Surgical Changes", text)
        self.assertIn("// shortcut:", text)
        # §2.8 numaralı tek-tuş kapanış menüsü ([1] /verify-sprint -> /commitx)
        self.assertIn("numaralı hızlı seçim menüsü", text)
        self.assertIn("`[1]`", text)
        self.assertIn("/verify-sprint", text)
        self.assertIn("/commitx", text)

    def test_l2_dev_workflow_step3_is_strictly_after_plan_before_code(self):
        text = DEV_WORKFLOW.read_text(encoding="utf-8")
        step21_idx = text.find("## Adım 2.1")
        step3_idx = text.find("## Adım 3 — Geliştir")
        marker = "Post-Approval Completeness"
        marker_idx = text.find(marker)

        self.assertGreater(step21_idx, -1, "Adım 2.1 bulunamadı")
        self.assertGreater(step3_idx, step21_idx, "Adım 3, Adım 2.1'den sonra gelmeli")
        self.assertGreater(marker_idx, step3_idx, "Post-Approval Completeness mutlaka Adım 3 altında olmalı")

        step3_block = text[step3_idx : text.find("## Adım 4", step3_idx)]
        self.assertIn("workaround", step3_block.lower())
        self.assertIn("// shortcut:", step3_block)
        self.assertIn("Plan-Before-Code", step3_block)
        self.assertIn("Surgical Changes", step3_block)

    def test_l3_karpathy_and_gstack_reference_bridge(self):
        karpathy = KARPATHY_SKILL.read_text(encoding="utf-8")
        sec4_idx = karpathy.find("## 4. Goal-Driven Execution")
        sec5_idx = karpathy.find("## 5. Council Deliberation")
        self.assertGreater(sec4_idx, -1)
        self.assertGreater(sec5_idx, sec4_idx)
        sec4 = karpathy[sec4_idx:sec5_idx]
        self.assertIn("Post-Approval Completeness", sec4)
        self.assertIn("workaround", sec4.lower())
        self.assertIn("// shortcut:", sec4)
        self.assertIn("transferred_gstack.md", sec4)

        gstack = GSTACK_REF.read_text(encoding="utf-8")
        self.assertIn("## 5.", gstack)
        self.assertIn("ETHOS.md", gstack)
        self.assertIn("Anti-Lazy-Deferral", gstack)
        self.assertIn("// shortcut:", gstack)

    def test_l4_global_plugin_and_opencode_routers(self):
        sync_src = SYNC_AGY.read_text(encoding="utf-8")
        self.assertIn("Post-Approval Completeness", sync_src)
        self.assertIn("// shortcut:", sync_src)

        cli_src = CLI_JS.read_text(encoding="utf-8")
        oc_start = cli_src.find("function buildOpenCodeAgentsMd")
        oc_end = cli_src.find("function cmdSyncOpenCode", oc_start)
        self.assertGreater(oc_start, -1)
        oc_block = cli_src[oc_start:oc_end]
        self.assertIn("Post-Approval Completeness", oc_block)
        self.assertIn("// shortcut:", oc_block)

    def test_l4_cli_init_and_update_propagate_agents_md_and_preserve_project_rules(self):
        """İlk kurulum (init) ve güncelleme (update) akışlarında AGENTS.md aktarımını doğrular."""
        temp_dir = Path(tempfile.mkdtemp(prefix="goku_ethos_cli_"))
        try:
            # 1) İlk kurulum (init --profile fullstack --minimal)
            res_init = subprocess.run(
                ["node", str(CLI_JS), "init", "-p", "fullstack", "-m"],
                cwd=str(temp_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(res_init.returncode, 0, f"init failed: {res_init.stderr}\n{res_init.stdout}")

            agent_agents = temp_dir / ".agent" / "AGENTS.md"
            root_agents = temp_dir / "AGENTS.md"
            self.assertTrue(agent_agents.is_file(), ".agent/AGENTS.md ilk kurulumda oluşmalı")
            self.assertTrue(root_agents.is_file(), "Kök AGENTS.md ilk kurulumda oluşmalı")

            for p in (agent_agents, root_agents):
                txt = p.read_text(encoding="utf-8")
                self.assertIn("Tembel Erteleme", txt, f"{p.name} ilk kurulumda yeni §2.5 ibaresini taşımalı")
                self.assertIn("// shortcut:", txt, f"{p.name} // shortcut: çıkış vanasını taşımalı")

            # 2) Eski AGENTS.md + özel proje kuralı simülasyonu -> update sonrası hem yeni kural eklenmeli hem özel kural korunmalı
            stale_text = (
                "# AGENTS.md — Global Ajan Sözleşmesi\n\n"
                "## 2. Oturum Sonu Zorunlu Adımlar\n"
                "5. **Sahte Bitti (Phantom Done) Yasağı:** Eski metin.\n\n"
                "## Proje Bazlı Ek Kurallar\n\n"
                "### Bu proje için özel test kuralı\n"
                "- CUSTOM_SENTINEL_RULE_42\n"
            )
            agent_agents.write_text(stale_text, encoding="utf-8")
            root_agents.write_text(stale_text, encoding="utf-8")

            res_upd = subprocess.run(
                ["node", str(CLI_JS), "update"],
                cwd=str(temp_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(res_upd.returncode, 0, f"update failed: {res_upd.stderr}\n{res_upd.stdout}")

            for p in (agent_agents, root_agents):
                updated_txt = p.read_text(encoding="utf-8")
                self.assertIn("Tembel Erteleme", updated_txt, f"{p.name} update sonrası yeni kuralı almalı")
                self.assertIn("CUSTOM_SENTINEL_RULE_42", updated_txt, f"{p.name} update sonrası proje kuralını korumalı")
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
