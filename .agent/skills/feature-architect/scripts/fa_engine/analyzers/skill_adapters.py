# -*- coding: utf-8 -*-
"""Optional Skill & Governance Output Adapter (`skill_adapters.py`).

Prevents God-skill duplication by ingesting existing structured reports emitted
by sibling skills or governance tools when present in `docs/plans/`:
  - `*audit*.json` (sibling skills: `security-audit`, `prelaunch`, `code-review`)
  - `*.sarif` / `*.sarif.json` (Semgrep, CodeQL, ESLint, Trivy)
  - `*dependency-cruiser*.json` (circular / forbidden dependency violations)
  - `*spectral*.json` (OpenAPI / AsyncAPI contract lint findings)
"""
from __future__ import annotations

import json
from pathlib import Path

from ..model import CoverageReport, EvidenceRef, Fact, ProjectProfile
from ..sarif import parse_sarif_file
from .base import AnalyzerContext, AnalyzerResult

_SPECTRAL_SEV_MAP = {0: "HIGH", 1: "MEDIUM", 2: "LOW", 3: "LOW"}
_DEPCRUISER_SEV_MAP = {"error": "HIGH", "warn": "MEDIUM", "info": "LOW"}


def _discover_adapter_files(root: Path) -> dict[str, list[Path]]:
    plans_dir = root / "docs" / "plans"
    if not plans_dir.is_dir():
        return {"audit": [], "sarif": [], "depcruiser": [], "spectral": []}
    return {
        "audit": sorted(plans_dir.glob("*audit*.json")),
        "sarif": sorted(set(plans_dir.glob("*.sarif")) | set(plans_dir.glob("*.sarif.json"))),
        "depcruiser": sorted(plans_dir.glob("*dependency-cruiser*.json")),
        "spectral": sorted(plans_dir.glob("*spectral*.json")),
    }


class SkillAdaptersAnalyzer:
    name = "skill_adapters"
    version = "2.5.0"

    def applies(self, profile: ProjectProfile) -> tuple[bool, str]:
        found = _discover_adapter_files(profile.root)
        total = sum(len(v) for v in found.values())
        if total > 0:
            kinds = ", ".join(k for k, v in found.items() if v)
            return True, f"Found {total} adapter report(s) ({kinds}) in docs/plans/"
        return False, "No pre-computed sibling skill or governance JSON/SARIF reports in docs/plans/"

    def analyze(self, ctx: AnalyzerContext) -> AnalyzerResult:
        applicable, reason = self.applies(ctx.profile)
        if not applicable:
            return AnalyzerResult(
                analyzer=self.name,
                version=self.version,
                applicable=False,
                applicability_reason=reason,
            )

        found = _discover_adapter_files(ctx.profile.root)
        facts: list[Fact] = []
        limitations: list[str] = []
        scanned = 0

        # 1. Sibling skill `*audit*.json`
        for jf in found["audit"]:
            scanned += 1
            rel = jf.relative_to(ctx.profile.root).as_posix()
            try:
                data = json.loads(jf.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            for item in data.get("findings", []) if isinstance(data, dict) else []:
                if not isinstance(item, dict):
                    continue
                facts.append(
                    Fact.create(
                        fact_id=f"ADAPT-{len(facts)+1:03d}",
                        code="SIBLING_SKILL_FINDING",
                        category=str(item.get("category", "SECURITY")),
                        fact_type="structural",
                        severity=str(item.get("severity", "MEDIUM")),
                        summary=str(item.get("summary", item.get("title", "Imported finding"))),
                        location=str(item.get("location", f"{rel}:1")),
                        evidence=[
                            EvidenceRef(
                                kind="doc",
                                level="L1",
                                derivation="config",
                                ref=f"{rel}:1",
                                line=1,
                                excerpt=str(item.get("id", jf.name)),
                            )
                        ],
                    )
                )

        # 2. OASIS SARIF 2.1.0 (`*.sarif` / `*.sarif.json`)
        for sf in found["sarif"]:
            scanned += 1
            sf_facts, sf_lims = parse_sarif_file(sf, ctx.profile.root)
            facts.extend(sf_facts)
            limitations.extend(sf_lims)

        # 3. `dependency-cruiser` JSON
        for df in found["depcruiser"]:
            scanned += 1
            rel = df.relative_to(ctx.profile.root).as_posix()
            try:
                data = json.loads(df.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            violations = ((data.get("summary") or {}).get("violations") or []) if isinstance(data, dict) else []
            for v in violations:
                if not isinstance(v, dict):
                    continue
                rule_obj = v.get("rule") if isinstance(v.get("rule"), dict) else {}
                rule_name = str(rule_obj.get("name") or "dependency-rule")
                sev = _DEPCRUISER_SEV_MAP.get(str(rule_obj.get("severity") or "warn").lower(), "MEDIUM")
                vtype = str(v.get("type") or "").lower()
                code = "CIRCULAR_MODULE_DEPENDENCY" if vtype == "cycle" or "circ" in rule_name.lower() else "ARCHITECTURAL_LAYER_DRIFT"
                src = str(v.get("from") or rel)
                dst = str(v.get("to") or "")
                facts.append(
                    Fact.create(
                        fact_id=f"DEPC-{len(facts)+1:03d}",
                        code=code,
                        category="ARCHITECTURE",
                        fact_type="structural",
                        severity=sev,
                        summary=f"dependency-cruiser `{rule_name}`: `{src}` -> `{dst}`",
                        location=f"{src}:1",
                        evidence=[
                            EvidenceRef(
                                kind="test",
                                level="L1",
                                derivation="config",
                                ref=f"{rel}:1",
                                line=1,
                                excerpt=f"{rule_name}: {src} -> {dst}",
                            )
                        ],
                    )
                )

        # 4. `spectral` JSON
        for spf in found["spectral"]:
            scanned += 1
            rel = spf.relative_to(ctx.profile.root).as_posix()
            try:
                items = json.loads(spf.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                code_name = str(item.get("code") or "spectral-rule")
                sev = _SPECTRAL_SEV_MAP.get(item.get("severity", 1), "MEDIUM")
                source = str(item.get("source") or rel)
                start_line = 1
                rng = item.get("range")
                if isinstance(rng, dict) and isinstance(rng.get("start"), dict):
                    try:
                        start_line = max(1, int(rng["start"].get("line", 0)) + 1)
                    except (TypeError, ValueError):
                        start_line = 1
                facts.append(
                    Fact.create(
                        fact_id=f"SPEC-{len(facts)+1:03d}",
                        code="API_CONTRACT_LINT",
                        category="ARCHITECTURE",
                        fact_type="structural",
                        severity=sev,
                        summary=f"Spectral `{code_name}`: {item.get('message', '')}",
                        location=f"{source}:{start_line}",
                        evidence=[
                            EvidenceRef(
                                kind="contract",
                                level="L1",
                                derivation="config",
                                ref=f"{source}:{start_line}",
                                line=start_line,
                                excerpt=code_name,
                            )
                        ],
                    )
                )

        return AnalyzerResult(
            analyzer=self.name,
            version=self.version,
            applicable=True,
            applicability_reason=reason,
            facts=facts,
            coverage=CoverageReport(scanned_files=scanned),
            limitations=limitations,
        )
