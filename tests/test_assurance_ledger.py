#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for Convergent Assurance Ledger (`assurance_ledger.py`), USER_INTENT seeding,
and auditor/sprint integration."""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

REPO_ROOT = Path(__file__).resolve().parent.parent
VERIFY_PRD_SCRIPTS = REPO_ROOT / ".agent" / "skills" / "verify-prd" / "scripts"
VERIFY_SPRINT_SCRIPTS = REPO_ROOT / ".agent" / "skills" / "verify-sprint" / "scripts"
for p in (str(REPO_ROOT), str(VERIFY_PRD_SCRIPTS), str(VERIFY_SPRINT_SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import assurance_ledger as al  # noqa: E402
import delivery  # noqa: E402
import sprint_auditor  # noqa: E402
import verify_prd_auditor as vpa  # noqa: E402


def _make_mini_project(root: Path) -> Path:
    (root / "src").mkdir(parents=True)
    (root / "src" / "pay.ts").write_text("export function pay() { return true; }\n", encoding="utf-8")
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "USER_INTENT.md").write_text(
        "# USER_INTENT\n"
        "## 1. Ana Hedef\n"
        "- Güvenli ödeme akışı.\n"
        "## 5. Hold / Ignore\n"
        "| HOLD-001 | Kripto ödeme | HOLD | Kapsam dışı | 2026-12-23 | v2 |\n"
        "## 6. Kritik Akışlar\n"
        "| Akış | Tier | Gerekçe | Glob |\n"
        "|---|---|---|---|\n"
        "| FLOW-PAY | 1 | Para akışı | `src/**` |\n",
        encoding="utf-8",
    )
    reg = root / "registry.md"
    reg.write_text(
        "<!-- lens-registry-version: 2026-12-23 -->\n"
        "- **L1.01** [domain:crud-form] Slice complete.\n"
        "- **L3.03** [domain:api-mutation] Idempotency & double submit.\n",
        encoding="utf-8",
    )
    return reg


class AssuranceLedgerTests(unittest.TestCase):
    def test_fingerprint_stable_across_line_shifts(self) -> None:
        fp1 = al._finding_fp({"class": "api-mutation/double-submit", "location": "src/pay.ts:10", "excerpt": "pay()"})
        fp2 = al._finding_fp({"class": "api-mutation/double-submit", "location": "src/pay.ts:99", "excerpt": "pay()"})
        self.assertEqual(fp1, fp2)

    def test_zero_duplicate_work_and_content_hash_invalidation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg = _make_mini_project(root)
            al.init_ledger(root, registry_path=reg)

            p1 = al.plan_work(root, registry_path=reg)
            self.assertEqual(p1["to_review_count"], 2)
            self.assertEqual(p1["cached_count"], 0)

            cells = [{"surface": c["surface"], "item": c["item"], "result": "clean"} for c in p1["to_review"]]
            al.ingest_findings(root, [], reviewer="r1", cells=cells, registry_path=reg)

            # Second plan with unchanged files MUST return 0 work
            p2 = al.plan_work(root, registry_path=reg)
            self.assertEqual(p2["to_review_count"], 0)
            self.assertEqual(p2["cached_count"], 2)
            self.assertEqual(p2["coverage_pct"], 100.0)

            # Adding ONE new lens item queues ONLY that item (delta)
            reg.write_text(
                reg.read_text(encoding="utf-8") + "- **L3.14** [domain:api-mutation] New retro rule.\n",
                encoding="utf-8",
            )
            p_delta = al.plan_work(root, registry_path=reg)
            self.assertEqual(p_delta["to_review_count"], 1)
            self.assertEqual(p_delta["to_review"][0]["item"], "L3.14")
            self.assertEqual(p_delta["cached_count"], 2)

            # Modifying a file invalidates ONLY surfaces containing it
            (root / "src" / "pay.ts").write_text("export function pay() { return false; }\n", encoding="utf-8")
            p_stale = al.plan_work(root, registry_path=reg)
            self.assertEqual(p_stale["to_review_count"], 3)
            self.assertIn("FLOW-PAY", p_stale["changed_surfaces"])

    def test_cross_lens_dedup_regression_and_lock_enforcement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg = _make_mini_project(root)
            al.init_ledger(root, registry_path=reg)

            f_l3 = {"class": "api-mutation/double-submit", "item": "L3.03", "severity": "MEDIUM", "location": "src/pay.ts:1", "summary": "dup"}
            f_l4 = {"class": "api-mutation/double-submit", "item": "L4.02", "severity": "HIGH", "location": "src/pay.ts:4", "summary": "dup"}
            res1 = al.ingest_findings(root, [f_l3, f_l4], reviewer="r1", registry_path=reg)
            self.assertEqual(res1["new"], 1)
            self.assertEqual(res1["deduped_in_batch"], 1)
            self.assertEqual(res1["total_findings"], 1)

            ledger = al.load_ledger(root / al.DEFAULT_LEDGER_REL)
            rec = ledger["findings"][0]
            fp = rec["fp"]
            self.assertEqual(rec["severity"], "HIGH")
            self.assertEqual(set(rec["lenses"]), {"L3", "L4"})

            # HIGH cannot be resolved without lock
            with self.assertRaises(ValueError):
                al.resolve_finding(root, fp, lock_type="na")

            al.resolve_finding(root, fp, lock_type="test", lock_ref="tests/pay.spec.ts::dup", variants=2)
            diff_ok = al.compute_diff(root)
            self.assertEqual(diff_ok["counts"]["FIXED"], 1)
            self.assertEqual(diff_ok["unlocked_high_count"], 0)

            # Re-seeing a FIXED finding flips it to REGRESSED
            res2 = al.ingest_findings(root, [f_l3], reviewer="r2", registry_path=reg)
            self.assertEqual(res2["regressed"], 1)
            self.assertEqual(al.compute_diff(root)["counts"]["REGRESSED"], 1)

            # verify_prd_auditor and sprint_auditor both block on REGRESSED
            (root / "package.json").write_text('{"name": "demo"}\n', encoding="utf-8")
            (root / "PRODUCT.md").write_text("# Demo\n", encoding="utf-8")
            v_res = vpa.audit_prd(root)
            self.assertIn("LEDGER_REGRESSED", {f["code"] for f in v_res["findings"]})
            self.assertIn("/verify-prd --deep", v_res["ledger"]["assure_hint"])
            self.assertIn("/assure", v_res["ledger"]["assure_hint"])
            self.assertIn("Güvence Defteri:", vpa.format_super_prompt_markdown(v_res))

            # Deep mode MUST NOT recursively suggest `/assure` and enables unified gates (incl. diff_triage)
            v_deep = vpa.audit_prd(root, deep=True)
            self.assertTrue(v_deep["ledger"]["deep"])
            self.assertTrue(v_deep["gates_audit"]["checked"])
            self.assertIn("Yakınsama kapısı açık", v_deep["ledger"]["assure_hint"])
            self.assertNotIn("`/assure` önerilir", v_deep["ledger"]["assure_hint"])

            (root / "KANBAN.md").write_text("# Board\n## Yapıldı\n", encoding="utf-8")
            s_res = sprint_auditor.audit_sprint(root)
            self.assertEqual(s_res["status"], "FAILED")
            self.assertTrue(any(f["card_id"] == "ASSURANCE_LEDGER" for f in s_res["findings"]))

    def test_waiver_rejects_ai_and_keeps_human_hold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg = _make_mini_project(root)
            al.init_ledger(root, registry_path=reg)
            f = {"class": "competitor/crypto-pay", "item": "L5.01", "severity": "LOW", "location": "src/pay.ts:1", "summary": "crypto"}
            al.ingest_findings(root, [f], reviewer="r1", registry_path=reg)
            fp = al.load_ledger(root / al.DEFAULT_LEDGER_REL)["findings"][0]["fp"]
            future = (dt.date.today() + dt.timedelta(days=30)).isoformat()

            for bot in ("AI", "agent-1", "claude", "llm"):
                with self.assertRaises(ValueError):
                    al.waive_finding(root, fp, status="HOLD", reason="Bu özellik bilinçli olarak kapsam dışıdır.", until=future, approved_by=bot)

            res = al.waive_finding(
                root, fp, status="HOLD",
                reason="Kullanıcı kararıyla v2 sürümüne ertelendi.",
                until=future, approved_by="Mustafa",
            )
            self.assertEqual(res["status"], "HOLD")

            # Re-ingest respects active HOLD
            re_ing = al.ingest_findings(root, [f], reviewer="r2", registry_path=reg)
            self.assertEqual(re_ing["waived_kept"], 1)
            self.assertEqual(al.compute_diff(root)["counts"]["HOLD"], 1)

    def test_gate_chapman_and_zero_overlap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg = _make_mini_project(root)
            al.init_ledger(root, registry_path=reg)
            p = al.plan_work(root, registry_path=reg)
            cells = [{"surface": c["surface"], "item": c["item"], "result": "clean"} for c in p["to_review"]]
            al.ingest_findings(root, [], reviewer="r1", cells=cells, registry_path=reg)

            # Runtime evidence pass
            ledger = al.load_ledger(root / al.DEFAULT_LEDGER_REL)
            ledger["runtime_evidence"] = {"status": "PASS", "ref": "smoke:ok"}
            al.save_ledger(root / al.DEFAULT_LEDGER_REL, ledger)

            # Zero overlap with findings -> blocked
            al.record_sweep(root, reviewed=2, cached=0, new_findings=0, changed_files=0, n1=3, n2=2, overlap=0)
            g0 = al.evaluate_gate(root, registry_path=reg)
            self.assertFalse(g0["passed"])
            self.assertTrue(any("CAPTURE_ZERO_OVERLAP" in b for b in g0["blockers"]))

            # High overlap -> Chapman remaining < 1.0 -> PASSED
            al.record_sweep(root, reviewed=0, cached=2, new_findings=0, changed_files=0, n1=5, n2=5, overlap=5)
            g1 = al.evaluate_gate(root, registry_path=reg)
            self.assertTrue(g1["passed"], f"Unexpected blockers: {g1['blockers']}")
            self.assertLess(g1["chapman_remaining_high"], 1.0)
            self.assertIn("Sabit nokta: evet", g1["summary"])

            # render outputs markdown without creating COVERAGE.md
            md = al.render_markdown(root, registry_path=reg)
            self.assertIn("PASSED", md)
            self.assertFalse((root / "docs" / "assurance" / "COVERAGE.md").exists())

    def test_lesson_dedup_and_secondbrain_format_and_compact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg = _make_mini_project(root)
            al.init_ledger(root, registry_path=reg)
            f1 = {"class": "api-mutation/double-submit", "item": "L3.03", "severity": "HIGH", "location": "src/a.ts:1", "summary": "dup a"}
            f2 = {"class": "api-mutation/double-submit", "item": "L3.03", "severity": "HIGH", "location": "src/b.ts:1", "summary": "dup b"}
            al.ingest_findings(root, [f1, f2], reviewer="r1", registry_path=reg)
            fps = [x["fp"] for x in al.load_ledger(root / al.DEFAULT_LEDGER_REL)["findings"]]

            l1 = al.record_lesson(root, fps[0], root_cause="Missing idempotency key")
            l2 = al.record_lesson(root, fps[1], root_cause="Duplicate class should not rewrite")
            self.assertTrue(l1["written"])
            self.assertFalse(l2["written"])
            self.assertEqual(l2["count"], 2)

            kb_text = (root / "knowledge-base.md").read_text(encoding="utf-8")
            self.assertEqual(kb_text.count("## [ASSURE-CLASS] api-mutation/double-submit"), 1)
            self.assertIn("### Problem", kb_text)
            self.assertIn("### Root Cause", kb_text)
            self.assertIn("### QA Beklenti / Bulgu", kb_text)

            # Compact 90+ day old locked FIXED findings
            al.resolve_finding(root, fps[0], lock_type="test", lock_ref="t::1")
            ledger = al.load_ledger(root / al.DEFAULT_LEDGER_REL)
            ledger["findings"][0]["fixed_at"] = (dt.date.today() - dt.timedelta(days=120)).isoformat()
            al.save_ledger(root / al.DEFAULT_LEDGER_REL, ledger)
            cmp_res = al.compact_ledger(root, days=90)
            self.assertEqual(cmp_res["compacted"], 1)
            compacted = al.load_ledger(root / al.DEFAULT_LEDGER_REL)["findings"][0]
            self.assertNotIn("summary", compacted)
            self.assertIn("lock", compacted)

    def test_seed_user_intent_never_overwrites(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            seeded1 = delivery.seed_project_templates(REPO_ROOT / ".agent", proj, "DemoProj")
            self.assertEqual(seeded1, ["docs/USER_INTENT.md"])
            target = proj / "docs" / "USER_INTENT.md"
            self.assertIn("DemoProj", target.read_text(encoding="utf-8"))
            self.assertIn("## 5. Hold / Ignore", target.read_text(encoding="utf-8"))
            self.assertIn("## 6. Kritik Akışlar", target.read_text(encoding="utf-8"))

            target.write_text("# Custom user content\n", encoding="utf-8")
            seeded2 = delivery.seed_project_templates(REPO_ROOT / ".agent", proj, "DemoProj")
            self.assertEqual(seeded2, [])
            self.assertEqual(target.read_text(encoding="utf-8"), "# Custom user content\n")

    def test_auditor_flags_missing_user_intent_as_advisory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "ok"}\n', encoding="utf-8")
            (root / "PRODUCT.md").write_text("# Ok\n", encoding="utf-8")
            res = vpa.audit_prd(root)
            self.assertEqual(res["status"], "PASSED")
            self.assertIn("USER_INTENT_MISSING", {a["code"] for a in res["advisory_findings"]})
            self.assertFalse(res["user_intent"]["found"])

    def test_cross_reviewer_proximity_dedup_and_owner_intent_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "packages" / "server" / "src").mkdir(parents=True)
            (root / "packages" / "server" / "src" / "store.ts").write_text("export const x = 1;\n", encoding="utf-8")
            (root / "packages" / "web" / "src").mkdir(parents=True)
            (root / "packages" / "web" / "src" / "App.tsx").write_text("export const App = () => null;\n", encoding="utf-8")
            # OWNER_INTENT.md at root should prevent duplicate docs/USER_INTENT.md seeding
            (root / "OWNER_INTENT.md").write_text("# Owner Intent\n## 1. Ana Hedef\n- Zero phantom.\n", encoding="utf-8")

            self.assertEqual(delivery.seed_project_templates(REPO_ROOT / ".agent", root, "OwnerProj"), [])
            self.assertFalse((root / "docs" / "USER_INTENT.md").exists())
            self.assertTrue(vpa._load_user_intent(root)["found"])

            init_res = al.init_ledger(root)
            self.assertEqual(init_res["tier1_surfaces"], 1)  # PKG-SERVER=Tier1, PKG-WEB=Tier2
            self.assertEqual(init_res["surfaces"], 2)

            # Same bug reported by two independent reviewers with different class names & ±3 line offset
            r_a = [{"class": "sqlite/replace-drops-cols", "item": "L3.09", "severity": "MEDIUM", "location": "packages/server/src/store.ts:100", "summary": "A"}]
            r_b = [{"class": "migration/runs-wipe", "item": "L3.09", "severity": "HIGH", "location": "packages/server/src/store.ts:103", "summary": "B"}]
            al.ingest_findings(root, r_a, reviewer="rA")
            res_b = al.ingest_findings(root, r_b, reviewer="rB")
            self.assertEqual(res_b["known"], 1)
            self.assertEqual(res_b["total_findings"], 1)
            merged = al.load_ledger(root / al.DEFAULT_LEDGER_REL)["findings"][0]
            self.assertEqual(merged["severity"], "HIGH")
            self.assertEqual(set(merged["reviewers"]), {"rA", "rB"})

    def test_gate_blocks_missing_kb_lessons_for_fixed_high_classes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg = _make_mini_project(root)
            al.init_ledger(root, registry_path=reg)
            p = al.plan_work(root, registry_path=reg)
            cells = [{"surface": c["surface"], "item": c["item"], "result": "clean"} for c in p["to_review"]]
            f_high = {
                "class": "ssrf/literal-ip",
                "item": "L3.03",
                "severity": "HIGH",
                "location": "src/pay.ts:1",
                "summary": "SSRF bypass",
            }
            al.ingest_findings(root, [f_high], reviewer="r1", cells=cells, registry_path=reg)
            fp = al.load_ledger(root / al.DEFAULT_LEDGER_REL)["findings"][0]["fp"]
            al.resolve_finding(root, fp, lock_type="test", lock_ref="tests/pay.spec.ts::ssrf", variants=1)

            ledger = al.load_ledger(root / al.DEFAULT_LEDGER_REL)
            ledger["runtime_evidence"] = {"status": "PASS", "ref": "smoke:ok"}
            al.save_ledger(root / al.DEFAULT_LEDGER_REL, ledger)
            al.record_sweep(root, reviewed=0, cached=2, new_findings=0, changed_files=0, n1=2, n2=2, overlap=2)

            # Without ## [ASSURE-CLASS] lesson, gate MUST block with MISSING_KB_LESSONS
            g_fail = al.evaluate_gate(root, registry_path=reg)
            self.assertFalse(g_fail["passed"])
            self.assertEqual(g_fail["missing_kb_lesson_classes"], ["ssrf/literal-ip"])
            self.assertTrue(any("MISSING_KB_LESSONS" in b for b in g_fail["blockers"]))

            # After recording class lesson, gate MUST pass
            al.record_lesson(root, fp, root_cause="Missing literal IP check")
            g_ok = al.evaluate_gate(root, registry_path=reg)
            self.assertTrue(g_ok["passed"], f"Unexpected blockers: {g_ok['blockers']}")
            self.assertEqual(g_ok["missing_kb_lesson_classes"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
