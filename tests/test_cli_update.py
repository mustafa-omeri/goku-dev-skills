#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test CLI Surgical Update (npx goku-dev-skills update).

Verifies:
1. Surgical Scope: Updates only already-installed skills, rules, and templates. Never downloads/copies uninstalled skills.
2. Minimal Mode Protection: Frontend minimal installs exclude component-themes, and update continues to bypass them.
3. Check / Dry-Run: `--check` accurately detects modified files without writing to disk.
4. Content Sync: Modified or outdated installed files are properly updated to match source.
5. Project Block Preservation: `## Proje Bazlı Ek Kurallar` in AGENTS.md is strictly preserved during update.
6. Metadata Maintenance: `.agent/goku.json` tracks versions and timestamps.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI_PATH = ROOT / "bin" / "cli.js"


class TestCliUpdate(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="goku_test_update_"))

    def tearDown(self):
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_surgical_update_preserves_installed_scope(self):
        # 1. Initialize backend profile in temp directory
        target_dir = self.temp_dir / "be_proj"
        init_cmd = ["node", str(CLI_PATH), "init", "-p", "backend", "--dest", str(target_dir)]
        res = subprocess.run(init_cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 0, f"Init failed: {res.stderr}")

        skills_dir = target_dir / ".agent" / "skills"
        initial_skills = sorted(d.name for d in skills_dir.iterdir() if d.is_dir())
        self.assertIn("musgoku", initial_skills)
        self.assertIn("my-idea", initial_skills)
        self.assertNotIn("frontend-design", initial_skills)
        self.assertNotIn("canvas-design", initial_skills)

        # 2. Modify one installed skill file to simulate outdated content
        test_skill_md = skills_dir / "my-idea" / "SKILL.md"
        self.assertTrue(test_skill_md.is_file())
        test_skill_md.write_text("--- \nname: my-idea\noutdated: true\n---", encoding="utf-8")

        # 3. Add custom project-specific rule to AGENTS.md
        agents_md = target_dir / ".agent" / "AGENTS.md"
        custom_block = "\n\n## Proje Bazlı Ek Kurallar\n\n### Özel Backend Kuralı\nBu kural asla silinmemelidir."
        agents_md.write_text(agents_md.read_text(encoding="utf-8") + custom_block, encoding="utf-8")

        # 4. Run update with --check (Dry-Run)
        check_cmd = ["node", str(CLI_PATH), "update", "--check", "--dest", str(target_dir)]
        check_res = subprocess.run(check_cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(check_res.returncode, 0, f"Check failed: {check_res.stderr}")
        self.assertIn(".agent/skills/my-idea/SKILL.md", check_res.stdout)
        self.assertIn("Check complete", check_res.stdout)

        # Verify dry-run did NOT touch the file
        self.assertIn("outdated: true", test_skill_md.read_text(encoding="utf-8"))

        # 5. Run actual update
        update_cmd = ["node", str(CLI_PATH), "update", "--dest", str(target_dir)]
        update_res = subprocess.run(update_cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(update_res.returncode, 0, f"Update failed: {update_res.stderr}")
        self.assertIn(".agent/skills/my-idea/SKILL.md", update_res.stdout)
        self.assertIn("updated successfully", update_res.stdout)

        # 6. Verify file was properly updated to source
        source_skill_md = ROOT / ".agent" / "skills" / "my-idea" / "SKILL.md"
        self.assertEqual(test_skill_md.read_text(encoding="utf-8"), source_skill_md.read_text(encoding="utf-8"))

        # 7. CRITICAL: Verify NO uninstalled skills were copied/downloaded
        updated_skills = sorted(d.name for d in skills_dir.iterdir() if d.is_dir())
        self.assertEqual(updated_skills, initial_skills, "Update must not add uninstalled skills!")
        self.assertNotIn("frontend-design", updated_skills)
        self.assertNotIn("canvas-design", updated_skills)

        # 8. Verify project-specific rules in AGENTS.md were strictly preserved
        updated_agents_content = agents_md.read_text(encoding="utf-8")
        self.assertIn("## Proje Bazlı Ek Kurallar", updated_agents_content)
        self.assertIn("### Özel Backend Kuralı", updated_agents_content)
        self.assertIn("Bu kural asla silinmemelidir.", updated_agents_content)

        # 9. Verify goku.json metadata exists and was updated
        goku_json_path = target_dir / ".agent" / "goku.json"
        self.assertTrue(goku_json_path.is_file())
        meta = json.loads(goku_json_path.read_text(encoding="utf-8"))
        self.assertEqual(meta["profile"], "backend")
        self.assertIn("lastUpdated", meta)

    def test_minimal_frontend_update_bypasses_heavy_themes(self):
        # 1. Initialize frontend minimal profile
        target_dir = self.temp_dir / "fe_proj"
        init_cmd = ["node", str(CLI_PATH), "init", "-p", "frontend", "-m", "--dest", str(target_dir)]
        res = subprocess.run(init_cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 0, f"Init minimal failed: {res.stderr}")

        fe_dir = target_dir / ".agent" / "skills" / "frontend-design"
        self.assertTrue(fe_dir.is_dir())
        self.assertFalse((fe_dir / "component-themes").exists(), "Minimal init must exclude component-themes")

        # 2. Run update on minimal frontend project
        update_cmd = ["node", str(CLI_PATH), "update", "--dest", str(target_dir)]
        update_res = subprocess.run(update_cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(update_res.returncode, 0, f"Update minimal failed: {update_res.stderr}")

        # 3. Verify component-themes was NOT re-introduced during update
        self.assertFalse((fe_dir / "component-themes").exists(), "Update must respect minimal mode and not fetch 55 themes")

    def test_update_syncs_non_md_templates(self):
        target_dir = self.temp_dir / "fe_tpl"
        init_cmd = ["node", str(CLI_PATH), "init", "-p", "frontend", "-m", "--dest", str(target_dir)]
        res = subprocess.run(init_cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 0, f"Init failed: {res.stderr}")

        html_tpl = target_dir / ".agent" / "templates" / "KULLANICI_REHBERI.template.html"
        yaml_tpl = target_dir / ".agent" / "templates" / "DEPLOYMENT_TARGET.template.yaml"
        self.assertTrue(html_tpl.is_file(), "frontend profili KULLANICI_REHBERI.template.html icermeli")
        self.assertTrue(yaml_tpl.is_file(), "frontend profili DEPLOYMENT_TARGET.template.yaml icermeli")

        html_tpl.write_text("<!-- outdated -->", encoding="utf-8")
        yaml_tpl.write_text("# outdated\n", encoding="utf-8")

        up_res = subprocess.run(
            ["node", str(CLI_PATH), "update", "--dest", str(target_dir)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(up_res.returncode, 0, f"Update failed: {up_res.stderr}")
        self.assertEqual(
            html_tpl.read_text(encoding="utf-8"),
            (ROOT / ".agent" / "templates" / "KULLANICI_REHBERI.template.html").read_text(encoding="utf-8"),
        )
        self.assertEqual(
            yaml_tpl.read_text(encoding="utf-8"),
            (ROOT / ".agent" / "templates" / "DEPLOYMENT_TARGET.template.yaml").read_text(encoding="utf-8"),
        )

    def test_update_installs_new_profile_assets_prunes_deprecated_and_preserves_custom(self):
        target_dir = self.temp_dir / "upgrade_proj"
        init_cmd = ["node", str(CLI_PATH), "init", "-p", "backend", "--dest", str(target_dir)]
        res = subprocess.run(init_cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 0, f"Init failed: {res.stderr}")

        skills_dir = target_dir / ".agent" / "skills"
        rules_dir = target_dir / ".agent" / "rules"
        templates_dir = target_dir / ".agent" / "templates"

        # Simulate an older installation:
        # 1) Missing newly-added profile skill & template
        shutil.rmtree(skills_dir / "denetci")
        (templates_dir / "FEATURE_MAP.template.md").unlink()

        # 2) Leftover deprecated wrapper skills removed from source package
        for dep in ("commitx", "gs-update"):
            dep_dir = skills_dir / dep
            dep_dir.mkdir(parents=True, exist_ok=True)
            (dep_dir / "SKILL.md").write_text(f"---\nname: {dep}\n---\nold wrapper\n", encoding="utf-8")

        # 3) Project-specific custom skill & custom rule (must NEVER be deleted)
        custom_skill_dir = skills_dir / "my-custom-skill"
        custom_skill_dir.mkdir(parents=True, exist_ok=True)
        (custom_skill_dir / "SKILL.md").write_text("---\nname: my-custom-skill\n---\ncustom\n", encoding="utf-8")
        custom_rule = rules_dir / "testunex-project-dossier.md"
        custom_rule.write_text("# Custom project dossier rule\n", encoding="utf-8")

        # Dry-run (--check) must report additions & removals without touching disk
        chk = subprocess.run(
            ["node", str(CLI_PATH), "update", "--check", "--dest", str(target_dir)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(chk.returncode, 0, f"Check failed: {chk.stderr}")
        self.assertFalse((skills_dir / "denetci").exists(), "Dry-run must not create new skills")
        self.assertTrue((skills_dir / "commitx").exists(), "Dry-run must not delete deprecated skills")
        self.assertIn("denetci", chk.stdout)
        self.assertIn("commitx", chk.stdout)

        # Real update
        up = subprocess.run(
            ["node", str(CLI_PATH), "update", "--dest", str(target_dir)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(up.returncode, 0, f"Update failed: {up.stderr}")

        # New profile assets must be installed
        self.assertTrue((skills_dir / "denetci" / "SKILL.md").is_file(), "New profile skill 'denetci' must be installed")
        self.assertTrue((templates_dir / "FEATURE_MAP.template.md").is_file(), "New profile template must be installed")

        # Deprecated wrapper skills must be pruned
        self.assertFalse((skills_dir / "commitx").exists(), "Deprecated skill 'commitx' must be removed")
        self.assertFalse((skills_dir / "gs-update").exists(), "Deprecated skill 'gs-update' must be removed")

        # Custom project assets must be preserved
        self.assertTrue((custom_skill_dir / "SKILL.md").is_file(), "Custom project skill must be preserved")
        self.assertTrue(custom_rule.is_file(), "Custom project rule must be preserved")

        # Out-of-profile skills must still NOT be installed
        self.assertFalse((skills_dir / "frontend-design").exists(), "Out-of-profile skill must not be added")
        self.assertFalse((skills_dir / "canvas-design").exists(), "Out-of-profile skill must not be added")

        # goku.json must reflect the synced skill list (with denetci, without commitx/gs-update)
        meta = json.loads((target_dir / ".agent" / "goku.json").read_text(encoding="utf-8"))
        self.assertIn("denetci", meta["installedSkills"])
        self.assertNotIn("commitx", meta["installedSkills"])
        self.assertNotIn("gs-update", meta["installedSkills"])

    def test_crlf_vs_lf_only_diff_not_reported_as_updated(self):
        target_dir = self.temp_dir / "eol_proj"
        init_cmd = ["node", str(CLI_PATH), "init", "-p", "backend", "--dest", str(target_dir)]
        res = subprocess.run(init_cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 0, f"Init failed: {res.stderr}")

        skill_md = target_dir / ".agent" / "skills" / "my-idea" / "SKILL.md"
        raw = skill_md.read_bytes()
        lf_bytes = raw.replace(b"\r\n", b"\n")
        crlf_bytes = lf_bytes.replace(b"\n", b"\r\n")
        # Kaynağın tersi satır sonuna çevir
        flipped = lf_bytes if b"\r\n" in raw else crlf_bytes
        self.assertNotEqual(raw, flipped, "Test file must contain at least one newline")
        skill_md.write_bytes(flipped)

        chk = subprocess.run(
            ["node", str(CLI_PATH), "update", "--check", "--dest", str(target_dir)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(chk.returncode, 0, f"Check failed: {chk.stderr}")
        self.assertNotIn(".agent/skills/my-idea/SKILL.md", chk.stdout)

        # Gerçek içerik farkı yine de yakalanmalı
        skill_md.write_bytes(flipped + b"\n# real change\n")
        chk_real = subprocess.run(
            ["node", str(CLI_PATH), "update", "--check", "--dest", str(target_dir)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(chk_real.returncode, 0, f"Check failed: {chk_real.stderr}")
        self.assertIn(".agent/skills/my-idea/SKILL.md", chk_real.stdout)

    def test_delivery_file_digest_normalizes_text_eol_keeps_binary_strict(self):
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        import delivery

        t_lf = self.temp_dir / "sample_lf.md"
        t_crlf = self.temp_dir / "sample_crlf.md"
        t_lf.write_bytes(b"line1\nline2\n")
        t_crlf.write_bytes(b"line1\r\nline2\r\n")
        self.assertEqual(delivery.file_digest(t_lf), delivery.file_digest(t_crlf))

        t_diff = self.temp_dir / "sample_diff.md"
        t_diff.write_bytes(b"line1\nline3\n")
        self.assertNotEqual(delivery.file_digest(t_lf), delivery.file_digest(t_diff))

        b_lf = self.temp_dir / "sample_lf.bin"
        b_crlf = self.temp_dir / "sample_crlf.bin"
        b_lf.write_bytes(b"\x00line1\n")
        b_crlf.write_bytes(b"\x00line1\r\n")
        self.assertNotEqual(delivery.file_digest(b_lf), delivery.file_digest(b_crlf))

    def test_init_and_update_delivery_parity_extras_root_files_and_no_leak(self):
        target_dir = self.temp_dir / "parity_proj"
        init_cmd = ["node", str(CLI_PATH), "init", "-p", "fullstack", "--dest", str(target_dir)]
        res = subprocess.run(init_cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 0, f"Init failed: {res.stderr}")

        # 1. Extra shared directories & rootFiles exist after init
        self.assertTrue((target_dir / ".agent" / "config" / "assets.json").is_file())
        self.assertTrue((target_dir / ".agent" / "observations" / "cross-cutting-principles.md").is_file())
        self.assertTrue((target_dir / ".agent" / "references" / "independent-verifier.md").is_file())
        self.assertTrue((target_dir / "readme-help.md").is_file())
        self.assertFalse((target_dir / ".agent" / "plans" / "acceptance-contract.json").exists())

        # 2. Source project rules must NOT leak on init
        agents_text = (target_dir / ".agent" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("Depo ne yapar, ne yapmaz", agents_text)
        self.assertIn("Henüz bu projeye özel ek bir kural tanımlanmamıştır", agents_text)

        # 3. Simulate missing extra files, missing readme-help.md, and outdated asset
        (target_dir / ".agent" / "config" / "assets.json").unlink()
        shutil.rmtree(target_dir / ".agent" / "references")
        (target_dir / "readme-help.md").unlink()

        # Check mode reports additions without touching disk
        chk = subprocess.run(
            ["node", str(CLI_PATH), "update", "--check", "--dest", str(target_dir)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(chk.returncode, 0, f"Check failed: {chk.stderr}")
        self.assertIn(".agent/config/assets.json", chk.stdout)
        self.assertIn("readme-help.md", chk.stdout)
        self.assertFalse((target_dir / ".agent" / "config" / "assets.json").exists())

        # Real update restores all missing files and keeps AGENTS.md leak-free
        up = subprocess.run(
            ["node", str(CLI_PATH), "update", "--dest", str(target_dir)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(up.returncode, 0, f"Update failed: {up.stderr}")
        self.assertTrue((target_dir / ".agent" / "config" / "assets.json").is_file())
        self.assertTrue((target_dir / ".agent" / "references" / "independent-verifier.md").is_file())
        self.assertTrue((target_dir / "readme-help.md").is_file())
        self.assertEqual(
            (target_dir / "readme-help.md").read_bytes(),
            (ROOT / "readme-help.md").read_bytes(),
        )
        agents_after = (target_dir / ".agent" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("Depo ne yapar, ne yapmaz", agents_after)
        self.assertIn("Henüz bu projeye özel ek bir kural tanımlanmamıştır", agents_after)


if __name__ == "__main__":
    unittest.main()
