#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Feature Architect v2 — Context-Aware Review Unit Partitioner & Hat Activation (`review_units.py`).

Partitions the Canonical Knowledge Graph (`knowledge-graph.json`) into logical review units
(by route/module/journey) and computes Round 0 specialist hat activation (`lead`, `support`, `skip`)
so hats only review units relevant to their domain and authority boundary.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


ALL_HATS = (
    "snr-product-owner",
    "snr-software-architect",
    "principal-ui-ux-specialist",
    "snr-seo-specialist",
    "snr-growth-marketing",
    "snr-qa-security-auditor",
)

HAT_PACKET_FILENAMES = {
    "snr-product-owner": "01-snr-product-owner-packet.json",
    "snr-software-architect": "02-snr-software-architect-packet.json",
    "principal-ui-ux-specialist": "03-principal-ui-ux-specialist-packet.json",
    "snr-seo-specialist": "04-snr-seo-specialist-packet.json",
    "snr-growth-marketing": "05-snr-growth-marketing-packet.json",
    "snr-qa-security-auditor": "06-snr-qa-security-auditor-packet.json",
}

HAT_CATEGORY_MAP = {
    "snr-product-owner": {"PRODUCT", "STUB_PAGE", "CORE_MODULE_GAP", "BROKEN_ROUTE"},
    "snr-software-architect": {"ARCHITECTURE", "ORPHAN_API_DB", "BROKEN_ROUTE", "PERFORMANCE"},
    "principal-ui-ux-specialist": {"UI_UX", "STUB_PAGE", "BROKEN_ROUTE"},
    "snr-seo-specialist": {"SEO", "PERFORMANCE", "BROKEN_ROUTE"},
    "snr-growth-marketing": {"GROWTH", "PRODUCT", "STUB_PAGE", "SEO"},
    "snr-qa-security-auditor": {"SECURITY", "QA", "ORPHAN_API_DB", "ARCHITECTURE", "PERFORMANCE"},
}

V11_WEB_PERF_CODES = {"BUNDLE_BUDGET_RISK", "EAGER_SUBROUTER_BUNDLE", "BROKEN_ROUTE"}
HOTSPOT_HATS = {"snr-product-owner", "snr-software-architect", "snr-qa-security-auditor"}
WAIVER_HATS = {"snr-software-architect", "snr-qa-security-auditor"}


def build_hat_packets(
    kg_data: dict[str, Any],
    snapshot_data: dict[str, Any] | None = None,
    waivers_doc: dict[str, Any] | None = None,
    *,
    is_public_surface: bool = False,
) -> dict[str, Any]:
    """Build 6 context-lean specialist hat input packets obeying V8 Zero-Drop and V11 SEO shields."""
    units = partition(kg_data, is_public_surface=is_public_surface)
    all_facts = list((snapshot_data or {}).get("facts", [])) if isinstance(snapshot_data, dict) else []
    has_v11_web_perf = any(
        isinstance(f, dict) and str(f.get("code") or "") in V11_WEB_PERF_CODES for f in all_facts
    )
    raw_snapshot_bytes = (
        len(json.dumps(snapshot_data, ensure_ascii=False).encode("utf-8")) if isinstance(snapshot_data, dict) else 0
    )

    ev_sum = (snapshot_data or {}).get("evolutionary_summary") if isinstance(snapshot_data, dict) else None
    ev_compact = (
        {
            "window_used": ev_sum.get("window_used"),
            "hotspots_top10": list(ev_sum.get("hotspots_top10") or [])[:10],
            "temporal_couplings": list(ev_sum.get("temporal_couplings") or [])[:10],
        }
        if isinstance(ev_sum, dict)
        else None
    )

    waiver_summary: list[dict[str, str]] = []
    if isinstance(waivers_doc, dict) and isinstance(waivers_doc.get("waivers"), list):
        for w in waivers_doc["waivers"]:
            if isinstance(w, dict) and w.get("status", "accepted") == "accepted":
                waiver_summary.append(
                    {
                        "finding_id": str(w.get("finding_id") or ""),
                        "fingerprint": str(w.get("fingerprint") or ""),
                        "expires_at": str(w.get("expires_at") or ""),
                    }
                )

    packets: dict[str, dict[str, Any]] = {}
    manifest_entries: list[dict[str, Any]] = []

    for hat in ALL_HATS:
        fname = HAT_PACKET_FILENAMES[hat]
        active_units = [u for u in units if u["hat_activation"].get(hat, "skip") != "skip"]
        not_applicable_hint = len(active_units) == 0
        # V11 Shield: never hint SEO to skip when Web Performance/Bundle/Route defects exist
        if hat == "snr-seo-specialist" and has_v11_web_perf:
            not_applicable_hint = False

        allowed_cats = HAT_CATEGORY_MAP[hat]
        hat_facts: list[dict[str, Any]] = []
        if not not_applicable_hint:
            for f in all_facts:
                if not isinstance(f, dict):
                    continue
                cat = str(f.get("category") or "").upper()
                sev = str(f.get("severity") or "").upper()
                code = str(f.get("code") or "")
                # V8 Zero-Drop: preserve ALL CRITICAL facts for active hats
                if sev == "CRITICAL" or cat in allowed_cats or (hat == "snr-seo-specialist" and code in V11_WEB_PERF_CODES):
                    hat_facts.append(f)

        packet: dict[str, Any] = {
            "schema": "feature-architect/hat-packet@1",
            "agent_id": hat,
            "not_applicable_hint": not_applicable_hint,
            "units": [
                {
                    "unit_id": u["unit_id"],
                    "title": u["title"],
                    "surface": u["surface"],
                    "role": u["hat_activation"].get(hat, "skip"),
                    "node_count": len(u.get("node_ids", [])),
                }
                for u in active_units
            ],
            "facts": hat_facts,
        }
        if ev_compact is not None and hat in HOTSPOT_HATS:
            packet["evolutionary_context"] = ev_compact
        if waiver_summary and hat in WAIVER_HATS:
            packet["active_waivers"] = waiver_summary

        pkt_bytes = len(json.dumps(packet, ensure_ascii=False).encode("utf-8"))
        reduction_pct = (
            round(max(0.0, (1.0 - (pkt_bytes / raw_snapshot_bytes)) * 100.0), 1)
            if raw_snapshot_bytes > 0
            else 0.0
        )
        packets[fname] = packet
        manifest_entries.append(
            {
                "agent_id": hat,
                "filename": fname,
                "packet_bytes": pkt_bytes,
                "reduction_pct": reduction_pct,
                "facts_included": len(hat_facts),
                "units_count": len(active_units),
                "not_applicable_hint": not_applicable_hint,
            }
        )

    return {
        "manifest": {
            "schema": "feature-architect/packets-manifest@1",
            "raw_snapshot_bytes": raw_snapshot_bytes,
            "packets": manifest_entries,
        },
        "packets": packets,
    }


