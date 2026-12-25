#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Oturum Devri ve Canlı Görev Panosu (HANDOFF.md) Doğrulama Kapısı.

Kural: .agent/rules/handoff-session-continuity.md
Sınıf: OLCULEBILIR

Denetlenen Hata ve Uyarı Kodları:
  E1 - Repo kökünde yasaklı mükerrer görev dosyası (TASK.md, ACTIVE_TASK.md, TODO.md, TASKS.md).
  E2 - Kapsam içi projede <repo-kök>/HANDOFF.md eksik veya boş.
  E3 - Git çalışma ağacında uygulama kaynak kodu değiştiği halde HANDOFF.md güncellenmemiş.
  E4 - HANDOFF.md üst bilgi/özet alanında doldurulmamış şablon yer tutucusu ([YYYY-MM-DD], [Ajan Adı] vb.).
  W1 - §3 Sıradaki İşler aktif görev tablosunda tamamlanmış (✅ BİTTİ / TAMAMLANDI) satır bırakılmış.
  W2 - Git çalışma ağacında arayüz (UI) bileşeni değiştiği halde docs/KULLANICI_TEST_REHBERI.md mevcut değil.
  W3 - docs/plans/ altındaki onaylı planda yer alan görevler HANDOFF.md içinde bulunamadı (Task Eviction / Buharlaşma).
  W4 - Kuyruktaki bekleyen planlar (docs/plans/ + HANDOFF.md §3) arasında aynı dosya/endpoint üzerinde ezme çakışması (Plan Clobber) var.
"""
import argparse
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

FORBIDDEN_TASK_FILES = ("TASK.md", "ACTIVE_TASK.md", "TODO.md", "TASKS.md")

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
    ".agent/skills/",
)

UI_EXTENSIONS = (".tsx", ".jsx", ".vue", ".svelte")

PLACEHOLDER_PATTERNS = (
    "[YYYY-MM-DD]",
    "[Ajan Adı]",
    "[Proje Adı]",
    "[değişen dosyalar ve davranış]",
    "[çalıştırılan komutlar ve gerçek sonuç]",
)

INLINE_CODE_RE = re.compile(r"`[^`]+`")
NEXT_WORK_HEADING_RE = re.compile(
    r"^(#{2,4})\s+(?:3\.\s+)?(?:⏭️\s*)?(?:Sıradaki\s+[İi]şler|BURADAN\s+DEVAM\s+ET)\b",
    re.IGNORECASE | re.MULTILINE,
)
ANY_HEADING_RE = re.compile(r"^(#{2,3})\s+\S", re.MULTILINE)
COMPLETED_ROW_RE = re.compile(r"^\|[^|]*\|[^|]*(?:✅\s*(?:BİTTİ|TAMAMLANDI)|\[x\]\s*BİTTİ)\b", re.IGNORECASE | re.MULTILINE)
PLAN_TASK_ID_RE = re.compile(
    r"\b([A-Z0-9]{2,10}-(?:FEAT|TASK|BUG|US|PL|PLAN|PRIV|ARCH|PO|UX|QA|GRW|MIG|DB|INFRA|SEC|AUTH|DOCS|OPT|DEL|CI|HYG|REP|DASH|RBAC|FE|BE)-[0-9]{2,4})\b"
)


def _check_plan_eviction(root: Path, handoff_text: str) -> List[Tuple[str, str]]:
    """docs/plans/ veya .agent/plans/ içindeki plan görevlerinin HANDOFF'tan buharlaşmasını (Task Eviction) denetler."""
    warnings: List[Tuple[str, str]] = []
    plan_dirs = [root / "docs" / "plans", root / ".agent" / "plans"]
    plan_files: List[Path] = []

    for pdir in plan_dirs:
        if pdir.is_dir():
            for pfile in pdir.rglob("*.md"):
                lower_parts = [part.lower() for part in pfile.parts]
                if "archive" in lower_parts or "walkthrough" in lower_parts or "walkthrough" in pfile.name.lower():
                    continue
                plan_files.append(pfile)

    for plan_file in plan_files:
        try:
            content = plan_file.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue

        plan_ids = set(PLAN_TASK_ID_RE.findall(content))
        rel_plan = str(plan_file.relative_to(root)).replace("\\", "/")
        has_filename_ref = plan_file.name in handoff_text

        if len(plan_ids) >= 2:
            present_in_handoff = [tid for tid in plan_ids if tid in handoff_text]
            if not present_in_handoff:
                sample_missing = ", ".join(sorted(plan_ids)[:3])
                warnings.append((
                    "W3",
                    f"'{rel_plan}' onaylı planındaki görevler ({sample_missing}...) "
                    f"HANDOFF.md içinde bulunamadı (Task Eviction / Buharlaşma Riski). "
                    f"Plandaki işler HANDOFF.md §3 canlı panosuna veya Gelecek Fazlar tablosuna mühürlenmelidir.",
                ))
        elif plan_file.name.startswith("plan_") and not has_filename_ref:
            warnings.append((
                "W3",
                f"'{rel_plan}' onaylı planı HANDOFF.md içinde referans verilmemiş "
                f"(Plan Traceability Eksik). HANDOFF.md §3 panosuna plan referansı ve görevler işlenmelidir.",
            ))
    return warnings


