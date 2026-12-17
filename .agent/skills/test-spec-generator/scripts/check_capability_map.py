#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CAPABILITY_MAP.md, app-map.graph.json ve Mermaid Sequence Diyagramları Tazelik Kapısı.

`docs/CAPABILITY_MAP.md` ile canlı kod tabanının (`fa_scan` / Graph IR `structureHash`)
asla birbirinden kopmamasını deterministik olarak garanti eder.

Denetim Kodları:
  E1_MISSING_CAPABILITY_MAP  - Uygulama kodu var ancak `docs/CAPABILITY_MAP.md` veya `docs/app-map.graph.json` eksik.
  E2_HASH_MISMATCH           - `CAPABILITY_MAP.md` içindeki `<!-- GRAPH-HASH: ... -->` ile JSON `structureHash` uyuşmuyor.
  E3_STALE_AGAINST_CODE      - Canlı kod taramasından çıkan `structureHash`, kayıtlı haritadan farklı (harita bayat).
  E4_MISSING_DIAGRAMS        - Graf akışlarından (`flowId`) biri için `docs/diagrams/<FLOW_ID>.mmd` eksik.
"""
from __future__ import annotations

import argparse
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
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import test_spec_scanner  # noqa: E402

GRAPH_HASH_RE = re.compile(r"<!--\s*GRAPH-HASH:\s*([a-f0-9]+)\s*-->")
APP_DIR_CANDIDATES = ("src", "app", "packages", "apps", "frontend/src", "backend/src", "server/src")


def is_in_scope(root: Path) -> tuple[bool, str]:
    """Projenin CAPABILITY_MAP kapısı kapsamında olup olmadığını belirler."""
    is_meta_tooling = (
        (root / ".agent" / "skills-catalog.html").is_file()
        and not (root / "src").is_dir()
        and not (root / "packages").is_dir()
    )
    if is_meta_tooling:
        return False, "meta-tooling deposu (kapsam dışı)"
    for rel in APP_DIR_CANDIDATES:
        if (root / rel).is_dir():
            return True, f"uygulama kaynak dizini bulundu: {rel}/"
    if (root / "docs" / "CAPABILITY_MAP.md").is_file() or (root / "docs" / "app-map.graph.json").is_file():
        return True, "mevcut yetenek haritası bulundu"
    return False, "uygulama kaynak dizini bulunamadı (kapsam dışı)"


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1", errors="replace")


def verify_capability_map(
    project_root: Path | str,
    *,
    check_code: bool = True,
    auto_sync: bool = False,
) -> dict[str, Any]:
    """`CAPABILITY_MAP.md`, `app-map.graph.json` ve diyagramların canlı koda tazeliğini doğrular."""
    root = Path(project_root).resolve()
    in_scope, reason = is_in_scope(root)
    if not in_scope:
        return {"status": "SKIPPED", "reason": reason, "errors": [], "warnings": [], "synced": False}

    graph_path = root / "docs" / "app-map.graph.json"
    cap_path = root / "docs" / "CAPABILITY_MAP.md"
    diag_dir = root / "docs" / "diagrams"

    synced_info: dict[str, Any] | None = None
    inv: dict[str, Any] | None = None
    live_hash = ""
    if check_code or auto_sync:
        inv = test_spec_scanner.build_test_inventory(root)
        live_graph = inv.get("app_map_graph") or {"schemaVersion": "app-map/graph@1", "nodes": [], "edges": [], "orphans": []}
        live_hash = test_spec_scanner.compute_graph_structure_hash(live_graph)

    def _inspect_current() -> tuple[list[dict[str, str]], list[dict[str, str]], str]:
        errors: list[dict[str, str]] = []
        warnings: list[dict[str, str]] = []
        stored_hash = ""

        if not graph_path.is_file() or not cap_path.is_file():
            missing = [p.name for p in (cap_path, graph_path) if not p.is_file()]
            errors.append({
                "code": "E1_MISSING_CAPABILITY_MAP",
                "message": (
                    f"Eksik yetenek haritası dosyası ({', '.join(missing)}). "
                    "Oluşturmak için: python .agent/skills/test-spec-generator/scripts/check_capability_map.py --sync"
                ),
            })
            return errors, warnings, stored_hash

        try:
            graph_data = json.loads(_read_text(graph_path))
        except Exception as exc:
            errors.append({"code": "E2_HASH_MISMATCH", "message": f"docs/app-map.graph.json okunamadı: {exc}"})
            return errors, warnings, stored_hash

        stored_hash = str(graph_data.get("structureHash") or "")
        computed_from_file = test_spec_scanner.compute_graph_structure_hash(graph_data)
        cap_txt = _read_text(cap_path)
        m_hash = GRAPH_HASH_RE.search(cap_txt)
        md_hash = m_hash.group(1) if m_hash else ""

        if not stored_hash or stored_hash != computed_from_file or md_hash != stored_hash:
            errors.append({
                "code": "E2_HASH_MISMATCH",
                "message": (
                    f"CAPABILITY_MAP.md ({md_hash or 'yok'}) ile app-map.graph.json ({stored_hash or 'yok'} / dosya={computed_from_file}) "
                    "structureHash uyuşmuyor. Haritayı `--sync` ile yenileyin."
                ),
            })

        if check_code and live_hash and stored_hash != live_hash:
            errors.append({
                "code": "E3_STALE_AGAINST_CODE",
                "message": (
                    f"Kod tabanı değişti: canlı structureHash={live_hash} ≠ kayıtlı={stored_hash or 'yok'}. "
                    "`CAPABILITY_MAP.md` ve Mermaid diyagramları bayat (`--sync` koşun)."
                ),
            })

        expected_flows = sorted(
            {
                str(n.get("flowId"))
                for n in graph_data.get("nodes", [])
                if n.get("flowId")
            }
            | {
                str(e.get("flowId"))
                for e in graph_data.get("edges", [])
                if e.get("flowId")
            }
        )
        missing_diags = [fid for fid in expected_flows if not (diag_dir / f"{fid}.mmd").is_file()]
        if missing_diags:
            sample = ", ".join(missing_diags[:5])
            errors.append({
                "code": "E4_MISSING_DIAGRAMS",
                "message": f"{len(missing_diags)} akış için `docs/diagrams/*.mmd` eksik ({sample}).",
            })

        return errors, warnings, stored_hash

    errors, warnings, stored_hash = _inspect_current()
    if errors and auto_sync and inv is not None:
        synced_info = test_spec_scanner.emit_capability_artifacts(root, inv, force=True)
        errors, warnings, stored_hash = _inspect_current()

    status = "FAIL" if errors else "PASS"
    return {
        "status": status,
        "root": root.as_posix(),
        "structure_hash": stored_hash,
        "live_hash": live_hash or stored_hash,
        "errors": errors,
        "warnings": warnings,
        "synced": bool(synced_info),
        "sync_info": synced_info,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CAPABILITY_MAP.md ve Graph IR tazelik kapısı")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Proje kök dizini")
    parser.add_argument("--check", action="store_true", help="Salt doğrulama modu (varsayılan)")
    parser.add_argument("--sync", action="store_true", help="Bayat veya eksikse otomatik --emit-graph ile eşitle")
    parser.add_argument("--skip-code-scan", action="store_true", help="Hızlı hash/dosya kontrolü (tam kod taraması olmadan)")
    parser.add_argument("--json", action="store_true", help="JSON çıktı üret")
    args = parser.parse_args(argv)

    res = verify_capability_map(
        args.root,
        check_code=not args.skip_code_scan,
        auto_sync=args.sync,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif res["status"] == "SKIPPED":
        print(f"[SKIP] check_capability_map: {res['reason']}")
    elif res["status"] == "PASS":
        sync_note = " (otomatik senkronize edildi)" if res["synced"] else ""
        print(f"[OK] check_capability_map: CAPABILITY_MAP.md & app-map.graph.json güncel (hash={res['structure_hash']}){sync_note}.")
    else:
        for e in res["errors"]:
            print(f"  [ERR] [{e['code']}] {e['message']}")
        print(f"[FAIL] check_capability_map: {len(res['errors'])} hata.")

    return 1 if res["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
