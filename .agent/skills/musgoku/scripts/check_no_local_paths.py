#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kişisel lokal path ve MCP yapılandırma sızıntı kapısı (ekip-dostu).

Kural: .agent/rules/handoff-session-continuity.md
Sınıf: OLCULEBILIR

Kullanım:
    python .agent/skills/musgoku/scripts/check_no_local_paths.py            # tüm git-tracked dosyaları tara
    python .agent/skills/musgoku/scripts/check_no_local_paths.py --staged   # yalnız stage edilmiş dosyaları tara
    python .agent/skills/musgoku/scripts/check_no_local_paths.py --json     # JSON çıktı
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

FORBIDDEN_FILES = {".mcp.json", "DEV_BRIEF.md"}

ALLOWLIST_PATHS = {
    ".agent/skills/musgoku/scripts/check_no_local_paths.py",
    "scripts/check_no_local_paths.py",
    "tests/test_no_local_paths_and_sanitize.py",
    ".githooks/pre-commit",
    "scripts/install-git-hooks.ps1",
}

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg",
    ".pdf", ".docx", ".xlsx", ".zip", ".7z", ".gz", ".jar",
    ".ttf", ".otf", ".woff", ".woff2", ".eot", ".db", ".sqlite",
    ".sqlite3", ".pyc", ".class", ".mp4", ".webm", ".mp3", ".wav",
}

_PLACEHOLDER_USERS = {
    "me", "user", "username", "yourname", "your-user", "example",
    "alice", "bob", "runner", "runneradmin", "ubuntu", "dev", "admin",
    "deployer", "data",
}

_VALID_USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")

USER_PROFILE_RE = re.compile(
    r"(?:(?P<win>[A-Za-z]:[\\/]+Users[\\/]+(?P<win_user>[^\\/\s\"'`<>|]+)[\\/])"
    r"|(?<![A-Za-z0-9_])(?P<mac>/Users/(?P<mac_user>[^/\s\"'`<>|]+)/)"
    r"|(?<![A-Za-z0-9_])(?P<lin>/home/(?P<lin_user>[a-z0-9._-]+)/))",
)

LEAK_PATTERNS = [
    ("vault-folder", re.compile(r"\bMyBrain[A-Za-z0-9_-]*\b", re.IGNORECASE)),
    ("hardcoded-vault-root", re.compile(r'"VAULT_ROOT"\s*:\s*"(?:[A-Za-z]:[\\/]|/Users/|/home/)', re.IGNORECASE)),
    ("hardcoded-mcp-dist", re.compile(r"(?:SecondBrainVaultMCP|MyFileSystemMCP)[\\/]+dist[\\/]+index\.js", re.IGNORECASE)),
    ("hardcoded-allowed-dirs", re.compile(r'"ALLOWED_DIRS"\s*:\s*"(?:[A-Za-z]:[\\/]|/Users/|/home/)', re.IGNORECASE)),
]

SECRET_PATTERNS = [
    ("secret-github-token", re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})\b")),
    ("secret-openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b")),
    ("secret-aws-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("secret-google-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("secret-db-url", re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^:\s/'\"`<>]+:([^@\s'\"`<>]{4,})@")),
]

_SECRET_PLACEHOLDER_RE = re.compile(
    r"(?:example|placeholder|changeme|password|your[_-]|dummy|fake|test|sample|1234567890|abcdefghij|\*{3,}|x{4,}|<[^>]+>)",
    re.IGNORECASE,
)


def _is_real_user_profile(line: str) -> bool:
    for m in USER_PROFILE_RE.finditer(line):
        user = (m.group("win_user") or m.group("mac_user") or m.group("lin_user") or "").strip().lower()
        if not user or not _VALID_USERNAME_RE.fullmatch(user) or user in _PLACEHOLDER_USERS:
            continue
        return True
    return False


