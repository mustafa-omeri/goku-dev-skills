#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Feature Architect v2 Full-Stack Deterministic Scanner CLI (`fa_scan.py`).

Executes:
  1. Multi-source verified discovery (`discovery.py`)
  2. Error-isolated deterministic analyzers (`analyzers/*`)
  3. Canonical Knowledge Graph assembly (`graph.py`)
  4. Snapshot v2 + backward-compatible v1 projection (`snapshot.py`)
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

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from fa_engine.analyzers.backend import BackendAnalyzer  # noqa: E402
from fa_engine.analyzers.base import Analyzer, AnalyzerContext, AnalyzerResult  # noqa: E402
from fa_engine.analyzers.frontend import FrontendAnalyzer  # noqa: E402
from fa_engine.cache import classify_incremental_changes  # noqa: E402
from fa_engine.discovery import discover_project  # noqa: E402
from fa_engine.graph import KnowledgeGraph, build_knowledge_graph, export_app_map_graph  # noqa: E402
from fa_engine.model import AnalyzerError, iter_repo_files  # noqa: E402
from fa_engine.sarif import compute_baseline_diff, export_sarif_v210, load_baseline_items  # noqa: E402
from fa_engine.snapshot import build_snapshot_v2  # noqa: E402


def _default_analyzers(
    run_build: bool = False,
    *,
    git_window: str = "",
    git_max_commits: int | None = None,
    openapi_base: str = "",
) -> list[Any]:
    analyzers: list[Any] = [
        FrontendAnalyzer(),
        BackendAnalyzer(),
    ]
    # Phase 2+ analyzers load dynamically as they are registered in fa_engine/analyzers/
    optional_modules = [
        ("fa_engine.analyzers.data", "DataGovernanceAnalyzer", {}),
        ("fa_engine.analyzers.supabase_baas", "SupabaseBaasAnalyzer", {}),
        ("fa_engine.analyzers.api_contract", "ApiContractAnalyzer", {"base_ref": openapi_base}),
        ("fa_engine.analyzers.authz", "AuthorizationSurfaceAnalyzer", {}),
        ("fa_engine.analyzers.build", "BuildHealthAnalyzer", {"run_build": run_build}),
        ("fa_engine.analyzers.fitness", "ArchitectureFitnessAnalyzer", {}),
        ("fa_engine.analyzers.ops_signals", "OperationsSignalsAnalyzer", {}),
        ("fa_engine.analyzers.adr", "AdrIntelligenceAnalyzer", {}),
        ("fa_engine.analyzers.skill_adapters", "SkillAdaptersAnalyzer", {}),
        ("fa_engine.analyzers.infra_configs", "InfraConfigsAnalyzer", {}),
        (
            "fa_engine.analyzers.git_hotspots",
            "GitHotspotsAnalyzer",
            {"git_window": git_window, "git_max_commits": git_max_commits},
        ),
    ]
    for mod_name, cls_name, kwargs in optional_modules:
        try:
            mod = __import__(mod_name, fromlist=[cls_name])
            cls = getattr(mod, cls_name)
            analyzers.append(cls(**kwargs) if kwargs else cls())
        except ImportError:
            continue
    return analyzers


