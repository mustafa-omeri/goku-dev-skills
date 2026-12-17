#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Graph-First Yetenek Haritasi, fa_scan zincir onarimi, Mermaid Sequence ve Anti-Phantom-Done testleri."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FA_SCRIPTS = ROOT / ".agent" / "skills" / "feature-architect" / "scripts"
TS_SCRIPTS = ROOT / ".agent" / "skills" / "test-spec-generator" / "scripts"
VS_SCRIPTS = ROOT / ".agent" / "skills" / "verify-sprint" / "scripts"
VP_SCRIPTS = ROOT / ".agent" / "skills" / "verify-prd" / "scripts"
SR_SCRIPTS = ROOT / ".agent" / "skills" / "spec-reconciler" / "scripts"

for p in (FA_SCRIPTS, TS_SCRIPTS, VS_SCRIPTS, VP_SCRIPTS, SR_SCRIPTS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


class GraphCapabilityPipelineTests(unittest.TestCase):
    def test_fa_scan_connects_graph_chains_and_emits_mermaid_and_capability_map(self) -> None:
        import fa_scan  # noqa: E402
        import test_spec_scanner  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "package.json").write_text('{"name":"demo-app","dependencies":{"react":"18.0.0"}}', encoding="utf-8")
            (root / "PRODUCT.md").write_text("# Demo\n- FR-01: Item creation\n", encoding="utf-8")
            (root / "src" / "pages").mkdir(parents=True)
            (root / "src" / "components").mkdir(parents=True)
            (root / "src" / "server").mkdir(parents=True)
            (root / "supabase" / "migrations").mkdir(parents=True)

            (root / "src" / "App.tsx").write_text(
                "import { DashboardPage } from './pages/DashboardPage';\n"
                "export function App() {\n"
                "  return <Routes><Route path=\"/dashboard\" element={<RequireAuth roles={['ADMIN']}><DashboardPage /></RequireAuth>} /></Routes>;\n"
                "}\n",
                encoding="utf-8",
            )
            (root / "src" / "pages" / "DashboardPage.tsx").write_text(
                "import { useState } from 'react';\n"
                "import { ItemCreateModal } from '../components/ItemCreateModal';\n"
                "export function DashboardPage() {\n"
                "  const [open, setOpen] = useState(false);\n"
                "  return <div><button data-testid=\"btn-new-item\" onClick={() => setOpen(true)}>Yeni Kayit</button><ItemCreateModal open={open} /></div>;\n"
                "}\n",
                encoding="utf-8",
            )
            (root / "src" / "components" / "ItemCreateModal.tsx").write_text(
                "import { apiClient } from '../api';\n"
                "export function ItemCreateModal({ open }: { open: boolean }) {\n"
                "  const save = () => apiClient.post('/api/items', { title: 'x' });\n"
                "  return <ItemCreateDialog data-testid=\"modal-item\" open={open} onOpenChange={() => {}}><form onSubmit={save}><input name=\"title\" required minLength={3} /></form></ItemCreateDialog>;\n"
                "}\n",
                encoding="utf-8",
            )
            (root / "src" / "server" / "items.ts").write_text(
                "const ItemService = {};\n"
                "app.post('/api/items', (req, res) => res.json({ ok: true }));\n"
                "app.get('/api/audit', (req, res) => res.json([]));\n",
                encoding="utf-8",
            )
            (root / "supabase" / "migrations" / "001_init.sql").write_text(
                "CREATE TABLE items (id uuid PRIMARY KEY, title text NOT NULL);\n"
                "CREATE POLICY \"items_owner\" ON items FOR INSERT WITH CHECK (true);\n",
                encoding="utf-8",
            )

            snap, kg, app_map = fa_scan.run_scan_full(root)
            self.assertEqual(app_map["schemaVersion"], "app-map/graph@1")
            edge_kinds = {e.kind for e in kg.edges}
            self.assertIn("opens_modal", edge_kinds)
            self.assertIn("submits_form", edge_kinds)
            self.assertIn("requests", edge_kinds)
            self.assertIn("renders", edge_kinds)

            route_nodes = [n for n in app_map["nodes"] if n["type"] == "route" and n["path"] == "/dashboard"]
            self.assertTrue(route_nodes)
            self.assertIn("ADMIN", route_nodes[0]["allowedRoles"])
            self.assertTrue(any(n["type"] == "modal" for n in app_map["nodes"]))
            self.assertTrue(any(o["target"] == "GET /api/audit" for o in app_map["orphans"]))

            inv = test_spec_scanner.build_test_inventory(root)
            emitted = test_spec_scanner.emit_capability_artifacts(root, inv)
            self.assertTrue((root / "docs" / "app-map.graph.json").is_file())
            self.assertTrue((root / "docs" / "CAPABILITY_MAP.md").is_file())
            self.assertGreater(emitted["diagrams_generated"], 0)
            mmd_text = Path(emitted["diagram_files"][0]).read_text(encoding="utf-8")
            self.assertIn("sequenceDiagram", mmd_text)
            self.assertIn("autonumber", mmd_text)

    def test_check_test_spec_edge_coverage_and_happy_path_gate(self) -> None:
        import check_test_spec  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            graph_p = root / "app-map.graph.json"
            caps_dir = root / "specs" / "capabilities" / "workspace"
            caps_dir.mkdir(parents=True)

            graph_p.write_text(
                json.dumps(
                    {
                        "schemaVersion": "app-map/graph@1",
                        "nodes": [{"id": "page:/dashboard", "type": "route", "flowId": "WRK-01", "path": "/dashboard"}],
                        "edges": [
                            {
                                "id": "edge:create-item",
                                "flowId": "WRK-01",
                                "from": "page:/dashboard",
                                "api": {"method": "POST", "path": "/api/items"},
                                "outcomes": [{"condition": "ok", "httpStatus": 201}, {"condition": "err", "httpStatus": 422}],
                                "verificationStatus": "untested",
                            }
                        ],
                        "orphans": [],
                    }
                ),
                encoding="utf-8",
            )
            feat_p = caps_dir / "items.feature"
            # Happy-path only P0 -> must FAIL
            feat_p.write_text(
                "@p0\nFeature: Items\n  Scenario: Create\n    When user calls POST /api/items\n    Then status is 201\n",
                encoding="utf-8",
            )
            res_fail = check_test_spec.validate_capability_coverage(graph_p, specs_dir=root / "specs" / "capabilities")
            self.assertEqual(res_fail["status"], "FAIL")
            self.assertTrue(any(e["code"] == "E_HAPPY_PATH_ONLY" for e in res_fail["errors"]))

            # Add @edge-case + 422 -> must PASS
            feat_p.write_text(
                "@p0 @edge-case\nFeature: Items\n  Scenario: Create & Validate\n    When user calls POST /api/items\n    Then status is 201 or 422\n",
                encoding="utf-8",
            )
            res_pass = check_test_spec.validate_capability_coverage(graph_p, specs_dir=root / "specs" / "capabilities")
            self.assertEqual(res_pass["status"], "PASS")

    def test_sprint_auditor_capability_promotion_and_wip_limit(self) -> None:
        import sprint_auditor  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "docs" / "specs").mkdir(parents=True)
            (root / "specs" / "capabilities" / "auth").mkdir(parents=True)
            (root / "docs" / "CAPABILITY_MAP.md").write_text("# CAPABILITY_MAP\n", encoding="utf-8")
            (root / "docs" / "KULLANICI_TEST_REHBERI.md").write_text("# Rehber\n## 1. Giris\n1. Ac\n", encoding="utf-8")
            (root / "docs" / "specs" / "S1-01.feature").write_text(
                "Feature: Login\n  Scenario: Valid Login\n    Given user\n    When submits\n    Then logged in\n",
                encoding="utf-8",
            )
            (root / "KANBAN.md").write_text(
                "## Yapılıyor\n"
                "### S1-02: A\n### S1-03: B\n### S1-04: C\n### S1-05: D\n\n"
                "## Yapıldı\n"
                "### S1-01: Login\n| Alan | Deger |\n|---|---|\n| gherkin | `docs/specs/S1-01.feature` |\n| test | `Login adimini test et` |\n",
                encoding="utf-8",
            )
            res = sprint_auditor.audit_sprint(root)
            self.assertEqual(res["status"], "FAILED")
            issue_types = {i["type"] for f in res["findings"] for i in f["issues"]}
            self.assertIn("WIP_LIMIT_EXCEEDED", issue_types)
            self.assertIn("CAPABILITY_PROMOTION_MISSING", issue_types)

    def test_verify_prd_auditor_blocks_phantom_done_from_testunex_report(self) -> None:
        import verify_prd_auditor  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "PRODUCT.md").write_text("# Prod\n- FR-01: Create item\n", encoding="utf-8")
            (root / "HANDOFF.md").write_text("# Handoff\nFR-01\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "KULLANICI_TEST_REHBERI.md").write_text("# Rehber\n", encoding="utf-8")
            (root / ".testunex").mkdir()
            (root / ".testunex" / "testunex-report.json").write_text(
                json.dumps(
                    {
                        "schemaVersion": "2.0.0",
                        "prd_bridge": {
                            "capabilityVerdicts": [
                                {"flowId": "WRK-01", "status": "FAILED_FUNCTIONAL", "blockingDefectIds": ["FBLK-001"], "advisoryIds": []}
                            ]
                        },
                        "coverage_and_drift": {"uncoveredEdges": []},
                        "ui_ux_advisory": [],
                    }
                ),
                encoding="utf-8",
            )
            res = verify_prd_auditor.audit_prd(root)
            codes = {f["code"] for f in res["findings"]}
            self.assertIn("TESTUNEX_CAPABILITY_FAILED", codes)

    def test_reconcile_scanner_detects_http_method_mismatch(self) -> None:
        import reconcile_scanner  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            fe = root / "fe"
            be = root / "be"
            fe.mkdir()
            be.mkdir()
            (fe / "Items.tsx").write_text("axios.delete('/api/items');\n", encoding="utf-8")
            (be / "items.ts").write_text("app.get('/api/items', () => {});\n", encoding="utf-8")
            scanner = reconcile_scanner.ReconcileScanner(backend_path=be, frontend_path=fe, project_root=root)
            scanner.scan_backend()
            scanner.scan_frontend()
            scanner.cross_analyze()
            self.assertTrue(any(f.type == "CONTRACT_MISMATCH" for f in scanner.findings))

    def test_frontend_analyzer_avoids_arrow_prop_self_render_and_auth_false_positives(self) -> None:
        from fa_scan import run_scan  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "src" / "components").mkdir(parents=True)
            (root / "src" / "pages").mkdir(parents=True)
            (root / "src" / "components" / "ActionPanel.tsx").write_text(
                "interface ActionPanelProps {\n"
                "  items: { id: string }[];\n"
                "  onSelect?: (id: string) => void;\n"
                "  onClose?: () => void;\n"
                "}\n"
                "export function ActionPanel({ items, onSelect, onClose }: ActionPanelProps) {\n"
                "  return (\n"
                "    <div>\n"
                "      <InlineNotice />\n"
                "      <button onClick={() => onSelect?.(items[0].id)}>Pick</button>\n"
                "      <button onClick={onClose}>Close</button>\n"
                "    </div>\n"
                "  );\n"
                "}\n"
                "function InlineNotice() { return <p>OK</p>; }\n",
                encoding="utf-8",
            )
            (root / "src" / "pages" / "AuthSettingsPage.tsx").write_text(
                "import { useState } from 'react';\n"
                "import { useAuth } from '../hooks/useAuth';\n"
                "import { ActionPanel } from '../components/ActionPanel';\n"
                "export function AuthSettingsPage() {\n"
                "  const { signInWithPassword } = useAuth();\n"
                "  const [open, setOpen] = useState(true);\n"
                "  const handleSave = () => signInWithPassword('a@b.c', 'secret');\n"
                "  return (\n"
                "    <main>\n"
                "      <ActionPanel\n"
                "        items={[{ id: '1' }].filter((b) => b.id === '1')}\n"
                "        onSelect={(id) => console.log(id)}\n"
                "        onClose={() => setOpen(false)}\n"
                "      />\n"
                "      <button onClick={handleSave}>Save</button>\n"
                "    </main>\n"
                "  );\n"
                "}\n",
                encoding="utf-8",
            )
            snap = run_scan(root)
            codes = {f["code"] for f in snap["facts"]}
            self.assertNotIn("UNWIRED_ACTION_PROP", codes)
            self.assertNotIn("UNMOUNTED_COMPONENT", codes)
            self.assertNotIn("UI_WITHOUT_BACKEND", codes)

    def test_capability_map_gate_detects_stale_code_and_auto_syncs(self) -> None:
        import check_capability_map  # noqa: E402
        import test_spec_scanner  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "package.json").write_text('{"name": "cap-demo", "dependencies": {"react": "^18.0.0"}}\n', encoding="utf-8")
            (root / "src" / "pages").mkdir(parents=True)
            (root / "src" / "pages" / "ItemsPage.tsx").write_text(
                "export function ItemsPage() { return <button onClick={() => fetch('/api/items')}>Load</button>; }\n",
                encoding="utf-8",
            )
            (root / "src" / "App.tsx").write_text(
                "import { ItemsPage } from './pages/ItemsPage';\n"
                "export function App() { return <Routes><Route path='/items' element={<ItemsPage />} /></Routes>; }\n",
                encoding="utf-8",
            )
            inv = test_spec_scanner.build_test_inventory(root)
            emitted = test_spec_scanner.emit_capability_artifacts(root, inv)
            self.assertTrue(emitted["structure_hash"])

            res_ok = check_capability_map.verify_capability_map(root, check_code=True)
            self.assertEqual(res_ok["status"], "PASS", f"Expected PASS, got {res_ok}")

            # Add new route/endpoint without updating CAPABILITY_MAP -> MUST catch E3_STALE_AGAINST_CODE
            (root / "src" / "pages" / "OrdersPage.tsx").write_text(
                "export function OrdersPage() { return <button onClick={() => fetch('/api/orders', { method: 'POST' })}>Order</button>; }\n",
                encoding="utf-8",
            )
            (root / "src" / "App.tsx").write_text(
                "import { ItemsPage } from './pages/ItemsPage';\n"
                "import { OrdersPage } from './pages/OrdersPage';\n"
                "export function App() { return <Routes><Route path='/items' element={<ItemsPage />} /><Route path='/orders' element={<OrdersPage />} /></Routes>; }\n",
                encoding="utf-8",
            )
            res_stale = check_capability_map.verify_capability_map(root, check_code=True)
            self.assertEqual(res_stale["status"], "FAIL")
            self.assertIn("E3_STALE_AGAINST_CODE", {e["code"] for e in res_stale["errors"]})

            # --sync heals automatically
            res_healed = check_capability_map.verify_capability_map(root, check_code=True, auto_sync=True)
            self.assertEqual(res_healed["status"], "PASS")
            self.assertTrue(res_healed["synced"])

    def test_verify_prd_stage0_creates_missing_prd_and_syncs_existing_prd(self) -> None:
        import verify_prd_auditor  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "package.json").write_text('{"name": "auto-prd-demo", "dependencies": {"react": "^18.0.0"}}\n', encoding="utf-8")
            (root / "PROJECT_BRIEF.md").write_text(
                "---\ntitle: AutoPrdDemo\nslug: auto-prd-demo\nprimary_language: tr\ndescription: Demo app\n---\n",
                encoding="utf-8",
            )
            (root / "src" / "pages").mkdir(parents=True)
            (root / "src" / "pages" / "HomePage.tsx").write_text(
                "export function HomePage() { return <div>Home</div>; }\n",
                encoding="utf-8",
            )
            (root / "src" / "pages" / "HomePage.test.tsx").write_text(
                "test('renders', () => {});\n",
                encoding="utf-8",
            )
            (root / "src" / "App.tsx").write_text(
                "import { HomePage } from './pages/HomePage';\n"
                "export function App() { return <Routes><Route path='/home' element={<HomePage />} /></Routes>; }\n",
                encoding="utf-8",
            )

            # No PRD exists -> --sync-prd Stage 0 creates PRODUCT.md + CAPABILITY_MAP.md
            res1 = verify_prd_auditor.audit_prd(root, sync_prd=True)
            self.assertEqual(res1["prd_preflight"]["action"], "CREATED")
            self.assertTrue((root / "PRODUCT.md").is_file())
            self.assertTrue((root / "docs" / "CAPABILITY_MAP.md").is_file())
            prod_txt = (root / "PRODUCT.md").read_text(encoding="utf-8")
            self.assertIn("/home", prod_txt)

            # Add new route /reports -> Stage 0 syncs existing PRODUCT.md automatically
            (root / "src" / "pages" / "ReportsPage.tsx").write_text(
                "export function ReportsPage() { return <div>Reports</div>; }\n",
                encoding="utf-8",
            )
            (root / "src" / "App.tsx").write_text(
                "import { HomePage } from './pages/HomePage';\n"
                "import { ReportsPage } from './pages/ReportsPage';\n"
                "export function App() { return <Routes><Route path='/home' element={<HomePage />} /><Route path='/reports' element={<ReportsPage />} /></Routes>; }\n",
                encoding="utf-8",
            )
            res2 = verify_prd_auditor.audit_prd(root, sync_prd=True)
            self.assertEqual(res2["prd_preflight"]["action"], "SYNCED")
            updated_txt = (root / "PRODUCT.md").read_text(encoding="utf-8")
            self.assertIn("/reports", updated_txt)
            self.assertIn("AUTO-PRD-SYNC:BEGIN", updated_txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
