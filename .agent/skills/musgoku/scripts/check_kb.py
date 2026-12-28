#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bilgi Tabanı (knowledge-base.md) Doğrulama Kapısı.

Kural: .agent/rules/knowledge-base-management.md
Sınıf: OLCULEBILIR

Denetlenen Hata ve Uyarı Kodları:
  E1 - Yeni eklenen knowledge-base.md satırında açık secret/token sızıntısı.
  E2 - Git çalışma ağacında uygulama/kaynak kodu değişti ancak knowledge-base.md
       güncellenmedi (muafiyet: mevcut HANDOFF.md diff'inde '[KB-NO-CHANGE: <somut gerekçe>]').
  W2 - Yeni eklenen KB kayıt bloğunda Meta: veya Kaynak: etiketi eksik.
  W3 - Yeni eklenen decision/override bloğunda 'Değerlendirilen Alternatifler' boş.
  W4 - Yeni eklenen kayıt başlığı/sınıfı dosyada 2+ kez geçiyor (kurala/skill'e terfi adayı).

Geriye Uyumluluk:
  Eski kayıtlar, '## [ASSURE-CLASS]' ve '### QA Beklenti / Bulgu' blokları git diff
  dışında taranmaz; böylece mevcut projelerde yanlış pozitif üretilmez.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

PROJECT_INDICATORS = (
    "package.json",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "pyproject.toml",
    "requirements.txt",
    "Cargo.toml",
    "go.mod",
    "PROJECT_BRIEF.md",
    "HANDOFF.md",
    "knowledge-base.md",
)

APP_CODE_PREFIXES = (
    "src/",
    "app/",
    "components/",
    "pages/",
    "api/",
    "server/",
    "backend/",
    "frontend/",
    "supabase/",
    "prisma/",
    "packages/",
    "apps/",
    "libs/",
    "crates/",
    "bin/",
    "scripts/",
    "extension/",
)

SOURCE_REPO_PREFIXES = (
    ".agent/skills/",
    ".agent/rules/",
)

SOURCE_REPO_FILES = (
    "delivery.py",
)

EXEMPTION_PLACEHOLDERS = {
    "",
    "gerekçe",
    "gerekce",
    "reason",
    "todo",
    "tbd",
    "...",
    "n/a",
}

SECRET_PATTERNS = (
    re.compile(r"\bsk-(?:live|test|proj)-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{16,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{25,}\b"),
)

KB_EXEMPT_RE = re.compile(r"\[KB-NO-CHANGE\s*:\s*([^\]]+)\]", re.IGNORECASE)
H2_RE = re.compile(r"^##\s+(.+)$")
DATE_SUFFIX_RE = re.compile(r"\s*[\(\-—–]\s*\d{4}-\d{2}-\d{2}\s*\)?\s*$")
META_RE = re.compile(r"(?:^|\*\*|\s)Meta:\s*\**\s*(.+)", re.IGNORECASE)
META_TYPE_RE = re.compile(r"\btype\s*=\s*(fix|decision|override|finding-fix)\b", re.IGNORECASE)
SOURCE_RE = re.compile(r"(?:^|\*\*|\s)Kaynak:\s*\**\s*\S+", re.IGNORECASE)
ALT_HEADING_RE = re.compile(r"^###\s+Değerlendirilen Alternatifler\b", re.IGNORECASE)


def is_in_scope(root: Path) -> Tuple[bool, str]:
    for indicator in PROJECT_INDICATORS:
        if (root / indicator).is_file():
            return True, f"proje göstergesi bulundu: {indicator}"
    return False, "proje göstergesi veya knowledge-base.md bulunamadı (kapsam dışı)"


def _run_git(root: Path, args: List[str]) -> Tuple[int, str]:
    if not (root / ".git").exists():
        return 1, ""
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return res.returncode, res.stdout
    except Exception:
        return 1, ""


def _get_git_dirty_files(root: Path) -> List[str]:
    rc, out = _run_git(root, ["status", "--porcelain"])
    if rc != 0:
        return []
    dirty: List[str] = []
    for raw_line in out.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split(maxsplit=1)
        if len(parts) < 2:
            continue
        path_part = parts[1].strip()
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1].strip()
        dirty.append(path_part.strip('"').replace("\\", "/"))
    return dirty


def _is_gitignored(root: Path, rel_path: str) -> bool:
    rc, _ = _run_git(root, ["check-ignore", "-q", rel_path])
    return rc == 0


def _get_added_kb_lines(root: Path) -> List[str]:
    """knowledge-base.md içinde HEAD'e göre yeni eklenen satırları döndürür.

    Dosya `.gitignore` içindeyse (bazı projelerde yerel tutulur) legacy kayıtları
    yanlış pozitif olarak taramaz; yalnız en sondaki kayıt bloğunu döndürür.
    """
    kb_file = root / "knowledge-base.md"
    if not kb_file.is_file():
        return []
    rc, _ = _run_git(root, ["ls-files", "--error-unmatch", "knowledge-base.md"])
    if rc != 0:
        if _is_gitignored(root, "knowledge-base.md"):
            lines = kb_file.read_text(encoding="utf-8", errors="replace").splitlines()
            blocks = _split_h2_blocks(lines)
            if not blocks:
                return []
            last_title, last_body = blocks[-1]
            # Sadece yeni standardı kullanan veya dosya sonuna yeni eklenmiş blokları kontrol et
            return [f"## {last_title}", *last_body]
        return kb_file.read_text(encoding="utf-8", errors="replace").splitlines()
    rc_diff, diff_out = _run_git(root, ["diff", "--unified=0", "HEAD", "--", "knowledge-base.md"])
    if rc_diff != 0:
        return []
    added: List[str] = []
    for line in diff_out.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            added.append(line[1:])
    return added


def _split_h2_blocks(lines: List[str]) -> List[Tuple[str, List[str]]]:
    blocks: List[Tuple[str, List[str]]] = []
    current_title: str | None = None
    current_body: List[str] = []
    for line in lines:
        m = H2_RE.match(line.strip())
        if m:
            if current_title is not None:
                blocks.append((current_title, current_body))
            current_title = m.group(1).strip()
            current_body = []
        elif current_title is not None:
            current_body.append(line)
    if current_title is not None:
        blocks.append((current_title, current_body))
    return blocks


def _normalize_title(title: str) -> str:
    cleaned = DATE_SUFFIX_RE.sub("", title).strip().lower()
    return re.sub(r"\s+", " ", cleaned)


def _is_skillset_source_repo(root: Path) -> bool:
    return (root / "delivery.py").is_file() and (root / "delivery.md").is_file()


def _is_valid_exemption_reason(raw_reason: str) -> bool:
    cleaned = raw_reason.strip().strip("<>`\"'").strip().lower()
    if len(cleaned) < 4 or cleaned in EXEMPTION_PLACEHOLDERS:
        return False
    return True


def _has_kb_exemption(root: Path) -> bool:
    """Yalnız mevcut oturumun HANDOFF.md diff satırlarındaki somut muafiyeti kabul eder.

    Tarihi HANDOFF.md satırları ve önceki commit mesajları yeni kirli değişiklikleri
    susturamaz; placeholder gerekçeler ('gerekçe', '<gerekçe>' vb.) reddedilir.
    """
    rc_diff, diff_out = _run_git(root, ["diff", "--unified=0", "HEAD", "--", "HANDOFF.md"])
    if rc_diff != 0:
        return False
    for line in diff_out.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue
        for match in KB_EXEMPT_RE.finditer(line[1:]):
            if _is_valid_exemption_reason(match.group(1)):
                return True
    return False


def _alternatives_section_filled(body: List[str]) -> bool:
    in_alt = False
    for line in body:
        stripped = line.strip()
        if ALT_HEADING_RE.match(stripped):
            in_alt = True
            continue
        if in_alt:
            if stripped.startswith("### ") or stripped.startswith("## "):
                return False
            if stripped and stripped not in {"-", "*", "—"}:
                return True
    return False


def validate_kb(root: Path, ignore_git_diff: bool = False) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    errors: List[Tuple[str, str]] = []
    warnings: List[Tuple[str, str]] = []

    in_scope, _reason = is_in_scope(root)
    if not in_scope:
        return errors, warnings

    if ignore_git_diff:
        return errors, warnings

    dirty_files = _get_git_dirty_files(root)
    kb_file = root / "knowledge-base.md"
    kb_dirty = "knowledge-base.md" in dirty_files

    is_source_repo = _is_skillset_source_repo(root)
    changed_code_files: List[str] = []
    for f in dirty_files:
        if f.endswith((".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx", ".html")):
            continue
        if "/tests/" in f or "/__tests__/" in f:
            continue
        if f.startswith(APP_CODE_PREFIXES) and not f.endswith(".md"):
            changed_code_files.append(f)
        elif is_source_repo and (f.startswith(SOURCE_REPO_PREFIXES) or f in SOURCE_REPO_FILES):
            changed_code_files.append(f)

    if changed_code_files and not kb_dirty:
        ignored_but_fresh = False
        if kb_file.is_file() and _is_gitignored(root, "knowledge-base.md"):
            try:
                kb_mtime = kb_file.stat().st_mtime
                app_mtimes = [(root / f).stat().st_mtime for f in changed_code_files if (root / f).exists()]
                latest_app_mtime = max(app_mtimes) if app_mtimes else 0.0
                ignored_but_fresh = kb_mtime >= (latest_app_mtime - 10.0)
            except OSError:
                ignored_but_fresh = False
        if not ignored_but_fresh and not _has_kb_exemption(root):
            sample = ", ".join(changed_code_files[:3])
            errors.append((
                "E2",
                f"Kaynak/kural kodu değişti ({sample}) ancak knowledge-base.md güncellenmedi "
                f"(bilinçli minor rötüş için mevcut HANDOFF.md diff'ine '[KB-NO-CHANGE: somut sebep]' ekleyin).",
            ))

    added_lines = _get_added_kb_lines(root)
    if not added_lines:
        return errors, warnings

    # E1: Yeni eklenen satırlarda secret/token sızıntısı
    for line in added_lines:
        if any(pat.search(line) for pat in SECRET_PATTERNS):
            errors.append((
                "E1",
                "knowledge-base.md içine eklenen satırda açık secret/token deseni tespit edildi. "
                "Değeri `<REDACTED>` ile değiştirin.",
            ))
            break

    # W2, W3, W4: Yalnız yeni eklenen ## blokları denetlenir
    added_blocks = _split_h2_blocks(added_lines)
    if not added_blocks:
        return errors, warnings

    all_titles_norm: List[str] = []
    if kb_file.is_file():
        for raw in kb_file.read_text(encoding="utf-8", errors="replace").splitlines():
            m = H2_RE.match(raw.strip())
            if m:
                all_titles_norm.append(_normalize_title(m.group(1)))

    seen_w4: set[str] = set()
    for title, body in added_blocks:
        body_text = "\n".join(body)
        has_meta = any(META_RE.search(ln) for ln in body)
        has_source = any(SOURCE_RE.search(ln) for ln in body)
        meta_type = None
        for ln in body:
            mm = META_TYPE_RE.search(ln)
            if mm:
                meta_type = mm.group(1).lower()
                break

        if not has_meta or not has_source:
            missing = []
            if not has_meta:
                missing.append("Meta:")
            if not has_source:
                missing.append("Kaynak:")
            warnings.append((
                "W2",
                f"Yeni KB bloğu '{title}' içinde {', '.join(missing)} etiketi eksik "
                f"(standart: '- **Meta:** type=<fix|decision|override|finding-fix> · source=<user|agent|audit|external-agent> · scope=<project|global> · lock=<test|gate|none>').",
            ))

        if meta_type in {"decision", "override"} and not _alternatives_section_filled(body):
            warnings.append((
                "W3",
                f"Yeni {meta_type} bloğu '{title}' içinde '### Değerlendirilen Alternatifler' bölümü eksik veya boş.",
            ))

        norm = _normalize_title(title)
        if norm and all_titles_norm.count(norm) >= 2 and norm not in seen_w4:
            seen_w4.add(norm)
            warnings.append((
                "W4",
                f"KB başlığı '{title}' dosyada {all_titles_norm.count(norm)} kez geçiyor. "
                f"Tekrarlayan konu için kural/skill terfisi değerlendirin.",
            ))

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="knowledge-base.md doğrulama kapısı")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Proje kök dizini")
    parser.add_argument("--strict", action="store_true", help="Uyarıları da hata say")
    parser.add_argument("--ignore-git-diff", action="store_true", help="Git diff kontrollerini atla")
    parser.add_argument("--json", action="store_true", help="JSON çıktı üret")
    args = parser.parse_args()

    root = args.root.resolve()
    in_scope, reason = is_in_scope(root)
    if not in_scope:
        if args.json:
            print(json.dumps({"status": "SKIP", "reason": reason, "errors": [], "warnings": []}, ensure_ascii=False))
        else:
            print(f"[SKIP] check_kb: {reason}")
        return 0

    errors, warnings = validate_kb(root, ignore_git_diff=args.ignore_git_diff)
    failed = bool(errors or (args.strict and warnings))

    if args.json:
        print(json.dumps({
            "status": "FAIL" if failed else "OK",
            "errors": [{"code": c, "message": m} for c, m in errors],
            "warnings": [{"code": c, "message": m} for c, m in warnings],
        }, ensure_ascii=False))
        return 1 if failed else 0

    for code, msg in warnings:
        print(f"  [WARN] [{code}] {msg}")
    for code, msg in errors:
        print(f"  [ERR]  [{code}] {msg}")

    if failed:
        print(f"[FAIL] check_kb: {len(errors)} hata, {len(warnings)} uyarı.")
        return 1

    print(f"[OK] check_kb: knowledge-base.md geçerli ({len(warnings)} uyarı).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
