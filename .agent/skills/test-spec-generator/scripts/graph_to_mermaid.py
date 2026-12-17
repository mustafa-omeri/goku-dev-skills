#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic Graph IR (`app-map.graph.json`) -> Mermaid Sequence Diagram (`docs/diagrams/<flow_id>.mmd`) compiler.

Zero LLM cost: every flowId in `app-map/graph@1` is compiled into an auditable
Mermaid `sequenceDiagram` covering happy path, negative validation, modal ESC/reset,
double-submit guard, and hard-reload persistence.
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


def _safe_alias(raw: str) -> str:
    cleaned = "".join(ch if ch.isalnum() else "_" for ch in raw).strip("_")
    return cleaned or "Node"


def compile_flow_to_mermaid(flow_id: str, graph: dict[str, Any]) -> str:
    """Compile a single `flowId` subgraph from `app-map.graph.json` into Mermaid `sequenceDiagram`."""
    nodes_by_id = {n["id"]: n for n in graph.get("nodes", []) if isinstance(n, dict) and "id" in n}
    flow_edges = [e for e in graph.get("edges", []) if e.get("flowId") == flow_id]
    if not flow_edges:
        # Fallback: include edges touching any node assigned to this flowId
        flow_node_ids = {n["id"] for n in graph.get("nodes", []) if n.get("flowId") == flow_id}
        flow_edges = [
            e
            for e in graph.get("edges", [])
            if e.get("from") in flow_node_ids or e.get("to") in flow_node_ids
        ]

    has_modal = any(
        e.get("edgeType") in {"open_modal", "close_modal"}
        or (nodes_by_id.get(e.get("to", ""), {}).get("type") == "modal")
        for e in flow_edges
    )
    has_api = any(bool(e.get("api")) or e.get("edgeType") == "logout_chain" for e in flow_edges)
    has_persistence = any(
        any(bool(o.get("persistenceCheck")) for o in (e.get("outcomes") or []))
        for e in flow_edges
    ) or any(bool(e.get("postChecks")) for e in flow_edges)

    lines: list[str] = [
        f"%% Auto-generated from app-map.graph.json for {flow_id} (Zero-LLM deterministic projection)",
        "sequenceDiagram",
        "    autonumber",
        "    actor User as Kullanici (UAT)",
        "    participant UI as Web UI",
    ]
    if has_modal:
        lines.append("    participant Modal as Modal / Dialog")
    if has_api:
        lines.append("    participant API as Backend API")
    if has_persistence:
        lines.append("    participant DB as Persistence / Session")

    lines.append("")
    if not flow_edges:
        route_nodes = [n for n in graph.get("nodes", []) if n.get("flowId") == flow_id]
        path_label = route_nodes[0].get("path", "/") if route_nodes else "/"
        lines.append(f"    User->>UI: Ziyaret et {path_label}")
        lines.append("    UI-->>User: Loading -> Populated / Empty / Error durumlari")
        return "\n".join(lines) + "\n"

    for edge in flow_edges:
        etype = edge.get("edgeType", "navigate")
        trig = edge.get("trigger") or {}
        trig_label = trig.get("label") or trig.get("selector") or etype
        src_node = nodes_by_id.get(edge.get("from", ""), {})
        dst_node = nodes_by_id.get(edge.get("to", ""), {})
        src_part = "Modal" if (has_modal and src_node.get("type") == "modal") else "UI"

        if etype == "open_modal":
            m_title = dst_node.get("title") or dst_node.get("id") or "Modal"
            lines.append(f"    User->>{src_part}: Tikla [{trig_label}]")
            lines.append(f"    {src_part}->>Modal: {m_title} ac (temiz form state)")
            lines.append("    alt ESC veya Disa Tiklama (Modal Lifecycle)")
            lines.append("        User->>Modal: Escape / Backdrop tikla")
            lines.append("        Modal-->>UI: Kapan ve taslak state sifirla")
            lines.append("    end")
            continue

        if etype == "logout_chain":
            api_info = edge.get("api") or {"method": "POST", "path": "/api/auth/logout"}
            lines.append(f"    User->>UI: Logout baslat [{trig_label}]")
            lines.append(f"    UI->>API: {api_info.get('method', 'POST')} {api_info.get('path', '/api/auth/logout')}")
            if has_persistence:
                lines.append("    API->>DB: Sunucu oturumunu iptal et (revoked)")
                lines.append("    DB-->>API: Oturum 0 aktif")
            lines.append("    API-->>UI: 200/204 + /login yonlendir")
            lines.append("    Note over UI,API: Token Replay (eski token -> 401) + goBack() engeli")
            continue

        api_info = edge.get("api")
        if api_info:
            method = api_info.get("method", "GET")
            ep_path = api_info.get("path", "/")
            guards = edge.get("guards") or []
            lines.append(f"    User->>{src_part}: Aksiyon [{trig_label}]")
            if "prevent_double_submit" in guards:
                lines.append(f"    {src_part}->>{src_part}: Butonu kilitle (1 istek garantisi)")
            lines.append(f"    {src_part}->>API: {method} {ep_path}")
            outcomes = edge.get("outcomes") or []
            if len(outcomes) > 1:
                for idx, out in enumerate(outcomes):
                    kw = "alt" if idx == 0 else "else"
                    cond = out.get("condition", f"outcome_{idx}")
                    status = out.get("httpStatus", 200)
                    lines.append(f"    {kw} {cond} (HTTP {status})")
                    if out.get("persistenceCheck") and has_persistence:
                        pc = out["persistenceCheck"]
                        lines.append("        API->>DB: Kalici yazim / state guncelle")
                        lines.append("        DB-->>API: OK")
                        lines.append(f"        API-->>{src_part}: {status}")
                        if pc.get("hardReload"):
                            lines.append(f"        User->>UI: Hard Reload (F5) + {pc.get('readBackApi', 'GET read-back')}")
                            lines.append("        UI-->>User: Kalici veri dogrulandi")
                    else:
                        sigs = ", ".join(out.get("expectedSignals") or [f"HTTP {status}"])
                        lines.append(f"        API-->>{src_part}: {status} ({sigs})")
                lines.append("    end")
            else:
                status = outcomes[0].get("httpStatus", 200) if outcomes else 200
                lines.append(f"    API-->>{src_part}: HTTP {status}")
        else:
            lines.append(f"    User->>{src_part}: Etkilesim [{trig_label}]")
            lines.append(f"    {src_part}-->>User: DOM/URL/Network/Storage yaniti")

    return "\n".join(lines) + "\n"


