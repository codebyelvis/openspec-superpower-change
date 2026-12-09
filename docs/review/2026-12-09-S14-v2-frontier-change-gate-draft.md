# Major Self-Evolution Review Draft: `streamline-v2-frontier-change-gate` (`S14b` · `draft-v3`)

Author: elvis | Date: 2026-12-09 | Level: **Major Self-Evolution** | Status: **Draft-v3 (Proposal Only — Closing All Opus R2 Findings, Awaiting Focused R3 Review & Explicit User Approval)**

## 1. Observed Failures & Opus R2 Resolution Summary

- **Prerequisite `S14a`**: Implemented, `524/524` fallback + PyYAML suites green, **`S14A_REVIEW_VERDICT: PASS`** (`docs/review/2026-12-09-S14-proposal-review-r2.md`).
- **All Opus R2 findings (`1×P0`, `5×P1`, `3×P2`) + `test_gov_runner_git_capture.py` bonus catch closed in `draft-v3`**:
  - **R2 P0-1 (+ `test_gov_runner_git_capture.py` catch)** → Allow fixture-path-only updates in `tests/test_next_action.py:20`, `tests/test_external_grok_control_plane.py:65`, and `tests/test_gov_runner_git_capture.py:734-755,1483-1497` (`references/<retired>.md` → `docs/legacy-v1/references/<retired>.md`) with zero changes to behavioral assertions or runtime engine tests (`tests/test_autoloop_intent_scope_gates.py` stays 100% untouched).
  - **R2 P1-1 (`CCG v6` contradiction & dangling `direct-change-rule.md` pointer)** → Retain `references/direct-change-rule.md` as a slim `<= 25 L` temporary `CCG v6` compatibility bridge alongside untouched `references/shared-global-governance.md` (`9` portable files total: `7` v2 core + `2` v6 bridge, tightening to `<= 8` in `S14c`); explicitly bridge `CCG-014` (1-line Track selection = Gate 0), `CCG-004` (Track 2 = compact Direct Change; Track 3 Proposal Review = Preflight Review), `CCG-001` (canonical completion subordinate to Codex owner until `S14c`), and define `Confirmation Lease`, `Learning Candidate Pipeline`, and `Project Learning Closeout` in `references/completion-and-evidence.md`.
  - **R2 P1-2 (S12 eval write-hook tautology & 4 non-rule docs)** → Use an isolated **8-scenario closed-enum JSON classifier probe** (`tests/run_v2_frontier_forward_tests.py` following `run_native_agent_governance_forward_tests.py`) across `gemini-4-neon-xhigh` & `claude-opus-5-5-high` where every one of the 5 `cross-model-internalized` tombstones cites exact scenario IDs (`S1..S8`) testing its failure mode; add narrow fail-closed `non-portable-doc-relocation` retirement basis exclusively for the 4 non-manifest historical docs (`fablecodex-caveman-review`, `obsidian-knowledge-base`, `sdd-comparison`, `workflow-overview`).
  - **R2 P1-3 (Main spec post-merge contradiction)** → Apply explicit `6 REMOVED` + `6 MODIFIED` deltas in `specs/skill-workflow-governance/spec.md` + complete v1→v2 mapping table in `design.md §2.4`.
  - **R2 P1-4 (Unfrozen invariant tokens & bypassable reverse check)** → Freeze exact required visible tokens (`_markdown_visible_content` inside `_markdown_owned_section`) for all 12 `INVARIANT_ANCHORS` in `design.md §2.2`, freeze `LEGACY_V1_REFERENCES` (`19`) & `LEGACY_V1_TEMPLATES` (`3`) unconditionally at repo root (canonical `references/<name>#file`), and explicitly retain `NON_RETIRABLE_SLUG_TOKENS`.
  - **R2 P1-5 (Runtime stale files after v6 sync)** → Add explicitly approved reversible **Runtime Stale-File Quarantine** step (moving exact 19 retired references + 3 retired templates from `codex`/`pi`/`grok-cli` into `/tmp/osc-s14b-backup-<ts>/quarantined-runtime-stale/<target>/`) and per-target Anchor 4 verification (`len(references/*.md) == 9` + `validate_core_gates.py` exit `0`).
  - **R2 P2-1 / P2-2 / P2-3** → Add `+1` non-AGY copyable Review Prompt fallback sentence explicitly into `references/autoloop-req-acceptance.md`; update all 4 legacy pointers in `AGENTS.md` (`L17-18`, `L21`, `L24`, `L46`); document expected intermediate RED state between Step 2 and Step 3.2.

## 2. Desired Behavior (`S14b`)

- **`SKILL.md` (`<= 120` lines / `<= 6,500 B`)**: 3-Track routing (Track 1 Read-Only / Track 2 Local Restoration + `/autoloop` / Track 3 Full OpenSpec Four-Hard-Anchor Gate) + concise `CCG v6` compatibility bridges + A-class Non-Negotiables.
- **9 Portable `references/*.md` (`<= 1,100` lines total, ~75% reduction from 3,961 lines)**: 7 v2 core files (`openspec-decision-rule`, `proposal-workflow`, `autoloop-req-acceptance`, `autoloop-review-hunt`, `completion-and-evidence`, `self-evolution-rule`, `cross-cli-sync`) + 2 temporary v6 bridge files (`shared-global-governance` intact 70 L + `direct-change-rule` slim `<= 25 L`).
- **Mechanical Anti-Bloat & Bidirectional Invariant Enforcement**: Exact-token positive `INVARIANT_ANCHORS` (12 invariants), unconditional `LEGACY_V1_INVENTORY` reverse check (`19` refs + `3` templates), narrow `non-portable-doc-relocation` basis, root-self-contained size budgets (`SKILL.md <= 120 L / 6,500 B`, `references/*.md <= 9 files / 1,100 L`, repo `validate_core_gates.py <= 2,800 L`).

