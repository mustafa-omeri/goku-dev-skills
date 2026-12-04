#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD seam tests for Supabase BaaS & Client-View/RPC/Outbox/Role/Flag parity analyzer."""
from __future__ import annotations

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
FA_SCRIPTS = REPO_ROOT / ".agent" / "skills" / "feature-architect" / "scripts"
if str(FA_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(FA_SCRIPTS))

import fa_scan  # noqa: E402


def _create_kalansure_like_broken_repo(root: Path) -> None:
    """Create a synthetic Supabase + React repo exhibiting the exact KalanSüre silent disconnects."""
    (root / "package.json").write_text(
        '{"name": "mini-ks", "dependencies": {"react": "^18.0.0", "@supabase/supabase-js": "^2.45.0"}}\n',
        encoding="utf-8",
    )
    mig_dir = root / "supabase" / "migrations"
    mig_dir.mkdir(parents=True)

    # 063 old view vs 069 v1 view with new columns
    (mig_dir / "063_v_published.sql").write_text(
        "CREATE OR REPLACE VIEW public.v_published AS\n"
        "SELECT id, slug, title FROM public.contents;\n",
        encoding="utf-8",
    )
    (mig_dir / "066_validate_content.sql").write_text(
        "CREATE OR REPLACE FUNCTION public.validate_content_attrs() RETURNS trigger AS $$\n"
        "BEGIN\n"
        "  IF NEW.content_type = 'exam' AND NEW.attributes->>'exam_body' IS NULL THEN\n"
        "    RAISE EXCEPTION 'exam_body required';\n"
        "  END IF;\n"
        "  IF NEW.content_type = 'concert' AND NEW.attributes->>'venue_name' IS NULL THEN\n"
        "    RAISE EXCEPTION 'venue_name required';\n"
        "  END IF;\n"
        "  RETURN NEW;\n"
        "END;\n"
        "$$ LANGUAGE plpgsql;\n",
        encoding="utf-8",
    )
    (mig_dir / "067_platform_outbox.sql").write_text(
        "CREATE TABLE platform.outbox_events (id uuid primary key, event_type text);\n"
        "CREATE OR REPLACE FUNCTION public.approve_content(p_id uuid) RETURNS void AS $$\n"
        "BEGIN\n"
        "  INSERT INTO platform.outbox_events (id, event_type) VALUES (p_id, 'approved');\n"
        "END;\n"
        "$$ LANGUAGE plpgsql;\n",
        encoding="utf-8",
    )
    (mig_dir / "069_v1_views.sql").write_text(
        "CREATE OR REPLACE VIEW public.v1_published AS\n"
        "SELECT id, slug, title, content_type, attributes, event_status FROM public.contents;\n",
        encoding="utf-8",
    )
    (mig_dir / "083_flags_and_partner.sql").write_text(
        "CREATE TYPE public.app_role AS ENUM ('admin', 'content_provider', 'partner_admin', 'partner_editor');\n"
        "CREATE OR REPLACE FUNCTION public.fn_flag(p_key text) RETURNS boolean AS $$\n"
        "BEGIN RETURN false; END;\n"
        "$$ LANGUAGE plpgsql;\n"
        "CREATE OR REPLACE FUNCTION public.assign_partner_package(p_id uuid) RETURNS void AS $$\n"
        "BEGIN\n"
        "  IF NOT public.fn_flag('billing_ready') THEN RAISE EXCEPTION 'flag disabled'; END IF;\n"
        "END;\n"
        "$$ LANGUAGE plpgsql;\n",
        encoding="utf-8",
    )
    # 084 claim_gift_item without auth.uid() / ownership check & without fn_flag
    (mig_dir / "084_personal_gifts.sql").write_text(
        "CREATE OR REPLACE FUNCTION public.claim_gift_item(p_gift_id uuid) RETURNS void\n"
        "LANGUAGE plpgsql SECURITY DEFINER AS $$\n"
        "BEGIN\n"
        "  UPDATE public.gift_items SET claimed = true WHERE id = p_gift_id;\n"
        "END;\n"
        "$$;\n",
        encoding="utf-8",
    )
    # 085 trigger regression: drops exam/concert RAISE EXCEPTION branches
    (mig_dir / "085_validate_content_v2.sql").write_text(
        "CREATE OR REPLACE FUNCTION public.validate_content_attrs() RETURNS trigger AS $$\n"
        "BEGIN\n"
        "  RETURN NEW;\n"
        "END;\n"
        "$$ LANGUAGE plpgsql;\n",
        encoding="utf-8",
    )

    # Edge function that does NOT consume outbox_events
    fn_dir = root / "supabase" / "functions" / "webhook-dispatcher"
    fn_dir.mkdir(parents=True)
    (fn_dir / "index.ts").write_text(
        "Deno.serve(async (req) => {\n"
        "  const body = await req.json();\n"
        "  return new Response(JSON.stringify({ ok: true, body }));\n"
        "});\n",
        encoding="utf-8",
    )

    # Frontend: reads stale v_published, selects missing columns, drops partner_admin in mapRoleRow, calls claim_gift_item
    src_content = root / "src" / "features" / "content"
    src_content.mkdir(parents=True)
    (src_content / "api.ts").write_text(
        "import { supabase } from '../../lib/supabase';\n"
        "export async function fetchContent(slug: string) {\n"
        "  return supabase.from('v_published').select('id, slug, title, content_type, attributes').eq('slug', slug);\n"
        "}\n"
        "export async function claimGift(id: string) {\n"
        "  return supabase.rpc('claim_gift_item', { p_gift_id: id });\n"
        "}\n",
        encoding="utf-8",
    )

    src_auth = root / "src" / "features" / "auth"
    src_auth.mkdir(parents=True)
    (src_auth / "api.ts").write_text(
        "export function mapRoleRow(role: string) {\n"
        "  if (role === 'admin' || role === 'content_provider') return role;\n"
        "  return null;\n"
        "}\n",
        encoding="utf-8",
    )

    src_pages = root / "src" / "pages"
    src_pages.mkdir(parents=True)
    (src_pages / "HomePage.tsx").write_text(
        "export function HomePage() { return <div>Home</div>; }\n",
        encoding="utf-8",
    )
    src_comp = root / "src" / "components"
    src_comp.mkdir(parents=True)
    (src_comp / "ConsentSettingsCard.tsx").write_text(
        "export function ConsentSettingsCard() { return <div>Consent</div>; }\n",
        encoding="utf-8",
    )
    (root / "src" / "App.tsx").write_text(
        "import { Route, Routes } from 'react-router-dom';\n"
        "import { HomePage } from './pages/HomePage';\n"
        "const PARTNER_ROLES = ['partner_admin', 'partner_editor'];\n"
        "export function App() {\n"
        "  return <Routes><Route path='/' element={<HomePage />} /></Routes>;\n"
        "}\n",
        encoding="utf-8",
    )

    # Superuser RLS check script illusion
    scripts_dir = root / "scripts"
    scripts_dir.mkdir(parents=True)
    (scripts_dir / "partner-check.mjs").write_text(
        "import pg from 'pg';\n"
        "const client = new pg.Client({ connectionString: process.env.DATABASE_URL, user: 'postgres' });\n"
        "// tests partner RLS directly as postgres superuser\n"
        "await client.query('SELECT * FROM partner_offers');\n",
        encoding="utf-8",
    )