def run_scan_with_graph(
    root: Path | str,
    *,
    peers: list[Path | str] | None = None,
    focus: list[str] | None = None,
    extra_analyzers: list[Analyzer] | None = None,
    run_build: bool = False,
    git_window: str = "",
    git_max_commits: int | None = None,
    openapi_base: str = "",
) -> tuple[dict[str, Any], KnowledgeGraph]:
    """Run deterministic L1/L2 scan and return `(snapshot_v2_dict, knowledge_graph)`."""
    profile = discover_project(root, explicit_peers=peers)
    ctx = AnalyzerContext(profile=profile)

    analyzers = _default_analyzers(
        run_build=run_build,
        git_window=git_window,
        git_max_commits=git_max_commits,
        openapi_base=openapi_base,
    )
    if extra_analyzers:
        analyzers.extend(extra_analyzers)

    results: list[AnalyzerResult] = []
    failed: list[AnalyzerError] = []

    for analyzer in analyzers:
        try:
            applicable, reason = analyzer.applies(profile)
            if not applicable:
                res = analyzer.analyze(ctx) if analyzer.name == "backend" else AnalyzerResult(
                    analyzer=analyzer.name,
                    version=getattr(analyzer, "version", "2.0.0"),
                    applicable=False,
                    applicability_reason=reason,
                )
                results.append(res)
                continue
            res = analyzer.analyze(ctx)
            results.append(res)
        except Exception as exc:
            failed.append(AnalyzerError(analyzer=getattr(analyzer, "name", "unknown"), message=str(exc)))

    kg, graph_facts = build_knowledge_graph(profile, results, ctx.shared_state)

    # Emit discovery conflict facts if present
    if profile.has_schema_conflict:
        from fa_engine.model import EvidenceRef, Fact

        kinds = ", ".join(sorted({s.kind for s in profile.schema_sources}))
        first_src = profile.schema_sources[0]
        graph_facts.append(
            Fact.create(
                fact_id="DISC-SCHEMA-001",
                code="SCHEMA_SOURCE_CONFLICT",
                category="ARCHITECTURE",
                fact_type="structural",
                severity="HIGH",
                summary=f"Multiple competing database schema sources detected ({kinds}); authoritative schema source is ambiguous.",
                location=f"{first_src.path}:1",
                evidence=[
                    EvidenceRef(
                        kind="config",
                        level="L1",
                        derivation="manifest",
                        ref=f"{s.path}:1",
                        line=1,
                        excerpt=f"{s.kind} ({s.entities_count} definitions)",
                    )
                    for s in profile.schema_sources
                ],
            )
        )

    # Emit missing PRD / product specification reconciliation fact for non-trivial apps
    fe_routes = ctx.shared_state.get("frontend", {}).get("declared_routes", [])
    be_eps = ctx.shared_state.get("backend", {}).get("endpoints", [])
    has_primary_prd = any(not p.startswith("peer_") for p in profile.prd_files)
    if not has_primary_prd and (len(fe_routes) >= 4 or len(be_eps) >= 4):
        from fa_engine.model import EvidenceRef, Fact

        peer_prd_hint = (
            f" (peer spec found: `{', '.join(profile.prd_files)}`, but primary repo has no `PRODUCT.md`/PRD)"
            if profile.prd_files
            else ""
        )
        graph_facts.append(
            Fact.create(
                fact_id="DISC-PRD-001",
                code="MISSING_PRD_SPEC",
                category="PRODUCT",
                fact_type="structural",
                severity="MEDIUM",
                summary=(
                    f"No formal `PRODUCT.md` or PRD specification found in primary root (`{len(fe_routes)}` routes, "
                    f"`{len(be_eps)}` endpoints){peer_prd_hint}; product requirements and council decisions must be reconciled into `PRODUCT.md`."
                ),
                location="PRODUCT.md:1",
                evidence=[
                    EvidenceRef(
                        kind="doc",
                        level="L1",
                        derivation="manifest",
                        ref="PRODUCT.md:1",
                        line=1,
                        excerpt=f"primary_prd_files=0; peer_prd_files={len(profile.prd_files)}",
                    )
                ],
            )
        )

    snapshot = build_snapshot_v2(
        profile=profile,
        focus=focus,
        analyzer_results=results,
        failed_analyzers=failed,
        kg=kg,
        extra_facts=graph_facts,
        shared_state=ctx.shared_state,
    )
    return snapshot, kg


def run_scan_full(
    root: Path | str,
    *,
    peers: list[Path | str] | None = None,
    focus: list[str] | None = None,
    extra_analyzers: list[Analyzer] | None = None,
    run_build: bool = False,
) -> tuple[dict[str, Any], KnowledgeGraph, dict[str, Any]]:
    """Run deterministic L1/L2 scan and return `(snapshot_v2_dict, knowledge_graph, app_map_graph)`."""
    profile = discover_project(root, explicit_peers=peers)
    ctx = AnalyzerContext(profile=profile)
    analyzers = _default_analyzers(run_build=run_build)
    if extra_analyzers:
        analyzers.extend(extra_analyzers)

    results: list[AnalyzerResult] = []
    failed: list[AnalyzerError] = []
    for analyzer in analyzers:
        try:
            applicable, reason = analyzer.applies(profile)
            if not applicable:
                res = analyzer.analyze(ctx) if analyzer.name == "backend" else AnalyzerResult(
                    analyzer=analyzer.name,
                    version=getattr(analyzer, "version", "2.0.0"),
                    applicable=False,
                    applicability_reason=reason,
                )
                results.append(res)
                continue
            results.append(analyzer.analyze(ctx))
        except Exception as exc:
            failed.append(AnalyzerError(analyzer=getattr(analyzer, "name", "unknown"), message=str(exc)))

    kg, graph_facts = build_knowledge_graph(profile, results, ctx.shared_state)
    snapshot = build_snapshot_v2(
        profile=profile,
        focus=focus,
        analyzer_results=results,
        failed_analyzers=failed,
        kg=kg,
        extra_facts=graph_facts,
        shared_state=ctx.shared_state,
    )
    app_map_graph = export_app_map_graph(kg, profile, ctx.shared_state, project_slug=profile.root.name)
    return snapshot, kg, app_map_graph


