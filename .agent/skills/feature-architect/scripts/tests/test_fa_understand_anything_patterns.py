#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD tests for SSW-FA-001, SSW-FA-002, and SSW-FA-003 (`S2-35..37`)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

KG_QUERY_CLI = SCRIPTS_DIR / "kg_query.py"


class UnderstandAnythingPatternsTests(unittest.TestCase):
    def test_01_ssw_fa_001_diff_impact_overlay_and_sandboxed_snippets(self) -> None:
        from fa_engine.graph import KnowledgeGraph
        from fa_engine.model import Edge, Node
        from fa_engine.snippets import read_sandboxed_snippet

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "api").mkdir(parents=True)
            (root / "src" / "hooks").mkdir(parents=True)
            (root / "src" / "pages").mkdir(parents=True)

            api_file = root / "src" / "api" / "orders.ts"
            hook_file = root / "src" / "hooks" / "useOrders.ts"
            page_file = root / "src" / "pages" / "OrdersPage.tsx"
            api_file.write_text("export async function fetchOrders() {\n  return [];\n}\n", encoding="utf-8")
            hook_file.write_text("export function useOrders() { return null; }\n", encoding="utf-8")
            page_file.write_text("export function OrdersPage() { return null; }\n", encoding="utf-8")

            # Binary and oversized (>2MB) and outside-root files for sandbox checks
            bin_file = root / "src" / "logo.bin"
            bin_file.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            big_file = root / "src" / "huge.txt"
            big_file.write_bytes(b"a" * (2 * 1024 * 1024 + 64))

            kg = KnowledgeGraph()
            kg.add_node(Node(id="Endpoint:GET:/orders", kind="Endpoint", name="GET /orders", file="src/api/orders.ts", line=1))
            kg.add_node(Node(id="Hook:useOrders", kind="Hook", name="useOrders", file="src/hooks/useOrders.ts", line=1))
            kg.add_node(Node(id="Screen:OrdersPage", kind="Screen", name="OrdersPage", file="src/pages/OrdersPage.tsx", line=1))
            kg.add_edge(Edge(source="Hook:useOrders", target="Endpoint:GET:/orders", kind="handled_by", evidence_ref="src/hooks/useOrders.ts:1"))
            kg.add_edge(Edge(source="Screen:OrdersPage", target="Hook:useOrders", kind="uses_hook", evidence_ref="src/pages/OrdersPage.tsx:1"))

            kg_path = root / "knowledge-graph.json"
            kg_path.write_text(json.dumps(kg.to_dict(), indent=2), encoding="utf-8")

            # 1. diff-impact + --write-overlay via CLI
            res = subprocess.run(
                [
                    sys.executable,
                    str(KG_QUERY_CLI),
                    "--kg",
                    str(kg_path),
                    "--root",
                    str(root),
                    "diff-impact",
                    "--file",
                    "src/api/orders.ts",
                    "--file",
                    "README.md",
                    "--write-overlay",
                    "--include-snippets",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertIn("Endpoint:GET:/orders", payload["seed_nodes"])
            self.assertIn("Hook:useOrders", payload["affected_nodes"])
            self.assertIn("Screen:OrdersPage", payload["affected_nodes"])
            self.assertEqual(payload["unmapped_files"], ["README.md"])
            self.assertIn("Screen", payload["affected_layers"])

            overlay = root / ".agent" / "plans" / "diff-overlay.json"
            self.assertTrue(overlay.is_file(), "diff-overlay.json must be written")
            overlay_data = json.loads(overlay.read_text(encoding="utf-8"))
            self.assertEqual(overlay_data["schema_version"], "feature-architect/diff-overlay@1")
            self.assertIn("Screen:OrdersPage", overlay_data["affected_nodes"])

            # 2. Sandbox guards: valid file passes; traversal, binary, and >2MB fail
            ok_snip = read_sandboxed_snippet(root, "src/api/orders.ts", start_line=1, end_line=2)
            self.assertTrue(ok_snip["ok"])
            self.assertIn("fetchOrders", ok_snip["content"])

            with self.assertRaises(ValueError):
                read_sandboxed_snippet(root, "../outside.txt")
            with self.assertRaises(ValueError):
                read_sandboxed_snippet(root, "src/logo.bin")
            with self.assertRaises(ValueError):
                read_sandboxed_snippet(root, "src/huge.txt")

            # CLI snippet subcommand rejects traversal cleanly with non-zero exit
            bad_cli = subprocess.run(
                [sys.executable, str(KG_QUERY_CLI), "--root", str(root), "snippet", "../outside.txt"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(bad_cli.returncode, 0)

    def test_02_ssw_fa_002_classifier_symbol_loss_and_parse_cache(self) -> None:
        from fa_engine import cache

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            f_service = root / "src" / "service.ts"
            f_service.write_text(
                "export function fetchItems() {\n  return [];\n}\n"
                "export function createItem() {\n  return { ok: true };\n}\n",
                encoding="utf-8",
            )
            cdir = root / ".fa" / "cache"

            # First classification -> STRUCTURAL
            r1 = cache.classify_incremental_changes(root, [f_service], cache_dir=cdir, analyzer_version="2.0.0")
            self.assertEqual(r1["structural_files"], ["src/service.ts"])
            self.assertEqual(r1["classifications"]["src/service.ts"], "STRUCTURAL")

            # Comment/whitespace-only edit -> CONTENT
            f_service.write_text(
                "// Updated header comment\n"
                "export function fetchItems() {\n  return [];\n}\n\n"
                "export function createItem() {\n  return { ok: true };\n}\n",
                encoding="utf-8",
            )
            r2 = cache.classify_incremental_changes(root, [f_service], cache_dir=cdir, analyzer_version="2.0.0")
            self.assertEqual(r2["content_only_files"], ["src/service.ts"])
            self.assertEqual(r2["structural_files"], [])
            self.assertEqual(r2["classifications"]["src/service.ts"], "CONTENT")

            # No edit -> NONE
            r3 = cache.classify_incremental_changes(root, [f_service], cache_dir=cdir, analyzer_version="2.0.0")
            self.assertEqual(r3["none_files"], ["src/service.ts"])

            # Structural edit -> STRUCTURAL
            f_service.write_text(
                "export function fetchItems() {\n  return [];\n}\n"
                "export function createItem() {\n  return { ok: true };\n}\n"
                "export function deleteItem() {\n  return true;\n}\n",
                encoding="utf-8",
            )
            r4 = cache.classify_incremental_changes(root, [f_service], cache_dir=cdir, analyzer_version="2.0.0")
            self.assertEqual(r4["structural_files"], ["src/service.ts"])

            # Parse cache hit & version invalidation
            digest = cache.sha256_file(f_service)
            cache.put_cached_parse(cdir, "src/service.ts", digest, "2.0.0", {"symbols": ["fetchItems"]})
            hit = cache.get_cached_parse(cdir, "src/service.ts", digest, "2.0.0")
            self.assertEqual(hit, {"symbols": ["fetchItems"]})
            self.assertIsNone(cache.get_cached_parse(cdir, "src/service.ts", digest, "2.1.0"))

            # Fail-closed symbol-loss guard: omitting existing createItem from extracted symbols MUST block
            prev_syms = [
                {"file": "src/service.ts", "kind": "function", "owner": "", "name": "fetchItems"},
                {"file": "src/service.ts", "kind": "function", "owner": "", "name": "createItem"},
            ]
            curr_omitted = [
                {"file": "src/service.ts", "kind": "function", "owner": "", "name": "fetchItems"},
            ]
            guard_block = cache.validate_symbol_preservation(root, prev_syms, curr_omitted)
            self.assertTrue(guard_block["blocked"])
            self.assertEqual(len(guard_block["still_present_omitted"]), 1)
            self.assertEqual(guard_block["still_present_omitted"][0]["name"], "createItem")

            # Verified deletion (symbol genuinely removed from source) -> allowed
            f_service.write_text("export function fetchItems() {\n  return [];\n}\n", encoding="utf-8")
            guard_ok = cache.validate_symbol_preservation(root, prev_syms, curr_omitted)
            self.assertFalse(guard_ok["blocked"])
            self.assertEqual(len(guard_ok["deleted"]), 1)
            self.assertEqual(guard_ok["deleted"][0]["name"], "createItem")

    def test_03_ssw_fa_003_infra_configs_and_ast_bridge_port(self) -> None:
        from fa_engine.analyzers.base import AnalyzerContext
        from fa_engine.analyzers.infra_configs import InfraConfigsAnalyzer
        from fa_engine.ast_bridge import (
            AstExtractionResult,
            RegexFallbackAstBridge,
            WebTreeSitterAstBridge,
            resolve_ast_bridge,
        )
        from fa_engine.discovery import discover_project

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".github" / "workflows").mkdir(parents=True)
            (root / "k8s").mkdir()
            (root / "infra").mkdir()
            (root / "db").mkdir()
            (root / "src").mkdir()

            (root / "Dockerfile").write_text("FROM node:22-alpine\nEXPOSE 3000\nUSER node\n", encoding="utf-8")
            (root / "docker-compose.yml").write_text(
                "services:\n"
                "  api:\n"
                "    build: .\n"
                "    depends_on:\n"
                "      - postgres\n"
                "  postgres:\n"
                "    image: postgres:16\n",
                encoding="utf-8",
            )
            (root / "db" / "schema.sql").write_text(
                "CREATE TABLE orders (id uuid PRIMARY KEY);\n"
                "CREATE VIEW active_orders AS SELECT * FROM orders;\n",
                encoding="utf-8",
            )
            (root / "openapi.json").write_text(
                json.dumps({"openapi": "3.1.0", "paths": {"/orders": {"get": {}}}}),
                encoding="utf-8",
            )
            (root / "infra" / "main.tf").write_text(
                'provider "aws" {}\nresource "aws_s3_bucket" "uploads" {}\nmodule "vpc" {}\n',
                encoding="utf-8",
            )
            (root / "k8s" / "deployment.yaml").write_text(
                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: orders-api\n",
                encoding="utf-8",
            )
            (root / ".github" / "workflows" / "ci.yml").write_text(
                "name: CI\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n",
                encoding="utf-8",
            )
            py_file = root / "src" / "orders.py"
            py_file.write_text("class OrderService:\n    def list_orders(self):\n        return []\n", encoding="utf-8")

            profile = discover_project(root)
            analyzer = InfraConfigsAnalyzer()
            applies, _ = analyzer.applies(profile)
            self.assertTrue(applies)

            res = analyzer.analyze(AnalyzerContext(profile=profile))
            summary = res.artifacts["infra_summary"]
            self.assertEqual(len(summary["dockerfiles"]), 1)
            self.assertIn("api", summary["compose_services"])
            self.assertIn("postgres", summary["compose_services"])
            self.assertIn("orders", summary["sql_objects"])
            self.assertEqual(len(summary["openapi_specs"]), 1)
            self.assertGreaterEqual(len(summary["terraform_blocks"]), 2)
            self.assertIn("Deployment:orders-api", summary["k8s_resources"])
            self.assertIn("CI", summary["workflows"])
            self.assertTrue(any(e.kind == "depends_on" for e in res.edges))

            # Opportunistic AstBridgePort: absent web-tree-sitter falls back cleanly to RegexFallbackAstBridge
            bridge_default = resolve_ast_bridge(root)
            self.assertIsInstance(bridge_default, RegexFallbackAstBridge)
            ext_default = bridge_default.extract_symbols(root, [py_file])
            self.assertEqual(ext_default.derivation, "syntax")
            sym_names = {s["name"] for s in ext_default.symbols}
            self.assertIn("OrderService", sym_names)
            self.assertIn("list_orders", sym_names)

            # When opportunistic WebTreeSitterAstBridge IS available (simulated seam), it takes precedence
            fake_wts = WebTreeSitterAstBridge(
                probe_fn=lambda _r: True,
                runner_fn=lambda _r, _files: AstExtractionResult(
                    backend="web-tree-sitter",
                    derivation="ast",
                    symbols=[{"file": "src/orders.py", "kind": "class", "owner": "", "name": "OrderService", "line": 1}],
                ),
            )
            chosen = resolve_ast_bridge(root, preferred=fake_wts)
            self.assertEqual(chosen.backend_name, "web-tree-sitter")
            ext_ast = chosen.extract_symbols(root, [py_file])
            self.assertEqual(ext_ast.derivation, "ast")
            self.assertEqual(ext_ast.symbols[0]["name"], "OrderService")


if __name__ == "__main__":
    unittest.main()
