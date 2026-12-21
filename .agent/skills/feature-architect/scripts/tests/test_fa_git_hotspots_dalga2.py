#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD tests for `/feature-architect` v2.5 Dalga 2 (`git_hotspots.py`, `/council` Q3 locked).

Covers:
  1. Hotspot (`EVOLUTIONARY_HOTSPOT`), temporal coupling (`TEMPORAL_COUPLING_CANDIDATE`),
     strict `INFERRED` behavioral status, and `evolution.py` hotspot-aware `now` prioritization.
  2. Adaptive window (`6 months ago / 200` -> `12 months ago / 400` if `< 30` commits) and
     deterministic CLI override (`--git-window`, `--git-max-commits`).
  3. PII safety (raw `%aE` author email NEVER emitted) and command/flag injection guard (`exit 2`).
  4. Bulk commit (>15 files) temporal coupling filter and `OWNERSHIP_FRAGMENTATION`.
  5. Non-git directory (`applies() == False`) and shallow clone confidence cap (`<= 40`).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import council_merger  # noqa: E402
import fa_scan  # noqa: E402
from fa_engine.discovery import discover_project  # noqa: E402
from fa_engine.evolution import build_evolution_horizon  # noqa: E402


def _git(repo: Path, *args: str, author_name: str = "Dev", author_email: str = "dev@example.com", date_iso: str | None = None) -> None:
    env = os.environ.copy()
    env["GIT_AUTHOR_NAME"] = author_name
    env["GIT_AUTHOR_EMAIL"] = author_email
    env["GIT_COMMITTER_NAME"] = author_name
    env["GIT_COMMITTER_EMAIL"] = author_email
    if date_iso:
        env["GIT_AUTHOR_DATE"] = date_iso
        env["GIT_COMMITTER_DATE"] = date_iso
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr or proc.stdout}")


def _init_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "config", "user.email", "test@example.com")
    (repo / "package.json").write_text(json.dumps({"name": "git-demo", "dependencies": {"react": "^18.0.0"}}), encoding="utf-8")
    (repo / "src").mkdir(parents=True, exist_ok=True)


