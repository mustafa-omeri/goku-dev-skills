# -*- coding: utf-8 -*-
"""Git Evolutionary Intelligence Analyzer (`git_hotspots.py` — Dalga 2, `/council` Q3 locked).

Implements *"Your Code as a Crime Scene"* metrics using pure Python stdlib + `git`:
  - Adaptive window: default `6 months ago / max 200 commits`; if `< 30` commits found
    and no explicit override is supplied, automatically widens to `12 months ago / max 400`.
  - Zero PII: `%aE` author emails are hashed in memory via SHA-256 and never persisted/emitted.
  - Injection-safe: `shell=False` list invocations + strict `--git-window` allowlist regex.
  - Noise-filtered: excludes merges, bulk commits (`> 15` files), lockfiles, build/vendor dirs,
    minified assets, and markdown docs.
  - Behavioral ceiling (`V3`): all emitted facts are `fact_type="behavioral"`, `status="INFERRED"`
    (`confidence=52` normal, `confidence=40` on shallow clones).
"""
from __future__ import annotations

import hashlib
import itertools
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any

from ..model import CoverageReport, EvidenceRef, Fact, ProjectProfile
from .base import AnalyzerContext, AnalyzerResult

DEFAULT_WINDOW = "6 months ago"
DEFAULT_MAX_COMMITS = 200
WIDENED_WINDOW = "12 months ago"
WIDENED_MAX_COMMITS = 400
ADAPTIVE_MIN_COMMITS = 30
MAX_COMMIT_FILES = 15

_WINDOW_RE = re.compile(
    r"^(?:\d{1,4}\s+(?:days?|weeks?|months?|years?)\s+ago|\d{4}-\d{2}-\d{2})$",
    re.IGNORECASE,
)
_NOISE_BASENAMES = frozenset(
    {
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "uv.lock",
        "cargo.lock",
        "composer.lock",
        "poetry.lock",
    }
)
_NOISE_DIR_PARTS = frozenset({"dist", "build", "node_modules", ".fa", "target", "out", ".next", "coverage"})


def validate_git_window(window: str) -> str:
    """Validate `--git-window` against a strict safe allowlist to prevent flag/command injection."""
    cleaned = str(window or "").strip()
    if not cleaned:
        return ""
    if cleaned.startswith("-") or not _WINDOW_RE.match(cleaned):
        raise ValueError(
            f"Invalid --git-window {window!r}; expected e.g. '6 months ago', '90 days ago', or '2026-01-01'."
        )
    return cleaned


def validate_max_commits(max_commits: int | None) -> int | None:
    """Validate `--git-max-commits` range (`1..2000`)."""
    if max_commits is None:
        return None
    val = int(max_commits)
    if val < 1 or val > 2000:
        raise ValueError(f"Invalid --git-max-commits {val}; expected integer between 1 and 2000.")
    return val


