# -*- coding: utf-8 -*-
"""Canonical Project Knowledge Graph builder and deterministic query engine (`graph.py`)."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json

from .analyzers.base import AnalyzerResult
from .model import KG_SCHEMA_VERSION, Edge, EvidenceRef, Fact, Node, ProjectProfile


@dataclass
class KnowledgeGraph:
    nodes: dict[str, Node] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)
    _adj: dict[str, list[Edge]] = field(default_factory=dict)
    _rev_adj: dict[str, list[Edge]] = field(default_factory=dict)

    def add_node(self, node: Node) -> None:
        if node.id not in self.nodes:
            self.nodes[node.id] = node
        else:
            existing = self.nodes[node.id]
            merged_attrs = {**existing.attrs, **node.attrs}
            existing.attrs = merged_attrs
            if not existing.file and node.file:
                existing.file = node.file
                existing.line = node.line

    def add_edge(self, edge: Edge) -> None:
        key = (edge.source, edge.target, edge.kind, edge.unresolved)
        for ex in self.edges:
            if (ex.source, ex.target, ex.kind, ex.unresolved) == key:
                return
        self.edges.append(edge)
        self._adj.setdefault(edge.source, []).append(edge)
        self._rev_adj.setdefault(edge.target, []).append(edge)

    def trace(self, start_id: str, max_depth: int = 6) -> dict[str, Any]:
        """Trace forward outgoing causal chain from `start_id`."""
        visited: set[str] = set()
        steps: list[dict[str, Any]] = []
        queue: deque[tuple[str, int]] = deque([(start_id, 0)])

        while queue:
            curr, depth = queue.popleft()
            if curr in visited or depth >= max_depth:
                continue
            visited.add(curr)
            for edge in self._adj.get(curr, []):
                steps.append(
                    {
                        "depth": depth + 1,
                        "from": edge.source,
                        "kind": edge.kind,
                        "to": edge.target,
                        "unresolved": edge.unresolved,
                        "derivation": edge.derivation,
                        "evidence_ref": edge.evidence_ref,
                    }
                )
                if not edge.unresolved:
                    queue.append((edge.target, depth + 1))

        return {
            "start": start_id,
            "exists": start_id in self.nodes,
            "steps": steps,
            "has_unresolved": any(s["unresolved"] for s in steps),
        }

    def unresolved_edges(self, kind_filter: set[str] | None = None) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for e in self.edges:
            if not e.unresolved:
                continue
            if kind_filter and e.kind not in kind_filter:
                continue
            out.append(e.to_dict())
        return sorted(out, key=lambda x: (x["kind"], x["source"], x["target"]))

    def consumers(self, target_id: str, max_depth: int = 4) -> list[dict[str, Any]]:
        """Find upstream callers/screens/hooks consuming `target_id`."""
        visited: set[str] = set()
        found: list[dict[str, Any]] = []
        queue: deque[tuple[str, int]] = deque([(target_id, 0)])
        while queue:
            curr, depth = queue.popleft()
            if curr in visited or depth >= max_depth:
                continue
            visited.add(curr)
            for edge in self._rev_adj.get(curr, []):
                src_node = self.nodes.get(edge.source)
                found.append(
                    {
                        "distance": depth + 1,
                        "consumer": edge.source,
                        "consumer_kind": src_node.kind if src_node else "Unknown",
                        "via": edge.kind,
                        "target": curr,
                        "evidence_ref": edge.evidence_ref,
                    }
                )
                queue.append((edge.source, depth + 1))
        return found

    def impact(self, node_id: str, max_depth: int = 3) -> dict[str, Any]:
        """Compute both upstream consumers and downstream dependencies affected by `node_id`."""
        upstream = self.consumers(node_id, max_depth=max_depth)
        downstream = self.trace(node_id, max_depth=max_depth)["steps"]
        affected_ids = sorted(
            {u["consumer"] for u in upstream}
            | {d["to"] for d in downstream if not d["unresolved"]}
        )
        return {
            "node": node_id,
            "affected_count": len(affected_ids),
            "affected_nodes": affected_ids,
            "upstream": upstream,
            "downstream": downstream,
        }

    def role_surface(self, role_name: str) -> dict[str, Any]:
        """Return components visible to `role_name` and endpoints guarded for/against `role_name`."""
        norm = role_name.removeprefix("ROLE_")
        visible_ui: list[str] = []
        allowed_eps: list[str] = []
        blocked_eps: list[str] = []
        for nid, node in sorted(self.nodes.items()):
            if node.kind in {"Screen", "Component"}:
                vroles = node.attrs.get("visible_roles") or []
                if not vroles or norm in vroles:
                    visible_ui.append(nid)
            elif node.kind == "Endpoint":
                aroles = node.attrs.get("allowed_roles") or []
                if not aroles or norm in aroles:
                    allowed_eps.append(nid)
                else:
                    blocked_eps.append(nid)
        return {
            "role": norm,
            "visible_ui": visible_ui,
            "allowed_endpoints": allowed_eps,
            "blocked_endpoints": blocked_eps,
        }

    def integrity_summary(self) -> dict[str, Any]:
        total_edges = len(self.edges)
        unresolved_count = sum(1 for e in self.edges if e.unresolved)
        resolved_ratio = ((total_edges - unresolved_count) / total_edges * 100.0) if total_edges else 100.0
        return {
            "nodes_count": len(self.nodes),
            "edges_count": total_edges,
            "unresolved_edges_count": unresolved_count,
            "pipeline_integrity_pct": round(resolved_ratio, 2),
        }

    def diff_impact(
        self,
        changed_files: list[str],
        *,
        max_depth: int = 2,
        base_ref: str = "",
    ) -> dict[str, Any]:
        """Map `changed_files` to KG seed nodes and compute upstream/downstream blast radius."""
        norm_changed = sorted({f.replace("\\", "/").lstrip("./") for f in changed_files if f and f.strip()})

        def _norm_node_file(raw: str) -> str:
            return raw.replace("\\", "/").lstrip("./")

        seed_nodes: set[str] = set()
        unmapped_files: list[str] = []

        for cf in norm_changed:
            matched_for_file = [
                nid
                for nid, node in self.nodes.items()
                if node.file and (
                    _norm_node_file(node.file) == cf
                    or _norm_node_file(node.file).endswith("/" + cf)
                    or cf.endswith("/" + _norm_node_file(node.file))
                )
            ]
            if matched_for_file:
                seed_nodes.update(matched_for_file)
            else:
                unmapped_files.append(cf)

        affected_nodes: set[str] = set(seed_nodes)
        impact_edges: list[dict[str, Any]] = []
        seen_edges: set[tuple[str, str, str]] = set()

        for sid in sorted(seed_nodes):
            imp = self.impact(sid, max_depth=max_depth)
            affected_nodes.update(imp["affected_nodes"])
            for u in imp["upstream"]:
                ek = (u["consumer"], u["via"], u["target"])
                if ek not in seen_edges:
                    seen_edges.add(ek)
                    impact_edges.append(
                        {
                            "direction": "upstream",
                            "from": u["consumer"],
                            "kind": u["via"],
                            "to": u["target"],
                            "distance": u["distance"],
                            "evidence_ref": u["evidence_ref"],
                        }
                    )
            for d in imp["downstream"]:
                ek = (d["from"], d["kind"], d["to"])
                if ek not in seen_edges:
                    seen_edges.add(ek)
                    impact_edges.append(
                        {
                            "direction": "downstream",
                            "from": d["from"],
                            "kind": d["kind"],
                            "to": d["to"],
                            "distance": d["depth"],
                            "evidence_ref": d["evidence_ref"],
                        }
                    )

        affected_files: set[str] = set()
        affected_layers: set[str] = set()
        for nid in affected_nodes:
            node = self.nodes.get(nid)
            if not node:
                continue
            if node.file:
                affected_files.add(_norm_node_file(node.file))
            layer = str(node.attrs.get("layer") or node.kind or "").strip()
            if layer:
                affected_layers.add(layer)

        return {
            "base_ref": base_ref,
            "changed_files": norm_changed,
            "unmapped_files": sorted(unmapped_files),
            "seed_nodes": sorted(seed_nodes),
            "affected_count": len(affected_nodes),
            "affected_nodes": sorted(affected_nodes),
            "affected_files": sorted(affected_files),
            "affected_layers": sorted(affected_layers),
            "edges": impact_edges,
        }

    def to_dict(self) -> dict[str, Any]:
        sorted_nodes = [self.nodes[k].to_dict() for k in sorted(self.nodes)]
        sorted_edges = sorted(
            (e.to_dict() for e in self.edges),
            key=lambda x: (x["source"], x["kind"], x["target"], x["unresolved"]),
        )
        return {
            "schema_version": KG_SCHEMA_VERSION,
            "summary": self.integrity_summary(),
            "nodes": sorted_nodes,
            "edges": sorted_edges,
        }


def build_knowledge_graph(
    profile: ProjectProfile,
    results: list[AnalyzerResult],
    shared_state: dict[str, Any],
) -> tuple[KnowledgeGraph, list[Fact]]:
    """Consolidate analyzer nodes/edges and reconcile cross-layer `HttpCall -> Endpoint` edges."""
    kg = KnowledgeGraph()
    graph_facts: list[Fact] = []

    for res in results:
        for n in res.nodes:
            kg.add_node(n)
        for e in res.edges:
            kg.add_edge(e)

    fe_state = shared_state.get("frontend", {})
    be_state = shared_state.get("backend", {})
    http_calls: list[dict[str, Any]] = fe_state.get("http_calls", [])
    endpoints: list[dict[str, Any]] = be_state.get("endpoints", [])

    # Index backend endpoints by (method, normalized_path) and normalized_path
    by_method_and_path: dict[tuple[str, str], list[dict[str, Any]]] = {}
    by_norm_path: dict[str, list[dict[str, Any]]] = {}
    for ep in endpoints:
        by_method_and_path.setdefault((ep["method"], ep["normalized_path"]), []).append(ep)
        by_norm_path.setdefault(ep["normalized_path"], []).append(ep)

    has_backend_context = bool(profile.backend_stacks or endpoints)

    for call in http_calls:
        key = (call["method"], call["normalized_path"])
        exact = by_method_and_path.get(key, [])
        same_path_other_verb = by_norm_path.get(call["normalized_path"], [])

        if exact:
            for ep in exact:
                kg.add_edge(
                    Edge(
                        source=call["id"],
                        target=ep["id"],
                        kind="handled_by",
                        derivation="syntax",
                        evidence_ref=f"{call['file']}:{call['line']}",
                        unresolved=False,
                    )
                )
        elif has_backend_context:
            reason = "http_method_mismatch" if same_path_other_verb else "missing_backend_handler"
            expected_target = f"Endpoint:{call['method']}:{call['raw_path']}"
            kg.add_edge(
                Edge(
                    source=call["id"],
                    target=expected_target,
                    kind="handled_by",
                    derivation="syntax",
                    evidence_ref=f"{call['file']}:{call['line']}",
                    unresolved=True,
                    attrs={"reason": reason},
                )
            )
            graph_facts.append(
                Fact.create(
                    fact_id=f"KG-PIPE-{len(graph_facts)+1:03d}",
                    code="BROKEN_DATA_PIPELINE",
                    category="ARCHITECTURE",
                    fact_type="structural",
                    severity="HIGH",
                    summary=(
                        f"Client HTTP call `{call['method']} {call['raw_path']}` at `{call['file']}:{call['line']}` "
                        f"has no matching backend handler ({reason})."
                    ),
                    location=f"{call['file']}:{call['line']}",
                    evidence=[
                        EvidenceRef(
                            kind="code",
                            level="L1",
                            derivation="syntax",
                            ref=f"{call['file']}:{call['line']}",
                            line=call["line"],
                            excerpt=call.get("excerpt", f"{call['method']} {call['raw_path']}"),
                        )
                    ],
                    attrs={
                        "method": call["method"],
                        "path": call["raw_path"],
                        "reason": reason,
                        "same_path_methods": sorted({e["method"] for e in same_path_other_verb}),
                    },
                )
            )

    return kg, graph_facts


def _slug_flow_id(domain: str, idx: int) -> str:
    prefix = "".join(c for c in domain.upper() if c.isalnum())[:4] or "CAP"
    return f"{prefix}-{idx:02d}"


def export_app_map_graph(
    kg: KnowledgeGraph,
    profile: ProjectProfile,
    shared_state: dict[str, Any],
    project_slug: str = "",
) -> dict[str, Any]:
    """Deterministically project KnowledgeGraph + analyzer shared_state into `app-map/graph@1`."""
    from datetime import datetime, timezone

    fe_state = shared_state.get("frontend", {})
    be_state = shared_state.get("backend", {})
    routes = fe_state.get("declared_routes", [])
    route_role_map = fe_state.get("route_role_map", {})
    modals = fe_state.get("modals", [])
    forms = fe_state.get("forms", [])
    controls = fe_state.get("controls", [])
    http_calls = fe_state.get("http_calls", [])
    ui_signals = fe_state.get("ui_states_signals", {})
    endpoints = be_state.get("endpoints", [])

    nodes_out: list[dict[str, Any]] = []
    edges_out: list[dict[str, Any]] = []
    orphans_out: list[dict[str, Any]] = []
    seen_node_ids: set[str] = set()
    seen_edge_ids: set[str] = set()

    def _add_node(obj: dict[str, Any]) -> None:
        if obj["id"] not in seen_node_ids:
            seen_node_ids.add(obj["id"])
            nodes_out.append(obj)

    def _add_edge(obj: dict[str, Any]) -> None:
        if obj["id"] not in seen_edge_ids:
            seen_edge_ids.add(obj["id"])
            edges_out.append(obj)

    flow_counter_by_domain: dict[str, int] = {}

    def _next_flow_id(domain: str) -> str:
        flow_counter_by_domain[domain] = flow_counter_by_domain.get(domain, 0) + 1
        return _slug_flow_id(domain, flow_counter_by_domain[domain])

    route_to_flow: dict[str, str] = {}
    for rpath in sorted(routes):
        domain = (rpath.strip("/").split("/")[0] or "root").lower()
        fid = _next_flow_id(domain)
        route_to_flow[rpath] = fid
        roles = route_role_map.get(rpath.strip("/") or "/", {}).get("roles", [])
        is_auth = bool(roles) or not any(tok in rpath.lower() for tok in ("login", "register", "signup", "forgot", "public"))
        _add_node(
            {
                "id": f"page:{rpath}",
                "type": "route",
                "flowId": fid,
                "domain": domain,
                "path": rpath,
                "authRequired": is_auth,
                "allowedRoles": roles,
                "requiredUiStates": ["loading", "empty", "populated", "error", "responsive_390px"],
                "origin": "static",
            }
        )

    # Map files to route node IDs via KG Route->renders->Screen/Component
    file_to_route: dict[str, str] = {}
    for edge in kg.edges:
        if edge.kind == "renders" and edge.source.startswith("Route:"):
            rpath = edge.source[len("Route:") :]
            tgt = kg.nodes.get(edge.target)
            if tgt and tgt.file:
                file_to_route[tgt.file] = f"page:{rpath}"

    # Modal nodes + open_modal edges
    for m in modals:
        mfile = m.get("file", "")
        parent_route = file_to_route.get(mfile, f"page:{routes[0]}" if routes else "page:/")
        domain = mfile.split("/")[-2].lower() if "/" in mfile else "ui"
        if domain == "components" and mfile.count("/") >= 2:
            domain = mfile.split("/")[-3].lower()
        mid = f"modal:{m['name'].lower()}-{m.get('line', 1)}"
        parent_node_obj = next((n for n in nodes_out if n["id"] == parent_route), None)
        fid = (
            parent_node_obj["flowId"]
            if parent_node_obj and parent_node_obj.get("domain") == domain
            else _next_flow_id(domain)
        )
        _add_node(
            {
                "id": mid,
                "type": "modal",
                "flowId": fid,
                "domain": domain,
                "title": m["name"],
                "parentNode": parent_route,
                "resetOnClose": True,
                "closeTriggers": ["key:Escape", "click:backdrop"],
                "selector": f"[data-testid='{m['testid']}']" if m.get("testid") else None,
                "origin": "static",
                "sourceRef": f"{mfile}:{m.get('line', 1)}",
            }
        )
        _add_edge(
            {
                "id": f"edge:open-{mid}",
                "flowId": fid,
                "from": parent_route,
                "to": mid,
                "edgeType": "open_modal",
                "allowedRoles": [],
                "trigger": {
                    "type": "click",
                    "selector": f"[data-testid='{m['testid']}']" if m.get("testid") else None,
                    "label": m["name"],
                    "destructive": False,
                },
                "outcomes": [{"condition": "modal_opened", "to": mid, "expectedSignals": ["dom:modal-visible"]}],
                "origin": "static",
                "sourceRef": f"{mfile}:{m.get('line', 1)}",
                "verificationStatus": "untested",
            }
        )

    # Controls -> navigate / action edges
    for idx, c in enumerate(controls):
        cfile = c.get("file", "")
        from_node = file_to_route.get(cfile, f"page:{routes[0]}" if routes else "page:/")
        parent_node_obj = next((n for n in nodes_out if n["id"] == from_node), None)
        fid = parent_node_obj["flowId"] if parent_node_obj else "UI-01"
        _add_edge(
            {
                "id": f"edge:ctrl-{idx+1}-{c.get('line', 1)}",
                "flowId": fid,
                "from": from_node,
                "edgeType": "logout_chain" if "logout" in c.get("label", "").lower() or "çıkış" in c.get("label", "").lower() else "navigate",
                "allowedRoles": [],
                "trigger": {
                    "type": "click",
                    "selector": c.get("selector"),
                    "label": c.get("label"),
                    "destructive": bool(c.get("destructive")),
                },
                "outcomes": [{"condition": "control_alive", "expectedSignals": ["dom:mutation_or_nav_or_network"]}],
                "origin": "static",
                "sourceRef": f"{cfile}:{c.get('line', 1)}",
                "verificationStatus": "untested",
            }
        )

    # Forms & HTTP calls -> submit/api_call edges with 2xx/422/500 outcomes
    matched_ep_keys: set[tuple[str, str]] = set()
    module_flow_ids: dict[str, str] = {}
    for call in http_calls:
        key = (call["method"], call["normalized_path"])
        matched_ep_keys.add(key)
        cfile = call.get("file", "")
        from_node = file_to_route.get(cfile, f"page:{routes[0]}" if routes else "page:/")
        parent_node_obj = next((n for n in nodes_out if n["id"] == from_node), None)
        cparts = [p.lower() for p in cfile.replace("\\", "/").split("/") if p]
        if "modules" in cparts and cparts.index("modules") + 1 < len(cparts):
            domain = cparts[cparts.index("modules") + 1]
        elif call["normalized_path"].startswith("/rest/v1/rpc/") and len(cparts) >= 2:
            domain = cparts[-2]
        else:
            domain = call["normalized_path"].strip("/").split("/")[0] or "api"
        if parent_node_obj and parent_node_obj.get("domain") == domain:
            fid = parent_node_obj["flowId"]
        else:
            fid = module_flow_ids.setdefault(domain, _next_flow_id(domain))
        is_mut = call["method"] in {"POST", "PUT", "PATCH", "DELETE"}
        outcomes: list[dict[str, Any]] = [
            {
                "condition": "valid_request",
                "httpStatus": 201 if call["method"] == "POST" else 200,
                "to": from_node,
                "expectedSignals": ["network:2xx"],
                **({"persistenceCheck": {"hardReload": True, "readBackApi": f"GET {call['raw_path']}"}} if is_mut else {}),
            }
        ]
        if is_mut:
            outcomes.append({"condition": "invalid_payload", "httpStatus": 422, "to": from_node, "expectedSignals": ["dom:inline-validation-error"]})
            outcomes.append({"condition": "server_error", "httpStatus": 500, "to": from_node, "expectedSignals": ["dom:error-toast", "no_white_screen"]})
        _add_edge(
            {
                "id": f"edge:api-{call['method'].lower()}-{call['normalized_path'].strip('/').replace('/', '-')}-{call.get('line', 1)}",
                "flowId": fid,
                "domain": domain,
                "from": from_node,
                "to": from_node,
                "edgeType": "submit" if is_mut else "api_call",
                "allowedRoles": [],
                "guards": ["prevent_double_submit"] if is_mut else [],
                "api": {"method": call["method"], "path": call["raw_path"], "requestFields": []},
                "outcomes": outcomes,
                "origin": "static",
                "sourceRef": f"{cfile}:{call.get('line', 1)}",
                "verificationStatus": "untested",
            }
        )

    # Orphan backend endpoints (not triggered by any UI HttpCall)
    for ep in endpoints:
        if (ep["method"], ep["normalized_path"]) not in matched_ep_keys:
            orphans_out.append(
                {
                    "type": "endpoint_without_ui_edge",
                    "target": f"{ep['method']} {ep['path']}",
                    "sourceRef": f"{ep.get('rel_file', ep.get('file', ''))}:{ep.get('line', 1)}",
                }
            )

    return {
        "schemaVersion": "app-map/graph@1",
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "projectSlug": project_slug or profile.root.name,
        "nodes": nodes_out,
        "edges": edges_out,
        "orphans": orphans_out,
    }


def write_diff_overlay(
    project_root: Path,
    impact_payload: dict[str, Any],
    *,
    overlay_path: Path | None = None,
) -> Path:
    """Persist a diff-impact overlay JSON safely inside `project_root` (default `.agent/plans/diff-overlay.json`)."""
    root_resolved = project_root.resolve()
    target = (
        (root_resolved / overlay_path).resolve()
        if overlay_path is not None and not overlay_path.is_absolute()
        else (overlay_path.resolve() if overlay_path is not None else (root_resolved / ".agent" / "plans" / "diff-overlay.json"))
    )
    if not target.is_relative_to(root_resolved):
        raise ValueError(f"Overlay output path escapes project root: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "schema_version": "feature-architect/diff-overlay@1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        **impact_payload,
    }
    target.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target
