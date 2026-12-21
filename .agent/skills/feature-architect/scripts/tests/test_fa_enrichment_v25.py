#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD tests for `/feature-architect` v2.5 Dalga 1 (`/council` locked scope).

Covers:
  1. Phase 1 wiring: `intelligence.py` (product_intelligence), `cache.py` (--incremental opt-in),
     `evolution.py` (evolution_horizons in merged.json & markdown), `ast_bridge.py` shortcut marker.
  2. Phase 2 `fa_engine/sarif.py`: deterministic `partial_fingerprints` (path/wording independent),
     SARIF 2.1.0 round-trip export/parse, path traversal rejection, baseline diff (`new/unchanged/updated/absent`).
  3. V12 Waiver governance: `WAIVER_EXPIRED`, `WAIVER_INVALID_APPROVER` (AI/bot denylist),
     `WAIVER_FORBIDDEN_ON_CRITICAL_SECURITY` (default hard block), `--allow-critical-breakglass`
     (<=30d, >=30-char justification, mitigation_plan, human approver, 60.0 cap preserved),
     and V8 Zero-Drop enforcing waived CRITICAL/HIGH IDs stay visible in reports.
  4. `skill_adapters.py`: optional `*.sarif`, `*dependency-cruiser*.json`, `*spectral*.json` ingest.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import council_merger  # noqa: E402
import fa_scan  # noqa: E402
from fa_engine.analyzers.base import AnalyzerContext  # noqa: E402
from fa_engine.analyzers.skill_adapters import SkillAdaptersAnalyzer  # noqa: E402
from fa_engine.discovery import discover_project  # noqa: E402


def _make_minimal_web_repo(root: Path) -> None:
    (root / "package.json").write_text(
        json.dumps({"name": "demo-app", "dependencies": {"react": "^18.0.0"}}),
        encoding="utf-8",
    )
    (root / "src" / "pages").mkdir(parents=True, exist_ok=True)
    (root / "src" / "App.tsx").write_text(
        'import { Routes, Route } from "react-router-dom";\n'
        'export function App() { return <Routes><Route path="/" element={<Home />} /></Routes>; }\n'
        'function Home() { return <div>Hello</div>; }\n',
        encoding="utf-8",
    )


def _sample_council_reports() -> list[dict]:
    return council_merger.build_sample_reports()


