#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tekil plan dokümanı için görev aktarımı ve geliştirme doğrulayıcısı (/verify-plan).

Bir `docs/plans/<dosya>.md` referansını okuyarak:
  1. Görev ID'leri HANDOFF.md ve (varsa) KANBAN.md'ye doğru aktarılmış mı?
  2. Vaat edilen [NEW]/[MODIFY]/[DELETE] dosya, migration, test ve endpoint'ler kodda mevcut mu?
  3. Her madde kanıtıyla `BİTTİ` / `YARIM` / `EKSİK` olarak tek tabloda raporlanır.

Kullanım:
  python .agent/skills/musgoku/scripts/verify_plan_execution.py --plan docs/plans/<plan>.md
  python .agent/skills/musgoku/scripts/verify_plan_execution.py --plan docs/plans/<plan>.md --strict --json
  python .agent/skills/musgoku/scripts/verify_plan_execution.py --plan docs/plans/<plan>.md --write-report docs/plans/report.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import check_handoff  # noqa: E402

PLAN_ACTION_FILE_RE = re.compile(
    r"\[(NEW|MODIFY|DELETE)\]\s+`([^`\n]+)`",
    re.IGNORECASE,
)
ENDPOINT_RE = re.compile(
    r"\b(GET|POST|PUT|DELETE|PATCH)\s+(/[A-Za-z0-9_./:{<>}-]{2,})",
)
PLACEHOLDER_SUBSTRINGS = (
    "<",
    ">",
    "...",
    "doldur",
    "yol/yeni_dosya",
    "yol/mevcut_dosya",
    "yol/silinecek_dosya",
    "mevcut-plan",
    "plan_sample",
)
DONE_MARKER_RE = re.compile(
    r"(?:✅|Yapıldı|BİTTİ|TAMAMLANDI|\[x\])",
    re.IGNORECASE,
)
SKIP_SCAN_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "dist",
    "build",
    "target",
    "yedekler",
    "backups",
    "docs",
}
CODE_TEXT_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".java", ".kt", ".go", ".rs", ".sql", ".cs", ".rb", ".php", ".yaml", ".yml",
}


def _is_placeholder(value: str) -> bool:
    low = value.strip().lower()
    if not low or "*" in low:
        return True
    return any(tok in low for tok in PLACEHOLDER_SUBSTRINGS)


def _classify_file(path_str: str) -> str:
    norm = path_str.replace("\\", "/").lower()
    name = norm.rsplit("/", 1)[-1]
    if "migrations/" in norm or name.endswith(".sql"):
        return "migration"
    if (
        norm.startswith("tests/")
        or "/tests/" in norm
        or "/__tests__/" in norm
        or name.startswith("test_")
        or ".test." in name
        or ".spec." in name
    ):
        return "test"
    return "file"


def _strip_code_fences_keep_content_check(line: str) -> bool:
    return bool(line.strip())


def extract_plan_items(plan_text: str) -> Dict[str, Any]:
    """Plan Markdown içeriğinden görev ID, dosya, migration, test ve endpoint maddelerini çıkarır."""
    tasks: List[str] = []
    seen_tasks = set()
    files: List[Dict[str, str]] = []
    migrations: List[Dict[str, str]] = []
    tests: List[Dict[str, str]] = []
    seen_paths = set()
    endpoints: List[Dict[str, str]] = []
    seen_endpoints = set()

    in_fence = False
    for raw_line in plan_text.splitlines():
        if raw_line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not _strip_code_fences_keep_content_check(raw_line):
            continue
        low_line = raw_line.lower()
        if "doldur" in low_line:
            continue

        for tid in check_handoff.PLAN_TASK_ID_RE.findall(raw_line):
            if tid not in seen_tasks:
                seen_tasks.add(tid)
                tasks.append(tid)

        for action, raw_path in PLAN_ACTION_FILE_RE.findall(raw_line):
            clean_path = raw_path.strip().replace("\\", "/")
            if clean_path.startswith("./"):
                clean_path = clean_path[2:]
            if _is_placeholder(clean_path) or ("/" not in clean_path and "." not in clean_path):
                continue
            key = (action.upper(), clean_path)
            if key in seen_paths:
                continue
            seen_paths.add(key)
            entry = {"action": action.upper(), "path": clean_path}
            kind = _classify_file(clean_path)
            if kind == "migration":
                migrations.append(entry)
            elif kind == "test":
                tests.append(entry)
            else:
                files.append(entry)

        for method, route in ENDPOINT_RE.findall(raw_line):
            clean_route = route.rstrip(".,;:)`")
            if _is_placeholder(clean_route) or clean_route.endswith("/") or clean_route.count("/") < 2:
                continue
            key = (method.upper(), clean_route)
            if key in seen_endpoints:
                continue
            seen_endpoints.add(key)
            endpoints.append({"method": method.upper(), "path": clean_route})

    return {
        "tasks": tasks,
        "files": files,
        "migrations": migrations,
        "tests": tests,
        "endpoints": endpoints,
    }


def _find_line_with_token(text: str, token: str) -> Tuple[Optional[int], str]:
    for idx, line in enumerate(text.splitlines(), start=1):
        if token in line:
            return idx, line
    return None, ""


