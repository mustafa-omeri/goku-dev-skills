#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Skillset Token & Context Bütçesi Ölçüm Kapısı (check_token_budget.py).

Ölçer:
  1. Her-tur sabit bağlam: .agent/AGENTS.md + tüm .agent/skills/*/SKILL.md description frontmatter
  2. Tetiklenen kural gövdesi: .agent/rules/*.md toplam ve en büyük tekil dosya boyutu
  3. Skill sayısı ve ortalama/maks SKILL.md gövde satırı
  4. Vurgu ifadesi sayısı (KESİN|ZORUNLU|MUTLAKA|CRITICAL|YASAK|⛔|ASLA)
  5. Beyaz liste (C8) güvenlik kapısı koruması: onay/sınır kuralları silinmemiş olmalı

Kullanım:
  python .agent/skills/musgoku/scripts/check_token_budget.py
  python .agent/skills/musgoku/scripts/check_token_budget.py --baseline docs/reports/token-baseline.json
  python .agent/skills/musgoku/scripts/check_token_budget.py --compare docs/reports/token-baseline.json
  python .agent/skills/musgoku/scripts/check_token_budget.py --enforce
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

EMPHASIS_RE = re.compile(r"KESİN|ZORUNLU|MUTLAKA|CRITICAL|YASAK|⛔|ASLA")

# Varsayılan bütçe eşikleri (GSW-FEAT-032 — gerçek multiline baseline'a kalibre)
DEFAULT_LIMITS = {
    "max_fixed_turn_bytes": 30500,        # AGENTS.md + skill descriptions (baseline 40562B -> <= 30500B, >=%25 düşüş)
    "max_rules_total_bytes": 172032,      # 168 KB (baseline 245592B -> <= 172032B, >=%30 düşüş)
    "max_single_rule_bytes": 14336,       # 14 KB (baseline 46363B; büyük tablolar references/rules/ altında)
    "max_skill_count": 46,                # 45 hedef (53 - 9 wrapper + denetci)
    "max_emphasis_count": 145,            # baseline 265 -> <= 145 (>=%45 budama, C8 beyaz liste korumalı)
}

# C8 Budama Dışı Güvenlik Kapıları (bu dosya/anahtar ifadeler mutlaka korunur)
WHITELIST_GUARDS: List[Tuple[str, List[str]]] = [
    (".agent/rules/no-unauthorized-commit.md", ["commit", "onay", "push"]),
    (".agent/rules/mandatory-git-release-workflow.md", ["git-release-workflow", "commit"]),
    (".agent/AGENTS.md", ["Vault", "git commit", "onay", "PLAN.template.md", "Gherkin", "/seal-plan", "development-workflow.md"]),
]


def parse_frontmatter_description(text: str) -> str:
    """SKILL.md YAML frontmatter içinden description değerini çıkarır."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return ""
    fm_lines = lines[1:end_idx]
    desc_parts: List[str] = []
    collecting = False
    for line in fm_lines:
        if collecting:
            if line.startswith(" ") or line.startswith("\t"):
                desc_parts.append(line.strip())
                continue
            break
        m = re.match(r"^description\s*:\s*(.*)$", line)
        if m:
            val = m.group(1).strip()
            if val in (">-", ">", "|", "|-", ""):
                collecting = True
            else:
                desc_parts.append(val.strip('"').strip("'"))
                break
    return " ".join(p for p in desc_parts if p).strip()


def approx_tokens(byte_count: int) -> int:
    """Türkçe + İngilizce teknik Markdown için yaklaşık token tahmini (~3.6 byte/token)."""
    return int(round(byte_count / 3.6))


def collect_metrics(root: Path) -> Dict[str, Any]:
    agent_dir = root / ".agent"
    agents_md = agent_dir / "AGENTS.md"
    rules_dir = agent_dir / "rules"
    skills_dir = agent_dir / "skills"

    agents_bytes = agents_md.stat().st_size if agents_md.is_file() else 0
    agents_text = agents_md.read_text(encoding="utf-8", errors="replace") if agents_md.is_file() else ""

    rules_detail: Dict[str, Dict[str, int]] = {}
    rules_total_bytes = 0
    max_rule_name = ""
    max_rule_bytes = 0
    emphasis_total = len(EMPHASIS_RE.findall(agents_text))

    if rules_dir.is_dir():
        for rf in sorted(rules_dir.glob("*.md")):
            text = rf.read_text(encoding="utf-8", errors="replace")
            size = rf.stat().st_size
            lines = len(text.splitlines())
            emp = len(EMPHASIS_RE.findall(text))
            rules_detail[rf.name] = {"bytes": size, "lines": lines, "emphasis": emp}
            rules_total_bytes += size
            emphasis_total += emp
            if size > max_rule_bytes:
                max_rule_bytes = size
                max_rule_name = rf.name

    skills_detail: Dict[str, Dict[str, int]] = {}
    desc_total_bytes = 0
    desc_total_chars = 0
    skill_bodies_bytes = 0
    skill_count = 0

    if skills_dir.is_dir():
        for sd in sorted(d for d in skills_dir.iterdir() if d.is_dir()):
            sf = sd / "SKILL.md"
            if not sf.is_file():
                continue
            skill_count += 1
            text = sf.read_text(encoding="utf-8", errors="replace")
            desc = parse_frontmatter_description(text)
            d_bytes = len(desc.encode("utf-8"))
            d_chars = len(desc)
            size = sf.stat().st_size
            lines = len(text.splitlines())
            emp = len(EMPHASIS_RE.findall(text))
            skills_detail[sd.name] = {
                "skill_bytes": size,
                "skill_lines": lines,
                "desc_bytes": d_bytes,
                "desc_chars": d_chars,
                "emphasis": emp,
            }
            desc_total_bytes += d_bytes
            desc_total_chars += d_chars
            skill_bodies_bytes += size
            emphasis_total += emp

    fixed_turn_bytes = agents_bytes + desc_total_bytes

    # C8 Beyaz Liste Koruması
    whitelist_violations: List[str] = []
    for rel_path, keywords in WHITELIST_GUARDS:
        fp = root / rel_path
        if not fp.is_file():
            whitelist_violations.append(f"Korunması gereken dosya eksik: {rel_path}")
            continue
        content_lower = fp.read_text(encoding="utf-8", errors="replace").lower()
        for kw in keywords:
            if kw.lower() not in content_lower:
                whitelist_violations.append(f"{rel_path} içinde '{kw}' koruma ifadesi eksik")

    return {
        "schema": "token-budget@1",
        "measured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "summary": {
            "agents_md_bytes": agents_bytes,
            "skill_count": skill_count,
            "skill_descriptions_chars": desc_total_chars,
            "skill_descriptions_bytes": desc_total_bytes,
            "fixed_turn_bytes": fixed_turn_bytes,
            "fixed_turn_approx_tokens": approx_tokens(fixed_turn_bytes),
            "rules_count": len(rules_detail),
            "rules_total_bytes": rules_total_bytes,
            "rules_total_approx_tokens": approx_tokens(rules_total_bytes),
            "max_single_rule_name": max_rule_name,
            "max_single_rule_bytes": max_rule_bytes,
            "skill_bodies_total_bytes": skill_bodies_bytes,
            "emphasis_count": emphasis_total,
        },
        "whitelist_violations": whitelist_violations,
        "rules": rules_detail,
        "skills": skills_detail,
    }


def evaluate_limits(metrics: Dict[str, Any], limits: Dict[str, int]) -> List[str]:
    s = metrics["summary"]
    violations: List[str] = list(metrics.get("whitelist_violations", []))
    if s["fixed_turn_bytes"] > limits["max_fixed_turn_bytes"]:
        violations.append(
            f"Her-tur sabit bağlam aşıldı: {s['fixed_turn_bytes']}B > {limits['max_fixed_turn_bytes']}B"
        )
    if s["rules_total_bytes"] > limits["max_rules_total_bytes"]:
        violations.append(
            f"Kurallar toplamı aşıldı: {s['rules_total_bytes']}B > {limits['max_rules_total_bytes']}B"
        )
    if s["max_single_rule_bytes"] > limits["max_single_rule_bytes"]:
        violations.append(
            f"Tek kural üst sınırı aşıldı ({s['max_single_rule_name']}): "
            f"{s['max_single_rule_bytes']}B > {limits['max_single_rule_bytes']}B"
        )
    if s["skill_count"] > limits["max_skill_count"]:
        violations.append(
            f"Skill sayısı üst sınırı aşıldı: {s['skill_count']} > {limits['max_skill_count']}"
        )
    if s["emphasis_count"] > limits["max_emphasis_count"]:
        violations.append(
            f"Vurgu ifadesi üst sınırı aşıldı: {s['emphasis_count']} > {limits['max_emphasis_count']}"
        )
    return violations


def format_compare(current: Dict[str, Any], baseline: Dict[str, Any]) -> str:
    cs = current["summary"]
    bs = baseline["summary"]
    rows = [
        ("Her-tur sabit (AGENTS+desc)", bs["fixed_turn_bytes"], cs["fixed_turn_bytes"], "B"),
        ("AGENTS.md", bs["agents_md_bytes"], cs["agents_md_bytes"], "B"),
        ("Skill açıklamaları", bs["skill_descriptions_bytes"], cs["skill_descriptions_bytes"], "B"),
        ("rules/*.md toplam", bs["rules_total_bytes"], cs["rules_total_bytes"], "B"),
        ("En büyük kural", bs["max_single_rule_bytes"], cs["max_single_rule_bytes"], "B"),
        ("Skill sayısı", bs["skill_count"], cs["skill_count"], ""),
        ("Vurgu ifadesi", bs["emphasis_count"], cs["emphasis_count"], ""),
    ]
    lines = [
        "| Metrik | Baseline | Güncel | Değişim |",
        "|---|---:|---:|---:|",
    ]
    for label, old, new, unit in rows:
        diff = new - old
        pct = (diff / old * 100.0) if old else 0.0
        sign = "+" if diff > 0 else ""
        lines.append(f"| {label} | {old}{unit} | {new}{unit} | {sign}{diff}{unit} ({sign}{pct:.1f}%) |")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Skillset Token & Context Bütçesi Kapısı")
    parser.add_argument("--root", default=".", help="Proje kök dizini")
    parser.add_argument("--baseline", help="Ölçümü baseline JSON dosyasına kaydet")
    parser.add_argument("--compare", help="Verilen baseline JSON ile karşılaştır")
    parser.add_argument("--enforce", action="store_true", help="Bütçe eşikleri aşılırsa exit 1 dön")
    parser.add_argument("--json", action="store_true", help="JSON çıktısı ver")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    metrics = collect_metrics(root)
    violations = evaluate_limits(metrics, DEFAULT_LIMITS)

    if args.baseline:
        out_path = Path(args.baseline)
        if not out_path.is_absolute():
            out_path = root / out_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    compare_md = ""
    if args.compare:
        base_path = Path(args.compare)
        if not base_path.is_absolute():
            base_path = root / base_path
        if base_path.is_file():
            baseline_data = json.loads(base_path.read_text(encoding="utf-8"))
            compare_md = format_compare(metrics, baseline_data)
        else:
            violations.append(f"Baseline dosyası bulunamadı: {base_path}")

    if args.json:
        payload = {
            "summary": metrics["summary"],
            "limits": DEFAULT_LIMITS,
            "violations": violations,
            "ok": len(violations) == 0,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        s = metrics["summary"]
        print("Skillset Token & Context Bütçesi Raporu")
        print(
            f"  Her-tur sabit : {s['fixed_turn_bytes']} B (~{s['fixed_turn_approx_tokens']} tok) "
            f"[AGENTS={s['agents_md_bytes']}B + desc={s['skill_descriptions_bytes']}B]"
        )
        print(
            f"  Kurallar      : {s['rules_total_bytes']} B (~{s['rules_total_approx_tokens']} tok, "
            f"{s['rules_count']} dosya, maks={s['max_single_rule_name']} {s['max_single_rule_bytes']}B)"
        )
        print(f"  Skill sayısı  : {s['skill_count']}")
        print(f"  Vurgu sayısı  : {s['emphasis_count']}")
        if compare_md:
            print("\n" + compare_md)
        if violations:
            print("\n[FAIL] Bütçe / Korumalar:")
            for v in violations:
                print(f"  - {v}")
        else:
            print("\n[OK] Tüm token bütçesi ve C8 beyaz liste korumaları yeşil.")

    if args.enforce and violations:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