class FeatureArchitectEnrichmentV25Tests(unittest.TestCase):
    def test_01_phase1_product_intelligence_and_no_default_cache_side_effect(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            out_dir = Path(tmp) / "out"
            sarif_path = out_dir / "scan.sarif"
            root.mkdir()
            _make_minimal_web_repo(root)

            rc = fa_scan.main(
                ["--root", str(root), "--out-dir", str(out_dir), "--sarif-out", str(sarif_path)]
            )
            self.assertEqual(rc, 0)

            # Default run must NOT create `.fa/cache` inside scanned repo
            self.assertFalse((root / ".fa" / "cache").exists())

            snap = json.loads((out_dir / "context-snapshot.json").read_text(encoding="utf-8"))
            self.assertIn("product_intelligence", snap)
            pi = snap["product_intelligence"]
            self.assertIn("topology", pi)
            self.assertIn("identity_model", pi)
            self.assertIn("observed_capabilities_status", pi)

            # Every emitted fact carries partial_fingerprints
            for fact in snap.get("facts", []):
                self.assertIn("partial_fingerprints", fact)
                fp = fact["partial_fingerprints"]
                self.assertIn("faRuleLocationHash", fp)
                self.assertIn("faContextHash", fp)

            # Valid OASIS SARIF 2.1.0 output
            self.assertTrue(sarif_path.is_file())
            sarif_doc = json.loads(sarif_path.read_text(encoding="utf-8"))
            self.assertEqual(sarif_doc.get("version"), "2.1.0")
            self.assertIn("runs", sarif_doc)
            self.assertEqual(len(sarif_doc["runs"]), 1)

    def test_02_phase1_incremental_cache_classification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            out_dir = Path(tmp) / "out"
            root.mkdir()
            _make_minimal_web_repo(root)
            app_file = root / "src" / "App.tsx"

            # First run: all files STRUCTURAL
            rc1 = fa_scan.main(["--root", str(root), "--incremental", "--out-dir", str(out_dir)])
            self.assertEqual(rc1, 0)
            self.assertTrue((root / ".fa" / "cache" / "fingerprints.json").is_file())
            snap1 = json.loads((out_dir / "context-snapshot.json").read_text(encoding="utf-8"))
            inc1 = snap1.get("incremental_summary", {})
            self.assertIn("src/App.tsx", inc1.get("structural_files", []))

            # Second run unchanged: NONE
            rc2 = fa_scan.main(["--root", str(root), "--incremental", "--out-dir", str(out_dir)])
            self.assertEqual(rc2, 0)
            snap2 = json.loads((out_dir / "context-snapshot.json").read_text(encoding="utf-8"))
            inc2 = snap2.get("incremental_summary", {})
            self.assertIn("src/App.tsx", inc2.get("none_files", []))

            # Third run comment-only change: CONTENT
            app_file.write_text(app_file.read_text(encoding="utf-8") + "// comment only\n", encoding="utf-8")
            rc3 = fa_scan.main(["--root", str(root), "--incremental", "--out-dir", str(out_dir)])
            self.assertEqual(rc3, 0)
            snap3 = json.loads((out_dir / "context-snapshot.json").read_text(encoding="utf-8"))
            inc3 = snap3.get("incremental_summary", {})
            self.assertIn("src/App.tsx", inc3.get("content_only_files", []))

    def test_03_sarif_fingerprints_independent_of_abs_path_and_llm_wording(self) -> None:
        from fa_engine import sarif

        fp_win = sarif.compute_partial_fingerprints(
            "SECURITY", r"C:\Users\dev\repo\src\api\Auth.ts:42", "missing @PreAuthorize"
        )
        fp_linux = sarif.compute_partial_fingerprints(
            "SECURITY", "/home/runner/work/repo/src/api/Auth.ts:99", "missing @PreAuthorize"
        )
        self.assertEqual(fp_win["faRuleLocationHash"], fp_linux["faRuleLocationHash"])
        self.assertEqual(fp_win["faContextHash"], fp_linux["faContextHash"])

        # Different wording (excerpt) still matches faRuleLocationHash
        fp_reworded = sarif.compute_partial_fingerprints(
            "SECURITY", "src/api/Auth.ts:10", "Completely different LLM explanation wording"
        )
        self.assertEqual(fp_win["faRuleLocationHash"], fp_reworded["faRuleLocationHash"])

    def test_04_sarif_roundtrip_and_path_traversal_blocked(self) -> None:
        from fa_engine import sarif

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            (root / "docs" / "plans").mkdir(parents=True, exist_ok=True)
            (root / "src").mkdir(parents=True, exist_ok=True)
            (root / "src" / "auth.ts").write_text("export const x = 1;\n", encoding="utf-8")

            ext_sarif = {
                "version": "2.1.0",
                "$schema": "https://docs.oasis-open.org/sarif/sarif/v2.1.0/os/schemas/sarif-schema-2.1.0.json",
                "runs": [
                    {
                        "tool": {
                            "driver": {
                                "name": "Semgrep",
                                "rules": [
                                    {
                                        "id": "ts.security.hardcoded-secret",
                                        "properties": {"tags": ["CWE-798", "OWASP-A07"]},
                                    }
                                ],
                            }
                        },
                        "results": [
                            {
                                "ruleId": "ts.security.hardcoded-secret",
                                "level": "error",
                                "message": {"text": "Hardcoded token detected"},
                                "locations": [
                                    {
                                        "physicalLocation": {
                                            "artifactLocation": {"uri": "src/auth.ts"},
                                            "region": {"startLine": 1},
                                        }
                                    }
                                ],
                            },
                            {
                                "ruleId": "ts.security.traversal",
                                "level": "error",
                                "message": {"text": "Should be blocked"},
                                "locations": [
                                    {
                                        "physicalLocation": {
                                            "artifactLocation": {"uri": "../../etc/passwd"},
                                            "region": {"startLine": 1},
                                        }
                                    }
                                ],
                            },
                        ],
                    }
                ],
            }
            sarif_file = root / "docs" / "plans" / "semgrep.sarif"
            sarif_file.write_text(json.dumps(ext_sarif), encoding="utf-8")

            facts, limitations = sarif.parse_sarif_file(sarif_file, root)
            self.assertEqual(len(facts), 1)
            self.assertEqual(facts[0].location, "src/auth.ts:1")
            self.assertTrue(any("traversal" in lim.lower() or "etc/passwd" in lim for lim in limitations))

            # Round-trip export -> parse
            exported = sarif.export_sarif_v210([facts[0].to_dict()])
            self.assertEqual(exported["version"], "2.1.0")
            self.assertEqual(len(exported["runs"][0]["results"]), 1)
            self.assertIn("partialFingerprints", exported["runs"][0]["results"][0])

    def test_05_council_merger_baseline_diff_and_evolution_horizons(self) -> None:
        base_reports = _sample_council_reports()
        run1 = council_merger.merge(base_reports)
        self.assertIn("evolution_horizons", run1)
        self.assertIn("now", run1["evolution_horizons"]["horizons"])
        self.assertIn("next", run1["evolution_horizons"]["horizons"])
        self.assertIn("future", run1["evolution_horizons"]["horizons"])

        # Build run2: drop one finding (fixed) and add a new finding
        run2_reports = json.loads(json.dumps(base_reports))
        removed_id = run2_reports[0]["audits"][0]["id"]
        run2_reports[0]["audits"] = run2_reports[0]["audits"][1:]
        run2_reports[0]["audits"].append(
            {
                "id": "PO-99",
                "category": "PRODUCT",
                "severity": "MEDIUM",
                "location": "src/pages/Billing.tsx:12",
                "evidence": "src/pages/Billing.tsx:12",
                "confidence": "verified",
                "issue": "Invoice download button missing.",
                "fix_proposal": "Wire invoice PDF export endpoint.",
            }
        )
        run2 = council_merger.merge(run2_reports, baseline_data=run1)
        bdiff = run2["baseline_diff"]
        self.assertEqual(bdiff["absent_count"], 1)
        self.assertEqual(bdiff["new_count"], 1)
        self.assertGreaterEqual(bdiff["unchanged_count"], 1)
        resolved_ids = {item["id"] for item in bdiff["resolved_items"]}
        self.assertIn(removed_id, resolved_ids)
        po99 = next(a for a in run2["audits"] if a["id"] == "PO-99")
        self.assertEqual(po99["baseline_state"], "new")

    def test_06_v12_waiver_anti_self_waiver_expiry_and_breakglass_cap(self) -> None:
        today = dt.date(2026, 12, 21)
        reports = [
            {
                "agent_id": "snr-qa-security-auditor",
                "role": "Senior QA, Security & 5-Layer TDD Auditor",
                "applicability": "applicable",
                "health_score": 82,
                "health_score_rationale": "Evaluated RBAC, IDOR, auth boundaries and test coverage across active routes.",
                "audits": [
                    {
                        "id": "QA-01",
                        "category": "SECURITY",
                        "severity": "CRITICAL",
                        "location": "src/api/AdminController.java:40",
                        "evidence": "src/api/AdminController.java:40 missing @PreAuthorize",
                        "confidence": "verified",
                        "issue": "Unprotected admin deletion endpoint.",
                        "fix_proposal": "Add @PreAuthorize('hasRole(\"ADMIN\")').",
                    },
                    {
                        "id": "QA-02",
                        "category": "QA",
                        "severity": "MEDIUM",
                        "location": "src/api/HealthController.java:10",
                        "evidence": "src/api/HealthController.java:10 static response",
                        "confidence": "verified",
                        "issue": "Minor health payload mismatch.",
                        "fix_proposal": "Align version field.",
                    },
                    {
                        "id": "QA-03",
                        "category": "QA",
                        "severity": "HIGH",
                        "location": "src/api/ReportController.java:20",
                        "evidence": "src/api/ReportController.java:20 unindexed filter",
                        "confidence": "verified",
                        "issue": "Slow report filter query.",
                        "fix_proposal": "Add composite index.",
                    },
                ],
                "ui_ux_mismatches": [],
                "new_features": [],
                "non_negotiable_constraints": [],
            }
        ]

        waivers_doc = {
            "schema_version": "feature-architect/waivers@1",
            "waivers": [
                {
                    "finding_id": "QA-01",
                    "status": "accepted",
                    "kind": "external",
                    "justification": "Internal mTLS gateway restricts access while RBAC migration lands in sprint.",
                    "mitigation_plan": "Deploy @PreAuthorize hotfix PR #412 within 14 days.",
                    "approved_by": "mustafa-lead",
                    "expires_at": (today + dt.timedelta(days=20)).isoformat(),
                },
                {
                    "finding_id": "QA-02",
                    "status": "accepted",
                    "kind": "external",
                    "justification": "Expired temporary waiver should automatically reactivate finding.",
                    "approved_by": "mustafa-lead",
                    "expires_at": (today - dt.timedelta(days=2)).isoformat(),
                },
                {
                    "finding_id": "QA-03",
                    "status": "accepted",
                    "kind": "external",
                    "justification": "Self-approved by an autonomous agent must be rejected immediately.",
                    "approved_by": "ai-agent-council",
                    "expires_at": (today + dt.timedelta(days=10)).isoformat(),
                },
            ],
        }

        # Without --allow-critical-breakglass: QA-01 blocked, QA-02 expired, QA-03 invalid approver
        merged_strict = council_merger.merge(
            reports, waivers_doc=waivers_doc, today=today, allow_critical_breakglass=False
        )
        codes = {w["code"] for w in merged_strict["governance"]["v12_waiver_warnings"]}
        self.assertIn("WAIVER_FORBIDDEN_ON_CRITICAL_SECURITY", codes)
        self.assertIn("WAIVER_EXPIRED", codes)
        self.assertIn("WAIVER_INVALID_APPROVER", codes)
        self.assertEqual(len(merged_strict["waived_findings"]), 0)
        self.assertEqual(merged_strict["health"]["maturity"], 60.0)

        # With --allow-critical-breakglass: QA-01 moves to waived_findings[], BUT 60.0 cap REMAINS!
        merged_bg = council_merger.merge(
            reports, waivers_doc=waivers_doc, today=today, allow_critical_breakglass=True
        )
        waived_ids = {w["id"] for w in merged_bg["waived_findings"]}
        self.assertIn("QA-01", waived_ids)
        self.assertTrue(merged_bg["health"]["critical_cap_applied"])
        self.assertEqual(merged_bg["health"]["maturity"], 60.0)

        # V8 Zero-Drop: waived CRITICAL ID must STILL be required in the Markdown report
        self.assertIn("QA-01", merged_bg["must_carry_ids"])
        self.assertIn("QA-01", council_merger.check_report("# Empty Report\nQA-03\n", merged_bg))
        md_rendered = council_merger.format_markdown(merged_bg)
        self.assertEqual(council_merger.check_report(md_rendered, merged_bg), [])
        self.assertIn("Waiver", md_rendered)

        # Break-glass >30 days expiry must be rejected
        waivers_too_long = json.loads(json.dumps(waivers_doc))
        waivers_too_long["waivers"][0]["expires_at"] = (today + dt.timedelta(days=45)).isoformat()
        merged_long = council_merger.merge(
            reports, waivers_doc=waivers_too_long, today=today, allow_critical_breakglass=True
        )
        self.assertEqual(len(merged_long["waived_findings"]), 0)
        long_codes = {w["code"] for w in merged_long["governance"]["v12_waiver_warnings"]}
        self.assertIn("WAIVER_EXPIRY_EXCEEDS_MAX", long_codes)

    def test_07_skill_adapters_sarif_depcruiser_and_spectral_ingest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / "docs" / "plans").mkdir(parents=True, exist_ok=True)
            (root / "src").mkdir(parents=True, exist_ok=True)
            (root / "src" / "a.ts").write_text("export const a = 1;\n", encoding="utf-8")

            # 1. SARIF
            (root / "docs" / "plans" / "codeql.sarif").write_text(
                json.dumps(
                    {
                        "version": "2.1.0",
                        "runs": [
                            {
                                "tool": {"driver": {"name": "CodeQL"}},
                                "results": [
                                    {
                                        "ruleId": "js/sql-injection",
                                        "level": "error",
                                        "message": {"text": "SQL injection risk"},
                                        "locations": [
                                            {
                                                "physicalLocation": {
                                                    "artifactLocation": {"uri": "src/a.ts"},
                                                    "region": {"startLine": 1},
                                                }
                                            }
                                        ],
                                    }
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            # 2. dependency-cruiser JSON
            (root / "docs" / "plans" / "dependency-cruiser-report.json").write_text(
                json.dumps(
                    {
                        "summary": {
                            "violations": [
                                {
                                    "type": "cycle",
                                    "from": "src/a.ts",
                                    "to": "src/b.ts",
                                    "rule": {"name": "no-circular", "severity": "error"},
                                }
                            ]
                        }
                    }
                ),
                encoding="utf-8",
            )
            # 3. spectral JSON
            (root / "docs" / "plans" / "spectral-report.json").write_text(
                json.dumps(
                    [
                        {
                            "code": "operation-description",
                            "message": "Operation must have a description.",
                            "severity": 1,
                            "source": "openapi.yaml",
                            "range": {"start": {"line": 12}},
                        }
                    ]
                ),
                encoding="utf-8",
            )

            profile = discover_project(root)
            adapter = SkillAdaptersAnalyzer()
            self.assertTrue(adapter.applies(profile)[0])
            res = adapter.analyze(AnalyzerContext(profile=profile))
            codes = {f.code for f in res.facts}
            self.assertIn("CIRCULAR_MODULE_DEPENDENCY", codes)
            self.assertIn("API_CONTRACT_LINT", codes)
            self.assertTrue(any(f.location == "src/a.ts:1" for f in res.facts))

    def test_08_ast_bridge_documents_shortcut_trigger(self) -> None:
        bridge_text = (SCRIPTS_DIR / "fa_engine" / "ast_bridge.py").read_text(encoding="utf-8")
        self.assertIn("shortcut:", bridge_text)


if __name__ == "__main__":
    unittest.main()
