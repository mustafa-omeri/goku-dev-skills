#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tip-Uyarlamalı FEATURE_MAP.md Ayrıştırıcı ve Drift Kapısı (check_feature_map.py).

Projelerdeki FEATURE_MAP.md dosyasını ayrıştırır (UI rotaları, API endpoint'leri,
CLI komutları) ve isteğe bağlı olarak kod tabanındaki aktif yüzeylerle karşılaştırıp
harita sapmasını (drift) raporlar.

Kullanım:
  python .agent/skills/musgoku/scripts/check_feature_map.py
  python .agent/skills/musgoku/scripts/check_feature_map.py --root <dir> --json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ENDPOINT_RE = re.compile(r"`((?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/[^`\s]+)`")
ROUTE_RE = re.compile(r"`(/[A-Za-z0-9_:/\-.*?=&]*)`")
ROW_RE = re.compile(r"^\|\s*(FM-(UI|API|CLI)-\d+)\s*\|\s*([^|]+)\|")


def parse_feature_map(path: Path) -> Dict[str, Any]:
    """FEATURE_MAP.md içinden UI rotaları, API uç noktaları ve CLI komutlarını çıkarır."""
    routes: List[str] = []
    endpoints: List[str] = []
    cli_commands: List[str] = []
    entries: List[Dict[str, str]] = []

    if not path.is_file():
        return {"exists": False, "routes": routes, "endpoints": endpoints, "cli_commands": cli_commands, "entries": entries}

    text = path.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        m = ROW_RE.match(line.strip())
        if not m:
            continue
        fm_id, kind, target_cell = m.group(1), m.group(2), m.group(3).strip()
        target = target_cell.strip("`").strip()
        entries.append({"id": fm_id, "kind": kind, "target": target})
        if kind == "API":
            em = ENDPOINT_RE.search(target_cell)
            ep = em.group(1) if em else target
            if ep and ep not in endpoints:
                endpoints.append(ep)
        elif kind == "UI":
            rm = ROUTE_RE.search(target_cell)
            rt = rm.group(1) if rm else target
            if rt and rt not in routes:
                routes.append(rt)
        elif kind == "CLI":
            if target and target not in cli_commands:
                cli_commands.append(target)

    return {
        "exists": True,
        "path": str(path),
        "routes": routes,
        "endpoints": endpoints,
        "cli_commands": cli_commands,
        "entries": entries,
    }


def detect_drift(
    parsed: Dict[str, Any],
    code_routes: Optional[Set[str]] = None,
    code_endpoints: Optional[Set[str]] = None,
) -> Dict[str, List[str]]:
    """Haritada eksik kalan kod rotalarını ve API uç noktalarını tespit eder."""
    mapped_routes = set(parsed.get("routes", []))
    mapped_endpoints = set(parsed.get("endpoints", []))

    missing_routes = sorted((code_routes or set()) - mapped_routes)
    missing_endpoints = sorted((code_endpoints or set()) - mapped_endpoints)
    return {
        "missing_routes": missing_routes,
        "missing_endpoints": missing_endpoints,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="FEATURE_MAP.md doğrulama ve drift kapısı")
    parser.add_argument("--root", default=".", help="Proje kök dizini")
    parser.add_argument("--json", action="store_true", help="JSON çıktısı")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    fm_path = root / "FEATURE_MAP.md"
    if not fm_path.is_file():
        fm_path = root / "docs" / "FEATURE_MAP.md"

    parsed = parse_feature_map(fm_path)
    if not parsed["exists"]:
        msg = "FEATURE_MAP.md bulunamadı (kapsam dışı / şablon: .agent/templates/FEATURE_MAP.template.md)."
        if args.json:
            print(json.dumps({"ok": True, "skipped": True, "message": msg}, ensure_ascii=False, indent=2))
        else:
            print(f"[SKIP] {msg}")
        return 0

    total = len(parsed["entries"])
    ok = total > 0
    if args.json:
        print(json.dumps({"ok": ok, "skipped": False, **parsed}, ensure_ascii=False, indent=2))
    else:
        if ok:
            print(
                f"[OK] FEATURE_MAP.md geçerli: {len(parsed['routes'])} UI rota, "
                f"{len(parsed['endpoints'])} API uç noktası, {len(parsed['cli_commands'])} CLI komut."
            )
        else:
            print("[FAIL] FEATURE_MAP.md mevcut ancak hiç FM-UI/FM-API/FM-CLI satırı içermiyor.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
