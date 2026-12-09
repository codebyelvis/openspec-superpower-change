# Change: Streamline `openspec-superpower-change` v2.0 Core Prose & Invariant Gates (`S14b`)

Author: elvis. Slice: `S14b` (Major Self-Evolution, Revision: `draft-v3` addressing all `1×P0`, `5×P1`, and `3×P2` findings from Opus R2 `docs/review/2026-12-09-S14-proposal-review-r2.md` plus `test_gov_runner_git_capture.py` legacy-doc path coupling). Status: proposal-only (awaiting focused R3 Proposal Review PASS and explicit user approval `已批准 streamline-v2-frontier-change-gate`; no v2 prose/gate edits or runtime sync authorized yet).

## Four-Slice Decomposition Context

- **`S14a` (Minor, implemented & `PASS` in Opus R2)**: Extracted cold-path Project Session Resume, External Rebind, and `probe_transition_candidate` (~631 lines) into `scripts/legacy_handoff_validator.py` with exact symbol re-exports in `scripts/validate_core_gates.py`, updating `cross-cli-portable-manifest.json`, `package.json`, `validate_distribution.py`, and `distribution/codex-plugin/` (`524/524` fallback + PyYAML suites green; `S14A_REVIEW_VERDICT: PASS`).
- **`S14b` (THIS Major change — atomic in-repo v2.0 slimming + v6 compatibility bridge)**:
  - Slim `SKILL.md` (`212 → <= 120` lines / `<= 6,500 B`) and converge `references/*.md` from **27 files (3,961 lines)** to **9 portable files (`<= 1,100` lines total)**: **7 v2 core references** + **2 temporary `CCG v6` compatibility bridge files** (`references/shared-global-governance.md` untouched + `references/direct-change-rule.md` slimmed to `<= 25` lines so `CCG-004` has zero dangling pointer until `S14c`). Relocate **19 legacy references + 3 legacy templates** to `docs/legacy-v1/`.
  - Atomically rewrite `scripts/validate_core_gates.py:main()` and L1601+ checks: replace whole-file `NON_RETIRABLE_FILES` lock with 12-item `NON_RETIRABLE_INVARIANTS`, frozen positive `INVARIANT_ANCHORS` (exact visible-content tokens inside owned Markdown sections), frozen `LEGACY_V1_INVENTORY` unconditional reverse archive provenance check on repo root, narrow `non-portable-doc-relocation` retirement basis for the 4 non-manifest docs, retained `NON_RETIRABLE_SLUG_TOKENS`, and root-self-contained Anti-Bloat Budget Gate (`SKILL.md <= 120 L / 6,500 B`, `references/*.md <= 9 files / 1,100 L`, `validate_core_gates.py <= 2,800 L`).
  - Keep `managed_rules.version = 6` (`references/shared-global-governance.md`), `scripts/validate_cross_cli_sync.py`, `scripts/{autoloop_ctl,gov_runner,check_commit_text}.py`, and companion byte-identical core (`validate_core_gates.py` L21–1600) untouched. Explicitly align `SKILL.md` and `references/completion-and-evidence.md` with active `CCG-001`, `CCG-004`, `CCG-011`, `CCG-012`, `CCG-014`, and `CCG-015` so zero runtime contradiction exists between v6 managed blocks and v2 skill prose.
  - Establish clean capability spec **`skill-workflow-governance-v2`** AND remove/update all conflicting legacy v1 requirements in `skill-workflow-governance` (`6 REMOVED` + `6 MODIFIED` deltas, zero post-merge contradiction).
  - Verify via S12 `dual-covered` **8-scenario closed-enum JSON classifier probe** (`tests/run_v2_frontier_forward_tests.py` across 2 distinct model families) where every `cross-model-internalized` tombstone cites the exact scenario IDs testing its failure mode.
  - Perform scoped 3-target cross-CLI sync (`codex`, `pi`, `grok-cli` via `--exclude-target antigravity-cli`) followed by an **explicitly approved Runtime Stale-File Quarantine step** moving the 19 retired references + 3 retired templates from each synced runtime root into `/tmp/osc-s14b-backup-<ts>/quarantined-runtime-stale/<target>/`, then assert exact 9-file parity and `validate_core_gates.py` exit `0` on every synced runtime root.
