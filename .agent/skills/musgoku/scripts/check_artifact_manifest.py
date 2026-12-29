#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kanonik Proje Artefakt Manifesti (`docs/architecture/artifact-manifest.json`) doğrulama kapısı.

Sözleşme: `skillsetworks/artifact-manifest@1`
Çekirdek motor: `.agent/skills/feature-architect/scripts/fa_engine/artifact_manifest.py`

Denetim Kodları:
  E_MISSING_MANIFEST  - `--require-manifest` aktifken manifest dosyası eksik.
  E_INVALID_JSON      - Manifest veya işaret edilen JSON okunamadı.
  E_BAD_SCHEMA        - `schema_version`, `artifacts` (list), zorunlu alan veya çıplak 16-hex hash geçersiz.
  E_PATH_ESCAPE       - Mutlak yol, `..`, Windows `\\` veya proje kökü dışına çıkan symlink tespit edildi.
  E_MISSING_ARTIFACT  - Manifestte kayıtlı `path` / `graph_path` dosyası diskte yok.
  E_HASH_MISMATCH     - Dosyanın canlı yapısal hash'i manifestteki `structure_hash` ile uyuşmuyor.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

SKILLS_ROOT = Path(__file__).resolve().parents[2]
FA_SCRIPTS_DIR = SKILLS_ROOT / "feature-architect" / "scripts"
if str(FA_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(FA_SCRIPTS_DIR))

from fa_engine.artifact_manifest import verify_artifact_manifest  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="skillsetworks/artifact-manifest@1 doğrulama kapısı")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Proje kök dizini")
    parser.add_argument("--check", action="store_true", help="Salt doğrulama modu (varsayılan)")
    parser.add_argument("--require-manifest", action="store_true", help="Manifest yoksa FAIL dön")
    parser.add_argument("--json", action="store_true", help="JSON çıktı üret")
    args = parser.parse_args(argv)

    res = verify_artifact_manifest(args.root, require_manifest=args.require_manifest)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif res["status"] == "SKIPPED":
        print(f"[SKIP] check_artifact_manifest: {res['reason']}")
    elif res["status"] == "PASS":
        print(
            f"[OK] check_artifact_manifest: {res['manifest_path']} geçerli "
            f"({res['artifact_count']} artefakt)."
        )
    else:
        for err in res["errors"]:
            print(f"  [ERR] [{err['code']}] {err['message']}")
        print(f"[FAIL] check_artifact_manifest: {len(res['errors'])} hata.")

    return 1 if res["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