def run_scan(
    root: Path | str,
    *,
    peers: list[Path | str] | None = None,
    focus: list[str] | None = None,
    extra_analyzers: list[Analyzer] | None = None,
    run_build: bool = False,
    git_window: str = "",
    git_max_commits: int | None = None,
    openapi_base: str = "",
) -> dict[str, Any]:
    """Public seam returning deterministic Snapshot v2 dictionary."""
    snapshot, _ = run_scan_with_graph(
        root,
        peers=peers,
        focus=focus,
        extra_analyzers=extra_analyzers,
        run_build=run_build,
        git_window=git_window,
        git_max_commits=git_max_commits,
        openapi_base=openapi_base,
    )
    return snapshot


def _format_summary_markdown(snap: dict[str, Any]) -> str:
    radar = snap["readiness_radar"]
    disc = snap["discovery_metadata"]
    lines = [
        "# Feature Architect v2 — Deterministic System Intelligence Summary",
        "",
    ]
    if disc["confirmed_peers"]:
        for c in disc.get("peer_candidates", []):
            if c.get("confirmed"):
                lines.append(
                    f"> 🔗 **Sibling Peer Bound Automatically:** `{c['name']}` (`{c['path']}`) — confidence={c['confidence']} ({'; '.join(c.get('signals', []))})"
                )
        lines.append("")
    lines.extend(
        [
            f"- **Root:** `{snap['project_metadata']['root']}` · **Topology:** `{snap['project_metadata']['topology']}` · **Tenancy:** `{snap['project_metadata']['tenancy_model']}`",
            f"- **Verified Peers:** `{', '.join(disc['confirmed_peers']) or 'none'}`",
            f"- **PRD / Product Specs:** `{', '.join(disc.get('prd_files', [])) or 'NONE (MISSING_PRD_SPEC)'}`",
            f"- **Input Hash:** `{snap['input_hash']}`",
        "",
        "## 4-Axis Measured Readiness Radar",
        f"1. **Analysis Coverage:** `{radar['analysis_coverage_files']}` files scanned (`{radar['failed_analyzers_count']}` analyzer failures)",
        f"2. **Knowledge Graph Pipeline Integrity:** `{radar['pipeline_integrity_pct']}%` (`{snap['graph_summary']['unresolved_edges_count']}` unresolved edges)",
        f"3. **Confirmed Structural Risks:** CRITICAL={radar['confirmed_risks']['CRITICAL']} · HIGH={radar['confirmed_risks']['HIGH']} · MEDIUM={radar['confirmed_risks']['MEDIUM']}",
        f"4. **Inferred Risks (Needs L2/L3 Verification):** CRITICAL={radar['inferred_risks']['CRITICAL']} · HIGH={radar['inferred_risks']['HIGH']} · MEDIUM={radar['inferred_risks']['MEDIUM']} (Max Depth: `{radar['max_verification_level']}`)",
            "",
            f"## Top Structural & Contract Facts (`{len(snap['facts'])}` total)",
        ]
    )
    for f in snap["facts"][:25]:
        lines.append(
            f"- **[{f['status']} · {f['severity']} · conf={f['confidence']}]** `{f['code']}` at `{f['location']}` — {f['summary']}"
        )
    if not snap["facts"]:
        lines.append("- Zero structural issues detected.")
    ev_sum = snap.get("evolutionary_summary")
    if isinstance(ev_sum, dict):
        lines.extend(
            [
                "",
                "## Evolutionary Summary (Git Hotspots)",
                f"- **Window Used:** `{ev_sum.get('window_used')}` (max `{ev_sum.get('max_commits_used')}`, adaptive_widened=`{ev_sum.get('adaptive_widened')}`, commits=`{ev_sum.get('commits_analyzed')}`, shallow=`{ev_sum.get('is_shallow')}`)",
                f"- **Top Hotspots:** `{', '.join(ev_sum.get('hotspot_files', [])[:5]) or 'none'}` · **Temporal Couplings:** `{len(ev_sum.get('temporal_couplings', []))}`",
            ]
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Feature Architect v2 — Full-Stack Deterministic Scanner")
    parser.add_argument("--root", default=".", help="Target project root directory")
    parser.add_argument("--peer", action="append", default=[], help="Optional explicit peer repo path")
    parser.add_argument("--focus", default="", help="Comma-separated focus areas")
    parser.add_argument("--build", action="store_true", help="Run non-destructive temporary bundle check (L2)")
    parser.add_argument("--incremental", action="store_true", help="Opt-in content/structural cache classification under .fa/cache")
    parser.add_argument("--git-window", default="", help="Override git hotspot window (e.g. '6 months ago', '2026-01-01')")
    parser.add_argument("--git-max-commits", type=int, default=None, help="Override max commits analyzed for git hotspots (1..2000)")
    parser.add_argument("--openapi-base", default="", help="Optional git ref for OpenAPI breaking-change diff (e.g. HEAD, origin/main)")
    parser.add_argument("--baseline", default="", help="Optional prior snapshot/merged/SARIF path for baseline diff")
    parser.add_argument("--sarif-out", default="", help="Optional path to export findings as OASIS SARIF 2.1.0")
    parser.add_argument("--out-dir", default="", help="Optional directory to persist context-snapshot.json & knowledge-graph.json")
    parser.add_argument("--format", choices=["json", "md"], default="json", help="Stdout output format")
    args = parser.parse_args(argv)

    root_path = Path(args.root)
    if not root_path.is_dir():
        print(f"[ERROR] Root directory does not exist: {args.root}", file=sys.stderr)
        return 2
    for p in args.peer:
        if not Path(p).is_dir():
            print(f"[ERROR] Peer directory does not exist: {p}", file=sys.stderr)
            return 2

    from fa_engine.analyzers.api_contract import validate_git_ref
    from fa_engine.analyzers.git_hotspots import validate_git_window, validate_max_commits

    try:
        validated_window = validate_git_window(args.git_window)
        validated_max_commits = validate_max_commits(args.git_max_commits)
        validated_openapi_base = validate_git_ref(args.openapi_base)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    focus_list = [f.strip() for f in args.focus.split(",") if f.strip()] if args.focus else None
    snapshot, kg = run_scan_with_graph(
        root_path,
        peers=args.peer or None,
        focus=focus_list,
        run_build=args.build,
        git_window=validated_window,
        git_max_commits=validated_max_commits,
        openapi_base=validated_openapi_base,
    )

    if args.incremental:
        tracked_files = list(iter_repo_files(root_path))
        snapshot["incremental_summary"] = classify_incremental_changes(root_path, tracked_files)

    if args.baseline:
        base_path = Path(args.baseline)
        if not base_path.is_file():
            print(f"[ERROR] Baseline file does not exist: {args.baseline}", file=sys.stderr)
            return 2
        base_doc = json.loads(base_path.read_text(encoding="utf-8", errors="replace"))
        snapshot["baseline_diff"] = compute_baseline_diff(
            snapshot.get("facts", []),
            load_baseline_items(base_doc),
        )

    if args.sarif_out:
        sarif_path = Path(args.sarif_out)
        sarif_path.parent.mkdir(parents=True, exist_ok=True)
        sarif_doc = export_sarif_v210(snapshot.get("facts", []))
        sarif_path.write_text(json.dumps(sarif_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    disc = snapshot.get("discovery_metadata", {})
    for c in disc.get("peer_candidates", []):
        if c.get("confirmed"):
            print(
                f"🔗 [FA-ENGINE] Sibling Peer Bound: {c['name']} ({c['path']}) — confidence={c['confidence']} [{'; '.join(c.get('signals', []))}]",
                file=sys.stderr,
            )

    if args.out_dir:
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        snap_file = out / "context-snapshot.json"
        kg_file = out / "knowledge-graph.json"
        kg_dict = kg.to_dict()
        snap_file.write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        kg_file.write_text(
            json.dumps(kg_dict, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        from fa_engine.artifact_manifest import (
            compute_kg_structure_hash,
            compute_snapshot_structure_hash,
            resolve_safe_rel_path,
            upsert_artifacts,
        )

        rel_kg = resolve_safe_rel_path(root_path, kg_file)
        rel_snap = resolve_safe_rel_path(root_path, snap_file)
        if rel_kg and rel_snap:
            upsert_artifacts(
                root_path,
                [
                    {
                        "role": "canonical_graph",
                        "schema": kg_dict.get("schema_version", "feature-architect/knowledge-graph@2"),
                        "path": rel_kg,
                        "structure_hash": compute_kg_structure_hash(kg_dict),
                        "producer": "feature-architect/fa_scan.py",
                    },
                    {
                        "role": "context_snapshot",
                        "schema": snapshot.get("schema_version", "feature-architect/snapshot@2"),
                        "path": rel_snap,
                        "structure_hash": compute_snapshot_structure_hash(snapshot),
                        "producer": "feature-architect/fa_scan.py",
                    },
                ],
            )
        else:
            print(
                "[SKIP] artifact-manifest: --out-dir proje kökü dışında olduğu için manifest güncellenmedi.",
                file=sys.stderr,
            )

    if args.format == "md":
        print(_format_summary_markdown(snapshot))
    else:
        print(json.dumps(snapshot, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