- **`S14c` (Future Major slice)**: Upgrade managed global governance `v6 → v7` (`validate_cross_cli_sync.py`, `sync_user_global.py`, `codex-account-a`, retire `direct-change-rule.md` bridge tightening `PORTABLE_REFS_MAX_FILES` to `8`, companion skill & Claude disposition, and relocate L21–1600 dropping `validate_core_gates.py <= 1,200` lines).
- **`S14d` (Future out-of-repo slice)**: Re-unify AGY runtime (`openspec-superpower-change` v2.0 mount under `managed_rule: not-applicable`, convert `spec-lite` into a thin content-triggered pointer to Track 3, align `~/.gemini/harness/scripts/check_harness.py` while keeping `GEMINI.md <= 3,500 B`).

## Why

1. **Weak-model prose weight constrains frontier models (`Gemini 4 Neon XHigh`, `GPT-6`, `Claude Opus 5.5`)**:
   - The skill currently carries **27 `references/*.md` (3,961 lines)** + **212-line `SKILL.md`** (**4,173 lines total**) plus hundreds of lines of English prose phrase-locks inside `scripts/validate_core_gates.py`.
   - The genuinely high-leverage daily mechanisms (`autoloop-req-acceptance.md`, `autoloop-review-hunt.md`, `openspec-decision-rule.md`, `proposal-workflow.md`, plus S13 scripts) total under 300 lines of prose.
2. **Self-locking S11 whole-file retirement ratchet (`validate_core_gates.py:2611-2620`)**:
   - `NON_RETIRABLE_FILES` locks 8 entire files forever. Replacing whole-file bans with **exact-token positive `INVARIANT_ANCHORS` + frozen `LEGACY_V1_INVENTORY` reverse provenance checks** protects every real invariant mechanically while permitting clean prose slimming.

## What Changes (Atomic In-Repo Batch + Explicitly Approved Runtime Stale-File Quarantine)

- **D1 — Bidirectional Invariant Defense & Honest Retirement Taxonomy**:
  - Lock **12 `NON_RETIRABLE_INVARIANTS`** with frozen exact visible-content tokens inside `_markdown_owned_section` (`validate_invariant_anchors`), retain `NON_RETIRABLE_SLUG_TOKENS`, protect `references/shared-global-governance.md` until `S14c`, and enforce frozen `LEGACY_V1_INVENTORY` (`19` references + `3` templates) unconditionally at repository root (`validate_legacy_archive_provenance`, canonical `target_surface: references/<name>#file`).
  - Add narrow, fail-closed retirement basis `non-portable-doc-relocation` exclusively for the 4 non-manifest historical docs (`fablecodex-caveman-review.md`, `obsidian-knowledge-base.md`, `sdd-comparison.md`, `workflow-overview.md`), keeping `mechanical-superseded` (`10` files) and targeted-scenario `cross-model-internalized` (`5` files) 100% honest.
  - Anchor the fixed one-round repo push lease canonically at `references/self-evolution-rule.md#iteration-authorization`, updating all 4 legacy pointers in `AGENTS.md`.
- **D2 — Converge `SKILL.md` (`<= 120 L / 6,500 B`) & `27 → 9` Portable `references/*.md` (`<= 1,100 L`) with Zero `CCG v6` Conflict**:
  - Rewrite `SKILL.md` into **3 clear tracks** preserving full `openspec-decision-rule.md` Track 3 boundaries, localized restoration Track 2 (with `+1` non-AGY copyable Review Prompt fallback sentence in `references/autoloop-req-acceptance.md`), and read-only Track 1 — while explicitly bridging `CCG-014` (1-line Track selection = Gate 0), `CCG-004` (Track 2 = `references/direct-change-rule.md` compact Direct Change; Track 3 Four-Anchor Proposal Review = Preflight Review), `CCG-001` (canonical completion authority subordinate to `CCG-001` Codex owner until `S14c`), and defining `Confirmation Lease`, `Learning Candidate Pipeline`, and `Project Learning Closeout` in `references/completion-and-evidence.md`.