def _task_marked_done(text: str, task_id: str) -> bool:
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        if task_id not in line:
            continue
        if DONE_MARKER_RE.search(line):
            return True
        # KANBAN kartında `durum | Yapıldı` takip eden 4 satır içinde olabilir
        window = "\n".join(lines[idx : idx + 5])
        if re.search(r"\|\s*durum\s*\|\s*(?:Yapıldı|BİTTİ|TAMAMLANDI)", window, re.IGNORECASE):
            return True
    return False


def _search_endpoint_in_repo(root: Path, route_path: str) -> Optional[str]:
    norm_route = route_path.rstrip("/")
    if not norm_route:
        return None
    for fpath in sorted(root.rglob("*")):
        if not fpath.is_file():
            continue
        rel_parts = set(fpath.relative_to(root).parts)
        if rel_parts & SKIP_SCAN_DIRS:
            continue
        if fpath.suffix.lower() not in CODE_TEXT_EXTENSIONS:
            continue
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lineno, _ = _find_line_with_token(text, norm_route)
        if lineno is not None:
            rel = str(fpath.relative_to(root)).replace("\\", "/")
            return f"{rel}:{lineno}"
    return None


def _check_file_list(
    root: Path,
    entries: List[Dict[str, str]],
    missing_code: str,
    findings: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    results: List[Dict[str, str]] = []
    for entry in entries:
        action = entry["action"]
        rel = entry["path"]
        target = root / rel
        exists = target.exists()
        if action == "DELETE":
            if not exists:
                results.append({"action": action, "path": rel, "status": "BİTTİ", "evidence": "silindi (diskte yok)"})
            else:
                results.append({"action": action, "path": rel, "status": "EKSİK", "evidence": f"{rel} (hâlâ mevcut)"})
                findings.append({
                    "code": "DELETE_STILL_EXISTS",
                    "item": rel,
                    "message": f"[DELETE] hedefli dosya diskte hâlâ mevcut: {rel}",
                })
        else:
            if exists:
                results.append({"action": action, "path": rel, "status": "BİTTİ", "evidence": rel})
            else:
                results.append({"action": action, "path": rel, "status": "EKSİK", "evidence": "bulunamadı"})
                findings.append({
                    "code": missing_code,
                    "item": rel,
                    "message": f"[{action}] hedefli dosya bulunamadı: {rel}",
                })
    return results


def verify_plan(root: Path | str, plan_path: Path | str) -> Dict[str, Any]:
    """Tekil plan dosyasını repo durumuna göre doğrular ve yapılandırılmış rapor döndürür."""
    root_p = Path(root).resolve()
    plan_p = Path(plan_path)
    if not plan_p.is_absolute():
        plan_p = (root_p / plan_p).resolve()
    if not plan_p.is_file():
        raise FileNotFoundError(f"Plan dosyası bulunamadı: {plan_p}")

    plan_text = plan_p.read_text(encoding="utf-8", errors="replace")
    extracted = extract_plan_items(plan_text)
    findings: List[Dict[str, str]] = []

    handoff_p = root_p / "HANDOFF.md"
    kanban_p = root_p / "KANBAN.md"
    handoff_text = handoff_p.read_text(encoding="utf-8", errors="replace") if handoff_p.is_file() else ""
    kanban_text = kanban_p.read_text(encoding="utf-8", errors="replace") if kanban_p.is_file() else ""
    has_kanban = kanban_p.is_file()

    file_results = _check_file_list(root_p, extracted["files"], "FILE_MISSING", findings)
    migration_results = _check_file_list(root_p, extracted["migrations"], "MIGRATION_MISSING", findings)
    test_results = _check_file_list(root_p, extracted["tests"], "TEST_MISSING", findings)

    endpoint_results: List[Dict[str, str]] = []
    for ep in extracted["endpoints"]:
        label = f"{ep['method']} {ep['path']}"
        hit = _search_endpoint_in_repo(root_p, ep["path"])
        if hit:
            endpoint_results.append({"method": ep["method"], "path": ep["path"], "status": "BİTTİ", "evidence": hit})
        else:
            endpoint_results.append({"method": ep["method"], "path": ep["path"], "status": "EKSİK", "evidence": "kodda bulunamadı"})
            findings.append({
                "code": "ENDPOINT_MISSING",
                "item": label,
                "message": f"Planlanan endpoint kaynak kodda bulunamadı: {label}",
            })

    code_items = file_results + migration_results + test_results + endpoint_results
    has_code_gap = any(item["status"] != "BİTTİ" for item in code_items)

    task_results: List[Dict[str, Any]] = []
    for tid in extracted["tasks"]:
        h_line, _ = _find_line_with_token(handoff_text, tid)
        k_line, _ = _find_line_with_token(kanban_text, tid) if has_kanban else (None, "")
        in_handoff = h_line is not None
        in_kanban = (k_line is not None) if has_kanban else True
        claimed_done = (in_handoff and _task_marked_done(handoff_text, tid)) or (
            has_kanban and k_line is not None and _task_marked_done(kanban_text, tid)
        )

        ev_parts: List[str] = []
        if in_handoff:
            ev_parts.append(f"HANDOFF.md:{h_line}")
        if has_kanban and k_line is not None:
            ev_parts.append(f"KANBAN.md:{k_line}")

        if not in_handoff:
            findings.append({
                "code": "TASK_MISSING_IN_HANDOFF",
                "item": tid,
                "message": f"Görev ID HANDOFF.md içinde yok: {tid}",
            })
        if has_kanban and k_line is None:
            findings.append({
                "code": "TASK_MISSING_IN_KANBAN",
                "item": tid,
                "message": f"Görev ID KANBAN.md içinde yok: {tid}",
            })

        if claimed_done and has_code_gap:
            findings.append({
                "code": "STATUS_DRIFT",
                "item": tid,
                "message": f"{tid} panoda tamamlandı işaretli ancak plandaki bazı dosya/endpoint/test maddeleri eksik.",
            })
            status = "YARIM"
        elif in_handoff and in_kanban:
            status = "BİTTİ"
        elif in_handoff or (has_kanban and k_line is not None):
            status = "YARIM"
        else:
            status = "EKSİK"

        task_results.append({
            "id": tid,
            "in_handoff": in_handoff,
            "in_kanban": in_kanban,
            "claimed_done": claimed_done,
            "status": status,
            "evidence": ", ".join(ev_parts) if ev_parts else "bulunamadı",
        })

    all_rows = task_results + code_items
    done_count = sum(1 for r in all_rows if r["status"] == "BİTTİ")
    partial_count = sum(1 for r in all_rows if r["status"] == "YARIM")
    missing_count = sum(1 for r in all_rows if r["status"] == "EKSİK")

    if not findings and partial_count == 0 and missing_count == 0:
        overall = "BİTTİ"
    elif done_count == 0 and partial_count == 0:
        overall = "EKSİK"
    else:
        overall = "YARIM"

    try:
        rel_plan = str(plan_p.relative_to(root_p)).replace("\\", "/")
    except ValueError:
        rel_plan = str(plan_p).replace("\\", "/")

    return {
        "plan": rel_plan,
        "overall_status": overall,
        "summary": {
            "total": len(all_rows),
            "done": done_count,
            "partial": partial_count,
            "missing": missing_count,
            "findings_count": len(findings),
        },
        "tasks": task_results,
        "files": file_results,
        "migrations": migration_results,
        "tests": test_results,
        "endpoints": endpoint_results,
        "findings": findings,
    }


def render_markdown(report: Dict[str, Any]) -> str:
    """Raporu tek Markdown tablosu ve bulgu listesi olarak biçimlendirir."""
    s = report["summary"]
    lines = [
        f"# Plan Doğrulama Raporu — `{report['plan']}`",
        "",
        f"**Genel Durum:** **{report['overall_status']}** · Toplam: `{s['total']}` · "
        f"BİTTİ: `{s['done']}` · YARIM: `{s['partial']}` · EKSİK: `{s['missing']}` · Bulgu: `{s['findings_count']}`",
        "",
        "| Kategori | Madde | Durum | Kanıt |",
        "|---|---|---|---|",
    ]
    for t in report["tasks"]:
        lines.append(f"| Görev | `{t['id']}` | {t['status']} | `{t['evidence']}` |")
    for f in report["files"]:
        lines.append(f"| Dosya ({f['action']}) | `{f['path']}` | {f['status']} | `{f['evidence']}` |")
    for m in report["migrations"]:
        lines.append(f"| Migration ({m['action']}) | `{m['path']}` | {m['status']} | `{m['evidence']}` |")
    for ep in report["endpoints"]:
        lines.append(f"| Endpoint | `{ep['method']} {ep['path']}` | {ep['status']} | `{ep['evidence']}` |")
    for ts in report["tests"]:
        lines.append(f"| Test ({ts['action']}) | `{ts['path']}` | {ts['status']} | `{ts['evidence']}` |")

    if report["findings"]:
        lines.extend(["", "## Bulgular"])
        for finding in report["findings"]:
            lines.append(f"- `[{finding['code']}]` {finding['message']}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Tekil plan dokümanı için görev ve kod kanıt doğrulayıcısı")
    parser.add_argument("--plan", required=True, help="Doğrulanacak plan markdown dosyası yolu")
    parser.add_argument("--root", default=".", help="Proje kök dizini (varsayılan: .)")
    parser.add_argument("--strict", action="store_true", help="Herhangi bir bulguda exit 1 döndür")
    parser.add_argument("--json", action="store_true", help="JSON çıktı üret")
    parser.add_argument("--write-report", default=None, help="Markdown raporunu belirtilen dosyaya yaz")
    args = parser.parse_args()

    try:
        report = verify_plan(args.root, args.plan)
    except FileNotFoundError as exc:
        print(f"[ERR] {exc}", file=sys.stderr)
        return 2

    md = render_markdown(report)
    if args.write_report:
        out_p = Path(args.write_report)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(md, encoding="utf-8")

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(md, end="")

    if args.strict and (report["findings"] or report["overall_status"] != "BİTTİ"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
