#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PRD Senkronizasyon ve Güncellik Kapısı (check_prd_sync.py).

Neden var?
----------
Plan uygulama, sprint kapanışı veya anlamlı özellik geliştirmesi sonrası
`HANDOFF.md` ve `PROJECT_BRIEF.md` güncellenirken projenin ürün şartnamesi
(`PRODUCT.md` / `docs/**/*prd*.md`) sessizce bayat kalabiliyordu.

Bu kapı, PRD bulunan projelerde deterministik git-diff ve şablon denetimi yapar:
  E1 PRD sapması (drift)       Yeni özellik/modül/migration dosyası eklendi, yeni plan/walkthrough
                               arşivlendi veya KANBAN kartı `Yapıldı` sütununa taşındı ama
                               PRD (`PRODUCT.md` / `docs/*-prd.md`) güncellenmedi.
                               (Bilinçli muafiyet: `HANDOFF.md` veya son commit mesajında
                                `[PRD-NO-CHANGE: <kısa gerekçe>]`)
  E2 Şablon yer tutucusu       PRD dosyasında doldurulmamış `[PROJE_ADI]`, `{{PROJE_ADI}}`,
                               `<doldur` yer tutucusu kalmış.
  W1 Çoklu dosya değişikliği   Yeni dosya yok ama >= 3 mevcut üretim kodu dosyası değiştirildi
                               ve PRD dokunulmadı (`--strict` ile exit 1).
  W2 Tarih damgası eksik       PRD güncellendi ancak içinde `YYYY-MM-DD` tarih damgası yok.

E1-E2 hata (exit 1) · W1-W2 uyarı (`--strict` ile exit 1) · exit 2 araç hatası.
Projede PRD dosyası yoksa kapsam dışı: [SKIP] (exit 0).

Kullanım
--------
    python .agent/skills/musgoku/scripts/check_prd_sync.py
    python .agent/skills/musgoku/scripts/check_prd_sync.py --since HEAD~1
    python .agent/skills/musgoku/scripts/check_prd_sync.py --strict --json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

IGNORE_SEGS = {".git", "node_modules", ".agent", "yedekler", "dist", "build", "target", "out", "archive", "backup"}
PROD_CODE_EXTS = (
    ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs",
    ".java", ".kt", ".py", ".sql", ".prisma", ".vue", ".svelte",
    ".go", ".rs", ".css", ".scss", ".html",
)
NON_PROD_PREFIXES = (".agent/", "docs/", "tests/", "test/", "__tests__/", "spec/", "scout/")
TEST_FILE_RE = re.compile(r"(?:^|/)(?:tests?|__tests__|spec)/|\.(?:test|spec)\.|(?:^|/)test_[^/]+\.py$", re.IGNORECASE)
PLAN_OR_WALKTHROUGH_RE = re.compile(r"^docs/plans/(?:plan_[^/]+\.md|.*walkthrough[^/]*\.md)$", re.IGNORECASE)
PRD_PLACEHOLDER_RE = re.compile(r"\[PROJE_ADI\]|\{\{PROJE_ADI\}\}|<doldur", re.IGNORECASE)
SUMMARY_LONG_SUFFIX = "_project_summary_long.md"
EXEMPTION_RE = re.compile(r"\[PRD-NO-CHANGE(?:\s*:[^\]]*)?\]", re.IGNORECASE)
DATE_RE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
KANBAN_DONE_ADD_RE = re.compile(r"^\+\s*\|\s*durum\s*\|\s*Yapıldı\s*\|", re.IGNORECASE | re.MULTILINE)


def find_project_root() -> Path:
    env = os.environ.get("AGENTS_PROJECT_ROOT")
    if env:
        return Path(env).resolve()
    return Path(__file__).resolve().parents[4]


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1", errors="replace")


def discover_prd_files(root: Path) -> list[Path]:
    """Projedeki PRD dosyalarını bulur.

    Öncelikli kanonik PRD'ler: `PRODUCT.md`, `PRD.md`, `docs/**/*prd*.md`, `docs/plans/user-added/**/*.md`.
    Kanonik PRD yoksa fallback: `docs/**/*_PROJECT_SUMMARY_LONG.md` (varsayılan PRD olarak kabul edilir).
    """
    found: list[Path] = []
    summary_long_fallback: list[Path] = []
    seen: set[Path] = set()

    def _add(p: Path, target: list[Path]) -> None:
        rp = p.resolve()
        if p.is_file() and rp not in seen:
            seen.add(rp)
            target.append(p)

    for root_name in ("PRODUCT.md", "PRD.md"):
        cand = root / root_name
        if cand.is_file():
            _add(cand, found)

    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for p in sorted(docs_dir.rglob("*.md")):
            rel = p.relative_to(root).as_posix()
            low = rel.lower()
            parts = low.split("/")
            if any(seg.startswith(".") or seg in IGNORE_SEGS for seg in parts):
                continue
            if low.startswith("docs/testing/") or "walkthrough" in low:
                continue
            if low.startswith("docs/plans/") and not low.startswith("docs/plans/user-added/"):
                continue
            name_low = p.name.lower()
            if low.startswith("docs/plans/user-added/") or "prd" in name_low:
                _add(p, found)
            elif name_low.endswith(SUMMARY_LONG_SUFFIX):
                _add(p, summary_long_fallback)

    return found if found else summary_long_fallback