@unittest.skipUnless(shutil.which("git"), "git binary required")
class FeatureArchitectGitHotspotsDalga2Tests(unittest.TestCase):
    def test_01_hotspot_temporal_coupling_and_evolution_now_prioritization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            out_dir = Path(tmp) / "out"
            _init_repo(repo)

            today = dt.date.today()
            core = repo / "src" / "core.ts"
            helper = repo / "src" / "helper.ts"
            for i in range(6):
                pad = "\n".join(f"export const line_{i}_{j} = {j};" for j in range(25))
                core.write_text(f"// rev {i}\n{pad}\n", encoding="utf-8")
                if i < 5:
                    helper.write_text(f"// helper rev {i}\nexport const h = {i};\n", encoding="utf-8")
                _git(
                    repo,
                    "add",
                    ".",
                )
                d_iso = f"{(today - dt.timedelta(days=20 - i)).isoformat()}T12:00:00Z"
                _git(repo, "commit", "-m", f"update core {i}", date_iso=d_iso)

            rc = fa_scan.main(["--root", str(repo), "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            snap = json.loads((out_dir / "context-snapshot.json").read_text(encoding="utf-8"))
            self.assertIn("evolutionary_summary", snap)
            ev = snap["evolutionary_summary"]
            self.assertIn("src/core.ts", ev["hotspot_files"])
            self.assertGreaterEqual(len(ev["temporal_couplings"]), 1)

            codes = {f["code"] for f in snap["facts"]}
            self.assertIn("EVOLUTIONARY_HOTSPOT", codes)
            self.assertIn("TEMPORAL_COUPLING_CANDIDATE", codes)
            for f in snap["facts"]:
                if f["code"] in {"EVOLUTIONARY_HOTSPOT", "TEMPORAL_COUPLING_CANDIDATE"}:
                    self.assertEqual(f["fact_type"], "behavioral")
                    self.assertEqual(f["status"], "INFERRED")

            # Direct evolution.py seam: MEDIUM finding in hotspot moves to `now`; dormant stays in `next`
            audits = [
                {"id": "ARCH-01", "severity": "MEDIUM", "decision": "REFACTOR", "location": "src/core.ts:10"},
                {"id": "ARCH-02", "severity": "MEDIUM", "decision": "REFACTOR", "location": "src/dormant.ts:10"},
            ]
            horizons = build_evolution_horizon(audits, hotspot_files=set(ev["hotspot_files"]))["horizons"]
            self.assertEqual([a["id"] for a in horizons["now"]], ["ARCH-01"])
            self.assertTrue(horizons["now"][0].get("hotspot_prioritized"))
            self.assertEqual([a["id"] for a in horizons["next"]], ["ARCH-02"])

            # Council merger seam forwards snapshot evolutionary_summary.hotspot_files
            reports = [
                {
                    "agent_id": "snr-software-architect",
                    "role": "Senior Software Architect & Systems Engineer",
                    "applicability": "applicable",
                    "health_score": 76,
                    "health_score_rationale": "Evaluated module coupling and hotspot evolution across active files.",
                    "audits": [
                        {
                            "id": "ARCH-01",
                            "category": "ARCHITECTURE",
                            "severity": "MEDIUM",
                            "decision": "REFACTOR",
                            "location": "src/core.ts:1",
                            "evidence": "src/core.ts:1 high churn",
                            "confidence": "verified",
                            "issue": "Core module mixes concerns.",
                            "fix_proposal": "Split module responsibilities.",
                        }
                    ],
                    "ui_ux_mismatches": [],
                    "new_features": [],
                    "non_negotiable_constraints": [],
                }
            ]
            merged = council_merger.merge(reports, snapshot_data=snap)
            now_ids = {a["id"] for a in merged["evolution_horizons"]["horizons"]["now"]}
            self.assertIn("ARCH-01", now_ids)

    def test_02_adaptive_window_widening_and_cli_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            out_dir = Path(tmp) / "out"
            _init_repo(repo)
            today = dt.date.today()
            target = repo / "src" / "app.ts"

            # 25 commits ~240 days ago (outside 6m, inside 12m)
            for i in range(25):
                target.write_text(f"export const oldv = {i};\n", encoding="utf-8")
                _git(repo, "add", ".")
                d_iso = f"{(today - dt.timedelta(days=240 + i)).isoformat()}T12:00:00Z"
                _git(repo, "commit", "-m", f"old {i}", date_iso=d_iso)

            # 10 commits in last 6 months (< 30 threshold -> auto widen to 12 months ago)
            for i in range(10):
                target.write_text(f"export const newv = {i};\n", encoding="utf-8")
                _git(repo, "add", ".")
                d_iso = f"{(today - dt.timedelta(days=10 + i)).isoformat()}T12:00:00Z"
                _git(repo, "commit", "-m", f"new {i}", date_iso=d_iso)

            rc = fa_scan.main(["--root", str(repo), "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            snap = json.loads((out_dir / "context-snapshot.json").read_text(encoding="utf-8"))
            ev = snap["evolutionary_summary"]
            self.assertEqual(ev["window_used"], "12 months ago")
            self.assertTrue(ev["adaptive_widened"])
            self.assertGreaterEqual(ev["commits_analyzed"], 30)

            # Explicit CLI override disables adaptive widening
            rc2 = fa_scan.main(
                ["--root", str(repo), "--git-window", "6 months ago", "--git-max-commits", "50", "--out-dir", str(out_dir)]
            )
            self.assertEqual(rc2, 0)
            snap2 = json.loads((out_dir / "context-snapshot.json").read_text(encoding="utf-8"))
            ev2 = snap2["evolutionary_summary"]
            self.assertEqual(ev2["window_used"], "6 months ago")
            self.assertFalse(ev2["adaptive_widened"])
            self.assertEqual(ev2["max_commits_used"], 50)

    def test_03_pii_zero_email_leak_and_flag_injection_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            out_dir = Path(tmp) / "out"
            _init_repo(repo)
            secret_email = "secret.dev@example.com"
            today = dt.date.today()
            f = repo / "src" / "pay.ts"
            for i in range(6):
                pad = "\n".join(f"export const p_{i}_{j} = {j};" for j in range(25))
                f.write_text(f"{pad}\n", encoding="utf-8")
                _git(repo, "add", ".")
                _git(
                    repo,
                    "commit",
                    "-m",
                    f"pay {i}",
                    author_name="Secret Dev",
                    author_email=secret_email,
                    date_iso=f"{(today - dt.timedelta(days=10 - i)).isoformat()}T12:00:00Z",
                )

            rc = fa_scan.main(["--root", str(repo), "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            snap_text = (out_dir / "context-snapshot.json").read_text(encoding="utf-8")
            self.assertNotIn(secret_email, snap_text)
            self.assertNotIn("Secret Dev", snap_text)

            # Flag injection must fail-closed with exit code 2 (both split arg and `=` form)
            with self.assertRaises(SystemExit) as cm:
                fa_scan.main(["--root", str(repo), "--git-window", "--exec=whoami"])
            self.assertEqual(cm.exception.code, 2)
            rc_bad_eq = fa_scan.main(["--root", str(repo), "--git-window=--exec=whoami"])
            self.assertEqual(rc_bad_eq, 2)
            rc_bad2 = fa_scan.main(["--root", str(repo), "--git-window", "6 months ago; echo pwn"])
            self.assertEqual(rc_bad2, 2)

    def test_04_bulk_commit_filter_and_ownership_fragmentation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            _init_repo(repo)
            today = dt.date.today()

            # 1 bulk commit touching 20 files -> MUST NOT produce temporal coupling
            for k in range(20):
                (repo / "src" / f"bulk_{k}.ts").write_text(f"export const b{k} = 1;\n", encoding="utf-8")
            _git(repo, "add", ".")
            _git(repo, "commit", "-m", "bulk format", date_iso=f"{(today - dt.timedelta(days=30)).isoformat()}T12:00:00Z")
            # Repeat 4 more times so raw count >= 5 if unfiltered
            for r in range(4):
                for k in range(20):
                    (repo / "src" / f"bulk_{k}.ts").write_text(f"export const b{k} = {r + 2};\n", encoding="utf-8")
                _git(repo, "add", ".")
                _git(repo, "commit", "-m", f"bulk repeat {r}", date_iso=f"{(today - dt.timedelta(days=25 - r)).isoformat()}T12:00:00Z")

            # 6 distinct authors touching `src/shared.ts` (top share = 1/6 < 0.40) -> OWNERSHIP_FRAGMENTATION
            shared = repo / "src" / "shared.ts"
            for a in range(6):
                shared.write_text(f"export const owner = {a};\n", encoding="utf-8")
                _git(repo, "add", "src/shared.ts")
                _git(
                    repo,
                    "commit",
                    "-m",
                    f"shared edit {a}",
                    author_name=f"Author{a}",
                    author_email=f"author{a}@corp.example",
                    date_iso=f"{(today - dt.timedelta(days=10 - a)).isoformat()}T12:00:00Z",
                )

            from fa_engine.analyzers.base import AnalyzerContext
            from fa_engine.analyzers.git_hotspots import GitHotspotsAnalyzer

            profile = discover_project(repo)
            res = GitHotspotsAnalyzer().analyze(AnalyzerContext(profile=profile))
            self.assertEqual(res.artifacts["evolutionary_summary"]["temporal_couplings"], [])
            codes = {f.code for f in res.facts}
            self.assertIn("OWNERSHIP_FRAGMENTATION", codes)
            # Zero emails leaked anywhere
            serialized = json.dumps({"facts": [f.to_dict() for f in res.facts], "artifacts": res.artifacts})
            self.assertNotIn("@corp.example", serialized)

    def test_05_non_git_dir_and_shallow_clone_confidence_cap(self) -> None:
        from fa_engine.analyzers.base import AnalyzerContext
        from fa_engine.analyzers.git_hotspots import GitHotspotsAnalyzer

        with tempfile.TemporaryDirectory() as tmp:
            plain = Path(tmp) / "plain"
            plain.mkdir()
            (plain / "package.json").write_text("{}", encoding="utf-8")
            self.assertFalse(GitHotspotsAnalyzer().applies(discover_project(plain))[0])

            # Shallow clone test using file:// local clone --depth 1
            origin = Path(tmp) / "origin"
            shallow = Path(tmp) / "shallow"
            _init_repo(origin)
            today = dt.date.today()
            (origin / "src" / "x.ts").write_text("export const x = 1;\n", encoding="utf-8")
            _git(origin, "add", ".")
            _git(origin, "commit", "-m", "c1", date_iso=f"{(today - dt.timedelta(days=5)).isoformat()}T12:00:00Z")
            (origin / "src" / "x.ts").write_text("export const x = 2;\n", encoding="utf-8")
            _git(origin, "add", ".")
            _git(origin, "commit", "-m", "c2", date_iso=f"{(today - dt.timedelta(days=2)).isoformat()}T12:00:00Z")

            origin_uri = origin.resolve().as_uri()
            proc = subprocess.run(
                ["git", "clone", "--depth", "1", origin_uri, str(shallow)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            res = GitHotspotsAnalyzer().analyze(AnalyzerContext(profile=discover_project(shallow)))
            self.assertTrue(res.artifacts["evolutionary_summary"]["is_shallow"])
            self.assertTrue(any("shallow" in lim.lower() for lim in res.limitations))
            for f in res.facts:
                self.assertEqual(f.status, "INFERRED")
                self.assertLessEqual(f.confidence, 40)


if __name__ == "__main__":
    unittest.main()
