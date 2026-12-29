#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD & Entegrasyon Testleri: Proje Artefakt Manifesti (skillsetworks/artifact-manifest@1)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FA_SCRIPTS = ROOT / ".agent" / "skills" / "feature-architect" / "scripts"
TS_SCRIPTS = ROOT / ".agent" / "skills" / "test-spec-generator" / "scripts"
MG_SCRIPTS = ROOT / ".agent" / "skills" / "musgoku" / "scripts"

for _p in (FA_SCRIPTS, TS_SCRIPTS, MG_SCRIPTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

HEX16_RE = re.compile(r"^[a-f0-9]{16}$")


def _create_mini_app(root: Path) -> None:
    (root / "package.json").write_text('{"name":"demo-app","dependencies":{"react":"18.0.0"}}', encoding="utf-8")
    (root / "src" / "pages").mkdir(parents=True)
    (root / "src" / "server").mkdir(parents=True)
    (root / "src" / "App.tsx").write_text(
        "import { Home } from './pages/Home';\n"
        "export function App() { return <Routes><Route path=\"/\" element={<Home />} /></Routes>; }\n",
        encoding="utf-8",
    )
    (root / "src" / "pages" / "Home.tsx").write_text(
        "export function Home() { return <button onClick={() => fetch('/api/ping')}>Ping</button>; }\n",
        encoding="utf-8",
    )
    (root / "src" / "server" / "api.ts").write_text(
        "app.get('/api/ping', (req, res) => res.json({ ok: true }));\n",
        encoding="utf-8",
    )


class ArtifactManifestTests(unittest.TestCase):
    def test_upsert_merge_list_schema_and_idempotency(self) -> None:
        from fa_engine import artifact_manifest as am  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "docs" / "architecture").mkdir(parents=True)
            kg_file = root / "docs" / "architecture" / "knowledge-graph.json"
            kg_file.write_text(json.dumps({"schema_version": "feature-architect/knowledge-graph@2", "nodes": [], "edges": []}), encoding="utf-8")
            kg_hash = am.compute_kg_structure_hash(json.loads(kg_file.read_text(encoding="utf-8")))
            self.assertRegex(kg_hash, HEX16_RE)

            r1 = am.upsert_artifacts(
                root,
                [
                    {
                        "role": "canonical_graph",
                        "schema": "feature-architect/knowledge-graph@2",
                        "path": "docs/architecture/knowledge-graph.json",
                        "structure_hash": kg_hash,
                        "producer": "feature-architect/fa_scan.py",
                    }
                ],
                generated_at="2026-12-29T10:00:00Z",
            )
            self.assertTrue(r1["written"])

            cap_file = root / "docs" / "CAPABILITY_MAP.md"
            graph_file = root / "docs" / "app-map.graph.json"
            graph_doc = {"schemaVersion": "app-map/graph@1", "nodes": [], "edges": [], "orphans": []}
            graph_hash = "0123456789abcdef"
            graph_doc["structureHash"] = graph_hash
            graph_file.write_text(json.dumps(graph_doc), encoding="utf-8")
            cap_file.write_text(f"# CAP\n<!-- GRAPH-HASH: {graph_hash} -->\n", encoding="utf-8")

            r2 = am.upsert_artifacts(
                root,
                [
                    {
                        "role": "canonical_capability_map",
                        "schema": "app-map/graph@1",
                        "path": "docs/CAPABILITY_MAP.md",
                        "graph_path": "docs/app-map.graph.json",
                        "structure_hash": graph_hash,
                        "producer": "test-spec-generator/check_capability_map.py",
                    }
                ],
                generated_at="2026-12-29T10:05:00Z",
            )
            self.assertTrue(r2["written"])

            manifest = am.load_artifact_manifest(root)
            self.assertEqual(manifest["schema_version"], "skillsetworks/artifact-manifest@1")
            self.assertEqual(manifest["project_root_name"], root.name)
            self.assertIsInstance(manifest["artifacts"], list)
            roles = {e["role"] for e in manifest["artifacts"]}
            self.assertEqual(roles, {"canonical_graph", "canonical_capability_map"})
            self.assertEqual(manifest["generated_at"], "2026-12-29T10:05:00Z")

            # Aynı role sahip farklı path kaydı korunmalı (dict değil list olma gerekçesi)
            alt_kg = root / "docs" / "plans" / "council" / "latest" / "knowledge-graph.json"
            alt_kg.parent.mkdir(parents=True)
            alt_kg.write_text(kg_file.read_text(encoding="utf-8"), encoding="utf-8")
            r_multi = am.upsert_artifacts(
                root,
                [
                    {
                        "role": "canonical_graph",
                        "schema": "feature-architect/knowledge-graph@2",
                        "path": "docs/plans/council/latest/knowledge-graph.json",
                        "structure_hash": kg_hash,
                        "producer": "feature-architect/fa_scan.py",
                    }
                ],
                generated_at="2026-12-29T10:06:00Z",
            )
            self.assertTrue(r_multi["written"])
            self.assertEqual(len(am.load_artifact_manifest(root)["artifacts"]), 3)

            # İdempotency: aynı içerikle tekrar yazılmamalı, generated_at değişmemeli
            r_idem = am.upsert_artifacts(
                root,
                [
                    {
                        "role": "canonical_graph",
                        "schema": "feature-architect/knowledge-graph@2",
                        "path": "docs/architecture/knowledge-graph.json",
                        "structure_hash": kg_hash,
                        "producer": "feature-architect/fa_scan.py",
                    }
                ],
                generated_at="2026-12-29T11:59:59Z",
            )
            self.assertFalse(r_idem["written"])
            self.assertEqual(am.load_artifact_manifest(root)["generated_at"], "2026-12-29T10:06:00Z")

    def test_snapshot_hash_ignores_machine_root_path(self) -> None:
        from fa_engine import artifact_manifest as am  # noqa: E402

        base = {
            "schema_version": "feature-architect/snapshot@2",
            "engine_version": "2.0.0",
            "input_hash": "sha256:abc",
            "project_metadata": {"root": "/machine-a/repo", "topology": "single", "tenancy_model": "none", "focus": ["all"]},
            "discovery_metadata": {"root": "/machine-a/repo", "peers": []},
            "entities_summary": {"routes": 1, "http_calls": 1, "endpoints": 1, "dtos": 0, "roles": 0},
            "graph_summary": {"nodes": 2, "edges": 1},
            "unresolved_dependencies": [],
            "facts": [{"id": "F-1", "code": "C1", "severity": "LOW", "status": "CONFIRMED", "location": "a.ts:1"}],
        }
        other = json.loads(json.dumps(base))
        other["project_metadata"]["root"] = "C:/machine-b/repo"
        other["discovery_metadata"]["root"] = "C:/machine-b/repo"
        h1 = am.compute_snapshot_structure_hash(base)
        h2 = am.compute_snapshot_structure_hash(other)
        self.assertRegex(h1, HEX16_RE)
        self.assertEqual(h1, h2)

    def test_verify_rejects_path_traversal_absolute_backslash_and_symlink_escape(self) -> None:
        from fa_engine import artifact_manifest as am  # noqa: E402

        bad_paths = [
            "../outside.json",
            "C:/temp/evil.json",
            "/etc/passwd",
            "docs\\architecture\\knowledge-graph.json",
        ]
        for bad in bad_paths:
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                mp = root / "docs" / "architecture" / "artifact-manifest.json"
                mp.parent.mkdir(parents=True)
                mp.write_text(
                    json.dumps(
                        {
                            "schema_version": "skillsetworks/artifact-manifest@1",
                            "project_root_name": root.name,
                            "generated_at": "2026-12-29T10:00:00Z",
                            "artifacts": [
                                {
                                    "role": "canonical_graph",
                                    "schema": "feature-architect/knowledge-graph@2",
                                    "path": bad,
                                    "structure_hash": "0123456789abcdef",
                                    "producer": "feature-architect/fa_scan.py",
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                res = am.verify_artifact_manifest(root)
                self.assertEqual(res["status"], "FAIL", f"Path should fail: {bad}")
                codes = {e["code"] for e in res["errors"]}
                self.assertIn("E_PATH_ESCAPE", codes, f"Expected E_PATH_ESCAPE for {bad}, got {codes}")

        # Symlink kaçış testi (OS symlink izni varsa)
        with tempfile.TemporaryDirectory() as td_root, tempfile.TemporaryDirectory() as td_out:
            root = Path(td_root)
            outside = Path(td_out) / "secret.json"
            outside.write_text('{"schema_version":"feature-architect/knowledge-graph@2","nodes":[],"edges":[]}', encoding="utf-8")
            link = root / "docs" / "architecture" / "link.json"
            link.parent.mkdir(parents=True)
            try:
                os.symlink(outside, link)
            except (OSError, NotImplementedError):
                return
            mp = root / "docs" / "architecture" / "artifact-manifest.json"
            mp.write_text(
                json.dumps(
                    {
                        "schema_version": "skillsetworks/artifact-manifest@1",
                        "project_root_name": root.name,
                        "generated_at": "2026-12-29T10:00:00Z",
                        "artifacts": [
                            {
                                "role": "canonical_graph",
                                "schema": "feature-architect/knowledge-graph@2",
                                "path": "docs/architecture/link.json",
                                "structure_hash": "0123456789abcdef",
                                "producer": "feature-architect/fa_scan.py",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            res = am.verify_artifact_manifest(root)
            self.assertEqual(res["status"], "FAIL")
            self.assertIn("E_PATH_ESCAPE", {e["code"] for e in res["errors"]})

    def test_verify_detects_missing_corrupt_bad_schema_prefixed_hash_and_stale_hash(self) -> None:
        from fa_engine import artifact_manifest as am  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.assertEqual(am.verify_artifact_manifest(root)["status"], "SKIPPED")
            req_res = am.verify_artifact_manifest(root, require_manifest=True)
            self.assertEqual(req_res["status"], "FAIL")
            self.assertIn("E_MISSING_MANIFEST", {e["code"] for e in req_res["errors"]})

            mp = root / "docs" / "architecture" / "artifact-manifest.json"
            mp.parent.mkdir(parents=True)
            mp.write_text("{broken json", encoding="utf-8")
            self.assertIn("E_INVALID_JSON", {e["code"] for e in am.verify_artifact_manifest(root)["errors"]})

            # sha256: önekli hash & dict artifacts reddedilmeli
            mp.write_text(
                json.dumps(
                    {
                        "schema_version": "skillsetworks/artifact-manifest@1",
                        "project_root_name": root.name,
                        "generated_at": "2026-12-29T10:00:00Z",
                        "artifacts": {},
                    }
                ),
                encoding="utf-8",
            )
            self.assertIn("E_BAD_SCHEMA", {e["code"] for e in am.verify_artifact_manifest(root)["errors"]})

            kg_file = root / "docs" / "architecture" / "knowledge-graph.json"
            kg_file.write_text(json.dumps({"schema_version": "feature-architect/knowledge-graph@2", "nodes": [], "edges": []}), encoding="utf-8")
            mp.write_text(
                json.dumps(
                    {
                        "schema_version": "skillsetworks/artifact-manifest@1",
                        "project_root_name": root.name,
                        "generated_at": "2026-12-29T10:00:00Z",
                        "artifacts": [
                            {
                                "role": "canonical_graph",
                                "schema": "feature-architect/knowledge-graph@2",
                                "path": "docs/architecture/knowledge-graph.json",
                                "structure_hash": "sha256:0123456789abcdef",
                                "producer": "feature-architect/fa_scan.py",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            self.assertIn("E_BAD_SCHEMA", {e["code"] for e in am.verify_artifact_manifest(root)["errors"]})

            # Bayat hash
            mp.write_text(
                json.dumps(
                    {
                        "schema_version": "skillsetworks/artifact-manifest@1",
                        "project_root_name": root.name,
                        "generated_at": "2026-12-29T10:00:00Z",
                        "artifacts": [
                            {
                                "role": "canonical_graph",
                                "schema": "feature-architect/knowledge-graph@2",
                                "path": "docs/architecture/knowledge-graph.json",
                                "structure_hash": "deadbeefdeadbeef",
                                "producer": "feature-architect/fa_scan.py",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            self.assertIn("E_HASH_MISMATCH", {e["code"] for e in am.verify_artifact_manifest(root)["errors"]})

            # Kayıp dosya
            kg_file.unlink()
            self.assertIn("E_MISSING_ARTIFACT", {e["code"] for e in am.verify_artifact_manifest(root)["errors"]})

    def test_e2e_fa_scan_and_test_spec_scanner_produce_valid_manifest_and_outside_out_dir_skips(self) -> None:
        import test_spec_scanner  # noqa: E402

        with tempfile.TemporaryDirectory() as td_proj, tempfile.TemporaryDirectory() as td_out:
            root = Path(td_proj)
            _create_mini_app(root)

            # 1) Root dışı --out-dir -> güvenli atlama, exit 0, manifest oluşmaz
            r_ext = subprocess.run(
                [sys.executable, str(FA_SCRIPTS / "fa_scan.py"), "--root", str(root), "--out-dir", td_out, "--format", "md"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(r_ext.returncode, 0, r_ext.stderr)
            self.assertFalse((root / "docs" / "architecture" / "artifact-manifest.json").exists())
            self.assertIn("manifest", r_ext.stderr.lower())

            # 2) Root içi --out-dir docs/architecture
            r_in = subprocess.run(
                [
                    sys.executable,
                    str(FA_SCRIPTS / "fa_scan.py"),
                    "--root",
                    str(root),
                    "--out-dir",
                    str(root / "docs" / "architecture"),
                    "--format",
                    "md",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(r_in.returncode, 0, r_in.stderr)

            # 3) test_spec_scanner emit_capability_artifacts
            inv = test_spec_scanner.build_test_inventory(root)
            test_spec_scanner.emit_capability_artifacts(root, inv)

            manifest_path = root / "docs" / "architecture" / "artifact-manifest.json"
            self.assertTrue(manifest_path.is_file())
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(data["schema_version"], "skillsetworks/artifact-manifest@1")
            self.assertIsInstance(data["artifacts"], list)
            by_role = {e["role"]: e for e in data["artifacts"]}
            self.assertIn("canonical_graph", by_role)
            self.assertIn("canonical_capability_map", by_role)
            self.assertEqual(by_role["canonical_capability_map"]["graph_path"], "docs/app-map.graph.json")
            for entry in data["artifacts"]:
                self.assertRegex(entry["structure_hash"], HEX16_RE)
                self.assertNotIn("\\", entry["path"])

            # 4) check_artifact_manifest.py --require-manifest PASS
            r_gate = subprocess.run(
                [sys.executable, str(MG_SCRIPTS / "check_artifact_manifest.py"), "--root", str(root), "--require-manifest"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(r_gate.returncode, 0, r_gate.stdout + r_gate.stderr)
            self.assertIn("[OK]", r_gate.stdout)

            # 5) İdempotency: tekrar çalıştırıldığında generated_at aynı kalmalı
            first_ts = data["generated_at"]
            test_spec_scanner.emit_capability_artifacts(root, inv)
            data_after = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(data_after["generated_at"], first_ts)

    def test_gate_skips_meta_tooling_repo(self) -> None:
        r = subprocess.run(
            [sys.executable, str(MG_SCRIPTS / "check_artifact_manifest.py"), "--root", str(ROOT)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[SKIP]", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