def is_in_scope(root: Path) -> Tuple[bool, str]:
    for indicator in PROJECT_INDICATORS:
        if (root / indicator).is_file():
            return True, f"proje göstergesi bulundu: {indicator}"
    for f in FORBIDDEN_TASK_FILES:
        if (root / f).is_file():
            return True, f"yasaklı görev dosyası bulundu: {f}"
    return False, "proje göstergesi veya HANDOFF.md bulunamadı (kapsam dışı)"


def _get_git_dirty_files(root: Path) -> List[str]:
    if not (root / ".git").exists():
        return []
    try:
        res = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        if res.returncode != 0:
            return []
        dirty = []
        for raw_line in res.stdout.splitlines():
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
    except Exception:
        return []


def _extract_active_next_work_block(text: str) -> str:
    """§3 Sıradaki İşler / Aktif Görev Panosu bölümünü bir sonraki başlığa kadar ayıklar."""
    lines = text.splitlines()
    start_idx = None
    start_level = 2

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if re.match(r"^#{2,4}\s+(?:3\.\s+)?(?:🎯\s*)?(?:Sıradaki\s+[İi]şler|Aktif\s+Sprint)", stripped, re.IGNORECASE):
            start_idx = idx
            start_level = len(stripped.split()[0])
            break

    if start_idx is None:
        return ""

    collected = []
    for line in lines[start_idx + 1:]:
        stripped = line.strip()
        m = re.match(r"^(#{2,4})\s+(.*)", stripped)
        if m:
            level = len(m.group(1))
            title_lower = m.group(2).lower()
            # Arşiv, geçmiş veya gelecek faz başlığına gelindiyse aktif panoyu bitir
            if any(k in title_lower for k in ("geçmiş", "arşiv", "tamamlanan", "gelecek", "parking", "sağlık", "nasıl test")):
                break
            if level <= start_level:
                break
        collected.append(line)
    return "\n".join(collected)


def _is_gitignored(root: Path, rel_path: str) -> bool:
    if not (root / ".git").exists():
        return False
    try:
        res = subprocess.run(
            ["git", "check-ignore", "-q", rel_path],
            cwd=str(root),
            capture_output=True,
            timeout=5,
        )
        return res.returncode == 0
    except Exception:
        return False