def partition(kg_data: dict[str, Any], *, is_public_surface: bool = False) -> list[dict[str, Any]]:
    """Partition Knowledge Graph nodes into logical review units with Round 0 hat activations."""
    nodes = kg_data.get("nodes", []) if isinstance(kg_data, dict) else []
    edges = kg_data.get("edges", []) if isinstance(kg_data, dict) else []

    routes = [n for n in nodes if isinstance(n, dict) and n.get("kind") == "Route"]
    units: list[dict[str, Any]] = []

    if not routes:
        # Backend-only / CLI / library fallback unit
        units.append(
            {
                "unit_id": "unit:core-system",
                "title": "Core System & Service Architecture",
                "surface": "public" if is_public_surface else "internal",
                "node_ids": [str(n.get("id")) for n in nodes if isinstance(n, dict) and n.get("id")],
                "hat_activation": {
                    "snr-product-owner": "lead",
                    "snr-software-architect": "lead",
                    "principal-ui-ux-specialist": "support" if any(n.get("kind") == "Component" for n in nodes) else "skip",
                    "snr-seo-specialist": "lead" if is_public_surface else "skip",
                    "snr-growth-marketing": "support" if is_public_surface else "skip",
                    "snr-qa-security-auditor": "lead",
                },
            }
        )
        return units

    adj: dict[str, list[str]] = {}
    for e in edges:
        if isinstance(e, dict):
            s = str(e.get("source", ""))
            t = str(e.get("target", ""))
            if s and t:
                adj.setdefault(s, []).append(t)

    for r in routes:
        rid = str(r.get("id", ""))
        rname = str(r.get("name", rid))
        is_pub = is_public_surface or any(
            k in rname.lower() for k in ("landing", "login", "register", "public", "pricing", "blog")
        )
        # Collect 2-hop neighborhood
        unit_nodes = {rid}
        for n1 in adj.get(rid, []):
            unit_nodes.add(n1)
            for n2 in adj.get(n1, []):
                unit_nodes.add(n2)

        units.append(
            {
                "unit_id": f"unit:{rname}",
                "title": f"Route Journey {rname}",
                "surface": "public" if is_pub else "authenticated",
                "node_ids": sorted(unit_nodes),
                "hat_activation": {
                    "snr-product-owner": "lead",
                    "snr-software-architect": "lead",
                    "principal-ui-ux-specialist": "lead",
                    "snr-seo-specialist": "lead" if is_pub else "skip",
                    "snr-growth-marketing": "lead" if is_pub else "support",
                    "snr-qa-security-auditor": "lead",
                },
            }
        )

    return units


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Feature Architect v2 — Review Unit Partitioner & Hat Packet Builder")
    parser.add_argument("--kg", required=True, help="Path to knowledge-graph.json")
    parser.add_argument("--snapshot", default="", help="Optional context-snapshot.json path for packet emission")
    parser.add_argument("--waivers", default="", help="Optional council-waivers.json path for packet emission")
    parser.add_argument("--emit-packets", default="", help="Directory to emit 01..06-*-packet.json and packets-manifest.json")
    parser.add_argument("--public", action="store_true", help="Treat root surface as public web")
    parser.add_argument("--output", help="Optional output JSON path")
    args = parser.parse_args(argv)

    kg_path = Path(args.kg)
    if not kg_path.is_file():
        print(f"[ERROR] Knowledge graph file not found: {kg_path}", file=sys.stderr)
        return 1

    kg_data = json.loads(kg_path.read_text(encoding="utf-8"))

    if args.emit_packets:
        snap_data = json.loads(Path(args.snapshot).read_text(encoding="utf-8")) if args.snapshot else None
        waivers_doc = json.loads(Path(args.waivers).read_text(encoding="utf-8")) if args.waivers else None
        bundle = build_hat_packets(
            kg_data,
            snapshot_data=snap_data,
            waivers_doc=waivers_doc,
            is_public_surface=args.public,
        )
        out_dir = Path(args.emit_packets)
        out_dir.mkdir(parents=True, exist_ok=True)
        for fname, pkt in bundle["packets"].items():
            (out_dir / fname).write_text(json.dumps(pkt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out_dir / "packets-manifest.json").write_text(
            json.dumps(bundle["manifest"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return 0

    units = partition(kg_data, is_public_surface=args.public)
    out = json.dumps({"schema": "feature-architect/review-units@1", "units": units}, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(out, encoding="utf-8")
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