def _is_production_code(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    if norm.startswith("./"):
        norm = norm[2:]
    low = norm.lower()
    if low.startswith(NON_PROD_PREFIXES) or low.endswith(".md"):
        return False
    if TEST_FILE_RE.search(low):
        return False
    if low.startswith(("supabase/functions/", "supabase/migrations/")):
        return True
    return low.endswith(PROD_CODE_EXTS)


def _run_git(root: Path, args: list[str]) -> str:
    git_exe = shutil.which("git")
    if not git_exe or not (root / ".git").exists():
        return ""
    try:
        proc = subprocess.run(
            [git_exe] + args,
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return proc.stdout if proc.returncode == 0 else ""
    except Exception:
        return ""


def collect_git_changes(root: Path, since: str | None = None) -> list[tuple[str, str]]:
    """Working tree ve opsiyonel `--since <ref>..HEAD` değişikliklerini (status, rel_path) olarak döndürür."""
    changes: dict[str, str] = {}

    # 1. Working tree (git status --porcelain -uall)
    status_out = _run_git(root, ["status", "--porcelain", "-uall"])
    for raw_line in status_out.splitlines():
        if len(raw_line) < 4:
            continue
        code = raw_line[:2]
        path_part = raw_line[3:].strip()
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1].strip()
        norm = path_part.strip('"').replace("\\", "/")
        if not norm:
            continue
        if "?" in code or "A" in code:
            st = "A"
        elif "D" in code:
            st = "D"
        elif "R" in code:
            st = "R"
        else:
            st = "M"
        changes[norm] = st

    # 2. Optional commit range (--since <ref>..HEAD)
    if since:
        diff_out = _run_git(root, ["diff", "--name-status", f"{since}..HEAD"])
        for raw_line in diff_out.splitlines():
            parts = raw_line.strip().split("\t")
            if len(parts) < 2:
                continue
            raw_st = parts[0].strip()
            norm = parts[-1].strip().strip('"').replace("\\", "/")
            if not norm:
                continue
            st = "A" if raw_st.startswith("A") else ("D" if raw_st.startswith("D") else ("R" if raw_st.startswith("R") else "M"))
            # Yeni dosya (A) önceliğini koru
            if norm not in changes or st == "A":
                changes[norm] = st

    return [(st, path) for path, st in sorted(changes.items())]


def _has_kanban_done_transition(root: Path, since: str | None = None) -> bool:
    """KANBAN.md diff'inde yeni `Yapıldı` durum geçişi olup olmadığını kontrol eder."""
    diff_chunks = [_run_git(root, ["diff", "--", "KANBAN.md"])]
    if since:
        diff_chunks.append(_run_git(root, ["diff", f"{since}..HEAD", "--", "KANBAN.md"]))
    combined = "\n".join(diff_chunks)
    return bool(KANBAN_DONE_ADD_RE.search(combined))


def _has_prd_exemption(root: Path, since: str | None = None) -> bool:
    """HANDOFF.md veya son commit mesajında `[PRD-NO-CHANGE: ...]` muafiyeti arar."""
    handoff = root / "HANDOFF.md"
    if handoff.is_file():
        if EXEMPTION_RE.search(_read_text(handoff)):
            return True
    if since:
        log_out = _run_git(root, ["log", "--format=%B", f"{since}..HEAD"])
    else:
        log_out = _run_git(root, ["log", "-1", "--format=%B"])
    return bool(EXEMPTION_RE.search(log_out))


def check(root: Path, since: str | None = None, auto_since: bool = False) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]], dict[str, Any]]:
    root = Path(root).resolve()
    prd_files = discover_prd_files(root)
    if not prd_files:
        return [], [], {
            "skipped": True,
            "prd_files": [],
            "prd_updated": False,
            "new_code_files": [],
            "modified_code_files": [],
        }

    prd_rels = {p.relative_to(root).as_posix() for p in prd_files}
    errors: list[tuple[str, str, str]] = []
    warnings: list[tuple[str, str, str]] = []

    # E2: Şablon yer tutucusu kontrolü
    for p in prd_files:
        rel = p.relative_to(root).as_posix()
        txt = _read_text(p)
        m = PRD_PLACEHOLDER_RE.search(txt)
        if m:
            errors.append((
                "E2",
                rel,
                f"PRD dosyasında doldurulmamış şablon yer tutucusu bulundu ({m.group(0)}).",
            ))

    effective_since = since
    changes = collect_git_changes(root, since=effective_since)
    if not changes and auto_since and effective_since is None:
        if _run_git(root, ["rev-parse", "--verify", "HEAD~1"]).strip():
            effective_since = "HEAD~1"
            changes = collect_git_changes(root, since=effective_since)
    changed_paths = {path for _st, path in changes}
    prd_updated_files = sorted(prd_rels & changed_paths)
    prd_updated = bool(prd_updated_files)

    # W2: PRD güncellendi ama tarih damgası yok
    for rel in prd_updated_files:
        txt = _read_text(root / rel)
        if not DATE_RE.search(txt):
            warnings.append((
                "W2",
                rel,
                "PRD güncellendi ancak içinde tarih damgası (YYYY-MM-DD) bulunamadı.",
            ))

    new_code_files = [p for st, p in changes if st == "A" and _is_production_code(p)]
    modified_code_files = [p for st, p in changes if st in ("M", "R") and _is_production_code(p)]
    new_plans = [p for st, p in changes if st == "A" and PLAN_OR_WALKTHROUGH_RE.match(p)]
    surface_graph_changed = any(
        p in changed_paths for p in ("docs/app-map.graph.json", "docs/CAPABILITY_MAP.md")
    )
    kanban_done = "KANBAN.md" in changed_paths and _has_kanban_done_transition(root, since=effective_since)

    if not prd_updated and not _has_prd_exemption(root, since=effective_since):
        triggers: list[str] = []
        if new_code_files:
            triggers.append(f"yeni kod dosyası ({', '.join(new_code_files[:2])})")
        if new_plans:
            triggers.append(f"plan/walkthrough ({', '.join(new_plans[:2])})")
        if kanban_done:
            triggers.append("KANBAN.md Yapıldı kart geçişi")
        if surface_graph_changed and (new_code_files or modified_code_files):
            triggers.append("Graph IR / CAPABILITY_MAP yüzey değişimi")

        if triggers:
            target_prd = sorted(prd_rels)[0]
            errors.append((
                "E1",
                target_prd,
                f"Teslimat sinyali tespit edildi ({'; '.join(triggers)}) ancak PRD "
                f"({', '.join(sorted(prd_rels)[:2])}) güncellenmedi! Özellik/gereksinim durumunu "
                f"PRD'ye işleyin (veya bilinçli muafiyet için HANDOFF.md'ye [PRD-NO-CHANGE: gerekçe] yazın).",
            ))
        elif len(modified_code_files) >= 3:
            target_prd = sorted(prd_rels)[0]
            warnings.append((
                "W1",
                target_prd,
                f"{len(modified_code_files)} mevcut üretim kodu dosyası değiştirildi ancak PRD "
                f"güncellenmedi — davranış/kapsam değiştiyse {target_prd} dosyasını güncelleyin.",
            ))

    stats = {
        "skipped": False,
        "prd_files": sorted(prd_rels),
        "prd_updated": prd_updated,
        "new_code_files": new_code_files,
        "modified_code_files": modified_code_files,
        "new_plans": new_plans,
        "kanban_done": kanban_done,
        "surface_graph_changed": surface_graph_changed,
    }
    return errors, warnings, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PRD senkronizasyon ve güncellik kapısı")
    parser.add_argument("--root", type=Path, default=None, help="Hedef proje kök dizini")
    parser.add_argument("--since", type=str, default=None, help="Commit sonrası diff için git ref (örn. HEAD~1)")
    parser.add_argument("--auto-since", action="store_true", help="Working tree boşsa son commit (HEAD~1) aralığını kontrol et")
    parser.add_argument("--strict", action="store_true", help="W1/W2 uyarılarını da hata (exit 1) say")
    parser.add_argument("--json", action="store_true", help="JSON çıktı üret")
    args = parser.parse_args(argv)

    root = args.root.resolve() if args.root else find_project_root()
    errors, warnings, stats = check(root, since=args.since, auto_since=args.auto_since)
    failed = bool(errors) or (args.strict and bool(warnings))

    if args.json:
        print(json.dumps({
            **stats,
            "errors": [{"code": c, "file": f, "message": m} for c, f, m in errors],
            "warnings": [{"code": c, "file": f, "message": m} for c, f, m in warnings],
            "exit": 1 if failed else 0,
        }, ensure_ascii=False, indent=2))
        return 1 if failed else 0

    if stats["skipped"]:
        print("[SKIP] PRD dosyası (PRODUCT.md / docs/*-prd.md) bulunamadı — oluşturmak için /verify-prd veya summarize_project.py --mode prd kullanın")
        return 0

    print(f"PRD: {', '.join(stats['prd_files'])} · Güncellendi: {'EVET' if stats['prd_updated'] else 'HAYIR'}")
    for code, target, msg in errors:
        print(f"[HATA] {code} {target}: {msg}")
    for code, target, msg in warnings:
        print(f"[UYARI] {code} {target}: {msg}")

    if failed:
        print(f"\nSONUC: {len(errors)} hata · {len(warnings)} uyarı · PRD senkronizasyonu eksik")
        return 1
    print(f"\nSONUC: PRD senkronizasyonu temiz ({len(warnings)} uyarı) · [OK]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