def scan_text(rel_path: str, text: str) -> List[Dict[str, object]]:
    """Verilen metni lokal path sızıntısı desenlerine karşı tarar."""
    findings: List[Dict[str, object]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        snippet = line.strip()[:140]
        if _is_real_user_profile(line):
            findings.append({"rule": "user-profile-path", "file": rel_path, "line": lineno, "snippet": snippet})
        for rule_id, pattern in LEAK_PATTERNS:
            if pattern.search(line):
                findings.append({"rule": rule_id, "file": rel_path, "line": lineno, "snippet": snippet})
        for rule_id, pattern in SECRET_PATTERNS:
            m = pattern.search(line)
            if not m:
                continue
            matched = m.group(1) if m.groups() else m.group(0)
            if _SECRET_PLACEHOLDER_RE.search(matched) or _SECRET_PLACEHOLDER_RE.search(line):
                continue
            redacted = pattern.sub("<REDACTED>", line.strip())[:140]
            findings.append({"rule": rule_id, "file": rel_path, "line": lineno, "snippet": redacted})
    return findings


def git_files(repo_root: Path, staged: bool) -> List[str]:
    git_exe = shutil.which("git")
    if not git_exe:
        return []
    if staged:
        cmd = [git_exe, "-C", str(repo_root), "diff", "--cached", "--name-only", "--diff-filter=ACMR"]
    else:
        cmd = [git_exe, "-C", str(repo_root), "ls-files"]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if res.returncode != 0:
        return []
    return [line.strip().replace("\\", "/") for line in res.stdout.splitlines() if line.strip()]


def read_target_text(repo_root: Path, rel_path: str, staged: bool) -> str | None:
    if Path(rel_path).suffix.lower() in BINARY_EXTENSIONS:
        return None
    if staged:
        res = subprocess.run(
            ["git", "-C", str(repo_root), "show", f":{rel_path}"],
            capture_output=True,
            check=False,
        )
        if res.returncode != 0 or b"\x00" in res.stdout[:4096]:
            return None
        return res.stdout.decode("utf-8", errors="replace")
    full_path = repo_root / rel_path
    if not full_path.is_file():
        return None
    raw = full_path.read_bytes()
    if b"\x00" in raw[:4096]:
        return None
    return raw.decode("utf-8", errors="replace")


def scan_repo(repo_root: Path, staged: bool = False) -> Dict[str, object]:
    files = git_files(repo_root, staged)
    findings: List[Dict[str, object]] = []
    for rel in files:
        if rel in ALLOWLIST_PATHS:
            continue
        if rel in FORBIDDEN_FILES:
            findings.append({
                "rule": "FORBIDDEN-FILE",
                "file": rel,
                "line": 0,
                "snippet": "kişisel dosya repoda takip edilmemeli (.gitignore'da olmalı; git rm --cached)",
            })
            continue
        text = read_target_text(repo_root, rel, staged)
        if text is None:
            continue
        findings.extend(scan_text(rel, text))
    return {
        "scope": "staged" if staged else "tracked",
        "scanned_files": len(files),
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Kişisel lokal path ve MCP sızıntı tarayıcısı")
    parser.add_argument("--staged", action="store_true", help="Yalnız stage edilmiş dosyaları tara")
    parser.add_argument("--repo", default=".", help="Depo kök dizini")
    parser.add_argument("--json", action="store_true", help="JSON çıktı üret")
    args = parser.parse_args()

    repo_root = Path(args.repo).resolve()
    if not (repo_root / ".git").exists():
        if args.json:
            print(json.dumps({"scope": "none", "scanned_files": 0, "findings": []}, ensure_ascii=False))
        else:
            print("[SKIP] .git dizini yok (kapsam dışı)")
        return 0

    report = scan_repo(repo_root, staged=args.staged)
    findings = report["findings"]

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1 if findings else 0

    if findings:
        print(f"[FAIL] {len(findings)} lokal path / kişisel dosya sızıntısı bulundu:")
        for item in findings:
            loc = f"{item['file']}:{item['line']}" if item["line"] else str(item["file"])
            print(f"  - [{item['rule']}] {loc}: {item['snippet']}")
        return 1

    print(f"[OK] Lokal path sızıntısı yok ({report['scanned_files']} {report['scope']} dosya tarandı).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
