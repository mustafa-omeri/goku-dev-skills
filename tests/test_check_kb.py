#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_kb.py bilgi tabanı (knowledge-base.md) doğrulama kapısı regresyon testi.

Kapsam:
  1. Gerçek repo (skillSetWorks) temiz mi? (legacy 3420 satır yanlış pozitif yok)
  2. Kapsam dışı tespiti (boş dizin vs proje dizini)
  3. E1: Yeni eklenen satırda secret/token sızıntısı
  4. W1: Uygulama/skill kodu değişti, knowledge-base.md güncellenmedi (ve [KB-NO-CHANGE:] muafiyeti)
  5. W2: Yeni eklenen KB bloğunda Meta:/Kaynak: eksik
  6. W3: Yeni decision/override bloğunda Değerlendirilen Alternatifler boş
  7. W4: Aynı başlık/sınıf 2+ kez tekrarlandı (terfi adayı)
  8. Geriye uyumluluk: eski kayıtlar, ## [ASSURE-CLASS] ve ### QA Beklenti / Bulgu
  9. --strict CLI exit kodu
"""
import subprocess
import sys
import tempfile
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / ".agent" / "skills" / "musgoku" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import check_kb as gate  # noqa: E402

failures = []


def check(label, condition, detail=""):
    print(f"  {'PASS' if condition else 'FAIL'}  {label}" + (f"  -- {detail}" if detail else ""))
    if not condition:
        failures.append(label)


def codes(entries):
    return {code for code, _message in entries}


def _git_init_and_commit(tmp_root: Path):
    subprocess.run(["git", "init"], cwd=str(tmp_root), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(tmp_root), capture_output=True, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=str(tmp_root), capture_output=True, check=True)
    subprocess.run(["git", "add", "."], cwd=str(tmp_root), capture_output=True, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(tmp_root), capture_output=True, check=True)


def test_real_repo():
    print("=== TEST 1: Gerçek repo (skillSetWorks) ===")
    errors, warnings = gate.validate_kb(ROOT, ignore_git_diff=True)
    check("gerçek depoda hata yok", not errors, "; ".join(f"{c}: {m}" for c, m in errors))
    check(
        "legacy kayıtlar W2/W3 yanlış pozitif üretmiyor",
        "W2" not in codes(warnings) and "W3" not in codes(warnings),
        "; ".join(f"{c}: {m}" for c, m in warnings if c in {"W2", "W3"}),
    )


def test_scope():
    print("=== TEST 2: Kapsam tespiti ===")
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_root = Path(tmp_dir)
        in_scope, reason = gate.is_in_scope(tmp_root)
        check("boş dizin kapsam dışı", not in_scope, reason)

        (tmp_root / "package.json").write_text("{}", encoding="utf-8")
        in_scope_pkg, reason_pkg = gate.is_in_scope(tmp_root)
        check("package.json varsa kapsam içi", in_scope_pkg, reason_pkg)


def test_git_diff_rules():
    print("=== TEST 3: E1, W1, [KB-NO-CHANGE], W2, W3, W4, geriye uyumluluk ===")
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_root = Path(tmp_dir)
        (tmp_root / "package.json").write_text("{}", encoding="utf-8")
        (tmp_root / "HANDOFF.md").write_text("# HANDOFF\n", encoding="utf-8")
        src_dir = tmp_root / "src"
        src_dir.mkdir(parents=True)
        app_file = src_dir / "service.ts"
        app_file.write_text("export const ok = true;\n", encoding="utf-8")

        legacy_kb = (
            "# knowledge-base.md\n\n"
            "## Eski Kayıt (2025-01-01)\n\n"
            "### Problem\nEski bir sorun.\n\n"
            "### Root Cause\nEski neden.\n\n"
            "### Solution\nEski çözüm.\n\n"
            "## [ASSURE-CLASS] api-mutation/double-submit — 2026-01-01\n"
            "### Problem\nTest\n"
            "### Root Cause\nTest\n"
            "### Çözüm\nTest\n"
            "### QA Beklenti / Bulgu\nLock: `test:x`\n"
        )
        kb_file = tmp_root / "knowledge-base.md"
        kb_file.write_text(legacy_kb, encoding="utf-8")
        _git_init_and_commit(tmp_root)

        # W1: kod değişti, KB değişmedi
        app_file.write_text("export const ok = false;\n", encoding="utf-8")
        errs, warns = gate.validate_kb(tmp_root)
        check("W1 tetikleniyor (kod değişti ama KB değişmedi)", "W1" in codes(warns) and not errs)

        # --strict W1'i exit 1 yapmalı
        strict_res = subprocess.run(
            [sys.executable, str(SCRIPTS / "check_kb.py"), "--root", str(tmp_root), "--strict"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        check("--strict W1 durumunda exit 1 döner", strict_res.returncode == 1, f"rc={strict_res.returncode}")

        # [KB-NO-CHANGE: ...] muafiyeti W1'i susturmalı
        (tmp_root / "HANDOFF.md").write_text("# HANDOFF\n[KB-NO-CHANGE: typo fix]\n", encoding="utf-8")
        _, warns_exempt = gate.validate_kb(tmp_root)
        check("[KB-NO-CHANGE:] muafiyeti W1 uyarısını kaldırır", "W1" not in codes(warns_exempt))
        (tmp_root / "HANDOFF.md").write_text("# HANDOFF\n", encoding="utf-8")

        # W2: yeni blokta Meta: ve Kaynak: eksik
        kb_file.write_text(
            legacy_kb + "\n## Yeni Kayıt (2026-12-28)\n\n### Problem\nSorun\n",
            encoding="utf-8",
        )
        _, warns_w2 = gate.validate_kb(tmp_root)
        check("W2 tetikleniyor (yeni blokta Meta:/Kaynak: eksik)", "W2" in codes(warns_w2))

        # W3: yeni decision/override bloğunda Değerlendirilen Alternatifler boş
        kb_file.write_text(
            legacy_kb
            + "\n## Öncelik Sırası Değişikliği (2026-12-28)\n\n"
            + "- **Meta:** type=override · source=user · scope=project · lock=none\n"
            + "- **Kaynak:** Kullanıcı Onayı\n\n"
            + "### Ajan Önerisi\n1 -> 2 -> 3\n\n"
            + "### Kullanıcı Seçimi / Sırası\n3 -> 1\n\n"
            + "### Değerlendirilen Alternatifler\n\n",
            encoding="utf-8",
        )
        _, warns_w3 = gate.validate_kb(tmp_root)
        check("W3 tetikleniyor (Değerlendirilen Alternatifler boş)", "W3" in codes(warns_w3))

        # Geçerli yeni override kaydı: E1/W1/W2/W3 yok
        kb_file.write_text(
            legacy_kb
            + "\n## Öncelik Sırası Değişikliği (2026-12-28)\n\n"
            + "- **Meta:** type=override · source=user · scope=project · lock=none\n"
            + "- **Kaynak:** Kullanıcı Onayı\n\n"
            + "### Ajan Önerisi\n1 -> 2 -> 3\n\n"
            + "### Kullanıcı Seçimi / Sırası\n3 -> 1\n\n"
            + "### Gerekçe\nCanlı risk önce kapanmalı.\n\n"
            + "### Değerlendirilen Alternatifler\n"
            + "- 1 -> 2 -> 3 sırası — canlı riski sona bırakıyordu.\n",
            encoding="utf-8",
        )
        errs_ok, warns_ok = gate.validate_kb(tmp_root)
        check(
            "geçerli yeni override kaydı E1/W1/W2/W3 üretmiyor",
            not errs_ok and not (codes(warns_ok) & {"W1", "W2", "W3"}),
            f"errs={errs_ok}, warns={warns_ok}",
        )

        # W4: aynı başlık/sınıf 2+ kez
        kb_file.write_text(
            kb_file.read_text(encoding="utf-8")
            + "\n## Öncelik Sırası Değişikliği (2026-12-29)\n\n"
            + "- **Meta:** type=override · source=user · scope=project · lock=none\n"
            + "- **Kaynak:** Kullanıcı Onayı\n\n"
            + "### Değerlendirilen Alternatifler\n"
            + "- Kaynakta tartışma yok, ajan uydurmadı\n",
            encoding="utf-8",
        )
        _, warns_w4 = gate.validate_kb(tmp_root)
        check("W4 tetikleniyor (aynı başlık 2+ kez)", "W4" in codes(warns_w4))

        # E1: yeni satırda secret sızıntısı (parçalı inşa: repo secret tarayıcılarına takılmasın)
        fake_key = "sk-" + "live-" + "1234567890abcdefghijklmnop"
        kb_file.write_text(
            legacy_kb
            + "\n## Secret Testi (2026-12-28)\n\n"
            + "- **Meta:** type=fix · source=audit · scope=project · lock=test\n"
            + "- **Kaynak:** Audit\n\n"
            + f"### Problem\nSızan anahtar: {fake_key}\n",
            encoding="utf-8",
        )
        errs_sec, _ = gate.validate_kb(tmp_root)
        check("E1 tetikleniyor (yeni satırda secret sızıntısı)", "E1" in codes(errs_sec))


def test_gitignored_kb_uses_last_block_only():
    print("=== TEST 4: gitignored knowledge-base.md yalnız son bloğu denetler ===")
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_root = Path(tmp_dir)
        (tmp_root / "package.json").write_text("{}", encoding="utf-8")
        (tmp_root / ".gitignore").write_text("knowledge-base.md\n", encoding="utf-8")
        (tmp_root / "src").mkdir()
        (tmp_root / "src" / "app.ts").write_text("export const a = 1;\n", encoding="utf-8")
        _git_init_and_commit(tmp_root)

        (tmp_root / "knowledge-base.md").write_text(
            "# KB\n\n"
            "## Eski Legacy Kayıt (2025-01-01)\n\n### Problem\nEski.\n\n"
            "## Yeni Kayıt (2026-12-28)\n\n"
            "- **Meta:** type=decision · source=user · scope=project · lock=gate\n"
            "- **Kaynak:** Kullanıcı Onayı\n\n"
            "### Değerlendirilen Alternatifler\n- Yok — tek yol\n",
            encoding="utf-8",
        )
        errs, warns = gate.validate_kb(tmp_root)
        check(
            "gitignored KB'de eski kayıt yanlış pozitif üretmiyor",
            not errs and not warns,
            f"errs={errs}, warns={warns}",
        )


def main():
    print("=" * 60)
    print("test_check_kb.py Regresyon Test Paketi")
    print("=" * 60)
    test_real_repo()
    test_scope()
    test_git_diff_rules()
    test_gitignored_kb_uses_last_block_only()

    print("\n" + "=" * 60)
    if failures:
        print(f"SONUÇ: {len(failures)} TEST BAŞARISIZ!")
        return 1
    print("SONUÇ: TÜM TESTLER BAŞARIYLA GEÇTİ!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