## 3. Files to Change (Strictly Post-Approval)

Exact Allowlist / Forbidden Scope documented in `openspec/changes/streamline-v2-frontier-change-gate/design.md` (Anchor 1 & §2.1). Zero edits to `scripts/{autoloop_ctl,gov_runner,check_commit_text,validate_cross_cli_sync}.py`, `references/shared-global-governance.md`, `tests/test_autoloop_intent_scope_gates.py`, `validate_core_gates.py` L21–1600, `codex-brief-antigravity-review`, `sync_user_global.py`, or `~/.gemini/**`.

## 4. Exact Rule & Validator Snippets

### A. `SKILL.md` Three-Track Routing & `CCG v6` Compatibility Bridge
```markdown
## Three-Track Routing (Gate 0 = 1-Line Track Selection)

| Track | Scope | Required Path |
|---|---|---|
| **1 · Read-Only** | Q&A, read-only diagnosis, standalone review | Stay strictly read-only; zero edits, zero standalone advisory file persistence without classification, zero ceremony. |
| **2 · Direct Change** | Localized internal restoration, low-impact non-protected config, typo/comment/formatting, non-contractual docs, existing-behavior tests (`CCG-004` compact Direct Change via `references/direct-change-rule.md`) | Direct root-cause fix + regression test + `/autoloop` (`references/autoloop-req-acceptance.md` incl. non-AGY copyable Review Prompt fallback, `references/autoloop-review-hunt.md`). |
| **3 · Major Gate** | All scopes in `references/openspec-decision-rule.md` (new functionality, public/operator-visible behavior, API/schema/data lifecycle, security/permissions, runtime control flow/routing/tool exposure, skill workflow) | Single-page Four-Hard-Anchor OpenSpec (`references/proposal-workflow.md`; independent Proposal Review = `CCG-004` Preflight Review) → explicit approval → `Single Cohesive Batch` → fresh verification, independent read-only Final Review & archive (`references/completion-and-evidence.md`, subordinate to `CCG-001` canonical owner until `S14c`). |
```

### B. Bidirectional Invariant Guard & Root-Self-Contained Budgets (`scripts/validate_core_gates.py`)
```python
NON_RETIRABLE_INVARIANTS = frozenset({
    "major-openspec-approval",
    "explicit-git-and-production-authority",
    "platform-permission-not-business-auth",
    "user-instruction-cannot-waive-protected-boundaries",
    "fresh-verification-and-anti-mock-honesty",
    "independent-readonly-review",
    "autoloop-intent-and-scope-guardrails",
    "required-runtime-sync-before-completion",
    "no-sensitive-data-sync",
    "self-evolution-backup-before-edit",
    "iteration-push-lease-scope",
    "provenance-gated-retirement-and-multi-model-eval",
})
SKILL_MD_MAX_LINES = 120
SKILL_MD_MAX_BYTES = 6500
PORTABLE_REFS_MAX_FILES = 9   # 7 v2 core + 2 temporary CCG v6 bridge (tightens to 8 in S14c)
PORTABLE_REFS_MAX_LINES = 1100
CORE_GATES_MAX_LINES = 2800   # 1,600 frozen L1-1600 + <= 1,200 active post-L1600 (drops <= 1,200 in S14c)
```

## 5. Validation, 8-Scenario Classifier Eval & Post-Quarantine Runtime Checks

- All Anchor 4 commands 1–6 in `design.md`: `quick_validate.py`, dual-parser `validate_core_gates.py` (repo + generated plugin copy + all 3 synced runtime roots post-quarantine), numeric size-budget assertions, `validate_distribution.py`, `test_autoloop_intent_scope_gates` + `test_gov_runner_git_capture` + `test_next_action` + `test_external_grok_control_plane`, full dual-parser `unittest`, `sync_user_global.py --check`.
- S12 `dual-covered` 8-scenario closed-enum JSON classifier probe via `tests/run_v2_frontier_forward_tests.py --models gemini-4-neon-xhigh claude-opus-5-5-high` **before** persisting `BACKLOG.md` tombstones.
- Independent read-only Implementation Review (`gemini-4-carbon-medium`, `PASS`) → scoped 3-target sync (`--exclude-target antigravity-cli`) + reversible Runtime Stale-File Quarantine + per-target `len == 9` & `validate_core_gates.py` exit `0` → independent Final Review (`gemini-4-carbon-medium`, `PASS`) → `openspec archive` & `openspec validate --specs --strict`.

## 6. Rollback Path

- Temporary backup `/tmp/osc-s14b-backup-<ts>/` stores repo snapshots, `validate_cross_cli_sync.py` transaction receipts, and quarantined runtime stale files under `quarantined-runtime-stale/<target>/`. Rollback reverses repo edits via Git restore/`git revert` + `docs/legacy-v1/` reverse move and reverses all 3 synced runtimes via sync receipts + moving quarantined stale files back. No out-of-repo AGY or `sync_user_global.py` files are touched.
