#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Canonical Knowledge Graph Query CLI (`kg_query.py`).

Provides deterministic queries over `knowledge-graph.json` (or live `--root`):
  - `trace --from <NodeId> [--depth N]`
  - `unresolved [--kind k1,k2]`
  - `consumers <NodeId> [--depth N]`
  - `impact <NodeId> [--depth N]`
  - `diff-impact [--file path ...] [--staged] [--base ref] [--write-overlay] [--include-snippets]`
  - `snippet <rel_path> [--start N] [--end M]`
  - `role-surface <RoleName>`
  - `summary`
"""
from __future__ import annotations

import argparse
import json
import subprocess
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

from fa_engine.graph import KnowledgeGraph, write_diff_overlay  # noqa: E402
from fa_engine.model import Edge, Node  # noqa: E402
from fa_engine.snippets import read_sandboxed_snippet  # noqa: E402


def _collect_git_changed_files(root: Path, *, staged: bool = False, base: str = "") -> list[str]:
    changed: list[str] = []
    if base:
        cmd = ["git", "-C", str(root), "diff", "--name-only", f"{base}...HEAD"]
    elif staged:
        cmd = ["git", "-C", str(root), "diff", "--cached", "--name-only"]
    else:
        cmd = ["git", "-C", str(root), "diff", "--name-only", "HEAD"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode == 0:
        changed.extend(line.strip() for line in proc.stdout.splitlines() if line.strip())
    if not base and not staged:
        untracked = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--others", "--exclude-standard"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if untracked.returncode == 0:
            changed.extend(line.strip() for line in untracked.stdout.splitlines() if line.strip())
    return sorted(set(changed))


def load_kg_from_file(path: Path) -> KnowledgeGraph:
    raw = json.loads(path.read_text(encoding="utf-8"))
    kg = KnowledgeGraph()
    for n in raw.get("nodes", []):
        kg.add_node(
            Node(
                id=n["id"],
                kind=n["kind"],
                name=n["name"],
                file=n.get("file", ""),
                line=int(n.get("line", 1)),
                root_label=n.get("root_label", "primary"),
                attrs=dict(n.get("attrs") or {}),
            )
        )
    for e in raw.get("edges", []):
        kg.add_edge(
            Edge(
                source=e["source"],
                target=e["target"],
                kind=e["kind"],
                derivation=e.get("derivation", "syntax"),
                evidence_ref=e.get("evidence_ref", ""),
                unresolved=bool(e.get("unresolved", False)),
                attrs=dict(e.get("attrs") or {}),
            )
        )
    return kg


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Feature Architect v2 — Canonical Knowledge Graph Query CLI")
    parser.add_argument("--kg", default="", help="Path to persisted knowledge-graph.json")
    parser.add_argument("--root", default="", help="Optional project root to build KG on the fly if --kg is omitted")

    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_trace = sub.add_parser("trace", help="Trace outgoing causal chain from a node")
    p_trace.add_argument("--from", dest="start_node", required=True, help="Starting node ID (e.g. Hook:useMetrics)")
    p_trace.add_argument("--depth", type=int, default=6)

    p_unres = sub.add_parser("unresolved", help="List unresolved broken edges in the Knowledge Graph")
    p_unres.add_argument("--kind", default="", help="Comma-separated edge kinds (e.g. handled_by,navigates_to)")

    p_cons = sub.add_parser("consumers", help="List upstream consumers of an endpoint, hook, or entity")
    p_cons.add_argument("target_node", help="Target node ID")
    p_cons.add_argument("--depth", type=int, default=4)

    p_imp = sub.add_parser("impact", help="Compute upstream & downstream blast radius for a node")
    p_imp.add_argument("node_id", help="Node ID to evaluate")
    p_imp.add_argument("--depth", type=int, default=3)

    p_diff = sub.add_parser("diff-impact", help="Map changed files to KG nodes and compute diff blast radius")
    p_diff.add_argument("--file", dest="files", action="append", default=[], help="Changed project-relative file path (repeatable)")
    p_diff.add_argument("--files-json", default="", help="Optional JSON file containing array of changed paths")
    p_diff.add_argument("--staged", action="store_true", help="Inspect staged git diff files")
    p_diff.add_argument("--base", default="", help="Compare <base>...HEAD")
    p_diff.add_argument("--depth", type=int, default=2)
    p_diff.add_argument("--write-overlay", action="store_true", help="Persist .agent/plans/diff-overlay.json")
    p_diff.add_argument("--overlay-out", default="", help="Custom relative path for diff-overlay.json")
    p_diff.add_argument("--include-snippets", action="store_true", help="Attach path-sandboxed snippets for changed/affected files")

    p_snip = sub.add_parser("snippet", help="Read a path-sandboxed source snippet inside project root")
    p_snip.add_argument("rel_path", help="Project-relative file path")
    p_snip.add_argument("--start", type=int, default=1)
    p_snip.add_argument("--end", type=int, default=40)

    p_role = sub.add_parser("role-surface", help="Inspect UI visibility and endpoint authorization for a role")
    p_role.add_argument("role_name", help="Role identifier (e.g. ADMIN, ORG_MANAGER)")

    sub.add_parser("summary", help="Emit Knowledge Graph node/edge integrity summary")

    args = parser.parse_args(argv)

    root_dir: Path | None = Path(args.root).resolve() if args.root else None
    if args.subcommand == "snippet":
        if root_dir is None:
            if args.kg:
                root_dir = Path(args.kg).resolve().parent
            else:
                print("[ERROR] --root <project-dir> is required for `snippet`.", file=sys.stderr)
                return 2
        if not root_dir.is_dir():
            print(f"[ERROR] Root directory not found: {root_dir}", file=sys.stderr)
            return 2
        try:
            snip_payload = read_sandboxed_snippet(root_dir, args.rel_path, start_line=args.start, end_line=args.end)
            print(json.dumps(snip_payload, ensure_ascii=False, indent=2))
            return 0
        except (ValueError, FileNotFoundError) as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
            return 1

    if args.kg:
        kg_file = Path(args.kg)
        if not kg_file.is_file():
            print(f"[ERROR] Knowledge Graph file not found: {args.kg}", file=sys.stderr)
            return 2
        kg = load_kg_from_file(kg_file)
        if root_dir is None:
            root_dir = kg_file.resolve().parent
    elif args.root:
        if not root_dir or not root_dir.is_dir():
            print(f"[ERROR] Root directory not found: {args.root}", file=sys.stderr)
            return 2
        from fa_scan import run_scan_with_graph

        _, kg = run_scan_with_graph(root_dir)
    else:
        print("[ERROR] Either --kg <knowledge-graph.json> or --root <project-dir> is required.", file=sys.stderr)
        return 2

    payload: dict[str, Any]
    if args.subcommand == "trace":
        payload = kg.trace(args.start_node, max_depth=args.depth)
    elif args.subcommand == "unresolved":
        kinds = {k.strip() for k in args.kind.split(",") if k.strip()} if args.kind else None
        unres = kg.unresolved_edges(kind_filter=kinds)
        payload = {"count": len(unres), "unresolved": unres}
    elif args.subcommand == "consumers":
        cons = kg.consumers(args.target_node, max_depth=args.depth)
        payload = {"target": args.target_node, "count": len(cons), "consumers": cons}
    elif args.subcommand == "impact":
        payload = kg.impact(args.node_id, max_depth=args.depth)
    elif args.subcommand == "diff-impact":
        changed = list(args.files or [])
        if args.files_json:
            fj = Path(args.files_json)
            if not fj.is_file():
                print(f"[ERROR] --files-json not found: {args.files_json}", file=sys.stderr)
                return 2
            raw_list = json.loads(fj.read_text(encoding="utf-8"))
            if isinstance(raw_list, list):
                changed.extend(str(x) for x in raw_list)
        if not changed and root_dir is not None:
            changed = _collect_git_changed_files(root_dir, staged=args.staged, base=args.base)

        payload = kg.diff_impact(changed, max_depth=args.depth, base_ref=args.base)

        if args.include_snippets and root_dir is not None:
            snippets_out: dict[str, Any] = {}
            for rf in sorted(set(payload["changed_files"] + payload["affected_files"])):
                try:
                    snippets_out[rf] = read_sandboxed_snippet(root_dir, rf, start_line=1, end_line=40)
                except (ValueError, FileNotFoundError) as exc:
                    snippets_out[rf] = {"ok": False, "error": str(exc)}
            payload["snippets"] = snippets_out

        if args.write_overlay or args.overlay_out:
            if root_dir is None:
                print("[ERROR] --root is required to write diff-overlay.json", file=sys.stderr)
                return 2
            ov_arg = Path(args.overlay_out) if args.overlay_out else None
            written = write_diff_overlay(root_dir, payload, overlay_path=ov_arg)
            payload["overlay_file"] = written.resolve().relative_to(root_dir.resolve()).as_posix()
    elif args.subcommand == "role-surface":
        payload = kg.role_surface(args.role_name)
    else:
        payload = kg.integrity_summary()

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
