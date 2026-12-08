#!/usr/bin/env python3
"""API dokumantasyonu kapisi — endpoint var, `docs/APIs/` karsiligi yok.

Neden var?
----------
`api-documentation-enforcement.md` 12 bölüm ve 30+ kontrol maddesi yaziyor ama
**hicbiri calistirilabilir degildi.** Kural "zorunlu" diyor, dosya degisse bile
kiminse `docs/APIs/` dosyasini elle bulup guncellemesi gerekiyordu. Session
devri yaziyordu, kapri yazmiyordu.

Bu script uc seyi olcer:
  1. her Spring endpoint'in `docs/APIs/` altinda yazili karsiligi var mi   (E1)
  2. endpoint varsa `docs/APIs/` dizini var mi                                (E2)
  3. controller'da @Tag, endpoint'te @Operation var mi                       (W1/W2)

Dokumantasyon *icerigi* (tarih damgasi, ornek JSON, migration guide) bu
scriptin konusu degil — o kalan TUTUM kalir ve beyanla denetlenir. Buradaki
kapi kasitli olarak **var/yok** denetler; yoksa olcumun guvenilirligi dustu.

Kontroller
----------
E1 endpoint belgelenmemis        her METHOD /path `docs/APIs/` altinda olmali
E2 docs/APIs dizini yok         endpoint varsa dokumantasyon dizini zorunlu
E3 git-diff API sapmasi          Git diff'te controller/route degisti ama docs/APIs guncellenmedi
E4 yasakli backend HTTP metodu   Backend'de PUT/DELETE/PATCH kullanildi (yalniz GET ve fiil tabanli POST)
E5 yasakli frontend HTTP metodu  Frontend istemcisinde .put/.delete/.patch veya fetch PUT/DELETE/PATCH kullanildi
W1 @Tag eksik                   controller sinifinda @Tag olmali
W2 @Operation eksik             endpoint metodunda @Operation olmali
W3 soft-delete izolasyon riski   Soft-delete entity'de @SQLRestriction/@SoftDelete yok veya fiziksel deleteById/DELETE FROM var

E1-E5 hata (exit 1) · W1-W3 uyari · exit 2 arac hatasi
Backend/Frontend API projesi degilse kapsam disi: exit 0.

Kullanim
--------
    python .agent/skills/musgoku/scripts/check_api_docs.py
    python .agent/skills/musgoku/scripts/check_api_docs.py --json

Ortam
-----
AGENTS_PROJECT_ROOT   proje kokunu elle verir
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Annotation tam nitelikli de yazilabilir:
#   @org.springframework.web.bind.annotation.PostMapping("/x")
# Onek grubu olmadan bu satirlar hic gorulmuyordu (3 endpoint kayipti).
ANNOTATION_RE = re.compile(
    r"@(?:[A-Za-z_][A-Za-z0-9_]*\.)*"
    r"(GetMapping|PostMapping|PutMapping|PatchMapping|DeleteMapping|RequestMapping)\b")
CONTROLLER_RE = re.compile(
    r"@(?:[A-Za-z_][A-Za-z0-9_]*\.)*(?:RestController|Controller)\b")
# `@RestControllerAdvice` icinde `@RestController` alt dizisi gecer; ayri ele alinir.
ADVICE_RE = re.compile(
    r"@(?:[A-Za-z_][A-Za-z0-9_]*\.)*(?:RestControllerAdvice|ControllerAdvice)\b")
CLASS_RE = re.compile(r"\b(?:public\s+|abstract\s+|final\s+)*(?:class|record)\s+\w+")
STRING_RE = re.compile(r'"([^"]*)"')
DOC_ENDPOINT_RE = re.compile(
    r"\b(GET|POST|PUT|PATCH|DELETE)\b[^\n`]{0,4}(/[A-Za-z0-9_\-{}/.]*)")
DOC_URL_LINE_RE = re.compile(
    r"(?:URL|Endpoint|Adres)\s*:\s*[*_`\s]*(/[A-Za-z0-9_\-{}/.]*)", re.IGNORECASE)
DOC_METHOD_LINE_RE = re.compile(
    r"Method\s*:\s*[*_`\s]*(GET|POST|PUT|PATCH|DELETE)", re.IGNORECASE)
IGNORE_DIRS = {"target", "build", "node_modules", ".git", "out"}

METHOD_BY_ANNOTATION = {
    "GetMapping": "GET",
    "PostMapping": "POST",
    "PutMapping": "PUT",
    "PatchMapping": "PATCH",
    "DeleteMapping": "DELETE",
}

FORBIDDEN_HTTP_METHODS = {"PUT", "DELETE", "PATCH"}
ALLOW_METHODS_COMMENT_RE = re.compile(
    r"ALLOW-HTTP-METHODS\s*:\s*([A-Za-z,\s]+)", re.IGNORECASE
)
FE_FORBIDDEN_CALL_RE = re.compile(
    r"\b(?:httpClient|axios|apiClient|api|client)\s*\.\s*(put|delete|patch)\s*\("
    r"|\bmethod\s*:\s*[\"'](PUT|DELETE|PATCH)[\"']",
    re.IGNORECASE,
)
ENTITY_RE = re.compile(r"@(?:[A-Za-z_][A-Za-z0-9_]*\.)*Entity\b")
SOFT_DELETE_FIELD_RE = re.compile(
    r"\b(?:isDeleted|is_deleted|deletedAt|deleted_at|deletedByParent|deleted_by_parent)\b"
    r"|Status\.DELETED\b"
)
GLOBAL_FILTER_RE = re.compile(r"@(?:SQLRestriction|SoftDelete|Where|Filter)\b")
HARD_DELETE_CALL_RE = re.compile(
    r"\.\s*(?:deleteById|deleteAllById)\s*\(|\bDELETE\s+FROM\b", re.IGNORECASE
)


def find_project_root() -> Path:
    env = os.environ.get("AGENTS_PROJECT_ROOT")
    if env:
        return Path(env).resolve()
    return Path(__file__).resolve().parents[4]


def read_args(text: str, start: int):
    """Annotasyonun '(' ... ')' arguman govdesini dondurur (string farkindali)."""
    return read_args_span(text, start)[0]


def read_args_span(text: str, start: int):
    """(arguman govdesi, kapanis parantezinden sonraki konum)."""
    i = start
    while i < len(text) and text[i] in " \t\r\n":
        i += 1
    if i >= len(text) or text[i] != "(":
        return "", i
    depth = 0
    in_string = False
    j = i
    while j < len(text):
        ch = text[j]
        if in_string:
            if ch == "\\":
                j += 2
                continue
            if ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[i + 1:j], j + 1
        j += 1
    return "", i


def has_operation(text: str, lower: int, ann_start: int, ann_end: int) -> bool:
    """`@Operation` mapping'in USTUNDE veya ALTINDA olabilir.

    Ust sinir = onceki mapping annotasyonunun sonu. `}` karakterini sinir
    almak yanlisti: `@Operation` -> `@ApiResponses({...})` -> `@GetMapping`
    zincirinde dizi literalinin `}`'i @Operation'i pencereden cikariyordu.
    """
    if "@Operation" in text[lower:ann_start]:
        return True
    stop = len(text)
    for token in ("{", "}"):
        found = text.find(token, ann_end)
        if found != -1:
            stop = min(stop, found)
    following = ANNOTATION_RE.search(text, ann_end)
    if following:
        stop = min(stop, following.start())
    return "@Operation" in text[ann_end:stop]


def join_paths(*parts) -> str:
    joined = "/".join(p.strip() for p in parts if p and p.strip())
    joined = re.sub(r"/{2,}", "/", joined)
    if not joined.startswith("/"):
        joined = "/" + joined
    return joined.rstrip("/") or "/"


def path_to_regex(path: str):
    """`/api/v1/users/{id}` -> calistirilabilir regex."""
    pattern = re.escape(path)
    pattern = re.sub(r"\\\{[^}]*\\\}", r"[^/]+", pattern)
    return re.compile(pattern)


def scan_java(root: Path):
    """(endpointler, @Tag eksik siniflar, @Operation eksik endpointler)."""
    endpoints = []
    missing_tag = []
    missing_operation = []

    java_root = root / "src" / "main" / "java"
    if not java_root.is_dir():
        return endpoints, missing_tag, missing_operation

    for path in sorted(java_root.rglob("*.java")):
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        class_match = CLASS_RE.search(text)
        if not class_match:
            continue
        class_pos = class_match.start()

        prefixes = []
        annotations = list(ANNOTATION_RE.finditer(text))
        prev_end = class_pos
        for index, match in enumerate(annotations):
            args, ann_end = read_args_span(text, match.end())
            # Sinif seviyesi = annotasyon `class` anahtar kelimesinden once.
            # (Argumanlardaki `{` dizi formu yuzunden `{}` kontrolu burada
            #  kullanilamaz: `@RequestMapping({"/v1/x", "/api/v1/x"})` yalan
            #  pozitif uretiyordu ve tum endpoint'ler oneksiz kaliyordu.)
            is_class_level = match.start() < class_pos

            # `@RequestMapping({"/v1/x", "/api/v1/x"})` dizi formunu da destekle:
            # argumanlardaki tum dizeler sirayla alinir.
            value_match = re.search(r"(?:value|path)\s*=\s*(.*)$", args)
            source = value_match.group(1) if value_match else args
            values = [m.group(1) for m in STRING_RE.finditer(source)] or [""]

            name = match.group(1)
            if is_class_level:
                if name == "RequestMapping":
                    prefixes = values
                prev_end = ann_end
                continue

            if name == "RequestMapping":
                methods = re.findall(r"RequestMethod\.(GET|POST|PUT|PATCH|DELETE)", args)
                if not methods:
                    prev_end = ann_end
                    continue
            else:
                methods = [METHOD_BY_ANNOTATION[name]]

            for http_method in methods:
                for value in values:
                    for base in (prefixes or [""]):
                        full_path = join_paths(base, value)
                        endpoints.append((http_method, full_path, path.name))
                        if not has_operation(text, prev_end, match.start(), ann_end):
                            missing_operation.append(
                                f"{http_method} {full_path} ({path.name})")
            prev_end = ann_end

        head = text[:class_pos]
        if CONTROLLER_RE.search(head) and not ADVICE_RE.search(head):
            if "@Tag" not in head:
                missing_tag.append(path.name)

    return endpoints, missing_tag, missing_operation


NEXT_EXPORT_RE = re.compile(
    r"\bexport\s+(?:async\s+)?function\s+(GET|POST|PUT|PATCH|DELETE)\b"
    r"|\bexport\s+const\s+(GET|POST|PUT|PATCH|DELETE)\s*="
)
FASTAPI_ROUTE_RE = re.compile(
    r"@(?:app|router)\.(get|post|put|patch|delete)\(\s*[\"']([^\"']+)[\"']",
    re.IGNORECASE,
)
EXPRESS_ROUTE_RE = re.compile(
    r"\b(?:app|router|fastify|server)\.(get|post|put|patch|delete)\(\s*[\"']([^\"']+)[\"']",
    re.IGNORECASE,
)
NEST_CTRL_RE = re.compile(r"@Controller\(\s*(?:[\"']([^\"']*)[\"'])?\s*\)")
NEST_METHOD_RE = re.compile(r"@(Get|Post|Put|Patch|Delete)\(\s*(?:[\"']([^\"']*)[\"'])?\s*\)")
FLASK_ROUTE_RE = re.compile(r"@(?:app|bp|blueprint)\.route\(\s*[\"']([^\"']+)[\"']([^)]*)\)", re.IGNORECASE)
REQ_METHOD_RE = re.compile(r"\b(?:req|request)\.method\s*===?\s*[\"'](GET|POST|PUT|PATCH|DELETE)[\"']", re.IGNORECASE)
TEST_PATH_RE = re.compile(r"(?:^|/)(?:tests?|__tests__|spec)/|\.(?:test|spec)\.|(?:^|/)test_[^/]+\.py$", re.IGNORECASE)


def _normalize_param_syntax(route_path: str) -> str:
    """`:id` ve `[id]` parametre biçimlerini `{id}` standardına çevirir."""
    out = re.sub(r"\[([^\]]+)\]", r"{\1}", route_path)
    out = re.sub(r"/:([A-Za-z_][A-Za-z0-9_]*)", r"/{\1}", out)
    return out


def scan_multi_stack_routes(root: Path):
    """Next.js App/Pages Router, FastAPI, Flask, Supabase Edge, Express/Fastify/Hono ve NestJS rotalarini tarar."""
    endpoints = []

    # 1. Next.js App Router: app/api/**/route.{ts,js,tsx,jsx} veya src/app/api/**
    for base_rel in ("app/api", "src/app/api"):
        api_dir = root / base_rel
        if not api_dir.is_dir():
            continue
        app_root = api_dir.parent  # app veya src/app
        for route_file in sorted(api_dir.rglob("route.*")):
            if route_file.suffix not in {".ts", ".js", ".tsx", ".jsx"}:
                continue
            if any(part in IGNORE_DIRS for part in route_file.parts):
                continue
            rel_dir = route_file.parent.relative_to(app_root).as_posix()
            norm_route = "/" + _normalize_param_syntax(rel_dir)
            text = route_file.read_text(encoding="utf-8", errors="replace")
            for m in NEXT_EXPORT_RE.finditer(text):
                method = (m.group(1) or m.group(2)).upper()
                endpoints.append((method, norm_route, route_file.name))

    # 2. Next.js Pages Router: pages/api/**/*.{ts,js} veya src/pages/api/**
    for base_rel in ("pages/api", "src/pages/api"):
        api_dir = root / base_rel
        if not api_dir.is_dir():
            continue
        pages_root = api_dir.parent
        for route_file in sorted(api_dir.rglob("*")):
            if not route_file.is_file() or route_file.suffix not in {".ts", ".js"}:
                continue
            rel_posix = route_file.relative_to(root).as_posix()
            if any(part in IGNORE_DIRS for part in route_file.parts) or TEST_PATH_RE.search(rel_posix):
                continue
            rel_no_ext = route_file.relative_to(pages_root).with_suffix("").as_posix()
            if rel_no_ext.endswith("/index"):
                rel_no_ext = rel_no_ext[:-6]
            norm_route = join_paths("/", _normalize_param_syntax(rel_no_ext))
            text = route_file.read_text(encoding="utf-8", errors="replace")
            methods = sorted(set(m.group(1).upper() for m in REQ_METHOD_RE.finditer(text))) or ["GET"]
            for method in methods:
                endpoints.append((method, norm_route, route_file.name))

    # 3. Supabase Edge Functions: supabase/functions/<fn-name>/index.{ts,js}
    sb_fn_dir = root / "supabase" / "functions"
    if sb_fn_dir.is_dir():
        for entry in sorted(sb_fn_dir.iterdir()):
            if not entry.is_dir() or entry.name.startswith("_") or entry.name in IGNORE_DIRS:
                continue
            for idx_name in ("index.ts", "index.js"):
                idx_file = entry / idx_name
                if idx_file.is_file():
                    text = idx_file.read_text(encoding="utf-8", errors="replace")
                    route_path = f"/functions/v1/{entry.name}"
                    methods = set(m.group(1).upper() for m in REQ_METHOD_RE.finditer(text))
                    if not methods:
                        methods.add("POST")
                    for method in sorted(methods):
                        endpoints.append((method, route_path, f"{entry.name}/{idx_name}"))
                    break

    # 4. Express / Fastify / Hono (TS/JS)
    for js_dir_name in ("src/routes", "routes", "src/api", "server/routes", "backend/src/routes"):
        js_dir = root / js_dir_name
        if not js_dir.is_dir():
            continue
        for js_file in sorted(js_dir.rglob("*")):
            if not js_file.is_file() or js_file.suffix not in {".ts", ".js", ".mjs", ".cjs"}:
                continue
            rel_posix = js_file.relative_to(root).as_posix()
            if any(part in IGNORE_DIRS for part in js_file.parts) or TEST_PATH_RE.search(rel_posix):
                continue
            text = js_file.read_text(encoding="utf-8", errors="replace")
            for m in EXPRESS_ROUTE_RE.finditer(text):
                endpoints.append((
                    m.group(1).upper(),
                    join_paths(_normalize_param_syntax(m.group(2))),
                    js_file.name,
                ))

    # 5. NestJS (*.controller.ts)
    for base_name in ("src", "apps", "backend/src"):
        nest_dir = root / base_name
        if not nest_dir.is_dir():
            continue
        for ctrl_file in sorted(nest_dir.rglob("*.controller.ts")):
            rel_posix = ctrl_file.relative_to(root).as_posix()
            if any(part in IGNORE_DIRS for part in ctrl_file.parts) or TEST_PATH_RE.search(rel_posix):
                continue
            text = ctrl_file.read_text(encoding="utf-8", errors="replace")
            ctrl_m = NEST_CTRL_RE.search(text)
            prefix = ctrl_m.group(1) if (ctrl_m and ctrl_m.group(1)) else ""
            for m in NEST_METHOD_RE.finditer(text):
                method = m.group(1).upper()
                sub = m.group(2) or ""
                full_path = join_paths(prefix, _normalize_param_syntax(sub))
                endpoints.append((method, full_path, ctrl_file.name))

    # 6. FastAPI & Flask: routers/, app/, src/api/, api/ altindaki .py dosyalari
    for py_dir_name in ("app", "routers", "src/api", "api"):
        py_dir = root / py_dir_name
        if not py_dir.is_dir():
            continue
        for py_file in sorted(py_dir.rglob("*.py")):
            rel_posix = py_file.relative_to(root).as_posix()
            if any(part in IGNORE_DIRS for part in py_file.parts) or TEST_PATH_RE.search(rel_posix):
                continue
            text = py_file.read_text(encoding="utf-8", errors="replace")
            for m in FASTAPI_ROUTE_RE.finditer(text):
                endpoints.append((m.group(1).upper(), join_paths(m.group(2)), py_file.name))
            for m in FLASK_ROUTE_RE.finditer(text):
                route_path = join_paths(re.sub(r"<(?:[^:>]+:)?([^>]+)>", r"{\1}", m.group(1)))
                rest = m.group(2) or ""
                methods = [mm.upper() for mm in re.findall(r"[\"'](GET|POST|PUT|PATCH|DELETE)[\"']", rest, re.IGNORECASE)] or ["GET"]
                for method in methods:
                    endpoints.append((method, route_path, py_file.name))

    return endpoints


def _is_route_file(norm: str) -> bool:
    norm_lower = norm.lower()
    if TEST_PATH_RE.search(norm_lower):
        return False
    return bool(
        (re.search(r"(?:Controller|Resource|Endpoint)\.java$", norm) and "src/main/java" in norm)
        or re.search(r"(?:^|/)(?:src/)?app/api/.+/route\.(?:ts|js|tsx|jsx)$", norm_lower)
        or re.search(r"(?:^|/)(?:src/)?pages/api/.+\.(?:ts|js)$", norm_lower)
        or re.search(r"^supabase/functions/(?!_shared/)[^/]+/index\.(?:ts|js)$", norm_lower)
        or norm_lower.endswith(".controller.ts")
        or re.search(r"(?:^|/)(?:src/|server/|backend/src/)?(?:routes|routers|controllers|endpoints)/.+\.(?:ts|js|mjs|cjs|py|go)$", norm_lower)
    )


def _is_api_doc_file(norm: str) -> bool:
    norm_lower = norm.lower()
    return (
        norm_lower.startswith("docs/apis/")
        or norm_lower.startswith("docs/api/")
        or norm_lower.endswith("api_docs.md")
        or norm_lower.endswith("openapi.yaml")
        or norm_lower.endswith("openapi.yml")
        or norm_lower.endswith("openapi.json")
        or norm_lower.endswith("swagger.json")
        or norm_lower.endswith("swagger.yaml")
    )


def check_git_diff_api_drift(root: Path, since: str | None = None) -> list[str]:
    """Git calisma agacinda (veya --since <ref>..HEAD icinde) API controller/route degisip docs/APIs guncellenmemisse yakalar."""
    if not (root / ".git").exists():
        return []
    try:
        changed_files: list[str] = []
        proc = subprocess.run(
            ["git", "status", "--porcelain", "-uall"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        if proc.returncode == 0:
            for raw_line in proc.stdout.splitlines():
                if len(raw_line) < 4:
                    continue
                file_part = raw_line[3:].strip().strip('"')
                if " -> " in file_part:
                    file_part = file_part.split(" -> ", 1)[1].strip().strip('"')
                norm = file_part.replace("\\", "/")
                if norm:
                    changed_files.append(norm)

        if since:
            diff_proc = subprocess.run(
                ["git", "diff", "--name-only", f"{since}..HEAD"],
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
            )
            if diff_proc.returncode == 0:
                for raw_line in diff_proc.stdout.splitlines():
                    norm = raw_line.strip().strip('"').replace("\\", "/")
                    if norm and norm not in changed_files:
                        changed_files.append(norm)

        changed_routes: list[str] = []
        docs_updated = False

        for norm in changed_files:
            if _is_api_doc_file(norm):
                docs_updated = True
                continue
            if _is_route_file(norm):
                changed_routes.append(norm)

        if docs_updated:
            return []
        return changed_routes
    except Exception:
        return []


def strip_decorators(path: str) -> str:
    return path.rstrip(".,;)`*_ \t")


def find_api_doc_dirs(root: Path) -> list[Path]:
    """docs/APIs (birincil) ve docs/api (alternatif) dizinlerini tekil olarak dondurur."""
    dirs: list[Path] = []
    seen: set[Path] = set()
    for rel in ("docs/APIs", "docs/api"):
        cand = root / rel
        if cand.is_dir():
            rp = cand.resolve()
            if rp not in seen:
                seen.add(rp)
                dirs.append(cand)
    return dirs


def collect_doc_paths(root: Path):
    """docs/APIs (veya docs/api) altinda yazili (METHOD, path) ciftleri.

    Iki yazim desteklenir:
      a) satir ici      `POST /api/v1/auth/login`
      b) ayri satirlar  `**URL:** /api/v1/auth/login` + `**Method:** POST`
    (b) ocai'nin gercek bicimidir; yalniz (a) desteklemek 223 yanlis
    pozitif uretiyordu.
    """
    found = []
    for docs_dir in find_api_doc_dirs(root):
        for path in sorted(docs_dir.rglob("*.md")):
            text = path.read_text(encoding="utf-8", errors="replace")
            pending = None
            for line in text.split("\n"):
                url_match = DOC_URL_LINE_RE.search(line)
                if url_match:
                    pending = strip_decorators(url_match.group(1))
                method_match = DOC_METHOD_LINE_RE.search(line)
                if method_match and pending:
                    found.append((method_match.group(1).upper(), pending))
                    pending = None
                    continue
                for method, api_path in DOC_ENDPOINT_RE.findall(line):
                    found.append((method, strip_decorators(api_path)))
    return found


def canonical(path: str) -> str:
    """`/api/v1/x`, `/v1/x`, `/x` -> ayni karsilastirma anahtari.

    Projeler ayni endpoint'i `/api/v1/...` ve `/v1/...` olarak iki sekilde
    map ediyor; dokumantasyon birini yaziyorsa digerini "belgelenmemis"
    saymak yanlis pozitiftir.
    """
    path = path.split("?")[0].rstrip("/")
    path = re.sub(r"^/api(?=/)", "", path)
    path = re.sub(r"^/v\d+(?=/|$)", "", path)
    return path or "/"


def collect_allowed_legacy_methods(root: Path) -> set[str]:
    """docs/APIs altindaki `<!-- ALLOW-HTTP-METHODS: PUT,DELETE -->` istisnalarini toplar."""
    allowed: set[str] = set()
    docs_dir = root / "docs" / "APIs"
    if not docs_dir.is_dir():
        return allowed
    for path in sorted(docs_dir.rglob("*.md")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for m in ALLOW_METHODS_COMMENT_RE.finditer(text):
            for token in m.group(1).split(","):
                tok = token.strip().upper()
                if tok in FORBIDDEN_HTTP_METHODS:
                    allowed.add(tok)
    return allowed


def scan_frontend_forbidden_methods(root: Path, allowed_methods: set[str]) -> list[tuple[str, str]]:
    """Frontend istemci kodunda (.ts/.tsx/.js/.jsx) PUT/DELETE/PATCH cagrilarini tarar."""
    violations: list[tuple[str, str]] = []
    fe_dirs = ("src", "app", "services", "lib")
    for dname in fe_dirs:
        base = root / dname
        if not base.is_dir():
            continue
        for fpath in sorted(base.rglob("*")):
            if not fpath.is_file() or fpath.suffix not in {".ts", ".tsx", ".js", ".jsx"}:
                continue
            if any(part in IGNORE_DIRS or part in {".agent", "__tests__", "test", "tests"} for part in fpath.parts):
                continue
            if fpath.name.endswith((".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx", ".test.js", ".spec.js")):
                continue
            # Next.js App Router route.ts dosyalari zaten E4 backend taramasinda
            if fpath.name.startswith("route.") and "api" in fpath.parts:
                continue
            text = fpath.read_text(encoding="utf-8", errors="replace")
            if "ALLOW-HTTP-METHODS" in text:
                continue
            for idx, line in enumerate(text.splitlines(), 1):
                stripped = line.strip()
                if stripped.startswith("//") or stripped.startswith("*"):
                    continue
                m = FE_FORBIDDEN_CALL_RE.search(line)
                if m:
                    method = (m.group(1) or m.group(2)).upper()
                    if method not in allowed_methods:
                        rel = fpath.relative_to(root).as_posix()
                        violations.append((
                            rel,
                            f"Frontend katmaninda yasakli HTTP metodu ({method}) kullanildi "
                            f"(satir {idx}) — Yalniz GET ve fiil tabanli POST kullanilmalidir",
                        ))
    return violations


def scan_soft_delete_warnings(root: Path) -> list[tuple[str, str]]:
    """Java @Entity ve Repository/Service siniflarinda soft-delete izolasyon eksiklerini tarar."""
    warnings: list[tuple[str, str]] = []
    java_root = root / "src" / "main" / "java"
    if not java_root.is_dir():
        return warnings
    for path in sorted(java_root.rglob("*.java")):
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if ENTITY_RE.search(text) and SOFT_DELETE_FIELD_RE.search(text):
            if not GLOBAL_FILTER_RE.search(text):
                warnings.append((
                    path.name,
                    "Soft-delete alani bulunan @Entity sinifinda Global Query Filter "
                    "(@SQLRestriction / @SoftDelete) eksik",
                ))
        if "ALLOW-HARD-DELETE" not in text and HARD_DELETE_CALL_RE.search(text):
            warnings.append((
                path.name,
                "Fiziksel silme (deleteById / DELETE FROM) tespit edildi — varsayilan standart "
                "Soft-Delete (POST + status='DELETED' / Global Query Filter) olmalidir",
            ))
    return warnings


def check(root: Path, since: str | None = None):
    errors = []
    warnings = []

    java_endpoints, missing_tag, missing_operation = scan_java(root)
    other_endpoints = scan_multi_stack_routes(root)
    endpoints = java_endpoints + other_endpoints
    documented = collect_doc_paths(root)
    api_doc_dirs = find_api_doc_dirs(root)
    allowed_methods = collect_allowed_legacy_methods(root)
    fe_violations = scan_frontend_forbidden_methods(root, allowed_methods)
    soft_delete_warns = scan_soft_delete_warnings(root)

    doc_index = sorted(set((m, canonical(p)) for m, p in documented))
    code_index = sorted(set((m, canonical(p), src) for m, p, src in endpoints))

    for rel_file, msg in fe_violations:
        errors.append(("E5", rel_file, msg))

    for fname, msg in soft_delete_warns:
        warnings.append(("W3", fname, msg))

    # E3: Git calisma agacinda (veya --since <ref>..HEAD) API controller/route degisip docs/APIs guncellenmedi.
    # Erken donus oncesinde calisir: regex ile parse edilemeyen route dosyalarinda da sapmayi yakalar.
    drift_routes = check_git_diff_api_drift(root, since=since)
    if drift_routes:
        errors.append((
            "E3",
            "docs/APIs",
            f"Git calisma agacinda API rotasi/controller degisti ({', '.join(drift_routes[:2])}) "
            f"ancak docs/APIs/ dokumantasyonu guncellenmedi!",
        ))

    if not endpoints and not errors and not warnings:
        return errors, warnings, {"endpoints": 0, "documented": len(documented),
                                 "backend": bool(documented)}

    if endpoints:
        for method, api_path, source in code_index:
            if method in FORBIDDEN_HTTP_METHODS and method not in allowed_methods:
                errors.append((
                    "E4",
                    source,
                    f"Yasakli HTTP metodu kullanildi: {method} {api_path} "
                    f"(Yalniz GET ve fiil tabanli POST kullanilmalidir)",
                ))

        if not api_doc_dirs:
            errors.append(("E2", "docs/APIs",
                           f"{len(code_index)} endpoint var ama docs/APIs dizini yok"))
        else:
            for method, api_path, source in code_index:
                if not any(m == method and (p == api_path
                                            or bool(path_to_regex(p).search(api_path)))
                           for m, p in doc_index):
                    errors.append(("E1", "docs/APIs",
                                   f"{method} {api_path} belgelenmemis ({source})"))

    for name in missing_tag:
        warnings.append(("W1", name, "controller sinifinda @Tag yok"))

    # @Operation eksigi tek tek listelenmez: 200 satirlik liste uyariyi
    # gormezlestirir. Tek satirlik ozet + `--verbose` ile tam liste.
    if missing_operation:
        warnings.append(("W2", "docs/APIs",
                         f"{len(missing_operation)} endpoint metodunda @Operation yok "
                         f"(tam liste icin --verbose)"))

    return errors, warnings, {"endpoints": len(code_index),
                              "documented": len(doc_index), "backend": bool(endpoints or errors or warnings)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="API dokumantasyonu ve POST-Only / Soft-Delete kapisi")
    parser.add_argument("--root", type=Path, default=None,
                        help="Hedef proje kok dizini (varsayilan: mevcut proje)")
    parser.add_argument("--since", type=str, default=None,
                        help="Commit sonrasi diff kontrolu icin git ref (orn. HEAD~1)")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verbose", action="store_true",
                        help="@Operation eksiklerini tam liste olarak yaz")
    args = parser.parse_args(argv)

    root = args.root.resolve() if args.root else find_project_root()
    errors, warnings, stats = check(root, since=args.since)

    if args.json:
        print(json.dumps({
            **stats,
            "errors": [{"code": c, "file": f, "message": m} for c, f, m in errors],
            "warnings": [{"code": c, "file": f, "message": m} for c, f, m in warnings],
            "exit": 1 if errors else 0,
        }, ensure_ascii=False, indent=2))
        return 1 if errors else 0

    if not stats["endpoints"] and not errors and not warnings:
        print("Spring/API endpoint bulunamadi — kural bu projede kapsam disi")
        print("\nSONUC: 0 endpoint · [OK]")
        return 0

    print(f"Endpoint: {stats['endpoints']} · docs/APIs yazili referans: "
          f"{stats['documented']}")
    for code, name, message in errors:
        print(f"[HATA] {code} {name}: {message}")
    for code, name, message in warnings:
        print(f"[UYARI] {code} {name}: {message}")

    if args.verbose:
        _endpoints, _tags, missing_op = scan_java(root)
        for endpoint in missing_op:
            print(f"[UYARI] W2 @Operation yok: {endpoint}")
    if errors:
        print(f"\nSONUC: {len(errors)} hata · {len(warnings)} uyari · dokumantasyon eksik")
        return 1
    print(f"\nSONUC: {stats['endpoints']} endpoint belgelenmis · [OK]")
    return 0


if __name__ == "__main__":
    sys.exit(main())