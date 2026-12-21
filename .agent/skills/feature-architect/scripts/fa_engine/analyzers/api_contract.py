# -*- coding: utf-8 -*-
"""API Contract Intelligence Engine (`api_contract.py`).

Reconciles client HTTP calls & TypeScript expectations against:
  1. OpenAPI / Swagger specification files in the repository (L2, `derivation='openapi'`)
  2. Static controller + DTO declarations across JVM/Python/Node backends (L1, `derivation='syntax'`)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

_GIT_REF_RE = re.compile(r"^[A-Za-z0-9._/\-~^]+$")
_HTTP_VERBS = ("get", "post", "put", "patch", "delete")


def validate_git_ref(ref: str) -> str:
    """Validate `--openapi-base` git ref against strict allowlist (prevents flag/shell injection)."""
    cleaned = str(ref or "").strip()
    if not cleaned:
        return ""
    if cleaned.startswith("-") or ".." in cleaned or not _GIT_REF_RE.match(cleaned):
        raise ValueError(f"Invalid --openapi-base git ref {ref!r}.")
    return cleaned


def _parse_openapi_text(text: str, rel_path: str) -> dict[str, Any] | None:
    if rel_path.lower().endswith(".json"):
        try:
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None
    try:
        import yaml  # type: ignore

        parsed = yaml.safe_load(text)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _load_git_openapi_spec(root: Path, base_ref: str, spec_rel_path: str) -> tuple[dict[str, Any] | None, str | None]:
    if shutil.which("git") is None:
        return None, f"git binary unavailable; OpenAPI diff skipped for `{spec_rel_path}`."
    posix_rel = spec_rel_path.replace("\\", "/").lstrip("./")
    if ".." in Path(posix_rel).parts:
        return None, f"Blocked unsafe OpenAPI path `{spec_rel_path}`."
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "show", f"{base_ref}:{posix_rel}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"git show failed for `{base_ref}:{posix_rel}`: {exc}"
    if proc.returncode != 0:
        return None, f"`{posix_rel}` not found at git ref `{base_ref}` (treated as newly added spec)."
    parsed = _parse_openapi_text(proc.stdout, posix_rel)
    if parsed is None:
        return None, f"Could not parse OpenAPI spec `{posix_rel}` at `{base_ref}`."
    return parsed, None


def _resolve_schema_node(schema: Any, schemas_map: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(schema, dict):
        return None
    ref = schema.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/"):
        target = schemas_map.get(ref.split("/")[-1])
        return target if isinstance(target, dict) else None
    return schema


def _openapi_type_family(prop_meta: Any) -> str:
    if not isinstance(prop_meta, dict):
        return "object"
    t = str(prop_meta.get("type") or "object").lower()
    if t == "integer":
        return "integer"
    return t


def _index_openapi_ops(spec: dict[str, Any]) -> tuple[dict[tuple[str, str], dict[str, Any]], dict[str, Any]]:
    schemas = (spec.get("components") or {}).get("schemas") or spec.get("definitions") or {}
    if not isinstance(schemas, dict):
        schemas = {}
    ops: dict[tuple[str, str], dict[str, Any]] = {}
    paths = spec.get("paths") or {}
    if isinstance(paths, dict):
        for raw_p, methods_obj in paths.items():
            if not isinstance(methods_obj, dict):
                continue
            for verb, op in methods_obj.items():
                if verb.lower() in _HTTP_VERBS and isinstance(op, dict):
                    ops[(verb.upper(), normalize_api_path(raw_p))] = {"raw_path": raw_p, "op": op}
    return ops, schemas


def diff_openapi_specs(old_spec: dict[str, Any], new_spec: dict[str, Any], spec_path: str) -> list[Fact]:
    """Detect deterministic L2 breaking changes between two OpenAPI specifications."""
    old_ops, old_schemas = _index_openapi_ops(old_spec)
    new_ops, new_schemas = _index_openapi_ops(new_spec)
    facts: list[Fact] = []

    def _emit(sev: str, summary: str, excerpt: str) -> None:
        facts.append(
            Fact.create(
                fact_id=f"API-BRK-{len(facts)+1:03d}",
                code="OPENAPI_BREAKING_CHANGE",
                category="ARCHITECTURE",
                fact_type="structural",
                severity=sev,
                summary=summary,
                location=f"{spec_path}:1",
                evidence=[
                    EvidenceRef(
                        kind="contract",
                        level="L2",
                        derivation="openapi",
                        ref=f"{spec_path}:1",
                        line=1,
                        excerpt=excerpt[:160],
                    )
                ],
            )
        )

    for key, old_entry in sorted(old_ops.items()):
        method, norm_path = key
        raw_p = old_entry["raw_path"]
        if key not in new_ops:
            _emit(
                "CRITICAL",
                f"Removed OpenAPI endpoint `{method} {raw_p}` in `{spec_path}`.",
                f"removed {method} {raw_p}",
            )
            continue

        old_op = old_entry["op"]
        new_op = new_ops[key]["op"]

        # Request body: newly added required field
        old_req_schema = _resolve_schema_node(
            (((old_op.get("requestBody") or {}).get("content") or {}).get("application/json") or {}).get("schema"),
            old_schemas,
        )
        new_req_schema = _resolve_schema_node(
            (((new_op.get("requestBody") or {}).get("content") or {}).get("application/json") or {}).get("schema"),
            new_schemas,
        )
        if isinstance(new_req_schema, dict):
            old_req = set((old_req_schema or {}).get("required") or [])
            new_req = set(new_req_schema.get("required") or [])
            for added_req in sorted(new_req - old_req):
                _emit(
                    "HIGH",
                    f"New required request field `{added_req}` added on `{method} {raw_p}`.",
                    f"{method} {raw_p} +required:{added_req}",
                )

        # Response 200/201: removed property or scalar type change
        old_resp_raw = (old_op.get("responses") or {}).get("200") or (old_op.get("responses") or {}).get("201") or {}
        new_resp_raw = (new_op.get("responses") or {}).get("200") or (new_op.get("responses") or {}).get("201") or {}
        old_resp = _resolve_schema_node(
            ((old_resp_raw.get("content") or {}).get("application/json") or {}).get("schema"), old_schemas
        )
        new_resp = _resolve_schema_node(
            ((new_resp_raw.get("content") or {}).get("application/json") or {}).get("schema"), new_schemas
        )
        if isinstance(old_resp, dict) and isinstance(new_resp, dict):
            old_props = old_resp.get("properties") if isinstance(old_resp.get("properties"), dict) else {}
            new_props = new_resp.get("properties") if isinstance(new_resp.get("properties"), dict) else {}
            for pname, pmeta in sorted(old_props.items()):
                if pname not in new_props:
                    _emit(
                        "HIGH",
                        f"Response field `{pname}` removed from `{method} {raw_p}`.",
                        f"{method} {raw_p} -resp:{pname}",
                    )
                else:
                    ot = _openapi_type_family(pmeta)
                    nt = _openapi_type_family(new_props[pname])
                    if ot != nt:
                        _emit(
                            "HIGH",
                            f"Response field `{pname}` type changed on `{method} {raw_p}` (`{ot}` -> `{nt}`).",
                            f"{method} {raw_p} resp:{pname} {ot}->{nt}",
                        )

    return facts

from ..model import (
    CoverageReport,
    EvidenceRef,
    Fact,
    ProjectProfile,
    extract_api_version_prefix,
    normalize_api_path,
)
from .base import AnalyzerContext, AnalyzerResult


def _canonical_scalar_family(raw_type: str) -> str:
    t = raw_type.strip().lower()
    if t.endswith("[]") or t.startswith(("list<", "set<", "array<", "readonlyarray<")):
        return "array"
    if any(k in t for k in ("bool", "boolean")):
        return "boolean"
    if any(k in t for k in ("int", "integer", "long", "double", "float", "bigdecimal", "number", "short")):
        return "number"
    if any(k in t for k in ("string", "uuid", "char", "localdate", "instant", "offsetdatetime", "datetime", "date")):
        return "string"
    return "object"


def _load_openapi_schemas(profile: ProjectProfile) -> dict[str, dict[str, Any]]:
    """Load OpenAPI schemas & paths if YAML/JSON files exist."""
    root_by_label = dict(profile.all_active_roots)
    specs: dict[str, dict[str, Any]] = {}
    for cs in profile.contract_sources:
        if cs.kind != "openapi_file":
            continue
        base = root_by_label.get(cs.root_label, profile.root)
        fpath = base / cs.path
        if not fpath.is_file():
            continue
        txt = fpath.read_text(encoding="utf-8", errors="replace")
        parsed = None
        if fpath.suffix.lower() == ".json":
            try:
                parsed = json.loads(txt)
            except Exception:
                parsed = None
        else:
            try:
                import yaml  # type: ignore

                parsed = yaml.safe_load(txt)
            except Exception:
                parsed = None
        if isinstance(parsed, dict):
            specs[cs.path] = parsed
    return specs


class ApiContractAnalyzer:
    name = "api_contract"
    version = "2.5.0"

    def __init__(self, *, base_ref: str = "") -> None:
        self.base_ref = validate_git_ref(base_ref)

    def applies(self, profile: ProjectProfile) -> tuple[bool, str]:
        if profile.frontend_stacks and (profile.backend_stacks or profile.contract_sources):
            return True, "Client + Server/Contract sources available for reconciliation"
        if self.base_ref and any(c.kind == "openapi_file" for c in profile.contract_sources):
            return True, "OpenAPI specification present for git base breaking-change diff"
        return False, "Requires both client HTTP calls and server endpoints or OpenAPI contract"

    def analyze(self, ctx: AnalyzerContext) -> AnalyzerResult:
        applicable, reason = self.applies(ctx.profile)
        if not applicable:
            return AnalyzerResult(
                analyzer=self.name,
                version=self.version,
                applicable=False,
                applicability_reason=reason,
            )

        fe_state = ctx.shared_state.get("frontend", {})
        be_state = ctx.shared_state.get("backend", {})
        http_calls: list[dict[str, Any]] = fe_state.get("http_calls", [])
        ts_interfaces: dict[str, dict[str, Any]] = fe_state.get("interfaces", {})
        endpoints: list[dict[str, Any]] = be_state.get("endpoints", [])
        be_dtos: dict[str, dict[str, Any]] = be_state.get("dtos", {})

        facts: list[Fact] = []
        limitations: list[str] = []

        openapi_specs = _load_openapi_schemas(ctx.profile)
        has_openapi_file = bool(openapi_specs)
        if not has_openapi_file:
            limitations.append("No static OpenAPI file in repository; contract comparison derived from static DTO/AST types.")

        # 0. OpenAPI git base breaking-change diff (`--openapi-base`)
        if self.base_ref and openapi_specs:
            for spec_key, new_spec in openapi_specs.items():
                old_spec, err_msg = _load_git_openapi_spec(ctx.profile.root.resolve(), self.base_ref, spec_key)
                if err_msg:
                    limitations.append(err_msg)
                elif isinstance(old_spec, dict):
                    facts.extend(diff_openapi_specs(old_spec, new_spec, spec_key))

        # Index OpenAPI endpoints & component schemas if available
        oa_endpoints: dict[tuple[str, str], dict[str, Any]] = {}
        oa_schemas: dict[str, dict[str, Any]] = {}
        for spec_key, spec in openapi_specs.items():
            schemas = (spec.get("components") or {}).get("schemas") or spec.get("definitions") or {}
            if isinstance(schemas, dict):
                oa_schemas.update(schemas)
            paths_obj = spec.get("paths") or {}
            if isinstance(paths_obj, dict):
                for raw_p, methods_obj in paths_obj.items():
                    if not isinstance(methods_obj, dict):
                        continue
                    for verb, op in methods_obj.items():
                        if verb.upper() in {"GET", "POST", "PUT", "PATCH", "DELETE"} and isinstance(op, dict):
                            oa_endpoints[(verb.upper(), normalize_api_path(raw_p))] = {
                                "spec_ref": f"{spec_key}:1",
                                "raw_path": raw_p,
                                "op": op,
                            }

        # Index static backend endpoints
        be_by_key: dict[tuple[str, str], list[dict[str, Any]]] = {}
        for ep in endpoints:
            be_by_key.setdefault((ep["method"], ep["normalized_path"]), []).append(ep)

        for call in http_calls:
            key = (call["method"], call["normalized_path"])
            matched_eps = be_by_key.get(key, [])
            oa_ep = oa_endpoints.get(key)

            # 1. Version prefix skew check (e.g. client /api/v2/orders vs backend /api/v1/orders)
            client_ver = extract_api_version_prefix(call["raw_path"])
            if client_ver and re_ver_is_numbered(client_ver) and matched_eps:
                server_vers = {
                    extract_api_version_prefix(ep["path"])
                    for ep in matched_eps
                    if extract_api_version_prefix(ep["path"]) and re_ver_is_numbered(extract_api_version_prefix(ep["path"]) or "")
                }
                if server_vers and client_ver not in server_vers:
                    # Also check normalized version number (v1 vs v2)
                    c_num = client_ver.split("/")[-1]
                    s_nums = {sv.split("/")[-1] for sv in server_vers if sv}
                    if c_num not in s_nums:
                        ep0 = matched_eps[0]
                        facts.append(
                            Fact.create(
                                fact_id=f"API-VER-{len(facts)+1:03d}",
                                code="API_VERSION_SKEW",
                                category="ARCHITECTURE",
                                fact_type="structural",
                                severity="HIGH",
                                summary=(
                                    f"Client calls `{call['raw_path']}` ({c_num}) at `{call['file']}:{call['line']}`, "
                                    f"but server only exposes version(s) `{', '.join(sorted(s_nums))}` (`{ep0['path']}`)."
                                ),
                                location=f"{call['file']}:{call['line']}",
                                evidence=[
                                    EvidenceRef(
                                        kind="code",
                                        level="L1",
                                        derivation="syntax",
                                        ref=f"{call['file']}:{call['line']}",
                                        line=call["line"],
                                        excerpt=call.get("excerpt", call["raw_path"]),
                                    )
                                ],
                            )
                        )

            # 2. Response DTO contract comparison
            ts_type_name = call.get("response_type")
            ts_iface = ts_interfaces.get(ts_type_name) if ts_type_name else None
            if not ts_iface:
                continue

            # Resolve authoritative server field map (OpenAPI schema first, then static DTO)
            server_fields: dict[str, str] | None = None
            contract_level = "L1"
            contract_deriv = "syntax"
            server_ref = ""

            if oa_ep:
                oa_schema = _resolve_openapi_response_schema(oa_ep, oa_schemas, ts_type_name, ts_iface)
                if isinstance(oa_schema, dict) and isinstance(oa_schema.get("properties"), dict):
                    server_fields = {
                        fname: str((fmeta or {}).get("type", "object"))
                        for fname, fmeta in oa_schema["properties"].items()
                    }
                    contract_level = "L2"
                    contract_deriv = "openapi"
                    server_ref = oa_ep["spec_ref"]

            if server_fields is None and matched_eps:
                ret_dto_name = matched_eps[0].get("return_dto") or ts_type_name
                be_dto = be_dtos.get(ret_dto_name)
                if be_dto:
                    server_fields = {f["name"]: f["type"] for f in be_dto["fields"]}
                    server_ref = f"{be_dto['file']}:1"

            if server_fields is not None:
                missing_fields: list[str] = []
                missing_optional_fields: list[str] = []
                type_mismatches: list[str] = []
                for tf in ts_iface["fields"]:
                    fname = tf["name"]
                    if fname not in server_fields:
                        if not tf["optional"]:
                            missing_fields.append(fname)
                        else:
                            missing_optional_fields.append(fname)
                    else:
                        fe_fam = _canonical_scalar_family(tf["type"])
                        be_fam = _canonical_scalar_family(server_fields[fname])
                        if fe_fam != "object" and be_fam != "object" and fe_fam != be_fam:
                            type_mismatches.append(f"{fname} (client={tf['type']} vs server={server_fields[fname]})")

                if missing_fields or type_mismatches:
                    details: list[str] = []
                    if missing_fields:
                        details.append(f"missing server field(s): {', '.join(missing_fields)}")
                    if type_mismatches:
                        details.append(f"incompatible field type(s): {', '.join(type_mismatches)}")
                    facts.append(
                        Fact.create(
                            fact_id=f"API-DTO-{len(facts)+1:03d}",
                            code="DTO_CONTRACT_MISMATCH",
                            category="ARCHITECTURE",
                            fact_type="structural",
                            severity="HIGH",
                            summary=(
                                f"Contract mismatch on `{call['method']} {call['raw_path']}` (`{ts_type_name}`): "
                                + "; ".join(details)
                                + "."
                            ),
                            location=f"{call['file']}:{call['line']}",
                            evidence=[
                                EvidenceRef(
                                    kind="contract" if contract_deriv == "openapi" else "code",
                                    level=contract_level,
                                    derivation=contract_deriv,
                                    ref=f"{ts_iface['file']}:{ts_iface['line']}",
                                    line=ts_iface["line"],
                                    excerpt=f"interface {ts_type_name}",
                                ),
                                EvidenceRef(
                                    kind="contract" if contract_deriv == "openapi" else "code",
                                    level=contract_level,
                                    derivation=contract_deriv,
                                    ref=server_ref or f"{call['file']}:{call['line']}",
                                    line=1,
                                    excerpt=ts_type_name,
                                ),
                            ],
                            attrs={
                                "endpoint": f"{call['method']} {call['raw_path']}",
                                "ts_type": ts_type_name,
                                "missing_fields": missing_fields,
                                "type_mismatches": type_mismatches,
                            },
                        )
                    )
                elif len(missing_optional_fields) >= 3 and (
                    len(missing_optional_fields) / max(1, len(ts_iface["fields"])) >= 0.4
                ):
                    facts.append(
                        Fact.create(
                            fact_id=f"API-DRIFT-{len(facts)+1:03d}",
                            code="DTO_SCHEMA_DRIFT",
                            category="ARCHITECTURE",
                            fact_type="structural",
                            severity="MEDIUM",
                            summary=(
                                f"DTO schema drift on `{call['method']} {call['raw_path']}` (`{ts_type_name}`): "
                                f"client interface declares {len(missing_optional_fields)} optional field(s) "
                                f"(`{', '.join(missing_optional_fields)}`) absent from backend `{ts_type_name}`."
                            ),
                            location=f"{ts_iface['file']}:{ts_iface['line']}",
                            evidence=[
                                EvidenceRef(
                                    kind="code",
                                    level="L1",
                                    derivation="syntax",
                                    ref=f"{ts_iface['file']}:{ts_iface['line']}",
                                    line=ts_iface["line"],
                                    excerpt=f"interface {ts_type_name}",
                                ),
                                EvidenceRef(
                                    kind="code",
                                    level="L1",
                                    derivation="syntax",
                                    ref=server_ref or f"{call['file']}:{call['line']}",
                                    line=1,
                                    excerpt=ts_type_name,
                                ),
                            ],
                            attrs={
                                "endpoint": f"{call['method']} {call['raw_path']}",
                                "ts_type": ts_type_name,
                                "missing_optional_fields": missing_optional_fields,
                            },
                        )
                    )

        return AnalyzerResult(
            analyzer=self.name,
            version=self.version,
            applicable=True,
            applicability_reason=reason,
            facts=facts,
            coverage=CoverageReport(scanned_files=len(http_calls) + len(openapi_specs)),
            limitations=limitations,
        )


def re_ver_is_numbered(prefix: str) -> bool:
    return prefix.endswith(("v1", "v2", "v3", "v4", "v5"))


def _resolve_openapi_response_schema(
    oa_ep: dict[str, Any],
    oa_schemas: dict[str, dict[str, Any]],
    ts_type_name: str | None,
    ts_iface: dict[str, Any],
) -> dict[str, Any] | None:
    """Resolve OpenAPI 200/201 JSON response schema, unwrapping UnifiedApiResponse/ApiResponse `data` envelopes."""
    responses = oa_ep["op"].get("responses") or {}
    resp_ok = responses.get("200") or responses.get("201") or {}
    content = (resp_ok.get("content") or {}).get("application/json") or {}
    schema = content.get("schema") or {}
    if not isinstance(schema, dict):
        return None

    ref_str = schema.get("$ref", "")
    if not ref_str and schema.get("type") == "array" and isinstance(schema.get("items"), dict):
        ref_str = schema["items"].get("$ref", "")

    schema_name = ref_str.split("/")[-1] if ref_str else (ts_type_name or "")
    oa_schema: dict[str, Any] | None = oa_schemas.get(schema_name) if schema_name else None
    if oa_schema is None and isinstance(schema.get("properties"), dict):
        oa_schema = schema

    if not isinstance(oa_schema, dict) or not isinstance(oa_schema.get("properties"), dict):
        return oa_schema

    props = oa_schema["properties"]
    ts_declares_data = any(f.get("name") == "data" for f in ts_iface.get("fields", []))
    is_response_wrapper = "apiresponse" in schema_name.lower() or schema_name.lower().startswith("baseresponse")
    if is_response_wrapper and "data" in props and not ts_declares_data:
        data_meta = props.get("data")
        if not isinstance(data_meta, dict):
            return None
        if "$ref" in data_meta:
            return oa_schemas.get(str(data_meta["$ref"]).split("/")[-1])
        if data_meta.get("type") == "array" and isinstance(data_meta.get("items"), dict) and "$ref" in data_meta["items"]:
            return oa_schemas.get(str(data_meta["items"]["$ref"]).split("/")[-1])
        if isinstance(data_meta.get("properties"), dict):
            return data_meta
        return None

    return oa_schema
