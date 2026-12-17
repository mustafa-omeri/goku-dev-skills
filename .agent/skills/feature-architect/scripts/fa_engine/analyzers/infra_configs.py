# -*- coding: utf-8 -*-
"""Zero-Dependency Non-Code Infrastructure & Config Analyzer (`infra_configs.py`, `SSW-FA-003`).

Parses Dockerfiles, Docker Compose, SQL schemas/migrations, OpenAPI/Swagger specs,
Terraform (`*.tf`), Kubernetes YAML manifests, and GitHub Actions workflows using
pure Python stdlib only.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..model import CoverageReport, Edge, EvidenceRef, Fact, Node, ProjectProfile, iter_repo_files
from .base import AnalyzerContext, AnalyzerResult

DOCKERFILE_FROM_RE = re.compile(r"(?im)^\s*FROM\s+([^\s]+)")
DOCKERFILE_EXPOSE_RE = re.compile(r"(?im)^\s*EXPOSE\s+([0-9/tcpudp\s]+)")
DOCKERFILE_USER_RE = re.compile(r"(?im)^\s*USER\s+([^\s]+)")

SQL_OBJ_RE = re.compile(
    r"(?im)\bCREATE\s+(?:OR\s+REPLACE\s+)?(?:MATERIALIZED\s+)?(TABLE|VIEW|FUNCTION)\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:[`\"\[]?[A-Za-z0-9_]+[`\"\]]?\.)?[`\"\[]?([A-Za-z0-9_]+)[`\"\]]?"
)
TF_BLOCK_RE = re.compile(r'(?m)^\s*(provider|resource|module)\s+"([^"]+)"(?:\s+"([^"]+)")?')
YAML_APIVERSION_RE = re.compile(r"(?m)^apiVersion\s*:\s*\S+")
YAML_KIND_RE = re.compile(r"(?m)^kind\s*:\s*([A-Za-z0-9_.-]+)")
YAML_META_NAME_RE = re.compile(r"(?ms)^metadata\s*:\s*\n(?:\s+[^\n]+\n)*?\s+name\s*:\s*([A-Za-z0-9_.-]+)")
GHA_NAME_RE = re.compile(r"(?m)^name\s*:\s*[\"']?([^\"'\n]+)[\"']?")
GHA_USES_RE = re.compile(r"(?m)^\s*-?\s*uses\s*:\s*([^\s#]+)")
OPENAPI_VER_RE = re.compile(r"(?m)^(?:openapi|swagger)\s*:\s*[\"']?([0-9.]+)[\"']?")


def _is_dockerfile(path: Path) -> bool:
    low = path.name.lower()
    return low == "dockerfile" or low.startswith("dockerfile.") or low.endswith(".dockerfile")


def _is_compose(path: Path) -> bool:
    low = path.name.lower()
    return low.endswith((".yml", ".yaml")) and (low.startswith("docker-compose") or low.startswith("compose"))


def _is_openapi(path: Path) -> bool:
    low = path.name.lower()
    return low.endswith((".json", ".yml", ".yaml")) and (low.startswith("openapi") or low.startswith("swagger"))


def _is_workflow(path: Path, root: Path) -> bool:
    try:
        rel = path.resolve().relative_to(root.resolve()).as_posix().lower()
    except ValueError:
        rel = path.as_posix().lower()
    return "/.github/workflows/" in f"/{rel}" and path.suffix.lower() in {".yml", ".yaml"}


def _parse_compose_services(text: str) -> tuple[list[str], list[tuple[str, str]]]:
    """Extract top-level compose service names and `depends_on` edges without PyYAML."""
    services: list[str] = []
    deps: list[tuple[str, str]] = []
    in_services = False
    services_indent = -1
    current_svc: str | None = None
    svc_indent = -1
    in_depends = False
    depends_indent = -1

    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()

        if not in_services:
            if stripped == "services:":
                in_services = True
                services_indent = indent
            continue

        if indent <= services_indent and not stripped.startswith("-"):
            break

        if svc_indent == -1 or indent <= svc_indent:
            if stripped.endswith(":") and not stripped.startswith("-"):
                svc_indent = indent
                current_svc = stripped[:-1].strip().strip("\"'")
                if current_svc and current_svc not in services:
                    services.append(current_svc)
                in_depends = False
            continue

        if current_svc is None:
            continue

        if stripped == "depends_on:":
            in_depends = True
            depends_indent = indent
            continue

        if in_depends:
            if indent <= depends_indent:
                in_depends = False
            elif stripped.startswith("- "):
                target = stripped[2:].strip().strip("\"'")
                if target:
                    deps.append((current_svc, target))
            elif stripped.endswith(":"):
                target = stripped[:-1].strip().strip("\"'")
                if target:
                    deps.append((current_svc, target))

    return services, deps


class InfraConfigsAnalyzer:
    name = "infra_configs"
    version = "2.0.0"

    def _collect_infra_files(self, root: Path) -> list[Path]:
        matched: list[Path] = []
        for fp in iter_repo_files(root, {"", ".dockerfile", ".yml", ".yaml", ".sql", ".json", ".tf"}):
            if (
                _is_dockerfile(fp)
                or _is_compose(fp)
                or _is_openapi(fp)
                or _is_workflow(fp, root)
                or fp.suffix.lower() in {".sql", ".tf", ".yml", ".yaml"}
            ):
                matched.append(fp)
        return matched

    def applies(self, profile: ProjectProfile) -> tuple[bool, str]:
        for _, r in profile.all_active_roots:
            for fp in self._collect_infra_files(r):
                if (
                    _is_dockerfile(fp)
                    or _is_compose(fp)
                    or _is_openapi(fp)
                    or _is_workflow(fp, r)
                    or fp.suffix.lower() in {".sql", ".tf"}
                ):
                    return True, "Detected non-code infrastructure/config artifacts"
                if fp.suffix.lower() in {".yml", ".yaml"}:
                    try:
                        txt = fp.read_text(encoding="utf-8", errors="replace")[:1024]
                    except OSError:
                        continue
                    if YAML_APIVERSION_RE.search(txt) and YAML_KIND_RE.search(txt):
                        return True, "Detected Kubernetes YAML manifest"
        return False, "No non-code infrastructure/config artifacts detected"

    def analyze(self, ctx: AnalyzerContext) -> AnalyzerResult:
        applicable, reason = self.applies(ctx.profile)
        if not applicable:
            return AnalyzerResult(
                analyzer=self.name,
                version=self.version,
                applicable=False,
                applicability_reason=reason,
            )

        nodes: list[Node] = []
        edges: list[Edge] = []
        facts: list[Fact] = []
        scanned = 0

        summary: dict[str, list[str]] = {
            "dockerfiles": [],
            "compose_services": [],
            "sql_objects": [],
            "openapi_specs": [],
            "terraform_blocks": [],
            "k8s_resources": [],
            "workflows": [],
        }

        for root_label, r in ctx.profile.all_active_roots:
            for fp in self._collect_infra_files(r):
                rel = fp.relative_to(r).as_posix()
                try:
                    txt = fp.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue

                if _is_dockerfile(fp):
                    scanned += 1
                    summary["dockerfiles"].append(rel)
                    images = DOCKERFILE_FROM_RE.findall(txt)
                    ports = [p.strip() for p in DOCKERFILE_EXPOSE_RE.findall(txt)]
                    users = DOCKERFILE_USER_RE.findall(txt)
                    nodes.append(
                        Node(
                            id=f"InfraConfig:Dockerfile:{rel}",
                            kind="InfraConfig",
                            name=fp.name,
                            file=rel,
                            line=1,
                            root_label=root_label,
                            attrs={"layer": "Infrastructure", "images": images, "ports": ports, "users": users},
                        )
                    )
                    if any(img.endswith(":latest") for img in images):
                        facts.append(
                            Fact.create(
                                fact_id=f"INFRA-DF-{len(facts)+1:03d}",
                                code="UNPINNED_CONTAINER_IMAGE",
                                category="OPERATIONS",
                                fact_type="structural",
                                severity="LOW",
                                summary=f"`{rel}` uses `:latest` base image tag instead of a pinned version.",
                                location=f"{rel}:1",
                                evidence=[EvidenceRef(kind="config", level="L1", derivation="config", ref=f"{rel}:1", line=1)],
                            )
                        )

                elif _is_compose(fp):
                    scanned += 1
                    services, deps = _parse_compose_services(txt)
                    for svc in services:
                        if svc not in summary["compose_services"]:
                            summary["compose_services"].append(svc)
                        nodes.append(
                            Node(
                                id=f"InfraService:{svc}",
                                kind="InfraService",
                                name=svc,
                                file=rel,
                                line=1,
                                root_label=root_label,
                                attrs={"layer": "Infrastructure"},
                            )
                        )
                    for src_svc, dst_svc in deps:
                        edges.append(
                            Edge(
                                source=f"InfraService:{src_svc}",
                                target=f"InfraService:{dst_svc}",
                                kind="depends_on",
                                derivation="config",
                                evidence_ref=f"{rel}:1",
                            )
                        )

                elif fp.suffix.lower() == ".sql":
                    scanned += 1
                    for m in SQL_OBJ_RE.finditer(txt):
                        sql_kind = m.group(1).upper()
                        obj_name = m.group(2)
                        line = txt[: m.start()].count("\n") + 1
                        if obj_name not in summary["sql_objects"]:
                            summary["sql_objects"].append(obj_name)
                        nodes.append(
                            Node(
                                id=f"InfraSql:{sql_kind}:{obj_name}",
                                kind="InfraSql",
                                name=obj_name,
                                file=rel,
                                line=line,
                                root_label=root_label,
                                attrs={"layer": "Data", "sql_kind": sql_kind},
                            )
                        )

                elif _is_openapi(fp):
                    scanned += 1
                    ver = ""
                    paths_count = 0
                    if fp.suffix.lower() == ".json":
                        try:
                            data = json.loads(txt)
                            ver = str(data.get("openapi") or data.get("swagger") or "")
                            paths_count = len(data.get("paths") or {}) if isinstance(data.get("paths"), dict) else 0
                        except ValueError:
                            ver = ""
                    else:
                        vm = OPENAPI_VER_RE.search(txt)
                        ver = vm.group(1) if vm else ""
                    summary["openapi_specs"].append(rel)
                    nodes.append(
                        Node(
                            id=f"InfraSpec:OpenAPI:{rel}",
                            kind="InfraSpec",
                            name=fp.name,
                            file=rel,
                            line=1,
                            root_label=root_label,
                            attrs={"layer": "API", "version": ver, "paths_count": paths_count},
                        )
                    )

                elif fp.suffix.lower() == ".tf":
                    scanned += 1
                    for m in TF_BLOCK_RE.finditer(txt):
                        btype, b1, b2 = m.group(1), m.group(2), m.group(3) or ""
                        label = f"{btype}:{b1}.{b2}" if b2 else f"{btype}:{b1}"
                        line = txt[: m.start()].count("\n") + 1
                        summary["terraform_blocks"].append(label)
                        nodes.append(
                            Node(
                                id=f"InfraTf:{label}",
                                kind="InfraResource",
                                name=label,
                                file=rel,
                                line=line,
                                root_label=root_label,
                                attrs={"layer": "Infrastructure"},
                            )
                        )

                elif _is_workflow(fp, r):
                    scanned += 1
                    nm = GHA_NAME_RE.search(txt)
                    wf_name = nm.group(1).strip() if nm else fp.stem
                    uses = GHA_USES_RE.findall(txt)
                    summary["workflows"].append(wf_name)
                    nodes.append(
                        Node(
                            id=f"InfraWorkflow:{rel}",
                            kind="InfraWorkflow",
                            name=wf_name,
                            file=rel,
                            line=1,
                            root_label=root_label,
                            attrs={"layer": "CI/CD", "uses": uses},
                        )
                    )

                elif fp.suffix.lower() in {".yml", ".yaml"} and YAML_APIVERSION_RE.search(txt) and YAML_KIND_RE.search(txt):
                    scanned += 1
                    kind = YAML_KIND_RE.search(txt).group(1)  # type: ignore[union-attr]
                    nm = YAML_META_NAME_RE.search(txt)
                    k8s_name = nm.group(1) if nm else fp.stem
                    label = f"{kind}:{k8s_name}"
                    summary["k8s_resources"].append(label)
                    nodes.append(
                        Node(
                            id=f"InfraK8s:{label}",
                            kind="InfraK8sResource",
                            name=label,
                            file=rel,
                            line=1,
                            root_label=root_label,
                            attrs={"layer": "Infrastructure", "k8s_kind": kind},
                        )
                    )

        return AnalyzerResult(
            analyzer=self.name,
            version=self.version,
            applicable=True,
            applicability_reason=reason,
            nodes=nodes,
            edges=edges,
            facts=facts,
            coverage=CoverageReport(scanned_files=scanned),
            artifacts={"infra_summary": summary},
        )
