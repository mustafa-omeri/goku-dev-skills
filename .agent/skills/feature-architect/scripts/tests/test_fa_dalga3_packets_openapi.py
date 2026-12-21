#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD tests for `/feature-architect` v2.5 Dalga 3.

Covers:
  1. `review_units.py --emit-packets`: 6 lean hat packets, `packets-manifest.json`,
     `reduction_pct > 0`, and V8 Zero-Drop (`CRITICAL` preserved across active hats).
  2. V11 Web Performance shield: `EAGER_SUBROUTER_BUNDLE` prevents `SEO` from getting
     `not_applicable_hint: true` and keeps the finding inside the SEO packet.
  3. `api_contract.py` + `fa_scan.py --openapi-base`: backend-only OpenAPI breaking-change
     detection (removed endpoint, new required request field, removed response field,
     scalar type change) at `L2` / `CONFIRMED`.
  4. Security: invalid `--openapi-base` flag/command injection rejected with `exit 2`.
  5. Safe fallback when OpenAPI file is newly added and absent at `base_ref`.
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

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import fa_scan  # noqa: E402
import review_units  # noqa: E402


def _git(repo: Path, *args: str) -> None:
    env = os.environ.copy()
    env["GIT_AUTHOR_NAME"] = "Test"
    env["GIT_AUTHOR_EMAIL"] = "test@example.com"
    env["GIT_COMMITTER_NAME"] = "Test"
    env["GIT_COMMITTER_EMAIL"] = "test@example.com"
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr or proc.stdout}")


