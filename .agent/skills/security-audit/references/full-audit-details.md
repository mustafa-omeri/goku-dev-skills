# Security Audit — Full Audit Setup & Planning Details

> Extracted from `security-audit/SKILL.md` for Progressive Disclosure.

## 1. Write Isolation & Promotion Rules (11-Step Contract)
- Parent owns `run-metadata.json`, `architecture.md`, `coverage-ledger.json`, `findings.json`, `REPORT.md`, `FINDINGS-DETAIL.md`, `NEEDS-VALIDATION.md`.
- Each agent gets `<output-dir>/agents/<agent-id>/` (`^[a-z0-9][a-z0-9_-]{0,63}$`, no Windows reserved names) with `scratch/` and `artifacts/`.
- Parent retains non-inheritable directory descriptors and allowlist; after sandbox exit, promotes allowlisted files via no-follow `fstat` (link count=1, exact size bounds), never copying symlinks/FIFOs/sockets/directories.
- Launch reproduced checks from an empty environment; never capture ambient credentials.

## 2. Coverage & Prior Runs
1. Compare relevant current source with prior records.
2. Carry prior `confirmed` only if relevant source/conditions unchanged; route through Phase 3 verifier.
3. Changed-source prior `confirmed` becomes a current `planned` revalidation unit.
4. Prior `needs_validation`, `deferred`, `blocked`, `out_of_scope` remain current work.
5. `rejected` suppresses only the unchanged failed claim.

## 3. Run Profiles & Cost Budget
- **`quick`:** Coarse units (`profile/quick/all-in-scope-subsystems`), 1 hunter wave + 1 final critic, 1 fresh verifier per candidate.
- **`standard`:** Full 6-phase workflow.
- **`deep`:** Split per subsystem/lifecycle, critic waves to clean pass, separate candidate & final verifiers.
- **Cost Budget:** Reserve 4 baseline recon + mandatory critics + ≥1 verifier before hunting. If budget cannot fund reserves or remaining candidates, stop and set `run_status: "incomplete"` with exact reason (`budget_cannot_fund_reconnaissance_and_reserves` / `critic_budget_exhausted` / `validation_budget_exhausted`).