def generate_all_diagrams(graph_path: Path | str, out_dir: Path | str) -> dict[str, Any]:
    """Compile every `flowId` in `app-map.graph.json` into `<out_dir>/<flow_id>.mmd`."""
    gp = Path(graph_path)
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    graph = json.loads(gp.read_text(encoding="utf-8"))

    flow_ids = sorted(
        {
            str(item["flowId"])
            for item in [*graph.get("nodes", []), *graph.get("edges", [])]
            if isinstance(item, dict) and item.get("flowId")
        }
    )
    written: list[str] = []
    for fid in flow_ids:
        mmd = compile_flow_to_mermaid(fid, graph)
        target = out_p / f"{fid}.mmd"
        target.write_text(mmd, encoding="utf-8")
        written.append(target.as_posix())
    return {"flow_count": len(flow_ids), "flows": flow_ids, "files": written}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="app-map.graph.json -> Mermaid Sequence Diagrams")
    parser.add_argument("--graph", default="docs/app-map.graph.json", help="Graph IR JSON dosyasi")
    parser.add_argument("--out-dir", default="docs/diagrams", help="Mermaid .mmd cikti klasoru")
    parser.add_argument("--json", action="store_true", help="JSON ozet bas")
    args = parser.parse_args(argv)

    res = generate_all_diagrams(args.graph, args.out_dir)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"[OK] Generated {res['flow_count']} Mermaid sequence diagram(s) -> {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