class FeatureArchitectDalga3Tests(unittest.TestCase):
    def _sample_kg_and_snapshot(self, *, include_web_perf: bool = False) -> tuple[dict, dict]:
        kg = {
            "schema_version": "feature-architect/knowledge-graph@2",
            "nodes": [
                {"id": "Route:/dashboard", "kind": "Route", "name": "/dashboard", "file": "src/App.tsx", "line": 10},
                {"id": "Component:Dashboard", "kind": "Component", "name": "Dashboard", "file": "src/pages/Dashboard.tsx", "line": 1},
            ],
            "edges": [
                {"source": "Route:/dashboard", "target": "Component:Dashboard", "kind": "renders", "unresolved": False},
            ],
        }
        facts = [
            {
                "id": "SEC-001",
                "code": "BACKEND_AUTHORIZATION_GAP",
                "category": "SECURITY",
                "severity": "CRITICAL",
                "status": "CONFIRMED",
                "location": "src/api/Admin.java:40",
                "summary": "Missing @PreAuthorize on admin endpoint.",
            },
            {
                "id": "PRD-001",
                "code": "STUB_PAGE",
                "category": "PRODUCT",
                "severity": "HIGH",
                "status": "CONFIRMED",
                "location": "src/pages/Reports.tsx:12",
                "summary": "Reports page is under construction. " + ("padding " * 80),
            },
            {
                "id": "UI-001",
                "code": "UI_CRAFT_FLOOR_DEFICIT",
                "category": "UI_UX",
                "severity": "MEDIUM",
                "status": "INFERRED",
                "location": "src/pages/Dashboard.tsx:22",
                "summary": "Raw spinner used instead of skeleton. " + ("details " * 80),
            },
            {
                "id": "GRW-001",
                "code": "ONBOARDING_GAP",
                "category": "GROWTH",
                "severity": "MEDIUM",
                "status": "INFERRED",
                "location": "src/pages/Welcome.tsx:5",
                "summary": "No activation checklist on first run. " + ("growth " * 80),
            },
            {
                "id": "DB-001",
                "code": "MISSING_FK_INDEX",
                "category": "ORPHAN_API_DB",
                "severity": "MEDIUM",
                "status": "CONFIRMED",
                "location": "migrations/V2.sql:8",
                "summary": "Missing FK index on orders.user_id. " + ("index " * 80),
            },
        ]
        if include_web_perf:
            facts.append(
                {
                    "id": "BUILD-SUBROUTER-001",
                    "code": "EAGER_SUBROUTER_BUNDLE",
                    "category": "PERFORMANCE",
                    "severity": "HIGH",
                    "status": "CONFIRMED",
                    "location": "src/MainDashboard.tsx:15",
                    "summary": "Nested router eagerly mounts 8 routes without React.lazy().",
                }
            )
        snapshot = {
            "schema_version": "feature-architect/snapshot@2",
            "facts": facts,
            "evolutionary_summary": {
                "window_used": "6 months ago",
                "hotspots_top10": [{"file": "src/pages/Dashboard.tsx", "revisions": 12, "churn_lines": 400}],
            },
            "limitations": ["verbose " * 200],
            "v1_projection": {"stub_pages": ["x"] * 50},
        }
        return kg, snapshot

    def test_01_emit_packets_reduces_size_and_preserves_critical_v8(self) -> None:
        kg, snap = self._sample_kg_and_snapshot(include_web_perf=False)
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            kg_path = tdir / "kg.json"
            snap_path = tdir / "snap.json"
            out_dir = tdir / "packets"
            kg_path.write_text(json.dumps(kg), encoding="utf-8")
            snap_path.write_text(json.dumps(snap), encoding="utf-8")

            rc = review_units.main(
                ["--kg", str(kg_path), "--snapshot", str(snap_path), "--emit-packets", str(out_dir)]
            )
            self.assertEqual(rc, 0)

            manifest_path = out_dir / "packets-manifest.json"
            self.assertTrue(manifest_path.is_file())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["packets"]), 6)

            # At least one hat packet achieves measurable size reduction
            self.assertTrue(any(p["reduction_pct"] > 0 for p in manifest["packets"]))

            # V8 Zero-Drop: CRITICAL SEC-001 preserved in every non-hint-skipped active hat packet
            for entry in manifest["packets"]:
                pkt = json.loads((out_dir / entry["filename"]).read_text(encoding="utf-8"))
                self.assertIn("agent_id", pkt)
                if not pkt["not_applicable_hint"]:
                    fact_ids = {f["id"] for f in pkt["facts"]}
                    self.assertIn("SEC-001", fact_ids, f"CRITICAL dropped from {entry['filename']}")

            # Hotspots propagated to PO/ARCH/QA
            arch_pkt = json.loads((out_dir / "02-snr-software-architect-packet.json").read_text(encoding="utf-8"))
            self.assertIn("hotspots_top10", arch_pkt.get("evolutionary_context", {}))

    def test_02_v11_web_perf_shield_keeps_seo_packet_active(self) -> None:
        kg, snap = self._sample_kg_and_snapshot(include_web_perf=True)
        bundle = review_units.build_hat_packets(kg, snapshot_data=snap)
        seo_pkt = bundle["packets"]["04-snr-seo-specialist-packet.json"]
        self.assertFalse(seo_pkt["not_applicable_hint"])
        fact_codes = {f["code"] for f in seo_pkt["facts"]}
        self.assertIn("EAGER_SUBROUTER_BUNDLE", fact_codes)

    @unittest.skipUnless(shutil.which("git"), "git binary required")
    def test_03_openapi_breaking_change_diff_backend_only_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "api-repo"
            out_dir = Path(tmp) / "out"
            repo.mkdir()
            _git(repo, "init")
            _git(repo, "config", "user.name", "Test")
            _git(repo, "config", "user.email", "test@example.com")

            # Minimal backend-only marker (no frontend stack)
            (repo / "pom.xml").write_text("<project></project>", encoding="utf-8")
            old_spec = {
                "openapi": "3.0.3",
                "info": {"title": "Orders API", "version": "1.0.0"},
                "paths": {
                    "/api/v1/orders": {
                        "get": {
                            "responses": {
                                "200": {
                                    "content": {
                                        "application/json": {
                                            "schema": {
                                                "type": "object",
                                                "required": ["id", "total"],
                                                "properties": {
                                                    "id": {"type": "string"},
                                                    "total": {"type": "integer"},
                                                    "currency": {"type": "string"},
                                                },
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "post": {
                            "requestBody": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "required": ["amount"],
                                            "properties": {"amount": {"type": "number"}},
                                        }
                                    }
                                }
                            },
                            "responses": {"201": {"description": "created"}},
                        },
                        "delete": {"responses": {"204": {"description": "deleted"}}},
                    }
                },
            }
            spec_path = repo / "openapi.json"
            spec_path.write_text(json.dumps(old_spec, indent=2), encoding="utf-8")
            _git(repo, "add", ".")
            _git(repo, "commit", "-m", "v1 openapi")

            # Modify spec with 4 breaking changes
            new_spec = json.loads(json.dumps(old_spec))
            del new_spec["paths"]["/api/v1/orders"]["delete"]  # removed endpoint
            new_spec["paths"]["/api/v1/orders"]["post"]["requestBody"]["content"]["application/json"]["schema"]["required"].append("idempotencyKey")  # new required req field
            resp_schema = new_spec["paths"]["/api/v1/orders"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
            del resp_schema["properties"]["currency"]  # removed response field
            resp_schema["properties"]["total"]["type"] = "string"  # scalar type change
            spec_path.write_text(json.dumps(new_spec, indent=2), encoding="utf-8")

            rc = fa_scan.main(["--root", str(repo), "--openapi-base", "HEAD", "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            snap = json.loads((out_dir / "context-snapshot.json").read_text(encoding="utf-8"))
            breaking = [f for f in snap["facts"] if f["code"] == "OPENAPI_BREAKING_CHANGE"]
            self.assertGreaterEqual(len(breaking), 4)
            summaries = " | ".join(f["summary"].lower() for f in breaking)
            self.assertIn("delete", summaries)
            self.assertIn("idempotencykey", summaries)
            self.assertIn("currency", summaries)
            self.assertIn("total", summaries)
            for b in breaking:
                self.assertEqual(b["status"], "CONFIRMED")
                self.assertEqual(b["evidence"][0]["level"], "L2")
                self.assertEqual(b["evidence"][0]["derivation"], "openapi")

    def test_04_openapi_base_flag_injection_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            with self.assertRaises(SystemExit) as cm:
                fa_scan.main(["--root", str(repo), "--openapi-base", "--exec=whoami"])
            self.assertEqual(cm.exception.code, 2)
            self.assertEqual(fa_scan.main(["--root", str(repo), "--openapi-base=--exec=whoami"]), 2)
            self.assertEqual(fa_scan.main(["--root", str(repo), "--openapi-base", "HEAD;rm -rf /"]), 2)
            self.assertEqual(fa_scan.main(["--root", str(repo), "--openapi-base", "HEAD/../other"]), 2)

    @unittest.skipUnless(shutil.which("git"), "git binary required")
    def test_05_new_openapi_absent_at_base_ref_is_safe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "api-repo"
            out_dir = Path(tmp) / "out"
            repo.mkdir()
            _git(repo, "init")
            _git(repo, "config", "user.name", "Test")
            _git(repo, "config", "user.email", "test@example.com")
            (repo / "pom.xml").write_text("<project></project>", encoding="utf-8")
            _git(repo, "add", ".")
            _git(repo, "commit", "-m", "init without openapi")

            (repo / "openapi.json").write_text(
                json.dumps({"openapi": "3.0.3", "info": {"title": "New", "version": "1"}, "paths": {}}),
                encoding="utf-8",
            )
            rc = fa_scan.main(["--root", str(repo), "--openapi-base", "HEAD", "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            snap = json.loads((out_dir / "context-snapshot.json").read_text(encoding="utf-8"))
            self.assertTrue(any("openapi.json" in lim for lim in snap.get("limitations", [])))


if __name__ == "__main__":
    unittest.main()