def validate_handoff(root: Path, ignore_git_diff: bool = False) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    errors: List[Tuple[str, str]] = []
    warnings: List[Tuple[str, str]] = []

    in_scope, _reason = is_in_scope(root)
    if not in_scope:
        return errors, warnings

    # E1: Yasaklı mükerrer görev takip dosyaları
    for fname in FORBIDDEN_TASK_FILES:
        if (root / fname).is_file():
            errors.append((
                "E1",
                f"Repo kökünde yasaklı mükerrer takip dosyası bulundu: '{fname}'. "
                f"Tek gerçek kaynak HANDOFF.md (§3 Canlı Görev Panosu) olmalıdır.",
            ))

    handoff_file = root / "HANDOFF.md"
    if not handoff_file.is_file():
        errors.append((
            "E2",
            "Proje kökünde HANDOFF.md bulunamadı! (.agent/templates/HANDOFF.template.md şablonundan oluşturun)",
        ))
        return errors, warnings

    try:
        text = handoff_file.read_text(encoding="utf-8")
    except Exception as exc:
        errors.append(("E2", f"HANDOFF.md okunamadı: {exc}"))
        return errors, warnings

    if len(text.strip()) < 50:
        errors.append(("E2", "HANDOFF.md içeriği boş veya çok kısa (< 50 karakter)."))
        return errors, warnings

    # E4: Üst bilgi / özet alanında (ilk 35 satır) doldurulmamış şablon yer tutucusu kontrolü
    head_lines = text.splitlines()[:35]
    head_clean = "\n".join(INLINE_CODE_RE.sub("", ln) for ln in head_lines)
    for token in PLACEHOLDER_PATTERNS:
        if token in head_clean:
            errors.append((
                "E4",
                f"HANDOFF.md içinde doldurulmamış şablon yer tutucusu bulundu: '{token}'.",
            ))

    # W1: §3 Sıradaki İşler aktif panosunda tamamlanmış (✅ BİTTİ / TAMAMLANDI) satır kalıntısı
    active_board = _extract_active_next_work_block(text)
    if active_board and COMPLETED_ROW_RE.search(active_board):
        warnings.append((
            "W1",
            "HANDOFF.md §3 Sıradaki İşler aktif tablosunda tamamlanmış ('✅ BİTTİ' / 'TAMAMLANDI') "
            "satır bulundu. Biten işler §1'e veya arşive taşınmalıdır.",
        ))

    # E3 & W2: Git çalışma ağacı kontrolleri
    if not ignore_git_diff:
        dirty_files = _get_git_dirty_files(root)
        if dirty_files:
            handoff_dirty = "HANDOFF.md" in dirty_files
            changed_app_files = [
                f for f in dirty_files
                if f.startswith(APP_CODE_PREFIXES)
                and not f.endswith((".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx", ".md", ".html"))
                and "/tests/" not in f
                and "/__tests__/" not in f
            ]
            if changed_app_files and not handoff_dirty:
                ignored_but_fresh = False
                if _is_gitignored(root, "HANDOFF.md"):
                    try:
                        h_mtime = handoff_file.stat().st_mtime
                        app_mtimes = [
                            (root / f).stat().st_mtime
                            for f in changed_app_files
                            if (root / f).exists()
                        ]
                        latest_app_mtime = max(app_mtimes) if app_mtimes else 0.0
                        # HANDOFF.md gitignored ise mtime en yeni uygulama değişikliğine >= (10s toleransla) taze sayılır
                        ignored_but_fresh = h_mtime >= (latest_app_mtime - 10.0)
                    except OSError:
                        ignored_but_fresh = False
                if not ignored_but_fresh:
                    sample = ", ".join(changed_app_files[:3])
                    errors.append((
                        "E3",
                        f"Git çalışma ağacında uygulama kaynak kodu değişti ({sample}) "
                        f"ancak HANDOFF.md güncellenmedi!",
                    ))

            changed_ui_files = [
                f for f in changed_app_files
                if f.endswith(UI_EXTENSIONS)
            ]
            guide_exists = (root / "docs" / "KULLANICI_TEST_REHBERI.md").is_file() or (root / "KULLANICI_TEST_REHBERI.md").is_file()
            if changed_ui_files and not guide_exists:
                warnings.append((
                    "W2",
                    f"Git çalışma ağacında UI bileşeni değişti ({changed_ui_files[0]}) "
                    f"ancak docs/KULLANICI_TEST_REHBERI.md mevcut değil.",
                ))

    # W3: Onaylı plan görevlerinin HANDOFF'tan buharlaşması kontrolü
    warnings.extend(_check_plan_eviction(root, text))

    # W4: Bekleyen sıralı planlar arasında birbirini ezme / yüzey çakışması (Clobber) kontrolü
    try:
        scripts_dir = Path(__file__).resolve().parent
        if str(scripts_dir) not in sys.path:
            sys.path.insert(0, str(scripts_dir))
        import plan_conflict_guard  # noqa: E402

        q_report = plan_conflict_guard.analyze_queue(root)
        for qf in q_report.get("findings", []):
            warnings.append((
                "W4",
                f"Bekleyen planlar arası çakışma ({qf['type']}): {qf['message']}",
            ))
    except Exception:
        pass

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="HANDOFF.md oturum devri ve görev panosu doğrulayıcısı")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Proje kök dizini")
    parser.add_argument("--strict", action="store_true", help="Uyarıları da hata say")
    parser.add_argument("--ignore-git-diff", action="store_true", help="Git diff E3/W2 denetimini atla")
    args = parser.parse_args()

    root = args.root.resolve()
    in_scope, reason = is_in_scope(root)
    if not in_scope:
        print(f"[SKIP] check_handoff: {reason}")
        return 0

    errors, warnings = validate_handoff(root, ignore_git_diff=args.ignore_git_diff)
    for code, msg in warnings:
        print(f"  [WARN] [{code}] {msg}")
    for code, msg in errors:
        print(f"  [ERR]  [{code}] {msg}")

    if errors or (args.strict and warnings):
        print(f"[FAIL] check_handoff: {len(errors)} hata, {len(warnings)} uyarı.")
        return 1

    print(f"[OK] check_handoff: HANDOFF.md geçerli ({len(warnings)} uyarı).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
