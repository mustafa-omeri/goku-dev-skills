# -*- coding: utf-8 -*-
"""SARIF 2.1.0 I/O, Stable Partial Fingerprints, Baseline Diff & V12 Waiver Engine (`sarif.py`).

Pure Python stdlib module implementing:
  - `compute_partial_fingerprints`: Repo-relative, wording-independent hashes
  - `parse_sarif_file`: Safe OASIS SARIF 2.1.0 ingest with path-traversal rejection
  - `export_sarif_v210`: OASIS SARIF 2.1.0 export for snapshots and council outputs
  - `compute_baseline_diff`: Cross-run `new | unchanged | updated | absent` classification
  - `apply_waivers`: V12 waiver governance with anti-AI-self-waiver, expiry & break-glass cap
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .model import EvidenceRef, Fact

SARIF_SCHEMA_URL = "https://docs.oasis-open.org/sarif/sarif/v2.1.0/os/schemas/sarif-schema-2.1.0.json"
SARIF_VERSION = "2.1.0"
WAIVERS_SCHEMA_VERSION = "feature-architect/waivers@1"

_LINE_SUFFIX_RE = re.compile(r":\d+(?:-\d+)?$")
_WIN_DRIVE_RE = re.compile(r"^[A-Za-z]:/")
_WS_RE = re.compile(r"\s+")
_AI_APPROVER_RE = re.compile(
    r"^(?:ai|agent|llm|bot|auto|council|assistant|copilot|claude|gemini|openai|anthropic|gpt)(?:$|[-_.\s])",
    re.IGNORECASE,
)
_KNOWN_SRC_MARKERS = ("/src/", "/app/", "/lib/", "/packages/", "/services/", "/docs/", "/backend/", "/frontend/")

_SARIF_LEVEL_TO_SEV = {
    "error": "HIGH",
    "warning": "MEDIUM",
    "note": "LOW",
    "none": "LOW",
}
_SEV_TO_SARIF_LEVEL = {
    "CRITICAL": "error",
    "HIGH": "error",
    "MEDIUM": "warning",
    "LOW": "note",
}


def normalize_repo_uri(location: str) -> str:
    """Normalize any file path/location string into a stable repo-relative POSIX URI."""
    raw = str(location or "").strip().replace("\\", "/")
    raw = _LINE_SUFFIX_RE.sub("", raw)
    if raw.startswith("file://"):
        raw = raw[7:]
    while raw.startswith("./"):
        raw = raw[2:]
    if _WIN_DRIVE_RE.match(raw) or raw.startswith("/"):
        low = raw.lower()
        for marker in _KNOWN_SRC_MARKERS:
            idx = low.find(marker)
            if idx != -1:
                return raw[idx + 1 :]
        parts = [p for p in raw.split("/") if p]
        return "/".join(parts[-3:]) if len(parts) >= 3 else "/".join(parts)
    return raw


def _is_safe_repo_uri(uri: str, project_root: Path) -> Path | None:
    """Resolve `uri` safely inside `project_root`; return None on traversal or escape."""
    raw = str(uri or "").strip().replace("\\", "/")
    if not raw or raw.startswith("file://"):
        return None
    if _WIN_DRIVE_RE.match(raw) or raw.startswith("/"):
        return None
    if ".." in Path(raw).parts:
        return None
    try:
        root_resolved = project_root.resolve()
        candidate = (root_resolved / raw).resolve()
        if not candidate.is_relative_to(root_resolved):
            return None
        return candidate
    except (OSError, ValueError):
        return None


def compute_partial_fingerprints(code: str, location: str, excerpt: str = "") -> dict[str, str]:
    """Compute stable, machine-path- and LLM-wording-independent partial fingerprints."""
    norm_uri = normalize_repo_uri(location)
    norm_code = str(code or "FINDING").strip().upper()
    norm_excerpt = _WS_RE.sub(" ", str(excerpt or "").strip()).lower()[:160]

    rule_loc_digest = hashlib.sha256(f"{norm_uri}::{norm_code}".encode("utf-8")).hexdigest()[:24]
    context_digest = hashlib.sha256(f"{norm_uri}::{norm_code}::{norm_excerpt}".encode("utf-8")).hexdigest()[:24]
    return {
        "faRuleLocationHash": f"sha256:{rule_loc_digest}",
        "faContextHash": f"sha256:{context_digest}",
    }


def _item_fingerprints(item: dict[str, Any]) -> dict[str, str]:
    existing = item.get("partial_fingerprints")
    if isinstance(existing, dict) and existing.get("faRuleLocationHash"):
        return {str(k): str(v) for k, v in existing.items()}
    code = str(item.get("code") or item.get("category") or "FINDING")
    loc = str(item.get("location") or "")
    excerpt = ""
    ev = item.get("evidence")
    if isinstance(ev, list) and ev and isinstance(ev[0], dict):
        excerpt = str(ev[0].get("excerpt") or "")
    elif isinstance(ev, str):
        excerpt = ev
    return compute_partial_fingerprints(code, loc, excerpt)


def _extract_line(location: str) -> int:
    m = re.search(r":(\d+)(?:-\d+)?$", str(location or "").strip())
    return int(m.group(1)) if m else 1


def parse_sarif_file(path: Path, project_root: Path) -> tuple[list[Fact], list[str]]:
    """Parse an OASIS SARIF 2.1.0 file into normalized `Fact` entries with path-traversal guards."""
    facts: list[Fact] = []
    limitations: list[str] = []

    try:
        doc = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError) as exc:
        return [], [f"SARIF parse failed for `{path.name}`: {exc}"]

    if not isinstance(doc, dict) or not isinstance(doc.get("runs"), list):
        return [], [f"SARIF `{path.name}` missing top-level `runs` array."]

    for run_idx, run in enumerate(doc["runs"]):
        if not isinstance(run, dict):
            continue
        driver = ((run.get("tool") or {}).get("driver") or {}) if isinstance(run.get("tool"), dict) else {}
        tool_name = str(driver.get("name") or f"external-sarif-{run_idx + 1}")
        rules_by_id: dict[str, dict[str, Any]] = {}
        for r in driver.get("rules") or []:
            if isinstance(r, dict) and r.get("id"):
                rules_by_id[str(r["id"])] = r

        for res in run.get("results") or []:
            if not isinstance(res, dict):
                continue
            rule_id = str(res.get("ruleId") or "EXTERNAL_RULE")
            level = str(res.get("level") or "warning").lower()
            sev = _SARIF_LEVEL_TO_SEV.get(level, "MEDIUM")
            msg_obj = res.get("message")
            msg_text = str(msg_obj.get("text") if isinstance(msg_obj, dict) else msg_obj or rule_id)

            locs = res.get("locations") or []
            uri = ""
            start_line = 1
            if locs and isinstance(locs[0], dict):
                phys = locs[0].get("physicalLocation") or {}
                if isinstance(phys, dict):
                    art = phys.get("artifactLocation") or {}
                    uri = str(art.get("uri") or "") if isinstance(art, dict) else ""
                    reg = phys.get("region") or {}
                    if isinstance(reg, dict) and reg.get("startLine"):
                        try:
                            start_line = max(1, int(reg["startLine"]))
                        except (TypeError, ValueError):
                            start_line = 1

            if not uri:
                limitations.append(f"SARIF `{path.name}` result `{rule_id}` skipped (missing artifactLocation.uri).")
                continue

            safe_path = _is_safe_repo_uri(uri, project_root)
            if safe_path is None:
                limitations.append(
                    f"SARIF `{path.name}` blocked unsafe/traversal URI `{uri}` for rule `{rule_id}`."
                )
                continue

            rel_uri = safe_path.relative_to(project_root.resolve()).as_posix()
            loc_str = f"{rel_uri}:{start_line}"

            rule_meta = rules_by_id.get(rule_id, {})
            props = rule_meta.get("properties") if isinstance(rule_meta.get("properties"), dict) else {}
            tags = [str(t) for t in (props.get("tags") or [])] if isinstance(props.get("tags"), list) else []
            cat = "SECURITY" if ("sec" in rule_id.lower() or "sql" in rule_id.lower() or any("CWE-" in t or "OWASP" in t for t in tags)) else "ARCHITECTURE"

            suppressions = res.get("suppressions") if isinstance(res.get("suppressions"), list) else []
            attrs: dict[str, Any] = {"source_tool": tool_name, "rule_id": rule_id}
            if tags:
                attrs["tags"] = tags
            if suppressions:
                attrs["suppressions"] = suppressions

            facts.append(
                Fact.create(
                    fact_id=f"SARIF-{len(facts) + 1:03d}",
                    code=rule_id,
                    category=cat,
                    fact_type="structural",
                    severity=sev,
                    summary=msg_text,
                    location=loc_str,
                    evidence=[
                        EvidenceRef(
                            kind="test",
                            level="L1",
                            derivation="config",
                            ref=loc_str,
                            line=start_line,
                            excerpt=f"[{tool_name}] {rule_id}",
                        )
                    ],
                    attrs=attrs,
                )
            )

    return facts, limitations


def export_sarif_v210(
    items: list[dict[str, Any]],
    *,
    tool_name: str = "feature-architect",
    tool_version: str = "2.5.0",
) -> dict[str, Any]:
    """Export snapshot facts or merged council audits as an OASIS SARIF 2.1.0 document."""
    rules_map: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []

    for item in items:
        if not isinstance(item, dict):
            continue
        rule_id = str(item.get("code") or item.get("category") or "FINDING")
        sev = str(item.get("severity") or "MEDIUM").upper()
        level = _SEV_TO_SARIF_LEVEL.get(sev, "warning")
        loc = str(item.get("location") or "")
        uri = normalize_repo_uri(loc)
        start_line = _extract_line(loc)
        msg = str(item.get("summary") or item.get("issue") or rule_id)
        fps = _item_fingerprints(item)

        if rule_id not in rules_map:
            rules_map[rule_id] = {
                "id": rule_id,
                "name": rule_id,
                "shortDescription": {"text": f"{tool_name}: {rule_id}"},
                "defaultConfiguration": {"level": level},
            }

        res_obj: dict[str, Any] = {
            "ruleId": rule_id,
            "level": level,
            "message": {"text": msg},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": uri, "uriBaseId": "%SRCROOT%"},
                        "region": {"startLine": start_line},
                    }
                }
            ],
            "partialFingerprints": fps,
        }
        if item.get("baseline_state"):
            res_obj["baselineState"] = str(item["baseline_state"])
        if item.get("suppressions"):
            res_obj["suppressions"] = item["suppressions"]
        results.append(res_obj)

    return {
        "$schema": SARIF_SCHEMA_URL,
        "version": SARIF_VERSION,
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": tool_name,
                        "semanticVersion": tool_version,
                        "rules": list(rules_map.values()),
                    }
                },
                "results": results,
            }
        ],
    }


def load_baseline_items(baseline_doc: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Extract comparable finding records from a prior `merged.json`, `snapshot.json`, or SARIF doc."""
    if not isinstance(baseline_doc, dict):
        return []
    if isinstance(baseline_doc.get("audits"), list):
        items = list(baseline_doc["audits"])
        if isinstance(baseline_doc.get("waived_findings"), list):
            items.extend(baseline_doc["waived_findings"])
        return [x for x in items if isinstance(x, dict)]
    if isinstance(baseline_doc.get("facts"), list):
        return [x for x in baseline_doc["facts"] if isinstance(x, dict)]
    if isinstance(baseline_doc.get("runs"), list):
        out: list[dict[str, Any]] = []
        for run in baseline_doc["runs"]:
            if not isinstance(run, dict):
                continue
            for r in run.get("results") or []:
                if not isinstance(r, dict):
                    continue
                locs = r.get("locations") or []
                uri = ""
                if locs and isinstance(locs[0], dict):
                    phys = locs[0].get("physicalLocation") or {}
                    art = phys.get("artifactLocation") or {} if isinstance(phys, dict) else {}
                    uri = str(art.get("uri") or "") if isinstance(art, dict) else ""
                rule_id = str(r.get("ruleId") or "FINDING")
                fps = r.get("partialFingerprints") if isinstance(r.get("partialFingerprints"), dict) else compute_partial_fingerprints(rule_id, uri)
                out.append(
                    {
                        "id": str(r.get("id") or rule_id),
                        "code": rule_id,
                        "severity": _SARIF_LEVEL_TO_SEV.get(str(r.get("level") or "warning").lower(), "MEDIUM"),
                        "location": uri,
                        "partial_fingerprints": fps,
                    }
                )
        return out
    return []


