#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skillSetWorks tum teslimat ve denetim testlerini kosturur."""
import subprocess
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = Path(__file__).resolve().parent

TEST_SCRIPTS = [
    ("Audit Data", HERE / "audit_data.py"),
    ("Audit Font Runtime", HERE / "audit_font_runtime.py"),
    ("Test Leak Fix", HERE / "test_leak_fix.py"),
    ("Test Root Files", HERE / "test_root_files.py"),
    ("Test Rule Gates", HERE / "test_rule_gates.py"),
    ("Test Backup Policy", HERE / "test_backup_policy.py"),
    ("Test Sprint Board", HERE / "test_sprint_board.py"),
    ("Check AGENTS Parity", HERE / "check_agents_parity.py"),
    ("Test Skills Catalog", HERE / "test_skills_catalog.py"),
    ("Test CLI Profiles", HERE / "test_cli_profiles.py"),
    ("Test CLI Update", HERE / "test_cli_update.py"),
    ("Test Design Slop", HERE / "test_design_slop.py"),
    ("Test Theme Bridge", HERE / "test_theme_bridge.py"),
    ("Test Project Brief", HERE / "test_project_brief.py"),
    ("Test Design Contract", HERE / "test_design_contract.py"),
    ("Test Check Handoff & All Gates", HERE / "test_check_handoff.py"),
    ("Test Project Summary", HERE / "test_project_summary.py"),
    ("Test Feature Architect", HERE / "test_feature_architect.py"),
    ("Test Council Workflow Integration", HERE / "test_council_workflow_integration.py"),
    ("Test Theme Skeleton Integration", HERE / "test_theme_skeleton_integration.py"),
    ("Test Prelaunch Security", HERE / "test_prelaunch_security.py"),
    ("Test Clean URL Routing", HERE / "test_clean_url_routing.py"),
    ("Test Feature Architect Six-Hat Council", HERE / "test_feature_architect_council.py"),
    ("Test Feature Architect v2 Benchmark & Purity", HERE / "test_feature_architect_bench.py"),
    ("Test Python Design Audit", HERE / "test_py_design_audit.py"),
    ("Test Scout Integration", HERE / "test_scout_integration.py"),
    ("Test Cognitive Counsel", HERE / "test_cognitive_counsel.py"),
    ("Test Sync Sibling Handoff", HERE / "test_sync_sibling_handoff.py"),
    ("Test Review PRD", HERE / "test_review_prd.py"),
    ("Test Test Spec Generator", HERE / "test_test_spec_generator.py"),
    ("Test Diff Triage", HERE / "test_diff_triage.py"),
    ("Test Plan Conflict Guard", HERE / "test_plan_conflict_guard.py"),
    ("Test UI Pre-Design Gate", HERE / "test_ui_predesign_gate.py"),
    ("Test Walkthrough Archive", HERE / "test_walkthrough_archive.py"),
    ("Test Agy Global Plugin", HERE / "test_agy_global_plugin.py"),
    ("Test Java Unused Gates", HERE / "test_java_unused_gates.py"),
    ("Test Smoke Runner", HERE / "test_smoke_runner.py"),
    ("Test Sprint Auditor", HERE.parent / ".agent" / "skills" / "verify-sprint" / "scripts" / "tests" / "test_sprint_auditor.py"),
    ("Test GSAP Init", HERE / "test_gsap_init.py"),
    ("Test Skill Pytest Suites", HERE / "test_skill_pytest_suites.py"),
    ("Test Self Check Gates", HERE / "test_self_check_gates.py"),
    ("Test Supabase BaaS Analyzer", HERE / "test_supabase_baas_analyzer.py"),
    ("Test Verify PRD Auditor", HERE / "test_verify_prd_auditor.py"),
]


def main():
    print("=" * 60)
    print("skillSetWorks Denetim ve Regresyon Test Paketi")
    print("=" * 60)

    failed = []
    executed = 0
    for name, script in TEST_SCRIPTS:
        if not script.exists():
            print(f"\n>>> Atlandı (yerel/opsiyonel paket): {name} ({script.name})")
            continue
        executed += 1
        print(f"\n>>> Koşuluyor: {name} ({script.name})")
        res = subprocess.run([sys.executable, str(script)], cwd=str(HERE.parent))
        if res.returncode != 0:
            failed.append(name)

    print("\n" + "=" * 60)
    if failed:
        print(f"SONUÇ: {len(failed)}/{executed} TEST BAŞARISIZ: {failed}")
        sys.exit(1)
    else:
        print(f"SONUÇ: {executed}/{executed} TESTİN HEPSİ BAŞARIYLA GEÇTİ!")
        sys.exit(0)


if __name__ == "__main__":
    main()