class SupabaseBaasAnalyzerTests(unittest.TestCase):
    def test_detects_all_kalansure_silent_disconnects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_kalansure_like_broken_repo(root)
            snap, kg = fa_scan.run_scan_with_graph(root)
            codes = {f["code"] for f in snap.get("facts", [])}

            self.assertIn("STALE_VIEW_REFERENCE", codes)
            self.assertIn("VIEW_COLUMN_MISMATCH", codes)
            self.assertIn("RPC_AUTH_OWNERSHIP_GAP", codes)
            self.assertIn("RPC_FLAG_GUARD_MISSING", codes)
            self.assertIn("ORPHAN_EVENT_PRODUCER", codes)
            self.assertIn("ROLE_MAPPER_DRIFT", codes)
            self.assertIn("TRIGGER_REGRESSION_RISK", codes)
            self.assertIn("RLS_SUPERUSER_TEST_ILLUSION", codes)
            self.assertIn("UNMOUNTED_COMPONENT", codes)

            # Edge function discovered as endpoint in KG
            ep_names = {n.name for n in kg.nodes.values() if n.kind == "Endpoint"}
            self.assertTrue(any("webhook-dispatcher" in n for n in ep_names), f"Missing edge function in {ep_names}")

    def test_clean_supabase_repo_emits_zero_critical_disconnects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                '{"name": "clean-ks", "dependencies": {"react": "^18.0.0", "@supabase/supabase-js": "^2.45.0"}}\n',
                encoding="utf-8",
            )
            mig_dir = root / "supabase" / "migrations"
            mig_dir.mkdir(parents=True)
            (mig_dir / "001_init.sql").write_text(
                "CREATE TYPE public.app_role AS ENUM ('admin', 'partner_admin');\n"
                "CREATE OR REPLACE VIEW public.v1_published AS SELECT id, slug, title FROM public.contents;\n"
                "CREATE OR REPLACE FUNCTION public.fn_flag(p_key text) RETURNS boolean AS $$ BEGIN RETURN true; END; $$ LANGUAGE plpgsql;\n"
                "CREATE OR REPLACE FUNCTION public.claim_gift_item(p_gift_id uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER AS $$\n"
                "BEGIN\n"
                "  IF NOT public.fn_flag('personal_gifts') THEN RAISE EXCEPTION 'disabled'; END IF;\n"
                "  IF auth.uid() IS NULL THEN RAISE EXCEPTION 'unauthorized'; END IF;\n"
                "  UPDATE public.gift_items SET claimed = true WHERE id = p_gift_id AND owner_id = auth.uid();\n"
                "END;\n"
                "$$;\n",
                encoding="utf-8",
            )
            src = root / "src"
            src.mkdir(parents=True)
            (src / "api.ts").write_text(
                "export async function load() { return supabase.from('v1_published').select('id, slug, title'); }\n"
                "export async function claim(id: string) { return supabase.rpc('claim_gift_item', { p_gift_id: id }); }\n"
                "export function mapRoleRow(role: string) {\n"
                "  if (role === 'admin' || role === 'partner_admin') return role;\n"
                "  return null;\n"
                "}\n",
                encoding="utf-8",
            )
            (src / "HomePage.tsx").write_text("export function HomePage() { return <div>OK</div>; }\n", encoding="utf-8")
            (src / "App.tsx").write_text(
                "import { HomePage } from './HomePage';\n"
                "export function App() { return <Routes><Route path='/' element={<HomePage />} /></Routes>; }\n",
                encoding="utf-8",
            )

            snap, _ = fa_scan.run_scan_with_graph(root)
            bad_codes = {
                "STALE_VIEW_REFERENCE",
                "VIEW_COLUMN_MISMATCH",
                "RPC_AUTH_OWNERSHIP_GAP",
                "RPC_FLAG_GUARD_MISSING",
                "ORPHAN_EVENT_PRODUCER",
                "ROLE_MAPPER_DRIFT",
                "TRIGGER_REGRESSION_RISK",
                "RLS_SUPERUSER_TEST_ILLUSION",
                "UNMOUNTED_COMPONENT",
            }
            found = {f["code"] for f in snap.get("facts", [])} & bad_codes
            self.assertEqual(found, set(), f"Unexpected false positives: {found}")


if __name__ == "__main__":
    unittest.main()
