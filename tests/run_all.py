#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skillSetWorks tum teslimat ve denetim testlerini kosturur."""
import argparse
import concurrent.futures
import os
import subprocess
import sys
import time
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
    ("Test Check KB", HERE / "test_check_kb.py"),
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
    ("Test Assurance Ledger", HERE / "test_assurance_ledger.py"),
    ("Test E2E Strategic Plan", HERE / "test_e2e_strategic_plan.py"),
    ("Test PRD & API Sync", HERE / "test_prd_and_api_sync.py"),
    ("Test ETHOS Completeness", HERE / "test_ethos_completeness.py"),
    ("Test Routing Regression", HERE / "test_routing_regression.py"),
    ("Test Token Budget", HERE / "test_token_budget.py"),
    ("Test Excuse Comments Gate", HERE / "test_excuse_comments.py"),
    ("Test Independent Verifier", HERE / "test_independent_verifier.py"),
    ("Test Feature Map", HERE / "test_feature_map.py"),
    ("Test Graph Capability Pipeline", HERE / "test_graph_capability_pipeline.py"),
    ("Test Artifact Manifest", HERE / "test_artifact_manifest.py"),
    ("Test Verify Plan Execution", HERE / "test_verify_plan_execution.py"),
    ("Test No Local Paths & Sanitize", HERE / "test_no_local_paths_and_sanitize.py"),
]


# Gerçek depo dosyalarına geçici enjeksiyon/geri-alma yapan testler çakışma önlemek için seri koşulur
SERIAL_ONLY_NAMES = {"Test Rule Gates"}


def _run_one(item: tuple[str, Path]) -> tuple[str, Path, int, str, float]:
    name, script = item
    started = time.monotonic()
    res = subprocess.run(
        [sys.executable, str(script)],
        cwd=str(HERE.parent),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    elapsed = time.monotonic() - started
    out = (res.stdout + ("\n" + res.stderr if res.stderr else "")).strip()
    return name, script, res.returncode, out, elapsed


def main():
    parser = argparse.ArgumentParser(description="skillSetWorks Denetim ve Regresyon Test Paketi")
    parser.add_argument(
        "--jobs",
        "-j",
        type=int,
        default=min(6, os.cpu_count() or 4),
        help="Paralel işçi sayısı (1 = seri)",
    )
    args = parser.parse_args()
    jobs = max(1, args.jobs)

    print("=" * 60)
    print(f"skillSetWorks Denetim ve Regresyon Test Paketi (jobs={jobs})")
    print("=" * 60)

    started_all = time.monotonic()
    failed = []
    executed = 0

    existing = []
    for name, script in TEST_SCRIPTS:
        if not script.exists():
            print(f"\n>>> Atlandı (yerel/opsiyonel paket): {name} ({script.name})")
            continue
        existing.append((name, script))

    parallel_items = [x for x in existing if x[0] not in SERIAL_ONLY_NAMES]
    serial_items = [x for x in existing if x[0] in SERIAL_ONLY_NAMES]

    def _report(name: str, script: Path, rc: int, out: str, elapsed: float) -> None:
        nonlocal executed
        executed += 1
        badge = "PASS" if rc == 0 else "FAIL"
        print(f"  [{badge}] {name:42s} ({elapsed:5.2f}s)  {script.name}")
        if rc != 0:
            failed.append(name)
            if out:
                for line in out.splitlines()[-20:]:
                    print(f"         | {line}")

    if jobs == 1:
        for item in existing:
            _report(*_run_one(item))
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
            for res in pool.map(_run_one, parallel_items):
                _report(*res)
        for item in serial_items:
            _report(*_run_one(item))

    total_elapsed = time.monotonic() - started_all
    print("\n" + "=" * 60)
    if failed:
        print(f"SONUÇ: {len(failed)}/{executed} TEST BAŞARISIZ ({total_elapsed:.1f}s): {failed}")
        sys.exit(1)
    else:
        print(f"SONUÇ: {executed}/{executed} TESTİN HEPSİ BAŞARIYLA GEÇTİ! ({total_elapsed:.1f}s)")
        sys.exit(0)


if __name__ == "__main__":
    main()