def compute_baseline_diff(
    current_items: list[dict[str, Any]],
    baseline_items: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare current items against baseline items via `faRuleLocationHash` (fallback: `id`)."""
    base_by_hash: dict[str, dict[str, Any]] = {}
    for b in baseline_items:
        if not isinstance(b, dict):
            continue
        bfp = _item_fingerprints(b)
        base_by_hash[bfp["faRuleLocationHash"]] = b

    matched_hashes: set[str] = set()
    new_count = 0
    unchanged_count = 0
    updated_count = 0

    for cur in current_items:
        if not isinstance(cur, dict):
            continue
        cfp = _item_fingerprints(cur)
        cur["partial_fingerprints"] = cfp
        h = cfp["faRuleLocationHash"]
        prev = base_by_hash.get(h)
        if prev is None:
            cur["baseline_state"] = "new"
            new_count += 1
        else:
            matched_hashes.add(h)
            prev_sev = str(prev.get("severity") or "").upper()
            cur_sev = str(cur.get("severity") or "").upper()
            prev_dec = str(prev.get("decision") or "").upper()
            cur_dec = str(cur.get("decision") or "").upper()
            if (prev_sev and cur_sev and prev_sev != cur_sev) or (prev_dec and cur_dec and prev_dec != cur_dec):
                cur["baseline_state"] = "updated"
                updated_count += 1
            else:
                cur["baseline_state"] = "unchanged"
                unchanged_count += 1

    resolved_items: list[dict[str, Any]] = []
    for h, prev in base_by_hash.items():
        if h not in matched_hashes:
            resolved_items.append(
                {
                    "id": str(prev.get("id") or prev.get("code") or h),
                    "code": str(prev.get("code") or prev.get("category") or "FINDING"),
                    "severity": str(prev.get("severity") or "MEDIUM"),
                    "location": str(prev.get("location") or ""),
                    "baseline_state": "absent",
                    "partial_fingerprints": _item_fingerprints(prev),
                }
            )

    return {
        "new_count": new_count,
        "unchanged_count": unchanged_count,
        "updated_count": updated_count,
        "absent_count": len(resolved_items),
        "resolved_items": resolved_items,
    }


def _parse_iso_date(val: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(val).strip())
    except (TypeError, ValueError):
        return None


def apply_waivers(
    audits: list[dict[str, Any]],
    waivers_doc: dict[str, Any] | None,
    *,
    today: dt.date | None = None,
    allow_critical_breakglass: bool = False,
) -> dict[str, Any]:
    """Apply V12 waiver governance rules without violating V8 Zero-Drop or CRITICAL score cap.

    Returns `{active_audits, waived_findings, warnings, has_waived_critical}`.
    """
    if not isinstance(waivers_doc, dict):
        return {
            "active_audits": list(audits),
            "waived_findings": [],
            "warnings": [],
            "has_waived_critical": False,
        }

    ref_date = today or dt.date.today()
    waivers = waivers_doc.get("waivers")
    if not isinstance(waivers, list):
        return {
            "active_audits": list(audits),
            "waived_findings": [],
            "warnings": [{"code": "WAIVER_INVALID_SCHEMA", "detail": "`waivers` must be a list."}],
            "has_waived_critical": False,
        }

    waiver_by_fp: dict[str, dict[str, Any]] = {}
    waiver_by_id: dict[str, dict[str, Any]] = {}
    for w in waivers:
        if not isinstance(w, dict):
            continue
        if w.get("fingerprint"):
            waiver_by_fp[str(w["fingerprint"]).strip()] = w
        if w.get("finding_id"):
            waiver_by_id[str(w["finding_id"]).strip()] = w

    active_audits: list[dict[str, Any]] = []
    waived_findings: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    has_waived_critical = False

    for aud in audits:
        fid = str(aud.get("id") or "")
        fps = _item_fingerprints(aud)
        aud["partial_fingerprints"] = fps
        w = waiver_by_fp.get(fps["faRuleLocationHash"]) or waiver_by_id.get(fid)
        if not w:
            active_audits.append(aud)
            continue

        status = str(w.get("status") or "accepted")
        if status != "accepted":
            active_audits.append(aud)
            continue

        approver = str(w.get("approved_by") or "").strip()
        if not approver or _AI_APPROVER_RE.search(approver):
            warnings.append(
                {
                    "code": "WAIVER_INVALID_APPROVER",
                    "finding_id": fid,
                    "detail": f"Waiver approver `{approver or '<empty>'}` must be a named human, not an AI/bot identity.",
                }
            )
            active_audits.append(aud)
            continue

        justification = str(w.get("justification") or "").strip()
        expires_str = str(w.get("expires_at") or "").strip()
        exp_date = _parse_iso_date(expires_str)
        if exp_date is not None and exp_date < ref_date:
            warnings.append(
                {
                    "code": "WAIVER_EXPIRED",
                    "finding_id": fid,
                    "detail": f"Waiver expired on `{expires_str}`; finding reactivated.",
                }
            )
            active_audits.append(aud)
            continue

        sev = str(aud.get("severity") or "").upper()
        cat = str(aud.get("category") or "").upper()
        is_crit_sec = sev == "CRITICAL" and cat == "SECURITY"

        if is_crit_sec and not allow_critical_breakglass:
            warnings.append(
                {
                    "code": "WAIVER_FORBIDDEN_ON_CRITICAL_SECURITY",
                    "finding_id": fid,
                    "detail": "CRITICAL SECURITY findings cannot be waived without explicit `--allow-critical-breakglass` CLI opt-in.",
                }
            )
            active_audits.append(aud)
            continue

        if sev == "CRITICAL":
            mitigation = str(w.get("mitigation_plan") or "").strip()
            if len(justification) < 30 or not mitigation:
                warnings.append(
                    {
                        "code": "WAIVER_BREAKGLASS_INCOMPLETE",
                        "finding_id": fid,
                        "detail": "CRITICAL break-glass waiver requires >=30 char justification and non-empty mitigation_plan.",
                    }
                )
                active_audits.append(aud)
                continue
            if exp_date is None or (exp_date - ref_date).days > 30:
                warnings.append(
                    {
                        "code": "WAIVER_EXPIRY_EXCEEDS_MAX",
                        "finding_id": fid,
                        "detail": "CRITICAL break-glass waiver requires `expires_at` within 30 days.",
                    }
                )
                active_audits.append(aud)
                continue
        elif len(justification) < 15:
            warnings.append(
                {
                    "code": "WAIVER_JUSTIFICATION_TOO_SHORT",
                    "finding_id": fid,
                    "detail": "Waiver requires at least 15 characters of justification.",
                }
            )
            active_audits.append(aud)
            continue

        suppression_entry = {
            "kind": str(w.get("kind") or "external"),
            "status": "accepted",
            "justification": justification,
            "approved_by": approver,
            "expires_at": expires_str or None,
        }
        if w.get("mitigation_plan"):
            suppression_entry["mitigation_plan"] = str(w["mitigation_plan"]).strip()
        if sev == "CRITICAL":
            suppression_entry["break_glass"] = True
            has_waived_critical = True

        waived_copy = dict(aud)
        waived_copy["suppressions"] = [suppression_entry]
        waived_copy["waived"] = True
        waived_findings.append(waived_copy)

    return {
        "active_audits": active_audits,
        "waived_findings": waived_findings,
        "warnings": warnings,
        "has_waived_critical": has_waived_critical,
    }
