#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bahane Yorumu & Gerekçesiz Susturma Kapısı (check_excuse_comments.py).

Lauren Tan'ın Ters Piramit ilkesi: metin uyarısı yerine deterministik kilit.
Git diff içindeki YENİ eklenen satırlarda (mevcut reponun tamamında değil):
  - Bahane yorumlarını (workaround, geçici çözüm, hack, şimdilik, for now, temporary fix)
  - Gerekçesiz linter/tip susturmalarını (@ts-ignore, @ts-nocheck, eslint-disable,
    @SuppressWarnings, # type: ignore, # noqa)
yakalar ve exit 1 döner.

Meşru tek istisna:
  // shortcut: <tavan>, <yükseltme tetikleyicisi>
  # shortcut: <tavan>, <yükseltme tetikleyicisi>

Kullanım:
  python .agent/skills/musgoku/scripts/check_excuse_comments.py
  python .agent/skills/musgoku/scripts/check_excuse_comments.py --staged
  python .agent/skills/musgoku/scripts/check_excuse_comments.py --json
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

CODE_EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs",
    ".py", ".java", ".kt", ".go", ".rs", ".cs", ".rb", ".php",
    ".vue", ".svelte", ".sql",
}

COMMENT_PREFIX_RE = re.compile(r"(?://|#|/\*|--)\s*(.+)$")
SHORTCUT_RE = re.compile(r"\bshortcut\s*:\s*[^,]+,\s*\S+", re.IGNORECASE)

EXCUSE_PATTERNS = [
    ("EXCUSE_COMMENT", re.compile(
        r"\b(workaround|quick\s+hack|dirty\s+hack|hacky|temporary\s+fix|temp\s+fix|"
        r"for\s+now|geçici\s+çözüm|geçici\s+olarak|şimdilik\s+böyle|yama\s+çözüm|"
        r"sonra\s+düzelt|fix\s+later|todo\s*:\s*fix)\b",
        re.IGNORECASE,
    )),
    ("UNJUSTIFIED_SUPPRESSION", re.compile(
        r"(@ts-ignore|@ts-nocheck|@ts-expect-error|eslint-disable(?:-next-line|-line)?|"
        r"@SuppressWarnings\b|#\s*type\s*:\s*ignore\b|#\s*noqa\b)",
        re.IGNORECASE,
    )),
]

# Gerekçeli susturma istisnası (örn. "# noqa: E402" veya "@ts-expect-error -- reason:")
JUSTIFIED_SUPPRESSION_RE = re.compile(
    r"(#\s*noqa\s*:\s*[A-Z]\d+|@\s*ts-expect-error\s+--\s+\S+|eslint-disable\S*\s+--\s+\S+)",
    re.IGNORECASE,
)

# Bu scriptin kendisi ve test fikstürleri tarama dışıdır
IGNORED_PATH_PARTS = ("check_excuse_comments.py", "test_excuse_comments.py", "tests/fixtures/")


def _is_code_file(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    if any(part in norm for part in IGNORED_PATH_PARTS):
        return False
    return Path(norm).suffix.lower() in CODE_EXTENSIONS


def scan_diff_text(diff_text: str) -> List[Dict[str, Any]]:
    """Unified git diff metnindeki yeni eklenen (+) kod satırlarını tarar."""
    findings: List[Dict[str, Any]] = []
    current_file = ""
    current_line = 0

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:].strip()
            continue
        if raw_line.startswith("@@ "):
            m = re.search(r"\+(\d+)", raw_line)
            current_line = int(m.group(1)) - 1 if m else 0
            continue
        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            current_line += 1
            if not current_file or not _is_code_file(current_file):
                continue
            added = raw_line[1:]
            # Meşru // shortcut: <tavan>, <tetikleyici> istisnası
            if SHORTCUT_RE.search(added):
                continue

            # @SuppressWarnings yorum olmadan da kodda geçebilir
            has_suppression = "@SuppressWarnings" in added
            cm = COMMENT_PREFIX_RE.search(added)
            target_text = cm.group(1) if cm else (added if has_suppression else "")
            if not target_text:
                continue

            if JUSTIFIED_SUPPRESSION_RE.search(added):
                continue

            for code, pat in EXCUSE_PATTERNS:
                m = pat.search(target_text)
                if m:
                    findings.append({
                        "code": code,
                        "file": current_file,
                        "line_no": current_line,
                        "match": m.group(0),
                        "line": added.strip()[:160],
                    })
                    break
        elif not raw_line.startswith("-"):
            current_line += 1

    return findings


def get_git_diff(root: Path, staged: bool = False) -> str:
    cmds = [["git", "diff", "--cached", "--unified=0"]] if staged else [
        ["git", "diff", "--unified=0"],
        ["git", "diff", "--cached", "--unified=0"],
    ]
    parts: List[str] = []
    for cmd in cmds:
        try:
            res = subprocess.run(
                cmd,
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
            )
            if res.returncode == 0 and res.stdout:
                parts.append(res.stdout)
        except (OSError, subprocess.SubprocessError):
            continue
    return "\n".join(parts)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Bahane yorumu ve gerekçesiz susturma kapısı")
    parser.add_argument("--root", default=".", help="Proje kök dizini")
    parser.add_argument("--staged", action="store_true", help="Yalnız staged diff tara")
    parser.add_argument("--json", action="store_true", help="JSON çıktı")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    diff_text = get_git_diff(root, staged=args.staged)
    findings = scan_diff_text(diff_text)

    if args.json:
        print(json.dumps({"ok": len(findings) == 0, "count": len(findings), "findings": findings}, ensure_ascii=False, indent=2))
    else:
        if not findings:
            print("[OK] Bahane yorumu veya gerekçesiz susturma bulunmadı.")
        else:
            print(f"[FAIL] {len(findings)} bahane yorumu / gerekçesiz susturma tespit edildi:")
            for f in findings:
                print(f"  - [{f['code']}] {f['file']}:{f['line_no']} ({f['match']}): {f['line']}")
            print("  Çözüm: Kök sorunu çözün veya bilinçli kısayolsa '// shortcut: <tavan>, <tetikleyici>' kullanın.")

    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