- **D3 — Atomic Rewrite of `validate_core_gates.py:main()` + Hard Anti-Bloat Budget Gate + Exact Legacy Fixture Path Updates**:
  - Keep L21–1600 companion byte-identical core, `_markdown_visible_content`, and all `legacy_handoff_validator` / `next_action` exports intact.
  - Update **only the legacy fixture file paths** in `tests/test_next_action.py:20`, `tests/test_external_grok_control_plane.py:65`, and `tests/test_gov_runner_git_capture.py:734-755,1483-1497` (`references/<retired>.md` → `docs/legacy-v1/references/<retired>.md`) with **zero changes to behavioral assertions or runtime engine tests** (`tests/test_autoloop_intent_scope_gates.py` stays 100% untouched).
- **D4 — Non-Contradictory Specs, 8-Scenario Dual-Model Classifier Eval & Clean 3-Target Sync + Quarantine**:
  - Create capability spec `skill-workflow-governance-v2` AND apply `6 REMOVED` + `6 MODIFIED` deltas to `skill-workflow-governance` so merged specs have zero contradictions.
  - Run isolated 8-scenario closed-enum JSON classifier probe (`tests/run_v2_frontier_forward_tests.py` across `gemini-4-neon-xhigh` & `claude-opus-5-5-high`) BEFORE persisting `BACKLOG.md` tombstones.
  - Sync `codex`, `pi`, `grok-cli` (`--exclude-target antigravity-cli`), quarantine the 19 retired references + 3 retired templates from each synced runtime root into `/tmp/osc-s14b-backup-<ts>/quarantined-runtime-stale/<target>/`, and verify `len(references/*.md) == 9` + `validate_core_gates.py` exit `0` on every synced runtime root.

## Impact

- **Affected specs**: `skill-workflow-governance-v2` (new), `skill-workflow-governance` (`6 REMOVED` + `6 MODIFIED` deltas)
- **Explicitly untouched in `S14b`**: `scripts/autoloop_ctl.py`, `scripts/gov_runner.py`, `scripts/check_commit_text.py`, `scripts/validate_cross_cli_sync.py`, `references/shared-global-governance.md` (v6), `tests/test_autoloop_intent_scope_gates.py`, `scripts/validate_core_gates.py` L21–1600 companion core, `codex-brief-antigravity-review`, `~/.codex/scripts/sync_user_global.py`, `~/.gemini/**`, `~/.codex-account-a/**`, `~/.claude/**`.
- **Explicit user approval covers**: (1) in-repo `S14b` implementation edits, AND (2) reversible quarantine-move of the exact 19 retired references + 3 retired templates from synced `codex`/`pi`/`grok-cli` runtime skill directories into `/tmp/osc-s14b-backup-<ts>/quarantined-runtime-stale/<target>/` during Step 3.5 (still NO `git add/commit/push` authority).

## Approval Status

- Change-id presented to user: `streamline-v2-frontier-change-gate` (`S14b`, `draft-v3`)
- Strict validation result: `PASS` (`openspec validate streamline-v2-frontier-change-gate --strict` & `openspec validate --specs --strict`, exit `0`)
- [x] Prerequisite `S14a` Implementation Review (`claude-opus-5-5-high` R2) PASS
- [x] Focused Proposal Review R3 (`gemini-4-carbon-medium`) PASS (`docs/review/2026-12-09-S14-proposal-review-r3.md`)
- [x] This specific scoped change-id approved for implementation + runtime stale-file quarantine (`已批准 streamline-v2-frontier-change-gate`, 2026-12-09)
