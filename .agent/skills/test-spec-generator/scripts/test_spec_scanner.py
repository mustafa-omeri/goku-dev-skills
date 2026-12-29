#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Birleşik Test Envanteri Çıkarıcı & Gherkin Dışa Aktarıcı (test_spec_scanner.py).

`feature-architect` (`fa_scan.run_scan_with_graph`) motorunu yeniden kullanarak
kod tabanı + kardeş repo yüzeylerini (rotalar, API uç noktaları, DB varlıkları,
roller, stub/kırık yapılar, çift-katmanlı `raw_hash`/`contract_hash` parmak izleri,
KG `impact` haritası) ve proje dokümanlarını (`PRODUCT.md`, PRD, API docs,
`docs/specs/*.feature`, `HANDOFF.md`) tek bir deterministik test envanterine toplar.

Ayrıca üretilen tek dosya `ACCEPTANCE_TEST_SPEC.md` içindeki tüm (veya filtrelenmiş)
Gherkin bloklarını saf bir `.feature` dosyasına ayıklar (`--export-feature`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

THIS_DIR = Path(__file__).resolve().parent
SKILLS_ROOT = THIS_DIR.parents[1]
FA_SCRIPTS_DIR = SKILLS_ROOT / "feature-architect" / "scripts"
if str(FA_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(FA_SCRIPTS_DIR))

import fa_scan  # noqa: E402
from fa_engine.model import iter_repo_files  # noqa: E402

REQ_ID_RE = re.compile(r"\b((?:FR|US|NFR|REQ|EPIC|AC)-[A-Z0-9-]*\d+)\b")
GHERKIN_FENCE_RE = re.compile(r"```gherkin\s*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)
FEATURE_LINE_RE = re.compile(r"^\s*(?:#[^\n]*\r?\n)*\s*Feature\s*:", re.IGNORECASE | re.MULTILINE)
SCENARIO_LINE_RE = re.compile(r"^\s*Scenario(?: Outline)?\s*:", re.IGNORECASE | re.MULTILINE)
SCENARIO_ID_RE = re.compile(r"\b(SC-[A-Z0-9]+-\d+)\b")
LANGUAGE_HEADER_RE = re.compile(r"^\s*#\s*language\s*:\s*([a-zA-Z_-]+)", re.IGNORECASE | re.MULTILINE)
API_DOC_EP_RE = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\s+(/[A-Za-z0-9_/\-{}:.$]+)")

VALIDATION_SIGNAL_RE = re.compile(
    r"@(?:NotNull|NotBlank|NotEmpty|Size|Min|Max|Email|Pattern|Valid|PreAuthorize|Secured|RolesAllowed)\b"
    r"|\bz\.(?:string|number|boolean|object|array|enum)\b"
    r"|\b(?:required|minLength|maxLength|pattern)\s*:",
    re.MULTILINE,
)

CORE_DOC_NAMES = (
    "PROJECT_BRIEF.md",
    "PRODUCT.md",
    "DESIGN.md",
    "DB_MIGRATIONS.md",
    "GLOSSARY.md",
    "HANDOFF.md",
    "README.md",
)


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1", errors="replace")


def sha256_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n")
    return "sha256:" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def _extract_primary_language(root: Path) -> str:
    brief = root / "PROJECT_BRIEF.md"
    if brief.is_file():
        m = re.search(r"^primary_language:\s*(.+)$", _read_text(brief), re.MULTILINE)
        if m:
            return m.group(1).strip().strip("\"'")
    return "tr"


def _extract_project_slug(root: Path) -> str:
    brief = root / "PROJECT_BRIEF.md"
    if brief.is_file():
        m = re.search(r"^project:\s*(.+)$", _read_text(brief), re.MULTILINE)
        if m:
            return m.group(1).strip().strip("\"'")
    pkg = root / "package.json"
    if pkg.is_file():
        try:
            data = json.loads(_read_text(pkg))
            if data.get("name"):
                return str(data["name"]).strip()
        except json.JSONDecodeError:
            pass
    return root.name


def _collect_doc_files(root: Path) -> dict[str, Any]:
    """Projedeki çekirdek dokümanları, PRD/API/RFC dosyalarını ve docs/specs/*.feature dosyalarını tarar."""
    docs_presence: dict[str, bool] = {}
    doc_paths: list[Path] = []

    for name in CORE_DOC_NAMES:
        cand = root / name
        exists = cand.is_file()
        docs_presence[name] = exists
        if exists:
            doc_paths.append(cand)

    glob_patterns = (
        "docs/**/*prd*.md",
        "docs/**/*PRD*.md",
        "docs/plans/user-added/**/*.md",
        "docs/**/*spec*.md",
        "docs/APIs/**/*.md",
        "docs/rfc/**/*.md",
        "RFCs/**/*.md",
        "*prd*.md",
        "*PRD*.md",
    )
    seen_paths = {p.resolve() for p in doc_paths}
    extra_docs: list[str] = []
    for pat in glob_patterns:
        for p in sorted(root.glob(pat)):
            if p.is_file() and p.resolve() not in seen_paths:
                seen_paths.add(p.resolve())
                doc_paths.append(p)
                extra_docs.append(p.relative_to(root).as_posix())

    requirements: list[str] = []
    seen_reqs: set[str] = set()
    req_lines: dict[str, str] = {}
    doc_endpoints: list[dict[str, str]] = []
    seen_doc_eps: set[tuple[str, str]] = set()
    doc_hashes: dict[str, dict[str, str]] = {}

    for p in doc_paths:
        text = _read_text(p)
        rel = p.relative_to(root).as_posix()
        req_sigs: list[str] = []
        ep_sigs: list[str] = []

        for line in text.splitlines():
            m_req = REQ_ID_RE.search(line)
            if m_req:
                rid = m_req.group(1)
                norm_line = re.sub(r"\s+", " ", line.strip())
                req_sigs.append(f"{rid}:{norm_line}")
                req_lines[rid] = norm_line
                if rid not in seen_reqs:
                    seen_reqs.add(rid)
                    requirements.append(rid)

        for m in API_DOC_EP_RE.finditer(text):
            key = (m.group(1).upper(), m.group(2))
            ep_sigs.append(f"{key[0]} {key[1]}")
            if key not in seen_doc_eps:
                seen_doc_eps.add(key)
                doc_endpoints.append({"method": key[0], "path": key[1], "source": rel})

        if p.name not in {"HANDOFF.md", "README.md"}:
            doc_hashes[rel] = {
                "raw_hash": sha256_file(p),
                "contract_hash": sha256_text(
                    json.dumps({"reqs": sorted(req_sigs), "eps": sorted(ep_sigs)}, sort_keys=True)
                ),
            }

    existing_features: list[dict[str, Any]] = []
    seen_feature_paths: set[Path] = set()
    for specs_dir in (root / "docs" / "specs", root / "specs"):
        if not specs_dir.is_dir():
            continue
        for fp in sorted(specs_dir.rglob("*.feature")):
            resolved_fp = fp.resolve()
            if resolved_fp in seen_feature_paths:
                continue
            seen_feature_paths.add(resolved_fp)
            ftxt = _read_text(fp)
            scenarios = re.findall(r"^\s*Scenario(?: Outline)?\s*:\s*(.+)$", ftxt, re.MULTILINE)
            tags = sorted(set(re.findall(r"@[A-Za-z0-9_-]+", ftxt)))
            existing_features.append(
                {
                    "file": fp.relative_to(root).as_posix(),
                    "scenarios": [s.strip() for s in scenarios],
                    "tags": tags,
                }
            )

    return {
        "docs": docs_presence,
        "extra_docs": extra_docs,
        "requirements": requirements,
        "req_lines": req_lines,
        "doc_endpoints": doc_endpoints,
        "doc_hashes": doc_hashes,
        "existing_features": existing_features,
    }


def _module_key(path_str: str) -> str:
    cleaned = path_str.strip("/")
    if not cleaned:
        return "root"
    parts = [p for p in cleaned.split("/") if p and not p.startswith(":") and not p.startswith("{")]
    for part in parts:
        if part.lower() in {"api", "v1", "v2", "v3", "main", "app"}:
            continue
        return part.lower()
    return parts[0].lower() if parts else "root"


def _risk_tier(kind: str, method: str, path: str, roles: list[str] | None = None) -> str:
    low_p = path.lower()
    if any(k in low_p for k in ("auth", "login", "register", "password", "token", "pay", "checkout", "billing")):
        return "P0"
    if roles or method.upper() == "DELETE":
        return "P0"
    if method.upper() in {"POST", "PUT", "PATCH"}:
        return "P1"
    if kind == "route" and any(k in low_p for k in ("admin", "settings", "users", "projects")):
        return "P1"
    if any(k in low_p for k in ("health", "actuator", "swagger")):
        return "P3"
    return "P2"


def _extract_validation_signals(file_path: Path) -> list[str]:
    if not file_path.is_file():
        return []
    text = _read_text(file_path)
    return sorted(set(m.group(0).strip() for m in VALIDATION_SIGNAL_RE.finditer(text)))


def _compute_surface_hashes(
    root: Path,
    file_rel: str,
    contract_payload: dict[str, Any],
) -> tuple[str, str]:
    raw_h = ""
    if file_rel:
        cand = root / file_rel
        if cand.is_file():
            raw_h = sha256_file(cand)
            signals = _extract_validation_signals(cand)
            if signals:
                contract_payload = {**contract_payload, "validation_signals": signals}
    contract_h = sha256_text(json.dumps(contract_payload, sort_keys=True, ensure_ascii=False))
    return raw_h, contract_h


def parse_feature_map_file(path: Path | str) -> dict[str, Any]:
    """FEATURE_MAP.md dosyasından UI rotaları, API uç noktaları ve CLI komutlarını çıkarır."""
    p = Path(path)
    routes: list[str] = []
    endpoints: list[str] = []
    cli_commands: list[str] = []
    entries: list[dict[str, str]] = []
    if not p.is_file():
        return {"exists": False, "routes": routes, "endpoints": endpoints, "cli_commands": cli_commands, "entries": entries}

    row_re = re.compile(r"^\|\s*(FM-(UI|API|CLI)-\d+)\s*\|\s*([^|]+)\|")
    ep_re = re.compile(r"`((?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/[^`\s]+)`")
    rt_re = re.compile(r"`(/[A-Za-z0-9_:/\-.*?=&]*)`")

    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        m = row_re.match(line.strip())
        if not m:
            continue
        fm_id, kind, cell = m.group(1), m.group(2), m.group(3).strip()
        target = cell.strip("`").strip()
        entries.append({"id": fm_id, "kind": kind, "target": target})
        if kind == "UI":
            rm = rt_re.search(cell)
            rt = rm.group(1) if rm else target
            if rt and rt not in routes:
                routes.append(rt)
        elif kind == "API":
            em = ep_re.search(cell)
            ep = em.group(1) if em else target
            if ep and ep not in endpoints:
                endpoints.append(ep)
        elif kind == "CLI":
            if target and target not in cli_commands:
                cli_commands.append(target)

    return {
        "exists": True,
        "path": p.as_posix(),
        "routes": routes,
        "endpoints": endpoints,
        "cli_commands": cli_commands,
        "entries": entries,
    }


def parse_capability_map_file(cap_path: Path | str) -> dict[str, Any]:
    """docs/CAPABILITY_MAP.md dosyasindan Flow ID, route, endpoint ve spec yollarini okur."""
    p = Path(cap_path)
    if not p.is_file():
        return {"exists": False, "path": p.as_posix(), "flows": [], "routes": [], "endpoints": []}
    text = _read_text(p)
    row_re = re.compile(
        r"^\|\s*`?([A-Z]{2,8}-\d{2,4})`?\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]*)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|"
    )
    flows: list[dict[str, Any]] = []
    routes: list[str] = []
    endpoints: list[str] = []
    ep_re = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\s+(/[^\s`|]+)", re.IGNORECASE)
    rt_re = re.compile(r"(/[A-Za-z0-9_:/{}.*-]*)")
    for line in text.splitlines():
        m = row_re.match(line.strip())
        if not m:
            continue
        fid = m.group(1).strip()
        title = m.group(2).strip()
        risk = m.group(3).strip()
        roles_raw = m.group(4).strip()
        surface_raw = m.group(5).strip()
        ep_raw = m.group(6).strip()
        spec_raw = m.group(7).strip("` ")
        for rt in rt_re.findall(surface_raw):
            if rt not in routes:
                routes.append(rt)
        for verb, ep_p in ep_re.findall(ep_raw):
            sig = f"{verb.upper()} {ep_p}"
            if sig not in endpoints:
                endpoints.append(sig)
        flows.append(
            {
                "flow_id": fid,
                "title": title,
                "risk": risk,
                "roles": [r.strip("` ") for r in roles_raw.split(",") if r.strip()],
                "surface": surface_raw,
                "endpoints": ep_raw,
                "spec_path": spec_raw,
            }
        )
    return {
        "exists": True,
        "path": p.as_posix(),
        "flows": flows,
        "routes": routes,
        "endpoints": endpoints,
    }


def compute_graph_structure_hash(graph: dict[str, Any]) -> str:
    """Zaman damgasından bağımsız deterministik app-map/graph@1 yapısal SHA-256 (16 char) hesaplar."""
    canonical = {
        "schemaVersion": str(graph.get("schemaVersion", "app-map/graph@1")),
        "nodes": sorted(
            [
                {
                    "id": str(n.get("id", "")),
                    "type": str(n.get("type", "")),
                    "domain": str(n.get("domain", "")),
                    "path": str(n.get("path", "")),
                    "flowId": str(n.get("flowId", "")),
                    "title": str(n.get("title", "")),
                    "allowedRoles": sorted(str(r) for r in (n.get("allowedRoles") or [])),
                }
                for n in graph.get("nodes", [])
            ],
            key=lambda x: (x["id"], x["type"], x["path"], x["flowId"]),
        ),
        "edges": sorted(
            [
                {
                    "id": str(e.get("id", "")),
                    "flowId": str(e.get("flowId", "")),
                    "from": str(e.get("from", "")),
                    "to": str(e.get("to", "")),
                    "edgeType": str(e.get("edgeType", "")),
                    "api": {
                        "method": str((e.get("api") or {}).get("method", "")),
                        "path": str((e.get("api") or {}).get("path", "")),
                    }
                    if e.get("api")
                    else None,
                }
                for e in graph.get("edges", [])
            ],
            key=lambda x: (x["flowId"], x["from"], x["to"], x["id"]),
        ),
        "orphans": sorted(
            [
                {"type": str(o.get("type", "")), "target": str(o.get("target", ""))}
                for o in graph.get("orphans", [])
            ],
            key=lambda x: (x["type"], x["target"]),
        ),
    }
    raw = json.dumps(canonical, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _render_capability_map_markdown(
    app_map_graph: dict[str, Any],
    untracked_surfaces: list[dict[str, Any]],
    existing_specs: list[dict[str, Any]],
    *,
    structure_hash: str = "",
) -> str:
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    nodes = app_map_graph.get("nodes", [])
    edges = app_map_graph.get("edges", [])
    route_nodes = [n for n in nodes if n.get("type") == "route"]
    modal_nodes = [n for n in nodes if n.get("type") == "modal"]
    api_edges = [e for e in edges if e.get("api")]
    domains = sorted({str(n.get("domain") or "core") for n in nodes if n.get("domain")})
    spec_files = {f.get("file", "") for f in existing_specs}

    flows_by_domain: dict[str, dict[str, dict[str, Any]]] = {}
    for n in nodes:
        fid = n.get("flowId")
        if not fid:
            continue
        dom = str(n.get("domain") or "core")
        entry = flows_by_domain.setdefault(dom, {}).setdefault(
            fid, {"routes": [], "modals": [], "endpoints": [], "roles": set()}
        )
        if n.get("type") == "route" and n.get("path"):
            entry["routes"].append(n["path"])
        elif n.get("type") == "modal":
            entry["modals"].append(n.get("title") or n["id"])
        for r in n.get("allowedRoles") or []:
            entry["roles"].add(r)

    for e in edges:
        fid = e.get("flowId")
        if not fid:
            continue
        dom = str(e.get("domain") or next((d for d, fm in flows_by_domain.items() if fid in fm), "core"))
        entry = flows_by_domain.setdefault(dom, {}).setdefault(
            fid, {"routes": [], "modals": [], "endpoints": [], "roles": set()}
        )
        if e.get("api"):
            sig = f"{e['api'].get('method', 'GET')} {e['api'].get('path', '/')}"
            if sig not in entry["endpoints"]:
                entry["endpoints"].append(sig)

    lines = [
        "# CAPABILITY_MAP.md — Canlı Ürün Yetenek Ağacı",
        "",
        f"<!-- GRAPH-HASH: {structure_hash or compute_graph_structure_hash(app_map_graph)} -->",
        "- **Schema Version:** `1.0.0`",
        f"- **Son Kod-Spec Senkronu:** `{now}`",
        "- **Minimum Kapsama Eşiği:** `%90`",
        "",
        "## Kapsama Özeti",
        "",
        "| Metrik | Kapsanan | Keşfedilen (Kod) | Durum |",
        "| :--- | :---: | :---: | :--- |",
        f"| Domain | {len(domains)} | {len(domains)} | OK |",
        f"| Route / Ekran | {len(route_nodes)} | {len(route_nodes)} | OK |",
        f"| Modal / Dialog | {len(modal_nodes)} | {len(modal_nodes)} | OK |",
        f"| API Endpoint Kenarı | {len(api_edges)} | {len(api_edges)} | OK |",
        f"| Untracked Yüzey | - | {len(untracked_surfaces)} | {'DRIFT' if untracked_surfaces else 'OK'} |",
        "",
        "## Yetenek Ağacı",
        "",
    ]
    for dom in sorted(flows_by_domain):
        lines.append(f"### Domain: `{dom}`")
        lines.append("")
        lines.append("| Flow ID | Yetenek | Risk | Roller | Route / Modal | API Endpoint | Kanonik Spec | Sequence Diyagram | Son Durum |")
        lines.append("| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- |")
        for fid, info in sorted(flows_by_domain[dom].items()):
            surfaces = ", ".join(f"`{x}`" for x in (info["routes"] + info["modals"])[:4]) or "-"
            eps = ", ".join(f"`{x}`" for x in info["endpoints"][:4]) or "-"
            roles_str = ", ".join(sorted(info["roles"])) or "standard_user"
            spec_cand = f"specs/capabilities/{dom}/{fid.lower()}.feature"
            status = "MAPPED" if spec_cand in spec_files else "PENDING_SPEC"
            lines.append(
                f"| `{fid}` | {dom} Akışı | P0 | `{roles_str}` | {surfaces} | {eps} | `{spec_cand}` | `docs/diagrams/{fid}.mmd` | `{status}` |"
            )
        lines.append("")

    lines.extend(["## Kapsanmayan Yüzeyler (Untracked Surface / Drift Kuyruğu)", "", "| Tip | Yüzey / Yol | Tespit Kaynağı | Aksiyon |", "| :--- | :--- | :--- | :--- |"])
    if untracked_surfaces:
        for us in untracked_surfaces[:40]:
            lines.append(f"| `{us['type']}` | `{us['target']}` | `{us.get('sourceRef', '-')}` | Spec ve haritaya bağla |")
    else:
        lines.append("| - | Yok | - | - |")
    lines.append("")
    return "\n".join(lines)


def emit_capability_artifacts(
    project_root: Path | str,
    inventory: dict[str, Any],
    *,
    force: bool = False,
) -> dict[str, Any]:
    """`docs/app-map.graph.json`, `docs/CAPABILITY_MAP.md` ve `docs/diagrams/*.mmd` üretir."""
    root = Path(project_root).resolve()
    docs_dir = root / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    graph = inventory.get("app_map_graph") or {"schemaVersion": "app-map/graph@1", "nodes": [], "edges": [], "orphans": []}
    structure_hash = compute_graph_structure_hash(graph)
    graph["structureHash"] = structure_hash
    graph_path = docs_dir / "app-map.graph.json"
    cap_path = docs_dir / "CAPABILITY_MAP.md"

    graph_orphans = [
        {"type": o.get("type", "ORPHAN"), "target": o.get("target", ""), "sourceRef": o.get("sourceRef", "")}
        for o in graph.get("orphans", [])
    ]
    inventory["untracked_surfaces"] = graph_orphans

    same_hash = False
    if not force and graph_path.is_file() and cap_path.is_file():
        try:
            prev_graph = json.loads(_read_text(graph_path))
            cap_txt = _read_text(cap_path)
            m_hash = re.search(r"<!--\s*GRAPH-HASH:\s*([a-f0-9]+)\s*-->", cap_txt)
            same_hash = (
                prev_graph.get("structureHash") == structure_hash
                and bool(m_hash)
                and m_hash.group(1) == structure_hash
            )
        except Exception:
            same_hash = False

    if not same_hash:
        graph_path.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cap_md = _render_capability_map_markdown(
            graph,
            graph_orphans,
            inventory.get("existing_features", []),
            structure_hash=structure_hash,
        )
        cap_path.write_text(cap_md, encoding="utf-8")

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import graph_to_mermaid  # noqa: E402

    diag_res = graph_to_mermaid.generate_all_diagrams(graph_path, docs_dir / "diagrams")

    from fa_engine.artifact_manifest import upsert_artifacts  # noqa: E402

    manifest_res = upsert_artifacts(
        root,
        [
            {
                "role": "canonical_capability_map",
                "schema": str(graph.get("schemaVersion", "app-map/graph@1")),
                "path": "docs/CAPABILITY_MAP.md",
                "graph_path": "docs/app-map.graph.json",
                "structure_hash": structure_hash,
                "producer": "test-spec-generator/check_capability_map.py",
            }
        ],
    )
    return {
        "graph_path": graph_path.as_posix(),
        "capability_map_path": cap_path.as_posix(),
        "manifest_path": manifest_res["path"],
        "structure_hash": structure_hash,
        "skipped_unchanged": same_hash,
        "diagrams_generated": diag_res["flow_count"],
        "diagram_files": diag_res["files"],
    }


def build_test_inventory(
    project_root: Path | str,
    *,
    peers: list[Path | str] | None = None,
    focus: list[str] | None = None,
) -> dict[str, Any]:
    """Kod tabanı (fa_scan) ve dokümanlardan birleşik deterministik test envanteri üretir."""
    root = Path(project_root).resolve()
    if hasattr(fa_scan, "run_scan_full"):
        snapshot, kg, app_map_graph = fa_scan.run_scan_full(root, peers=peers, focus=focus)
    else:
        snapshot, kg = fa_scan.run_scan_with_graph(root, peers=peers, focus=focus)
        app_map_graph = {"schemaVersion": "app-map/graph@1", "nodes": [], "edges": [], "orphans": []}
    v1 = snapshot.get("v1_projection", {})

    # 1. Rotalar (v1 declared + KG Route/Screen düğümleri)
    routes_set: set[str] = set()
    route_details: list[dict[str, Any]] = []
    for item in v1.get("routes", {}).get("declared", []):
        rpath = item.get("path") if isinstance(item, dict) else str(item)
        rfile = item.get("file", "") if isinstance(item, dict) else ""
        if rpath and rpath not in routes_set:
            routes_set.add(rpath)
            mod = _module_key(rpath)
            raw_h, contract_h = _compute_surface_hashes(
                root,
                rfile,
                {"kind": "route", "path": rpath, "module": mod},
            )
            route_details.append(
                {
                    "path": rpath,
                    "file": rfile,
                    "module": mod,
                    "risk_tier": _risk_tier("route", "GET", rpath),
                    "raw_hash": raw_h,
                    "contract_hash": contract_h,
                }
            )

    for node in kg.nodes.values():
        if node.kind == "Route":
            rpath = node.attrs.get("path") or node.name
            if rpath and rpath not in routes_set:
                routes_set.add(rpath)
                mod = _module_key(rpath)
                raw_h, contract_h = _compute_surface_hashes(
                    root,
                    node.file or "",
                    {"kind": "route", "path": rpath, "module": mod, "attrs": node.attrs},
                )
                route_details.append(
                    {
                        "path": rpath,
                        "file": node.file or "",
                        "module": mod,
                        "risk_tier": _risk_tier("route", "GET", rpath),
                        "raw_hash": raw_h,
                        "contract_hash": contract_h,
                    }
                )

    # 2. Backend Endpoint'leri (KG Endpoint düğümleri)
    endpoints: list[dict[str, Any]] = []
    seen_eps: set[tuple[str, str]] = set()
    for node in sorted(kg.nodes.values(), key=lambda n: n.id):
        if node.kind == "Endpoint":
            method = str(node.attrs.get("method", "GET")).upper()
            path = str(node.attrs.get("path", ""))
            if path and (method, path) not in seen_eps:
                seen_eps.add((method, path))
                roles_list = sorted(str(r) for r in (node.attrs.get("allowed_roles") or []) if r)
                mod = _module_key(path)
                raw_h, contract_h = _compute_surface_hashes(
                    root,
                    node.file or "",
                    {
                        "kind": "endpoint",
                        "method": method,
                        "path": path,
                        "allowed_roles": roles_list,
                    },
                )
                endpoints.append(
                    {
                        "method": method,
                        "path": path,
                        "file": node.file or "",
                        "module": mod,
                        "allowed_roles": roles_list,
                        "risk_tier": _risk_tier("endpoint", method, path, roles_list),
                        "raw_hash": raw_h,
                        "contract_hash": contract_h,
                    }
                )

    # 3. Veri Modelleri / Tablolar / DTO'lar
    data_models: list[dict[str, str]] = []
    for node in sorted(kg.nodes.values(), key=lambda n: n.id):
        if node.kind in {"Table", "Entity", "Dto", "Model"}:
            data_models.append({"kind": node.kind, "name": node.name, "file": node.file or ""})

    # 4. Roller
    roles = sorted({str(r) for r in v1.get("roles", []) if r})
    for ep in endpoints:
        for r in ep.get("allowed_roles", []):
            if r:
                roles.append(str(r))
    roles = sorted(set(roles))

    # 5. Doküman & mevcut feature envanteri
    doc_info = _collect_doc_files(root)
    peer_paths = v1.get("roots", {}).get("peers", [])

    # 6. Modül bazlı gruplama + dosya bazlı çift-katmanlı hash'ler + KG etki haritası
    modules: dict[str, dict[str, Any]] = {}
    file_contracts: dict[str, dict[str, Any]] = {}

    for rd in route_details:
        mk = rd["module"]
        mod = modules.setdefault(mk, {"routes": [], "endpoints": [], "files": []})
        mod["routes"].append(rd["path"])
        if rd["file"]:
            if rd["file"] not in mod["files"]:
                mod["files"].append(rd["file"])
            fc = file_contracts.setdefault(rd["file"], {"routes": [], "endpoints": [], "models": []})
            fc["routes"].append(rd["path"])

    for ep in endpoints:
        mk = ep["module"]
        mod = modules.setdefault(mk, {"routes": [], "endpoints": [], "files": []})
        mod["endpoints"].append(f"{ep['method']} {ep['path']}")
        if ep["file"]:
            if ep["file"] not in mod["files"]:
                mod["files"].append(ep["file"])
            fc = file_contracts.setdefault(ep["file"], {"routes": [], "endpoints": [], "models": []})
            fc["endpoints"].append(
                {
                    "method": ep["method"],
                    "path": ep["path"],
                    "allowed_roles": ep["allowed_roles"],
                }
            )

    for dm in data_models:
        if dm["file"]:
            fc = file_contracts.setdefault(dm["file"], {"routes": [], "endpoints": [], "models": []})
            fc["models"].append(f"{dm['kind']}:{dm['name']}")

    file_hashes: dict[str, dict[str, str]] = {}
    for rel_file, payload in sorted(file_contracts.items()):
        cand = root / rel_file
        if not cand.is_file():
            continue
        raw_h = sha256_file(cand)
        signals = _extract_validation_signals(cand)
        contract_h = sha256_text(
            json.dumps({**payload, "validation_signals": signals}, sort_keys=True, ensure_ascii=False)
        )
        file_hashes[rel_file] = {"raw_hash": raw_h, "contract_hash": contract_h}

    # Tüm kaynak kod dosyalarını da fast-path raw_hash + doğrulama imzası takibine al
    code_suffixes = {".ts", ".tsx", ".js", ".jsx", ".vue", ".svelte", ".java", ".kt", ".py", ".go", ".sql", ".prisma"}
    for fpath in iter_repo_files(root, code_suffixes):
        rel = fpath.relative_to(root).as_posix()
        if rel not in file_hashes:
            raw_h = sha256_file(fpath)
            signals = _extract_validation_signals(fpath)
            file_hashes[rel] = {
                "raw_hash": raw_h,
                "contract_hash": sha256_text(json.dumps({"file": rel, "validation_signals": signals}, sort_keys=True)),
            }

    for doc_rel, dh in doc_info["doc_hashes"].items():
        file_hashes[doc_rel] = dh

    # KG dolaylı etki haritası (file -> impacted surface keys)
    kg_impact_map: dict[str, list[str]] = {}
    for node in sorted(kg.nodes.values(), key=lambda n: n.id):
        if not node.file:
            continue
        imp = kg.impact(node.id, max_depth=3)
        impacted_surfaces: set[str] = set()
        for aid in imp.get("affected_nodes", []) + [node.id]:
            anode = kg.nodes.get(aid)
            if not anode:
                continue
            if anode.kind == "Endpoint":
                m = str(anode.attrs.get("method", "GET")).upper()
                p = str(anode.attrs.get("path", ""))
                if p:
                    impacted_surfaces.add(f"endpoint:{m}:{p}")
            elif anode.kind == "Route":
                p = anode.attrs.get("path") or anode.name
                if p:
                    impacted_surfaces.add(f"route:{p}")
        if impacted_surfaces:
            existing = set(kg_impact_map.get(node.file, []))
            kg_impact_map[node.file] = sorted(existing | impacted_surfaces)

    fm_candidate = root / "FEATURE_MAP.md"
    if not fm_candidate.is_file():
        fm_candidate = root / "docs" / "FEATURE_MAP.md"
    feature_map_info = parse_feature_map_file(fm_candidate)
    for fm_route in feature_map_info.get("routes", []):
        routes_set.add(fm_route)

    cap_map_info = parse_capability_map_file(root / "docs" / "CAPABILITY_MAP.md")
    cap_routes = set(cap_map_info.get("routes", []))
    cap_eps = set(cap_map_info.get("endpoints", []))
    untracked_surfaces: list[dict[str, Any]] = []
    if cap_map_info.get("exists"):
        for r in sorted(routes_set):
            if r not in cap_routes:
                untracked_surfaces.append({"type": "ROUTE", "target": r, "sourceRef": "code-scan"})
        for ep in endpoints:
            sig = f"{ep['method']} {ep['path']}"
            if sig not in cap_eps:
                untracked_surfaces.append({"type": "ENDPOINT", "target": sig, "sourceRef": ep.get("file", "")})
    for orph in app_map_graph.get("orphans", []):
        untracked_surfaces.append({"type": orph.get("type", "ORPHAN"), "target": orph.get("target", ""), "sourceRef": orph.get("sourceRef", "")})

    modals_list = [
        {"id": n["id"], "title": n.get("title"), "parentNode": n.get("parentNode"), "sourceRef": n.get("sourceRef")}
        for n in app_map_graph.get("nodes", [])
        if n.get("type") == "modal"
    ]
    controls_list = [
        {"id": e["id"], "trigger": e.get("trigger"), "from": e.get("from"), "sourceRef": e.get("sourceRef")}
        for e in app_map_graph.get("edges", [])
        if e.get("trigger")
    ]

    return {
        "project_name": _extract_project_slug(root),
        "primary_language": _extract_primary_language(root),
        "root": root.as_posix(),
        "peers": peer_paths,
        "stack": v1.get("stack", {}),
        "routes": sorted(routes_set),
        "route_details": sorted(route_details, key=lambda x: x["path"]),
        "endpoints": endpoints,
        "modals": modals_list,
        "controls": controls_list,
        "feature_map": feature_map_info,
        "capability_map": cap_map_info,
        "app_map_graph": app_map_graph,
        "untracked_surfaces": untracked_surfaces,
        "roles": roles,
        "data_models": data_models,
        "modules": dict(sorted(modules.items())),
        "file_hashes": file_hashes,
        "kg_impact_map": kg_impact_map,
        "gaps": {
            "stub_pages": v1.get("stub_pages", []),
            "stub_actions": v1.get("stub_actions", []),
            "broken_routes": v1.get("broken_routes", []),
            "orphan_endpoints": v1.get("orphan_endpoints", []),
            "orphan_fields": v1.get("orphan_fields", []),
        },
        "docs": doc_info["docs"],
        "extra_docs": doc_info["extra_docs"],
        "requirements": doc_info["requirements"],
        "req_lines": doc_info["req_lines"],
        "doc_endpoints": doc_info["doc_endpoints"],
        "existing_features": doc_info["existing_features"],
    }


def _filter_gherkin_block(blk: str, only_scenario_ids: set[str]) -> str:
    """Bir ```gherkin bloğundaki yalnızca hedef Scenario ID'lerini korur."""
    lines = blk.splitlines()
    header_lines: list[str] = []
    scenarios: list[list[str]] = []
    current_sc: list[str] | None = None
    pending_tags: list[str] = []

    for line in lines:
        stripped = line.strip()
        if re.match(r"^Scenario(?: Outline)?\s*:", stripped, re.IGNORECASE):
            if current_sc is not None:
                scenarios.append(current_sc)
            current_sc = pending_tags + [line]
            pending_tags = []
        elif stripped.startswith("@"):
            if current_sc is not None and re.match(r"^Scenario", current_sc[-1].strip(), re.IGNORECASE):
                pending_tags.append(line)
            elif current_sc is None:
                # Feature-level tags vs first scenario tags
                if any(re.match(r"^Feature\s*:", h.strip(), re.IGNORECASE) for h in header_lines):
                    pending_tags.append(line)
                else:
                    header_lines.append(line)
            else:
                # Tag before next scenario while inside previous scenario
                scenarios.append(current_sc)
                current_sc = None
                pending_tags = [line]
        else:
            if current_sc is None:
                if pending_tags:
                    header_lines.extend(pending_tags)
                    pending_tags = []
                header_lines.append(line)
            else:
                current_sc.append(line)

    if current_sc is not None:
        scenarios.append(current_sc)

    kept_scenarios: list[str] = []
    for sc_lines in scenarios:
        sc_text = "\n".join(sc_lines)
        ids = set(SCENARIO_ID_RE.findall(sc_text))
        if ids & only_scenario_ids:
            kept_scenarios.append(sc_text.rstrip())

    if not kept_scenarios:
        return ""
    header_txt = "\n".join(header_lines).rstrip()
    return (header_txt + "\n\n" + "\n\n".join(kept_scenarios)).strip()


def export_feature_file(
    spec_path: Path | str,
    out_path: Path | str | None = None,
    *,
    only_scenario_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Tek ACCEPTANCE_TEST_SPEC.md dosyasındaki ```gherkin bloklarını tek .feature dosyasına ayıklar."""
    spec_p = Path(spec_path).resolve()
    if not spec_p.is_file():
        raise FileNotFoundError(f"Spesifikasyon dosyası bulunamadı: {spec_p}")

    text = _read_text(spec_p)
    blocks = [m.group(1).strip() for m in GHERKIN_FENCE_RE.finditer(text) if m.group(1).strip()]
    if not blocks:
        raise ValueError(f"Dosyada hiç ```gherkin kod bloğu bulunamadı: {spec_p}")

    lang = "tr"
    cleaned_blocks: list[str] = []
    for blk in blocks:
        lm = LANGUAGE_HEADER_RE.search(blk)
        if lm:
            lang = lm.group(1).strip()
            blk = LANGUAGE_HEADER_RE.sub("", blk).strip()
        if only_scenario_ids is not None:
            blk = _filter_gherkin_block(blk, only_scenario_ids)
        if blk:
            cleaned_blocks.append(blk)

    header = f"# language: {lang}\n# Auto-exported from {spec_p.name}\n\n"
    combined = header + ("\n\n".join(cleaned_blocks) + "\n" if cleaned_blocks else "")

    feature_count = len(FEATURE_LINE_RE.findall(combined))
    scenario_count = len(SCENARIO_LINE_RE.findall(combined))

    resolved_out: str | None = None
    if out_path is not None:
        out_p = Path(out_path).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(combined, encoding="utf-8")
        resolved_out = out_p.as_posix()

    return {
        "feature_count": feature_count,
        "scenario_count": scenario_count,
        "out_path": resolved_out,
        "content": combined,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Projeden birleşik test envanteri çıkarır ve ACCEPTANCE_TEST_SPEC.md -> .feature ayıklar."
    )
    parser.add_argument("--root", default=".", help="Proje kök dizini")
    parser.add_argument("--peer", action="append", default=[], help="Opsiyonel kardeş repo yolu")
    parser.add_argument("--focus", default="", help="Virgülle ayrılmış odaklı modül listesi")
    parser.add_argument("--json", action="store_true", help="JSON çıktısı bas")
    parser.add_argument("--out", default="", help="Çıktı dosyası yolu")
    parser.add_argument("--emit-graph", action="store_true", help="docs/app-map.graph.json, CAPABILITY_MAP.md ve Mermaid .mmd üret")
    parser.add_argument("--export-feature", default="", help="Tek .md spesifikasyonundan saf .feature üret")
    args = parser.parse_args(argv)

    if args.export_feature:
        out_target = args.out or None
        res = export_feature_file(args.export_feature, out_target)
        if args.json:
            printable = {k: v for k, v in res.items() if k != "content"}
            print(json.dumps(printable, ensure_ascii=False, indent=2))
        else:
            print(
                f"[OK] Exported {res['feature_count']} Feature(s), {res['scenario_count']} Scenario(s)"
                + (f" -> {res['out_path']}" if res["out_path"] else "")
            )
        return 0

    focus_list = [f.strip() for f in args.focus.split(",") if f.strip()] if args.focus else None
    peers_list: list[Path | str] | None = list(args.peer) if args.peer else None
    inventory = build_test_inventory(args.root, peers=peers_list, focus=focus_list)
    if args.emit_graph:
        inventory["emitted_capability_artifacts"] = emit_capability_artifacts(args.root, inventory)
    payload = json.dumps(inventory, ensure_ascii=False, indent=2)

    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(payload + "\n", encoding="utf-8")

    if args.json or not args.out:
        print(payload)
    else:
        print(
            f"[OK] Inventory written to {args.out}: "
            f"{len(inventory['routes'])} routes, {len(inventory['endpoints'])} endpoints, "
            f"{len(inventory['requirements'])} reqs"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
