# -*- coding: utf-8 -*-
"""Opportunistic `AstBridgePort` (`web-tree-sitter` seam + zero-dep regex fallback, `SSW-FA-003`).

Allows `feature-architect` to leverage `web-tree-sitter` when installed in a target
environment without ever requiring Node/WASM dependencies in `.agent/` core.
"""
from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol, runtime_checkable


@dataclass
class AstExtractionResult:
    backend: str
    derivation: str  # "ast" | "syntax"
    symbols: list[dict[str, object]] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)


@runtime_checkable
class AstBridgePort(Protocol):
    backend_name: str

    def is_available(self, root: Path) -> bool: ...

    def extract_symbols(self, root: Path, files: list[Path]) -> AstExtractionResult: ...


_PY_DEF_RE = re.compile(r"(?m)^([ \t]*)(?:async\s+)?(def|class)\s+([A-Za-z_][A-Za-z0-9_]*)")
_JS_TS_DECL_RE = re.compile(
    r"(?m)^\s*(?:export\s+(?:default\s+)?)?(?:async\s+)?(function|class|interface|type)\s+([A-Za-z_$][A-Za-z0-9_$]*)"
)
_GENERIC_FN_RE = re.compile(r"(?m)^\s*(?:pub\s+)?(?:async\s+)?(fn|func|struct|enum)\s+([A-Za-z_][A-Za-z0-9_]*)")


class WebTreeSitterAstBridge:
    """Opportunistic adapter for `web-tree-sitter` WASM AST parsing when present on disk."""

    backend_name = "web-tree-sitter"

    def __init__(
        self,
        *,
        probe_fn: Callable[[Path], bool] | None = None,
        runner_fn: Callable[[Path, list[Path]], AstExtractionResult] | None = None,
    ) -> None:
        self._probe_fn = probe_fn
        self._runner_fn = runner_fn

    def is_available(self, root: Path) -> bool:
        if self._probe_fn is not None:
            return bool(self._probe_fn(root))
        if shutil.which("node") is None:
            return False
        env_path = os.environ.get("FA_WEB_TREE_SITTER_PATH", "").strip()
        if env_path and Path(env_path).exists():
            return True
        return (root / "node_modules" / "web-tree-sitter").is_dir()

    def extract_symbols(self, root: Path, files: list[Path]) -> AstExtractionResult:
        if self._runner_fn is not None:
            return self._runner_fn(root, files)
        if not self.is_available(root):
            return RegexFallbackAstBridge().extract_symbols(root, files)
        # shortcut: zero-dep syntax fallback (no untrusted target-repo WASM execution), trigger: verified non-TS/non-Python polyglot AST gap >20% false-positive rate
        res = RegexFallbackAstBridge().extract_symbols(root, files)
        res.limitations.append("web-tree-sitter binary detected without configured grammar runner; used syntax fallback.")
        return res


class RegexFallbackAstBridge:
    """Zero-dependency deterministic symbol extractor used whenever `web-tree-sitter` is absent."""

    backend_name = "regex-fallback"

    def is_available(self, root: Path) -> bool:
        return True

    def extract_symbols(self, root: Path, files: list[Path]) -> AstExtractionResult:
        root_resolved = root.resolve()
        symbols: list[dict[str, object]] = []
        for fp in sorted(files):
            if not fp.is_file():
                continue
            try:
                rel = fp.resolve().relative_to(root_resolved).as_posix()
                txt = fp.read_text(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                continue

            suffix = fp.suffix.lower()
            if suffix == ".py":
                current_class = ""
                class_indent = -1
                for m in _PY_DEF_RE.finditer(txt):
                    indent = len(m.group(1))
                    kind = "class" if m.group(2) == "class" else "function"
                    name = m.group(3)
                    line = txt[: m.start()].count("\n") + 1
                    if kind == "class":
                        current_class = name
                        class_indent = indent
                        owner = ""
                    elif current_class and indent > class_indent:
                        kind = "method"
                        owner = current_class
                    else:
                        current_class = ""
                        class_indent = -1
                        owner = ""
                    symbols.append({"file": rel, "kind": kind, "owner": owner, "name": name, "line": line})
            elif suffix in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
                for m in _JS_TS_DECL_RE.finditer(txt):
                    symbols.append(
                        {
                            "file": rel,
                            "kind": m.group(1),
                            "owner": "",
                            "name": m.group(2),
                            "line": txt[: m.start()].count("\n") + 1,
                        }
                    )
            else:
                for m in _GENERIC_FN_RE.finditer(txt):
                    symbols.append(
                        {
                            "file": rel,
                            "kind": m.group(1),
                            "owner": "",
                            "name": m.group(2),
                            "line": txt[: m.start()].count("\n") + 1,
                        }
                    )

        return AstExtractionResult(backend=self.backend_name, derivation="syntax", symbols=symbols)


def resolve_ast_bridge(root: Path, *, preferred: AstBridgePort | None = None) -> AstBridgePort:
    """Select the highest-fidelity available AST bridge without requiring optional runtime packages."""
    if preferred is not None and preferred.is_available(root):
        return preferred
    wts = WebTreeSitterAstBridge()
    if wts.is_available(root):
        return wts
    return RegexFallbackAstBridge()