def _is_noise_file(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/").strip()
    if not norm:
        return True
    p = Path(norm)
    low_name = p.name.lower()
    if low_name in _NOISE_BASENAMES:
        return True
    if low_name.endswith((".min.js", ".min.css", ".md", ".map")):
        return True
    if any(part in _NOISE_DIR_PARTS for part in p.parts[:-1]):
        return True
    return False


def _hash_author(raw_email: str) -> str:
    norm = raw_email.strip().lower().encode("utf-8", errors="ignore")
    return hashlib.sha256(norm).hexdigest()[:16]


def _run_git(root: Path, args: list[str], *, timeout: int = 15) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _check_is_shallow(root: Path) -> bool:
    try:
        proc = _run_git(root, ["rev-parse", "--is-shallow-repository"], timeout=10)
        return proc.returncode == 0 and proc.stdout.strip().lower() == "true"
    except (OSError, subprocess.SubprocessError):
        return False


def _fetch_commits(root: Path, *, window: str, max_commits: int) -> list[dict[str, Any]]:
    """Parse `git log --no-merges --numstat` into anonymized commit records."""
    proc = _run_git(
        root,
        [
            "log",
            f"--since={window}",
            f"--max-count={max_commits}",
            "--no-merges",
            "--numstat",
            "--pretty=format:@@%H|%aE",
        ],
    )
    if proc.returncode != 0:
        return []

    commits: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None

    for line in proc.stdout.splitlines():
        if line.startswith("@@"):
            if cur is not None:
                commits.append(cur)
            header = line[2:]
            sha, _, email = header.partition("|")
            # Immediately hash email; never store raw email string
            cur = {
                "sha": sha.strip()[:12],
                "author_hash": _hash_author(email),
                "files": [],
            }
            continue
        if cur is None or "\t" not in line:
            continue
        parts = line.split("\t", 2)
        if len(parts) != 3:
            continue
        added_raw, deleted_raw, raw_path = parts
        if _is_noise_file(raw_path):
            continue
        # Handle git rename format `old => new` best-effort
        clean_path = raw_path.replace("\\", "/")
        if " => " in clean_path:
            clean_path = clean_path.split(" => ")[-1].replace("}", "").replace("{", "")
        added = int(added_raw) if added_raw.isdigit() else 0
        deleted = int(deleted_raw) if deleted_raw.isdigit() else 0
        cur["files"].append((clean_path, added, deleted))

    if cur is not None:
        commits.append(cur)
    return commits


class GitHotspotsAnalyzer:
    name = "git_hotspots"
    version = "2.5.0"

    def __init__(self, *, git_window: str = "", git_max_commits: int | None = None) -> None:
        self.git_window = validate_git_window(git_window)
        self.git_max_commits = validate_max_commits(git_max_commits)

    def applies(self, profile: ProjectProfile) -> tuple[bool, str]:
        if shutil.which("git") is None:
            return False, "git binary not available"
        git_marker = profile.root / ".git"
        if git_marker.exists():
            return True, "Git repository detected for evolutionary hotspot analysis"
        return False, "Target root is not a git repository"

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
        limitations: list[str] = []
        is_shallow = _check_is_shallow(root)
        if is_shallow:
            limitations.append(
                "Shallow git clone detected; commit history is incomplete so evolutionary signals are capped at low confidence."
            )

        explicit_override = bool(self.git_window or self.git_max_commits is not None)
        window_used = self.git_window or DEFAULT_WINDOW
        max_commits_used = self.git_max_commits or DEFAULT_MAX_COMMITS
        adaptive_widened = False

        commits = _fetch_commits(root, window=window_used, max_commits=max_commits_used)
        if not explicit_override and len(commits) < ADAPTIVE_MIN_COMMITS:
            widened = _fetch_commits(root, window=WIDENED_WINDOW, max_commits=WIDENED_MAX_COMMITS)
            if len(widened) >= len(commits):
                commits = widened
                window_used = WIDENED_WINDOW
                max_commits_used = WIDENED_MAX_COMMITS
                adaptive_widened = True

        file_revs: dict[str, int] = defaultdict(int)
        file_added: dict[str, int] = defaultdict(int)
        file_deleted: dict[str, int] = defaultdict(int)
        file_latest_sha: dict[str, str] = {}
        file_authors: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        co_changes: dict[tuple[str, str], int] = defaultdict(int)

        for commit in commits:
            entries: list[tuple[str, int, int]] = commit["files"]
            if not entries:
                continue
            is_bulk = len(entries) > MAX_COMMIT_FILES
            unique_paths = sorted({e[0] for e in entries})
            sha = commit["sha"]
            ahash = commit["author_hash"]

            if not is_bulk:
                for path, add, dele in entries:
                    file_revs[path] += 1
                    file_added[path] += add
                    file_deleted[path] += dele
                    file_latest_sha.setdefault(path, sha)
                    file_authors[path][ahash] += 1

                if len(unique_paths) >= 2:
                    for a, b in itertools.combinations(unique_paths, 2):
                        co_changes[(a, b)] += 1

        derivation = "heuristic" if is_shallow else "config"
        facts: list[Fact] = []
        hotspot_entries: list[dict[str, Any]] = []

        for path in sorted(file_revs):
            revs = file_revs[path]
            churn = file_added[path] + file_deleted[path]
            author_counts = file_authors[path]
            unique_authors = len(author_counts)
            top_share = round(max(author_counts.values()) / revs, 3) if (revs > 0 and author_counts) else 0.0
            score = round(revs * max(1, churn / 25.0), 2)

            if revs >= 5 and churn >= 120:
                sev = "HIGH" if (revs >= 10 and churn >= 300) else "MEDIUM"
                hotspot_entries.append(
                    {
                        "file": path,
                        "revisions": revs,
                        "churn_lines": churn,
                        "unique_authors_count": unique_authors,
                        "top_author_share": top_share,
                        "hotspot_score": score,
                        "latest_sha": file_latest_sha.get(path, ""),
                    }
                )
                facts.append(
                    Fact.create(
                        fact_id=f"GIT-HOT-{len(facts)+1:03d}",
                        code="EVOLUTIONARY_HOTSPOT",
                        category="ARCHITECTURE",
                        fact_type="behavioral",
                        severity=sev,
                        summary=(
                            f"`{path}` is an evolutionary hotspot ({revs} revisions, {churn} churn lines, "
                            f"{unique_authors} distinct authors in `{window_used}`)."
                        ),
                        location=f"{path}:1",
                        evidence=[
                            EvidenceRef(
                                kind="config",
                                level="L1",
                                derivation=derivation,
                                ref=f"{path}:1",
                                line=1,
                                excerpt=f"sha={file_latest_sha.get(path, '')} revs={revs} churn={churn} authors={unique_authors}",
                            )
                        ],
                        requested_status="INFERRED",
                        attrs={
                            "revisions": revs,
                            "churn_lines": churn,
                            "unique_authors_count": unique_authors,
                            "top_author_share": top_share,
                            "window_used": window_used,
                        },
                    )
                )

            if revs >= 5 and unique_authors >= 5 and top_share < 0.40:
                facts.append(
                    Fact.create(
                        fact_id=f"GIT-OWN-{len(facts)+1:03d}",
                        code="OWNERSHIP_FRAGMENTATION",
                        category="ARCHITECTURE",
                        fact_type="behavioral",
                        severity="MEDIUM",
                        summary=(
                            f"`{path}` shows ownership fragmentation ({unique_authors} distinct authors, "
                            f"top share `{top_share:.0%}` across {revs} revisions)."
                        ),
                        location=f"{path}:1",
                        evidence=[
                            EvidenceRef(
                                kind="config",
                                level="L1",
                                derivation=derivation,
                                ref=f"{path}:1",
                                line=1,
                                excerpt=f"revs={revs} unique_authors={unique_authors} top_share={top_share}",
                            )
                        ],
                        requested_status="INFERRED",
                        attrs={
                            "revisions": revs,
                            "unique_authors_count": unique_authors,
                            "top_author_share": top_share,
                        },
                    )
                )

        hotspot_entries.sort(key=lambda x: (-x["hotspot_score"], -x["revisions"], x["file"]))
        hotspots_top10 = hotspot_entries[:10]
        hotspot_files = [h["file"] for h in hotspots_top10]

        coupling_entries: list[dict[str, Any]] = []
        for (a, b), count in sorted(co_changes.items()):
            if count < 4:
                continue
            denom = min(file_revs.get(a, 0), file_revs.get(b, 0))
            if denom <= 0:
                continue
            ratio = round(count / denom, 3)
            if ratio >= 0.60:
                coupling_entries.append(
                    {
                        "file_a": a,
                        "file_b": b,
                        "co_commits": count,
                        "coupling_ratio": ratio,
                    }
                )
        coupling_entries.sort(key=lambda x: (-x["coupling_ratio"], -x["co_commits"], x["file_a"], x["file_b"]))
        coupling_top10 = coupling_entries[:10]

        for cp in coupling_top10:
            facts.append(
                Fact.create(
                    fact_id=f"GIT-CPL-{len(facts)+1:03d}",
                    code="TEMPORAL_COUPLING_CANDIDATE",
                    category="ARCHITECTURE",
                    fact_type="behavioral",
                    severity="MEDIUM",
                    summary=(
                        f"`{cp['file_a']}` and `{cp['file_b']}` changed together in {cp['co_commits']} commits "
                        f"(coupling ratio `{cp['coupling_ratio']:.0%}`)."
                    ),
                    location=f"{cp['file_a']}:1",
                    evidence=[
                        EvidenceRef(
                            kind="config",
                            level="L1",
                            derivation=derivation,
                            ref=f"{cp['file_a']}:1",
                            line=1,
                            excerpt=f"co_changes={cp['co_commits']} ratio={cp['coupling_ratio']} partner={cp['file_b']}",
                        )
                    ],
                    requested_status="INFERRED",
                    attrs=cp,
                )
            )

        summary = {
            "window_used": window_used,
            "max_commits_used": max_commits_used,
            "adaptive_widened": adaptive_widened,
            "commits_analyzed": len(commits),
            "is_shallow": is_shallow,
            "hotspot_files": hotspot_files,
            "hotspots_top10": hotspots_top10,
            "temporal_couplings": coupling_top10,
        }

        return AnalyzerResult(
            analyzer=self.name,
            version=self.version,
            applicable=True,
            applicability_reason=reason,
            facts=facts,
            coverage=CoverageReport(scanned_files=len(file_revs)),
            limitations=limitations,
            artifacts={"evolutionary_summary": summary},
        )
