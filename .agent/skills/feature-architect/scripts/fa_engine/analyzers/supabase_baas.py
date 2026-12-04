# -*- coding: utf-8 -*-
"""Supabase / SQL-as-Backend & Client-View/RPC Parity Analyzer (`supabase_baas.py`).

Detects silent runtime disconnects invisible to unit tests and REST-only analyzers:
  1. `STALE_VIEW_REFERENCE`: Client queries an older view (`v_published`) when a versioned view (`v1_published`) exists.
  2. `VIEW_COLUMN_MISMATCH`: Client `.from(view).select(...)` expects columns absent from the SQL view definition.
  3. `RPC_AUTH_OWNERSHIP_GAP`: Mutating `SECURITY DEFINER` / client-called RPC lacks `auth.uid()` / ownership / role guard.
  4. `RPC_FLAG_GUARD_MISSING`: Project enforces `fn_flag(...)` server-side, but a mutating client RPC omits `fn_flag(...)`.
  5. `TRIGGER_REGRESSION_RISK`: Later SQL migration overwrites a trigger/validation function with fewer `RAISE EXCEPTION` checks.
  6. `ORPHAN_EVENT_PRODUCER`: SQL/backend writes to `outbox_events` / event queue with zero consumer in Edge Functions/workers.
  7. `ROLE_MAPPER_DRIFT`: Client auth role mapper (`mapRoleRow`, `parseRole`, etc.) omits roles defined in DB enum / app routes.
  8. `RLS_SUPERUSER_TEST_ILLUSION`: RLS/partner check script runs as `postgres` / `service_role` without role downgrade/JWT session.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..model import CoverageReport, EvidenceRef, Fact, Node, ProjectProfile, iter_repo_files
from .base import AnalyzerContext, AnalyzerResult

SQL_LINE_COMMENT_RE = re.compile(r"--[^\n]*")
SQL_VIEW_RE = re.compile(
    r"CREATE\s+(?:OR\s+REPLACE\s+)?VIEW\s+(?:([A-Za-z_][A-Za-z0-9_]*)\.)?[\"`]?([A-Za-z_][A-Za-z0-9_]*)[\"`]?\s+AS\s+SELECT\s+([\s\S]*?)\bFROM\b",
    re.IGNORECASE,
)
SQL_FUNC_RE = re.compile(
    r"CREATE\s+(?:OR\s+REPLACE\s+)?FUNCTION\s+(?:([A-Za-z_][A-Za-z0-9_]*)\.)?[\"`]?([A-Za-z_][A-Za-z0-9_]*)[\"`]?\s*\(([^)]*)\)([\s\S]*?)\$\$([\s\S]*?)\$\$([^;]*);",
    re.IGNORECASE,
)
SQL_ENUM_ROLE_RE = re.compile(
    r"CREATE\s+TYPE\s+(?:[A-Za-z_][A-Za-z0-9_]*\.)?[\"`]?([A-Za-z0-9_]*role[A-Za-z0-9_]*)[\"`]?\s+AS\s+ENUM\s*\(([^)]+)\)",
    re.IGNORECASE,
)
SQL_OUTBOX_INSERT_RE = re.compile(
    r"\bINSERT\s+INTO\s+(?:([A-Za-z_][A-Za-z0-9_]*)\.)?[\"`]?([A-Za-z0-9_]*(?:outbox|event_queue)[A-Za-z0-9_]*)[\"`]?",
    re.IGNORECASE,
)
SUPA_FROM_SELECT_RE = re.compile(
    r"\.from\s*\(\s*[\"'`]([A-Za-z_][A-Za-z0-9_]*)[\"'`]\s*\)[\s\S]{0,160}?\.select\s*\(\s*[\"'`]([^\"'`]+)[\"'`]",
    re.MULTILINE,
)
SUPA_RPC_CALL_RE = re.compile(
    r"\.rpc\s*\(\s*[\"'`]([A-Za-z_][A-Za-z0-9_]*)[\"'`]",
    re.MULTILINE,
)
ROLE_MAPPER_FN_RE = re.compile(
    r"\b(?:export\s+)?function\s+((?:map|parse|normalize)[A-Za-z0-9_]*Role[A-Za-z0-9_]*)\s*\([^)]*\)\s*(?::[^{]+)?\{",
    re.MULTILINE,
)
AUTH_GUARD_SQL_RE = re.compile(
    r"\b(?:auth\.uid\s*\(|auth\.role\s*\(|auth\.jwt\s*\(|request\.jwt|owner_id\s*=|user_id\s*=|(?:is_admin|has_role|check_role|partner_members|event_members)\b)",
    re.IGNORECASE,
)
MUTATING_SQL_RE = re.compile(r"\b(?:INSERT\s+INTO|UPDATE\s+\w+|DELETE\s+FROM)\b", re.IGNORECASE)
FLAG_CALL_SQL_RE = re.compile(r"\b(?:fn_flag|is_feature_enabled|feature_flag)\s*\(", re.IGNORECASE)


def _strip_sql_comments(sql: str) -> str:
    return SQL_LINE_COMMENT_RE.sub("", sql)


def _parse_select_columns(select_clause: str) -> tuple[set[str], bool]:
    """Return `(column_names, has_wildcard)` from a SQL SELECT list."""
    cleaned = _strip_sql_comments(select_clause)
    cols: set[str] = set()
    has_star = False
    # Split on top-level commas (outside parentheses)
    parts: list[str] = []
    depth = 0
    buf: list[str] = []
    for ch in cleaned:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    if buf:
        parts.append("".join(buf))

    for part in parts:
        expr = part.strip()
        if not expr:
            continue
        if expr == "*" or expr.endswith(".*"):
            has_star = True
            continue
        as_m = re.search(r"\bAS\s+[\"`]?([A-Za-z_][A-Za-z0-9_]*)[\"`]?\s*$", expr, re.IGNORECASE)
        if as_m:
            cols.add(as_m.group(1).lower())
            continue
        tok_m = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\s*$", expr)
        if tok_m:
            cols.add(tok_m.group(1).lower())
    return cols, has_star


def _parse_client_select_columns(select_str: str) -> list[str]:
    """Extract top-level column names from a PostgREST `.select('id, slug, rel:tbl(a)')` string."""
    cols: list[str] = []
    depth = 0
    buf: list[str] = []
    parts: list[str] = []
    for ch in select_str:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    if buf:
        parts.append("".join(buf))

    for raw in parts:
        item = raw.strip()
        if not item or "*" in item or "(" in item or "!" in item:
            continue
        if ":" in item:
            item = item.split(":", 1)[1].strip()
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", item):
            cols.append(item.lower())
    return cols


def _read_balanced_brace_body(text: str, open_idx: int) -> str:
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i]
    return text[open_idx + 1 : open_idx + 800]


def _is_test_file(rel: str) -> bool:
    low = rel.lower()
    return (
        "/tests/" in f"/{low}"
        or "/__tests__/" in f"/{low}"
        or ".test." in low
        or ".spec." in low
        or low.endswith(".d.ts")
    )


class SupabaseBaasAnalyzer:
    name = "supabase_baas"
    version = "1.0.0"

    def applies(self, profile: ProjectProfile) -> tuple[bool, str]:
        root = profile.root
        if (root / "supabase").is_dir():
            return True, "Detected supabase/ directory (SQL migrations / Edge Functions)"
        pkg = root / "package.json"
        if pkg.is_file():
            txt = pkg.read_text(encoding="utf-8", errors="replace")
            if "@supabase/" in txt:
                return True, "Detected @supabase/* dependency in package.json"
        if any(s.kind == "sql_migrations" for s in profile.schema_sources):
            return True, "Detected SQL migrations for client/SQL parity check"
        return False, "No Supabase or SQL-as-Backend artifacts detected"

    def analyze(self, ctx: AnalyzerContext) -> AnalyzerResult:
        applicable, reason = self.applies(ctx.profile)
        if not applicable:
            return AnalyzerResult(
                analyzer=self.name,
                version=self.version,
                applicable=False,
                applicability_reason=reason,
            )

        root = ctx.profile.root.resolve()
        nodes: list[Node] = []
        facts: list[Fact] = []
        scanned = 0

        # 1. Discover Supabase Edge Functions as Endpoint nodes
        fn_root = root / "supabase" / "functions"
        edge_fn_texts: list[tuple[str, str]] = []
        if fn_root.is_dir():
            for fn_index in sorted(fn_root.glob("*/index.*")):
                if not fn_index.is_file():
                    continue
                scanned += 1
                fn_name = fn_index.parent.name
                rel = fn_index.relative_to(root).as_posix()
                txt = fn_index.read_text(encoding="utf-8", errors="replace")
                edge_fn_texts.append((rel, txt))
                ep_path = f"/functions/v1/{fn_name}"
                nodes.append(
                    Node(
                        id=f"Endpoint:POST:{ep_path}",
                        kind="Endpoint",
                        name=f"POST {ep_path}",
                        file=rel,
                        line=1,
                        attrs={
                            "method": "POST",
                            "path": ep_path,
                            "normalized_path": ep_path,
                            "runtime": "supabase-edge-function",
                        },
                    )
                )

        # 2. Parse SQL migrations in chronological order
        views: dict[str, dict[str, Any]] = {}
        functions_history: dict[str, list[dict[str, Any]]] = {}
        db_roles: set[str] = set()
        outbox_producers: list[dict[str, Any]] = []
        has_flag_helper = False
        flag_guarded_rpcs: set[str] = set()

        sql_files = sorted(iter_repo_files(root, {".sql"}), key=lambda p: p.as_posix())
        for sf in sql_files:
            scanned += 1
            rel = sf.relative_to(root).as_posix()
            raw_sql = sf.read_text(encoding="utf-8", errors="replace")
            clean_sql = _strip_sql_comments(raw_sql)

            for vm in SQL_VIEW_RE.finditer(clean_sql):
                vname = vm.group(2).lower()
                cols, has_star = _parse_select_columns(vm.group(3))
                vline = clean_sql[: vm.start()].count("\n") + 1
                views[vname] = {
                    "name": vname,
                    "columns": cols,
                    "has_star": has_star,
                    "file": rel,
                    "line": vline,
                }

            for fm in SQL_FUNC_RE.finditer(clean_sql):
                fname = fm.group(2).lower()
                header = (fm.group(4) or "") + " " + (fm.group(6) or "")
                body = fm.group(5) or ""
                fline = clean_sql[: fm.start()].count("\n") + 1
                if fname in {"fn_flag", "is_feature_enabled"}:
                    has_flag_helper = True
                if FLAG_CALL_SQL_RE.search(body):
                    flag_guarded_rpcs.add(fname)
                functions_history.setdefault(fname, []).append(
                    {
                        "name": fname,
                        "header": header,
                        "body": body,
                        "file": rel,
                        "line": fline,
                        "raise_count": len(re.findall(r"\bRAISE\s+EXCEPTION\b", body, re.IGNORECASE)),
                        "is_trigger": bool(re.search(r"\bRETURNS\s+trigger\b", header, re.IGNORECASE)),
                        "is_sec_definer": bool(re.search(r"\bSECURITY\s+DEFINER\b", header, re.IGNORECASE)),
                        "is_mutating": bool(MUTATING_SQL_RE.search(body)),
                    }
                )

            for em in SQL_ENUM_ROLE_RE.finditer(clean_sql):
                for rval in re.findall(r"'([a-zA-Z0-9_]+)'", em.group(2)):
                    db_roles.add(rval.lower())

            for om in SQL_OUTBOX_INSERT_RE.finditer(clean_sql):
                tname = om.group(2).lower()
                oline = clean_sql[: om.start()].count("\n") + 1
                outbox_producers.append({"table": tname, "file": rel, "line": oline})

        # Map stale views to versioned upgrades (e.g. v_published -> v1_published)
        view_upgrades: dict[str, str] = {}
        for vname in views:
            m = re.match(r"^v(\d+)_(.+)$", vname)
            if m:
                legacy = f"v_{m.group(2)}"
                if legacy in views:
                    view_upgrades[legacy] = vname

        # 3. Check Trigger Regressions across incremental migrations
        for fname, hist in sorted(functions_history.items()):
            if len(hist) < 2:
                continue
            latest = hist[-1]
            if not (latest["is_trigger"] or fname.startswith(("validate_", "check_"))):
                continue
            max_prev = max(hist[:-1], key=lambda x: x["raise_count"])
            if max_prev["raise_count"] >= 2 and latest["raise_count"] < max_prev["raise_count"]:
                facts.append(
                    Fact.create(
                        fact_id=f"SUPA-TRG-{len(facts)+1:03d}",
                        code="TRIGGER_REGRESSION_RISK",
                        category="ARCHITECTURE",
                        fact_type="structural",
                        severity="HIGH",
                        summary=(
                            f"SQL function `{fname}` in `{latest['file']}:{latest['line']}` reduces validation checks "
                            f"(`RAISE EXCEPTION` count dropped from {max_prev['raise_count']} in `{max_prev['file']}` to {latest['raise_count']})."
                        ),
                        location=f"{latest['file']}:{latest['line']}",
                        evidence=[
                            EvidenceRef(
                                kind="code",
                                level="L1",
                                derivation="syntax",
                                ref=f"{latest['file']}:{latest['line']}",
                                line=latest["line"],
                                excerpt=f"CREATE OR REPLACE FUNCTION {fname}",
                            )
                        ],
                        attrs={"function": fname, "prev_checks": max_prev["raise_count"], "new_checks": latest["raise_count"]},
                    )
                )

        # 4. Scan frontend code for view queries, RPC calls, and role mappers
        called_rpcs: dict[str, tuple[str, int]] = {}
        all_ts_texts: list[tuple[str, str]] = []
        for fp in iter_repo_files(root, {".ts", ".tsx", ".js", ".jsx", ".mjs"}):
            rel = fp.relative_to(root).as_posix()
            txt = fp.read_text(encoding="utf-8", errors="replace")
            all_ts_texts.append((rel, txt))
            if _is_test_file(rel):
                continue
            scanned += 1

            # 4a. View references & column parity
            for sm in SUPA_FROM_SELECT_RE.finditer(txt):
                target_tbl = sm.group(1).lower()
                sel_raw = sm.group(2)
                sline = txt[: sm.start()].count("\n") + 1
                if target_tbl in view_upgrades:
                    newer = view_upgrades[target_tbl]
                    facts.append(
                        Fact.create(
                            fact_id=f"SUPA-VIEW-{len(facts)+1:03d}",
                            code="STALE_VIEW_REFERENCE",
                            category="ARCHITECTURE",
                            fact_type="structural",
                            severity="CRITICAL",
                            summary=(
                                f"Client `{rel}:{sline}` queries legacy view `{target_tbl}` while newer versioned view "
                                f"`{newer}` exists (`{views[newer]['file']}`)."
                            ),
                            location=f"{rel}:{sline}",
                            evidence=[
                                EvidenceRef(
                                    kind="code",
                                    level="L1",
                                    derivation="syntax",
                                    ref=f"{rel}:{sline}",
                                    line=sline,
                                    excerpt=f".from('{target_tbl}').select('{sel_raw[:80]}')",
                                )
                            ],
                            attrs={"legacy_view": target_tbl, "newer_view": newer},
                        )
                    )
                if target_tbl in views and not views[target_tbl]["has_star"]:
                    req_cols = _parse_client_select_columns(sel_raw)
                    missing_cols = [c for c in req_cols if c not in views[target_tbl]["columns"]]
                    if missing_cols:
                        facts.append(
                            Fact.create(
                                fact_id=f"SUPA-COL-{len(facts)+1:03d}",
                                code="VIEW_COLUMN_MISMATCH",
                                category="ARCHITECTURE",
                                fact_type="structural",
                                severity="CRITICAL",
                                summary=(
                                    f"Client `{rel}:{sline}` selects column(s) `{', '.join(missing_cols)}` from view "
                                    f"`{target_tbl}`, but SQL view `{views[target_tbl]['file']}` does not expose them (runtime undefined)."
                                ),
                                location=f"{rel}:{sline}",
                                evidence=[
                                    EvidenceRef(
                                        kind="code",
                                        level="L1",
                                        derivation="syntax",
                                        ref=f"{rel}:{sline}",
                                        line=sline,
                                        excerpt=f".from('{target_tbl}').select('{sel_raw[:80]}')",
                                    )
                                ],
                                attrs={"view": target_tbl, "missing_columns": missing_cols},
                            )
                        )

            # 4b. Collect client RPC calls
            for rm in SUPA_RPC_CALL_RE.finditer(txt):
                rpc_name = rm.group(1).lower()
                rline = txt[: rm.start()].count("\n") + 1
                called_rpcs.setdefault(rpc_name, (rel, rline))

            # 4c. Role mapper drift
            if db_roles:
                for mm in ROLE_MAPPER_FN_RE.finditer(txt):
                    fn_name = mm.group(1)
                    body = _read_balanced_brace_body(txt, mm.end() - 1)
                    mline = txt[: mm.start()].count("\n") + 1
                    mapped_roles = {r.lower() for r in re.findall(r"['\"]([a-zA-Z0-9_]+)['\"]", body)} & db_roles
                    if len(mapped_roles) >= 1 and "null" in body:
                        missing_roles = sorted(db_roles - mapped_roles)
                        if missing_roles:
                            facts.append(
                                Fact.create(
                                    fact_id=f"SUPA-ROLE-{len(facts)+1:03d}",
                                    code="ROLE_MAPPER_DRIFT",
                                    category="SECURITY",
                                    fact_type="structural",
                                    severity="CRITICAL",
                                    summary=(
                                        f"Auth role mapper `{fn_name}` (`{rel}:{mline}`) drops DB role(s) "
                                        f"`{', '.join(missing_roles)}` to `null` instead of mapping them."
                                    ),
                                    location=f"{rel}:{mline}",
                                    evidence=[
                                        EvidenceRef(
                                            kind="code",
                                            level="L1",
                                            derivation="syntax",
                                            ref=f"{rel}:{mline}",
                                            line=mline,
                                            excerpt=f"function {fn_name} missing {', '.join(missing_roles)}",
                                        )
                                    ],
                                    attrs={"mapper": fn_name, "missing_roles": missing_roles},
                                )
                            )

        # 5. Audit called RPCs for Auth/Ownership and Feature Flag Guards
        for rpc_name, (caller_rel, caller_line) in sorted(called_rpcs.items()):
            hist = functions_history.get(rpc_name)
            if not hist:
                continue
            fn = hist[-1]
            if fn["is_mutating"] and fn["is_sec_definer"] and not AUTH_GUARD_SQL_RE.search(fn["body"]):
                facts.append(
                    Fact.create(
                        fact_id=f"SUPA-RPC-AUTH-{len(facts)+1:03d}",
                        code="RPC_AUTH_OWNERSHIP_GAP",
                        category="SECURITY",
                        fact_type="structural",
                        severity="CRITICAL",
                        summary=(
                            f"Mutating SECURITY DEFINER RPC `{rpc_name}` (`{fn['file']}:{fn['line']}`, called from `{caller_rel}:{caller_line}`) "
                            f"lacks `auth.uid()` / ownership / membership verification (IDOR risk)."
                        ),
                        location=f"{fn['file']}:{fn['line']}",
                        evidence=[
                            EvidenceRef(
                                kind="code",
                                level="L1",
                                derivation="syntax",
                                ref=f"{fn['file']}:{fn['line']}",
                                line=fn["line"],
                                excerpt=f"CREATE OR REPLACE FUNCTION {rpc_name} SECURITY DEFINER",
                            )
                        ],
                        attrs={"rpc": rpc_name, "caller": f"{caller_rel}:{caller_line}"},
                    )
                )
            if (
                has_flag_helper
                and flag_guarded_rpcs
                and fn["is_mutating"]
                and rpc_name not in flag_guarded_rpcs
                and rpc_name not in {"fn_flag", "is_feature_enabled"}
            ):
                facts.append(
                    Fact.create(
                        fact_id=f"SUPA-RPC-FLAG-{len(facts)+1:03d}",
                        code="RPC_FLAG_GUARD_MISSING",
                        category="SECURITY",
                        fact_type="structural",
                        severity="HIGH",
                        summary=(
                            f"Mutating RPC `{rpc_name}` (`{fn['file']}:{fn['line']}`) omits server-side `fn_flag(...)` "
                            f"feature-flag guard despite active feature-flag architecture in project."
                        ),
                        location=f"{fn['file']}:{fn['line']}",
                        evidence=[
                            EvidenceRef(
                                kind="code",
                                level="L1",
                                derivation="syntax",
                                ref=f"{fn['file']}:{fn['line']}",
                                line=fn["line"],
                                excerpt=f"RPC {rpc_name} without fn_flag(...)",
                            )
                        ],
                        attrs={"rpc": rpc_name},
                    )
                )

        # 6. Check Outbox / Event Queue consumers
        if outbox_producers:
            search_corpus = edge_fn_texts + all_ts_texts
            seen_tables: set[str] = set()
            for prod in outbox_producers:
                tname = prod["table"]
                if tname in seen_tables:
                    continue
                seen_tables.add(tname)
                consumer_re = re.compile(
                    rf"(?:\.from\s*\(\s*['\"`][A-Za-z0-9_.]*{re.escape(tname)}['\"`]\s*\)|\b(?:SELECT|UPDATE|DELETE)\b[\s\S]{{0,120}}\b{re.escape(tname)}\b)",
                    re.IGNORECASE,
                )
                has_consumer = any(
                    consumer_re.search(txt) for rel, txt in search_corpus if not _is_test_file(rel)
                )
                if not has_consumer:
                    facts.append(
                        Fact.create(
                            fact_id=f"SUPA-OUTBOX-{len(facts)+1:03d}",
                            code="ORPHAN_EVENT_PRODUCER",
                            category="ARCHITECTURE",
                            fact_type="structural",
                            severity="CRITICAL",
                            summary=(
                                f"Outbox/queue table `{tname}` is written in `{prod['file']}:{prod['line']}` "
                                f"but no Edge Function, worker, or service consumes it (events accumulate silently)."
                            ),
                            location=f"{prod['file']}:{prod['line']}",
                            evidence=[
                                EvidenceRef(
                                    kind="code",
                                    level="L1",
                                    derivation="syntax",
                                    ref=f"{prod['file']}:{prod['line']}",
                                    line=prod["line"],
                                    excerpt=f"INSERT INTO {tname}",
                                )
                            ],
                            attrs={"table": tname},
                        )
                    )

        # 7. Check RLS / Partner check scripts for superuser bypass illusion
        for rel, txt in all_ts_texts:
            low = rel.lower()
            if not any(tok in low for tok in ("rls", "partner-check", "partner_check", "db-check", "db_check")):
                continue
            uses_superuser = bool(
                re.search(r"user\s*:\s*['\"]postgres['\"]|SUPABASE_SERVICE_ROLE_KEY|service_role", txt, re.IGNORECASE)
            )
            downgrades_role = bool(
                re.search(r"SET\s+(?:LOCAL\s+)?ROLE\b|signInWithPassword|anon_key|ANON_KEY", txt, re.IGNORECASE)
            )
            if uses_superuser and not downgrades_role:
                facts.append(
                    Fact.create(
                        fact_id=f"SUPA-RLS-ENV-{len(facts)+1:03d}",
                        code="RLS_SUPERUSER_TEST_ILLUSION",
                        category="SECURITY",
                        fact_type="structural",
                        severity="HIGH",
                        summary=(
                            f"Verification script `{rel}` connects as `postgres` / `service_role` without role downgrade "
                            f"(`SET LOCAL ROLE`) or real JWT session, silently bypassing RLS."
                        ),
                        location=f"{rel}:1",
                        evidence=[
                            EvidenceRef(
                                kind="code",
                                level="L1",
                                derivation="syntax",
                                ref=f"{rel}:1",
                                line=1,
                                excerpt=rel,
                            )
                        ],
                        attrs={"script": rel},
                    )
                )

        ctx.shared_state["supabase_baas"] = {
            "views": sorted(views.keys()),
            "rpcs": sorted(called_rpcs.keys()),
            "db_roles": sorted(db_roles),
            "edge_functions": [rel for rel, _ in edge_fn_texts],
        }

        return AnalyzerResult(
            analyzer=self.name,
            version=self.version,
            applicable=True,
            applicability_reason=reason,
            nodes=nodes,
            facts=facts,
            coverage=CoverageReport(scanned_files=scanned),
        )
