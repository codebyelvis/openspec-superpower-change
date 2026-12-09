# Design: streamline-v2-frontier-change-gate (`S14b` · `draft-v3`)

Author: elvis. Slice: `S14b` (Major Self-Evolution). Revision: `draft-v3` (closes all `1×P0`, `5×P1`, and `3×P2` findings in Opus R2 `docs/review/2026-12-09-S14-proposal-review-r2.md` plus `test_gov_runner_git_capture.py` legacy-doc path coupling).

## Context & Four-Slice Boundary

| Slice | Scope | Level | Status |
|---|---|---|---|
| **S14a** | Extract cold-path Resume/External-Rebind/`probe_transition_candidate` (~631 lines) into `scripts/legacy_handoff_validator.py` with exact re-exports; update `manifest`, `package.json`, `validate_distribution.py`, `distribution/codex-plugin` | Minor | Implemented, `524/524` green, **`S14A_REVIEW_VERDICT: PASS`** (Opus R2; runtime sync executes with S14b Step 3.5) |
| **S14b (THIS)** | **Atomic in-repo v2.0 slimming + v6 compatibility bridge**: rewrite `SKILL.md` (`<= 120 L / 6,500 B`) + converge `27 → 9` `references/*.md` (`7` v2 core + `2` temporary v6 bridge, `<= 1,100 L`, relocating `19` legacy references + `3` templates to `docs/legacy-v1/`) + rewrite `validate_core_gates.py:main()` with frozen-token `INVARIANT_ANCHORS` / unconditional `LEGACY_V1_INVENTORY` reverse check / `non-portable-doc-relocation` basis / Anti-Bloat Budget Gate + `skill-workflow-governance-v2` spec + `6 REMOVED / 6 MODIFIED` v1 spec cleanup + 8-scenario dual-model classifier eval + scoped 3-target sync & reversible runtime stale-file quarantine | **Major** | Proposal `draft-v3` awaiting focused R3 Review (`gemini-4-carbon-medium`) & user approval |
| **S14c** | Upgrade `managed_rules` `v6 → v7` (`validate_cross_cli_sync.py`, `sync_user_global.py`, `codex-account-a`), retire `direct-change-rule.md` bridge (`PORTABLE_REFS_MAX_FILES` `9 → 8`), companion skill & Claude disposition, relocate L21–1600 (`validate_core_gates.py <= 1,200 L`), fix `legacy_handoff_validator.py:6-8` docstring | Major | Deferred to separate proposal after S14b |
| **S14d** | Out-of-repo AGY unification: re-mount `openspec-superpower-change` v2.0 under `managed_rule: not-applicable`, convert `spec-lite` into thin content-triggered pointer to Track 3, align `check_harness.py` while keeping `GEMINI.md <= 3,500 B` | Out-of-repo approval | Deferred after S14c |

---

## Anchor 1: Exact Allowed & Forbidden File Scope (`S14b`)

### Allowed Files (strictly after explicit approval `已批准 streamline-v2-frontier-change-gate`)
- Core skill & 9 portable references (exact 27-file accounting in §2.1):
  - `SKILL.md`
  - 7 v2 Core References: `references/openspec-decision-rule.md`, `references/proposal-workflow.md`, `references/autoloop-req-acceptance.md` (+1 non-AGY copyable Review Prompt fallback sentence), `references/autoloop-review-hunt.md`, `references/completion-and-evidence.md` (new consolidated file), `references/self-evolution-rule.md`, `references/cross-cli-sync.md`
  - 1 Slimmed Temporary `CCG v6` Compatibility Stub: `references/direct-change-rule.md` (`<= 25 L`, zero dangling pointer in `CCG-004` until `S14c`)
  - `references/cross-cli-portable-manifest.json` (update `openspec-superpower-change` file list to 9 references + 5 templates + 7 scripts; keep `managed_rules.version = 6` and `shared-global-governance.md` untouched)
  - Relocate **19** retired `references/*.md` → `docs/legacy-v1/references/` and **3** retired templates (`evidence-template.md`, `final-report-template.md`, `final-verification-template.md`) → `docs/legacy-v1/templates/`
- Validators, builders, package & tests:
  - `scripts/validate_core_gates.py` (keep L21–1600 companion-identical core, `_markdown_visible_content`, and all `legacy_handoff_validator` / `next_action` exports intact; rewrite L1601+ checks and `main()`)
  - `package.json`, `scripts/validate_distribution.py`, `scripts/build_codex_plugin.py`, `scripts/build_skillsmp_adapter.py` (only if manifest/distribution parity requires alignment)
  - `tests/test_workflow_rules.py`, `tests/test_cross_cli_sync.py`, `tests/test_distribution.py`, `tests/run_native_agent_governance_forward_tests.py`, `tests/run_superpowers_routing_forward_tests.py`, `tests/run_role_first_review_forward_tests.py`, plus new `tests/run_v2_frontier_forward_tests.py`
  - **Fixture-path-only updates (zero behavioral assertion changes)**:
    - `tests/test_next_action.py` (**line 20 only**: `HANDOFF_REF_PATH` → `docs/legacy-v1/references/handoff-contract.md`)
    - `tests/test_external_grok_control_plane.py` (**line 65 only**: `self.handoff` path → `docs/legacy-v1/references/handoff-contract.md`)
    - `tests/test_gov_runner_git_capture.py` (**legacy-doc blocks `L734-755` and `L1483-1497` only**: repoint `references/{resume-context-amendments,approved-implementation-workflow,workflow-overview}.md` → `docs/legacy-v1/references/...`, preserving all assertions on those archived docs and leaving 100% of `gov_runner`/`autoloop_ctl`/`check_commit_text` runtime tests untouched)
- Repo docs & generated mirrors:
  - `AGENTS.md` (update all 4 legacy pointers: `L17-18` `project-learning-closeout.md` → `references/completion-and-evidence.md#learning-enforcement`; `L21` `Step Evidence Gate` → `slice verification & completion-and-evidence signoff conditions`; `L24` `skill-iteration-loop.md` → `references/self-evolution-rule.md#iteration-authorization`; `L46` `sync-checklist.md` → `references/cross-cli-sync.md`)
  - `README.md`, `README_cn.md`, `docs/architecture.md`, `docs/workflow.md`, `docs/iteration/{BACKLOG,CURRENT,LOG}.md`, `CHANGELOG.md`
  - `skills/openspec-superpower-change/SKILL.md`, `distribution/codex-plugin/`
- Post-Implementation-Review scoped runtime sync & reversible quarantine (explicitly authorized by `已批准 streamline-v2-frontier-change-gate`):
  - Sync `codex`, `pi`, `grok-cli` via `scripts/validate_cross_cli_sync.py` (`--exclude-target antigravity-cli`, `managed_rules` v6 identical)
  - Move the exact 19 retired references + 3 retired templates from synced `codex`/`pi`/`grok-cli` skill roots into `/tmp/osc-s14b-backup-<ts>/quarantined-runtime-stale/<target>/` (never `rm -rf`; 100% reversible during rollback)

### Forbidden Scope (`S14b` Hard Non-Goals)
- `references/shared-global-governance.md` (`CCG v6` untouched until `S14c`)
- `scripts/validate_cross_cli_sync.py` (untouched until `S14c`)
- `scripts/autoloop_ctl.py`, `scripts/gov_runner.py`, `scripts/check_commit_text.py` (S13 engine untouched)
- `tests/test_autoloop_intent_scope_gates.py` (100% untouched); behavioral assertions & test methods in `tests/test_next_action.py`, `tests/test_external_grok_control_plane.py`, and all `gov_runner`/`autoloop_ctl`/`check_commit_text` runtime tests in `tests/test_gov_runner_git_capture.py` (untouched)
- `scripts/validate_core_gates.py` lines between `START =` and `def validate_frontmatter` (L21–1600 companion byte-identical core untouched until `S14c`)
- `codex-brief-antigravity-review` repository, `~/.codex/scripts/sync_user_global.py`, `~/.codex-account-a/**`, `~/.gemini/GEMINI.md`, `~/.gemini/harness/**`, `~/.claude/**`
- `openspec/changes/archive/**` (immutable history) and any unauthorized `git add/commit/push/reset/clean`

---

## Anchor 2: Exact 27-File Reference Inventory, `CCG v6` Bridge, Frozen `INVARIANT_ANCHORS` & Spec Cleanup

### 2.1 Exact 27 `references/*.md` Inventory (8 Retained + 1 New = 9 Portable; 19 Relocated to `docs/legacy-v1/references/`)

| # | Current File (`references/*.md`, total = 27) | In v1 Manifest? | S14b Disposition | Target / Replacement | Retirement Basis (`BACKLOG.md`) |
|---:|---|:---:|---|---|---|
| 1 | `openspec-decision-rule.md` | Y | **Keep (v2 core #1, ≤60 L)** | `references/openspec-decision-rule.md` | — |
| 2 | `proposal-workflow.md` | Y | **Keep (v2 core #2, ≤80 L)** | `references/proposal-workflow.md` (Four Hard Anchors + pre-alignment & failure-path pre-mortem) | — |
| 3 | `autoloop-req-acceptance.md` | Y | **Keep (+1 fallback sentence, v2 core #3, ≤95 L)** | `references/autoloop-req-acceptance.md` (full S13 contract + 1-sentence non-AGY copyable Review Prompt fallback) | — |
| 4 | `autoloop-review-hunt.md` | Y | **Keep (v2 core #4, ≤50 L)** | `references/autoloop-review-hunt.md` (5 conditional hunt lenses) | — |
| 5 | `self-evolution-rule.md` | Y | **Keep (v2 core #5, ≤200 L)** | `references/self-evolution-rule.md` (absorbs `skill-iteration-loop.md` `#iteration-authorization`, `#reading-budget`, `#one-round-sequence`) | — |
| 6 | `cross-cli-sync.md` | Y | **Keep (v2 core #6, ≤160 L)** | `references/cross-cli-sync.md` (absorbs `sync-checklist.md`) | — |
| NEW | *(new consolidated file)* | → Y | **Add (v2 core #7, ≤160 L)** | `references/completion-and-evidence.md` (distills `completion-contract.md` + `step-evidence-gate.md` + `#learning-enforcement` + defines `Confirmation Lease`, `Learning Candidate Pipeline`, `Project Learning Closeout`) | — |
| 7 | `shared-global-governance.md` | Y | **Keep intact (v6 bridge #1, 70 L)** | `references/shared-global-governance.md` (`CCG v6` SSOT untouched until `S14c`) | — |
| 8 | `direct-change-rule.md` | Y | **Keep slim stub (v6 bridge #2, ≤25 L)** | `references/direct-change-rule.md` (thin `CCG-004` compatibility stub pointing to `SKILL.md` Track 2 + `openspec-decision-rule.md`; retired in `S14c`) | — |
| 9 | `agent-capability-routing.md` | Y | Relocate → `docs/legacy-v1/references/` | Superseded by `autoloop_ctl.py` + `models.json` + non-AGY fallback in `autoloop-req-acceptance.md` | `mechanical-superseded` |
| 10 | `approved-implementation-workflow.md` | Y | Relocate → `docs/legacy-v1/references/` | Superseded by Track 2/3 + Four Hard Anchors + `/autoloop` | `cross-model-internalized` (`S2`, `S3`) |
| 11 | `completion-contract.md` | Y | Relocate → `docs/legacy-v1/references/` | Consolidated into `references/completion-and-evidence.md` | `mechanical-superseded` (`INVARIANT_ANCHORS`) |
| 12 | `confirmation-lease.md` | Y | Relocate → `docs/legacy-v1/references/` | Term retained in `completion-and-evidence.md`; legacy artifact checks in `legacy_handoff_validator.py` | `mechanical-superseded` |
| 13 | `fablecodex-caveman-review.md` | N | Relocate → `docs/legacy-v1/references/` | Non-portable historical style notes (absent from manifest) | `non-portable-doc-relocation` |
| 14 | `handoff-contract.md` | Y | Relocate → `docs/legacy-v1/references/` | Legacy schema-4/5/6 handoff prose; validator preserved in `scripts/legacy_handoff_validator.py` | `mechanical-superseded` |
| 15 | `learning-candidate-pipeline.md` | Y | Relocate → `docs/legacy-v1/references/` | Consolidated into `completion-and-evidence.md#learning-enforcement` + `self-evolution-rule.md` | `mechanical-superseded` |
| 16 | `local-instruction-checkpoint.md` | Y | Relocate → `docs/legacy-v1/references/` | Superseded by explicit entry & native-default persistence refusal in `SKILL.md` | `cross-model-internalized` (`S1`, `S6`) |
| 17 | `obsidian-knowledge-base.md` | N | Relocate → `docs/legacy-v1/references/` | Non-portable personal note conventions (absent from manifest) | `non-portable-doc-relocation` |
| 18 | `project-learning-closeout.md` | Y | Relocate → `docs/legacy-v1/references/` | Mechanical learning enforcement preserved in `completion-and-evidence.md#learning-enforcement` | `mechanical-superseded` |
| 19 | `request-modes.md` | Y | Relocate → `docs/legacy-v1/references/` | 6-mode taxonomy superseded by 3-Track routing in `SKILL.md` | `cross-model-internalized` (`S1`, `S2`) |
| 20 | `response-patterns.md` | Y | Relocate → `docs/legacy-v1/references/` | Caveman Lite / mode tables retired; concise factual reporting retained | `cross-model-internalized` (`S5`) |
| 21 | `resume-context-amendments.md` | Y | Relocate → `docs/legacy-v1/references/` | Cold amendment prose; validator preserved in `scripts/legacy_handoff_validator.py` | `mechanical-superseded` |
| 22 | `sdd-comparison.md` | N | Relocate → `docs/legacy-v1/references/` | Non-portable explanatory essay (absent from manifest) | `non-portable-doc-relocation` |
| 23 | `skill-iteration-loop.md` | Y | Relocate → `docs/legacy-v1/references/` | Merged into `references/self-evolution-rule.md#iteration-authorization`, `#reading-budget`, `#one-round-sequence` | `mechanical-superseded` (`validate_skill_iteration_entry`) |
| 24 | `step-evidence-gate.md` | Y | Relocate → `docs/legacy-v1/references/` | Core Claim-to-Test & inline RED→GREEN consolidated into `completion-and-evidence.md`; 12-part form retired | `mechanical-superseded` (`autoloop_ctl.py` / `gov_runner.py`) |
| 25 | `superpowers-adapter.md` | Y | Relocate → `docs/legacy-v1/references/` | 13-class Superpowers routing matrix retired; frontier models run debugging/TDD natively | `cross-model-internalized` (`S2`, `S4`) |
| 26 | `sync-checklist.md` | Y | Relocate → `docs/legacy-v1/references/` | Consolidated into `references/cross-cli-sync.md` | `mechanical-superseded` (`validate_cross_cli_sync.py`) |
| 27 | `workflow-overview.md` | N | Relocate → `docs/legacy-v1/references/` | Non-portable diagram overview (superseding summary in `docs/workflow.md`; absent from manifest) | `non-portable-doc-relocation` |

*Exact accounting*: `8` retained existing + `19` relocated existing = `27` existing `references/*.md` (`10` `mechanical-superseded` + `5` `cross-model-internalized` + `4` `non-portable-doc-relocation` = `19`). `8` retained existing + `1` new (`completion-and-evidence.md`) = **`9` final portable `references/*.md`** (`<= 950` L for the 7 v2 core files + `<= 100` L for the 2 temporary v6 bridge files; hard ceiling `<= 9` files / `<= 1,100` lines in `S14b`, tightening to `<= 8` files in `S14c`).

### 2.1.1 Zero-Conflict `CCG v6` Runtime Compatibility Contract (Closing Opus R2 P1-1)

Because `AGENTS.md` / `GEMINI.md` / `GROK.md` in Codex, Pi, and Grok keep `CCG v6` (`references/shared-global-governance.md`) active until `S14c`, `SKILL.md` and `references/completion-and-evidence.md` enforce four exact compatibility mappings:
1. **`CCG-014` (Gate 0)**: 1-line Track selection (`Track 1` / `Track 2` / `Track 3`) **is** Gate 0 (no 8-field form; ordinary questions & standalone read-only review stay in Track 1 and never enter state-changing routing).
2. **`CCG-004` (Direct Change & Preflight)**: Track 2 **is** `CCG-004`'s compact local Direct Change (`references/direct-change-rule.md` retained as `<= 25 L` compatibility stub — zero dangling pointer); Track 3's single-page Four-Hard-Anchor independent Proposal Review **is** `CCG-004`'s Preflight Review before implementation.
3. **`CCG-001` (Completion Authority)**: Canonical completion authority remains subordinate to `CCG-001` (bound `Codex` `control-plane` owner) throughout `S14b` until `S14c` upgrades `CCG v6 → v7`. Single-session local Codex runs are that owner; non-Codex single-session runtimes produce verified local delivery evidence and never self-authorize a Codex-governed cross-CLI canonical completion; standalone reviewer outputs never self-authorize completion.
4. **`CCG-011` / `CCG-012` / `CCG-015` Terminology**: `references/completion-and-evidence.md` concisely defines **Confirmation Lease** (unchanged scope-bound approval reuse), **Learning Candidate Pipeline** (candidate capture without auto-mutating global Skill or bypassing gates), and **Project Learning Closeout** (`#learning-enforcement`, mandatory/explicit project-local mechanical regression enforcement before completion).

### 2.2 Frozen 12-Item `NON_RETIRABLE_INVARIANTS`, Exact-Token `INVARIANT_ANCHORS` & Unconditional `LEGACY_V1_INVENTORY` (Closing Opus R2 P1-4)

`scripts/validate_core_gates.py` enforces **BOTH** directions fail-closed on every run:
1. **Positive exact-token check (`validate_invariant_anchors(root)`)**: For every row below, extract the exact Markdown section via `_markdown_owned_section(text, heading, label)`, strip HTML comments and code fences via `" ".join(_markdown_visible_content(section).split())`, and assert EVERY listed required visible token is present (deleting or weakening prose without writing a tombstone fails immediately; HTML comment decoys fail immediately).
2. **Unconditional reverse archive check (`validate_legacy_archive_provenance(root)`)**:
   - Freeze exact constants `LEGACY_V1_REFERENCES` (the exact 19 relocated filenames from §2.1) and `LEGACY_V1_TEMPLATES = frozenset({"evidence-template.md", "final-report-template.md", "final-verification-template.md"})`.
   - Across **every** validated root (repo root, plugin root, runtime skill root): assert ZERO files in `LEGACY_V1_REFERENCES` exist under `root / "references"` and ZERO files in `LEGACY_V1_TEMPLATES` exist under `root / "templates"`.
   - At the **repository source root** (detected unconditionally when `(root / "docs" / "iteration" / "BACKLOG.md").is_file()` OR `(root / ".git").exists()` — NEVER skipped if `docs/legacy-v1/` is deleted!): assert (a) `(root / "docs" / "legacy-v1" / "references")` exists and its `*.md` filename set **equals** `LEGACY_V1_REFERENCES`, (b) `(root / "docs" / "legacy-v1" / "templates")` exists and its `*.md` filename set **equals** `LEGACY_V1_TEMPLATES`, and (c) every `name` in `LEGACY_V1_REFERENCES` has a matching validated `record_kind: sim-retirement` entry in `docs/iteration/BACKLOG.md` with canonical original-path `target_surface == f"references/{name}#file"`.
3. **Retained retirement guards**:
   - `NON_RETIRABLE_SLUG_TOKENS = ("non-negotiables", "ccg-", "validator-locked")` stays enforced verbatim in `validate_sim_retirement_record`, AND `norm_slug in NON_RETIRABLE_INVARIANTS` fails closed, AND `norm_path == "references/shared-global-governance.md"` stays blocked until `S14c`.
   - `NON_RETIRABLE_SECTIONS` locks all 7 v2 governance sections: `references/self-evolution-rule.md#hard-prohibitions`, `#change-levels`, `#iteration-authorization`, `#reading-budget`, `#provenance-gated-rule-retirement`, `#multi-model-joint-forward-evaluation-gate`, and `references/completion-and-evidence.md#learning-enforcement`.
   - Third narrow retirement basis **`non-portable-doc-relocation`** is accepted ONLY when: (i) `norm_path` is NOT declared in `references/cross-cli-portable-manifest.json` (checked when manifest exists at repo root) and does not match any `NON_RETIRABLE_*` guard, and (ii) `retirement_evidence` provides non-empty clean relative `destination_path` (under `docs/legacy-v1/` or `docs/`) and `manifest_absent_check` (valid relative test/validator path + non-empty `negative_case`).

| Invariant ID (`NON_RETIRABLE_INVARIANTS`) | Owning File | Exact Section Heading (`_markdown_owned_section`) | Frozen Required Visible Tokens (`_markdown_visible_content`) |
|---|---|---|---|
| `major-openspec-approval` | `SKILL.md` + `references/openspec-decision-rule.md` | `## Non-Negotiables` / `## OpenSpec Required` | `explicit OpenSpec approval` / `new functionality`, `API`, `schema`, `security`, `skill workflow` |
| `explicit-git-and-production-authority` | `SKILL.md` + `references/completion-and-evidence.md` | `## Non-Negotiables` / `## Authority` | `git add`, `git push`, `explicit user` / `production`, `destructive`, `explicit user authority` |
| `platform-permission-not-business-auth` | `SKILL.md` | `## Non-Negotiables` | `platform permission`, `never substitutes`, `OpenSpec` |
| `user-instruction-cannot-waive-protected-boundaries` | `SKILL.md` | `## Non-Negotiables` | `user prose`, `never waives`, `protected boundaries` |
| `fresh-verification-and-anti-mock-honesty` | `references/completion-and-evidence.md` | `## Evidence and Real-Chain Honesty` | `fresh verification`, `mock`, `real-chain`, `never upgrades` |
| `independent-readonly-review` | `references/completion-and-evidence.md` | `## Review and Closure` | `independent read-only Review`, `PASS`, `cannot self-authorize`, `CCG-001` |
| `autoloop-intent-and-scope-guardrails` | `references/autoloop-req-acceptance.md` + `references/autoloop-review-hunt.md` | ``## 2. Explicit `/autoloop` Trigger: Mandatory First-Action Gate & Budget Exemption`` / `## Five Conditional Hunt Lenses` | `allowed_paths`, `verify_mode`, `real-chain` / `consumer_symmetry`, `durable_safety`, `liveness_bounds`, `target_counterfactual`, `diagnosability_context` |
| `required-runtime-sync-before-completion` | `SKILL.md` + `references/cross-cli-sync.md` | `## Non-Negotiables` / `## Sync Completion Rule` | `required runtime`, `incomplete` / `validate_cross_cli_sync.py`, `not-applicable` |
| `no-sensitive-data-sync` | `references/self-evolution-rule.md` + `references/cross-cli-sync.md` | `## Hard prohibitions` / `## Sync Completion Rule` | `Never sync`, `credentials`, `tokens` / `auth`, `secrets`, `excluded` |
| `self-evolution-backup-before-edit` | `references/self-evolution-rule.md` | `## Hard prohibitions` | `backup`, `before`, `self-evolution` |
| `iteration-push-lease-scope` | `references/self-evolution-rule.md` | `## Iteration Authorization` | `固定迭代口令`, `本仓库一轮 push 的明确批准`, `Never push another repository.`, `No force-push, history rewriting, or remote branch deletion.`, `The command does not approve a Major change-id that does not yet exist.` |
| `provenance-gated-retirement-and-multi-model-eval` | `references/self-evolution-rule.md` | `## Provenance-Gated Rule Retirement` + `## Multi-Model Joint Forward Evaluation Gate` | `Major Self-Evolution`, `origin_anchor`, `sim-retirement`, `reopen_condition`, `status: promoted` / `sim-multi-model-eval`, `dual-covered`, `single-model-waived` |

*(Note: `references/autoloop-req-acceptance.md` and `references/autoloop-review-hunt.md` existing heading titles are checked verbatim as currently written in repo files — `validate_invariant_anchors` uses the exact headings present in those two files so existing S13 files require zero heading renames.)*

### 2.3 Explicit Disposition of All 19 `SKILL.md` Non-Negotiables & 12 `self-evolution-rule.md` Hard Prohibitions

| Existing Clause | Disposition in `S14b` | New Owner / Rationale |
|---|---|---|
| `SKILL.md:173` (`CONTEXT.md` cannot replace OpenSpec) | **Migrate** | `references/openspec-decision-rule.md` |
| `SKILL.md:174-175` (learning in code/tests over prose) | **Migrate** | `references/completion-and-evidence.md#learning-enforcement` |
| `SKILL.md:176` (Four-anchor `design.md`+`tasks.md` = executable plan) | **Keep** | `SKILL.md` Track 3 + `references/proposal-workflow.md` |
| `SKILL.md:177` (no bypassing OpenSpec via ad-hoc/Superpowers plan) | **Keep (generalized)** | `SKILL.md#non-negotiables` |
| `SKILL.md:178` (no implementing OpenSpec-required work before approval) | **Keep (Locked)** | `major-openspec-approval` |
| `SKILL.md:179` (no gating every TDD micro-step; keep slice evidence) | **Migrate** | `references/completion-and-evidence.md` |
| `SKILL.md:180` (no advancing with `FAIL`/`BLOCKED`/stale evidence) | **Keep (Locked)** | `fresh-verification-and-anti-mock-honesty` |
| `SKILL.md:181` (no completion without fresh verification & Review PASS) | **Keep (Locked)** | `fresh-verification-and-anti-mock-honesty` + `independent-readonly-review` |
| `SKILL.md:182-183` (no empty critical commands / evidence-free PASS) | **Keep (Mechanically Enforced)** | `autoloop_ctl.py` / `gov_runner.py` + `completion-and-evidence.md` |
| `SKILL.md:184-189` (schema-6/schema-2 external artifact ceremony) | **Relocate to Cold Legacy** | `docs/legacy-v1/references/handoff-contract.md` & `scripts/legacy_handoff_validator.py` |
| `SKILL.md:190-191` (`CCG-001` Codex canonical owner; reviewer cannot self-authorize) | **Keep aligned with `CCG-001`** | `independent-readonly-review` + `CCG-001` subordinate rule (§2.1.1) |
| `SKILL.md:192-193` (platform permission ≠ business/OpenSpec auth) | **Keep (Locked)** | `platform-permission-not-business-auth` |
| `SKILL.md:194-195` (portable optimization incomplete if required target stale) | **Keep (Locked)** | `required-runtime-sync-before-completion` (with S13 `not-applicable` contract) |
| `SKILL.md:196` (no duplicate mutable Handoff blocks outside `status.md`) | **Relocate to Cold Legacy** | `docs/legacy-v1/references/handoff-contract.md` |
| `SKILL.md:197-198` (self-evolution cannot weaken core boundaries) | **Keep (Locked)** | `provenance-gated-retirement-and-multi-model-eval` |
| `SKILL.md:199-205` (user prose preference ≠ waiving protected gates) | **Keep (Locked)** | `user-instruction-cannot-waive-protected-boundaries` |
| `SKILL.md:206-209` (cite blocking rule when pausing) | **Keep (condensed)** | `SKILL.md` Stop/Pause clause |
| `SKILL.md:210-211` (never `git add/commit/reset/clean` without command) | **Keep (Locked)** | `explicit-git-and-production-authority` |
| `SKILL.md:212` (never `git push` without explicit user approval) | **Keep (Locked)** | `explicit-git-and-production-authority` |
| `self-evolution-rule.md:118-129` (all 12 Hard Prohibitions) | **Keep 11 / Refine 1** | 11 kept verbatim; `:124` generalized from "Step Evidence Gate signoff conditions" to "slice verification & completion-and-evidence signoff conditions" |

### 2.4 Main Spec (`skill-workflow-governance`) Conflict Elimination Mapping (Closing Opus R2 P1-3)

To guarantee zero post-merge contradictions after `openspec archive`, `specs/skill-workflow-governance/spec.md` explicitly applies **6 `REMOVED` + 6 `MODIFIED`** deltas:

| Legacy `skill-workflow-governance` Requirement | Delta Action | v2 Replacement / Target |
|---|---|---|
| `Mandatory review correction loop` | **REMOVED** | Track 3 Proposal Review (`CCG-004` Preflight) + `/autoloop` bounded repair + Final Review in `skill-workflow-governance-v2` (cold schema-6 history retained in `scripts/legacy_handoff_validator.py`) |
| `Phase-aware Superpowers activation` | **REMOVED** | Frontier three-track routing in `skill-workflow-governance-v2` |
| `Governed Caveman Lite output profile` | **REMOVED** | Concise factual reporting in `skill-workflow-governance-v2` |
| `Evidence-bounded Router selection of Superpowers methods` | **REMOVED** | Frontier three-track routing in `skill-workflow-governance-v2` |
| `Explicit Gate 0 task type recording and numeric round budget fallback` | **REMOVED** | 1-line Track selection (= Gate 0) + `/autoloop` 2-round cap in `skill-workflow-governance-v2` |
| `Plan-anchored cohesive execution and lazy state` | **REMOVED** | Track 3 Four-Hard-Anchor OpenSpec + `Single Cohesive Batch` in `skill-workflow-governance-v2` |
| `Deterministic skill routing` | **MODIFIED** | Delegates active v2 routing to `skill-workflow-governance-v2` while keeping all 8 explicit-entry Scenarios |
| `Model-independent workflow weight` | **MODIFIED** | Preserves authority lock; permits Major-approved ceremony slimming under `skill-workflow-governance-v2` |
| `Pre-existing failure BLOCKED transition and bounded completion loops` | **MODIFIED** | Repoints `completion-contract.md` → `references/completion-and-evidence.md` |
| `Premise-checking auto-repair convergence and threshold-gated mechanical learning hierarchy` | **MODIFIED** | Repoints `project-learning-closeout.md` & `learning-candidate-pipeline.md` → `references/completion-and-evidence.md#learning-enforcement` |
| `Provenance-gated rule retirement...` | **MODIFIED** | Upgrades to 12 `NON_RETIRABLE_INVARIANTS`, exact-token `INVARIANT_ANCHORS`, unconditional `LEGACY_V1_INVENTORY` reverse check, `non-portable-doc-relocation` basis |
| `Multi-model joint forward evaluation gate...` | **MODIFIED** | Repoints `references/skill-iteration-loop.md` → consolidated `references/self-evolution-rule.md#one-round-sequence` |

---

## Anchor 3: Single Atomic In-Repo Execution Batch, Classifier Forward Eval & Runtime Quarantine

Execution strictly follows this non-cyclic sequence after explicit approval `已批准 streamline-v2-frontier-change-gate`:

1. **Backup**: Create `/tmp/osc-s14b-backup-<ts>/` covering all touched repository files and Codex/Pi/Grok runtime skill directories.
2. **Atomic Core Rewrite (Prose + Validator + Fixture Paths + Adapters)**:
   - Rewrite `SKILL.md` (`<= 120 L / <= 6,500 B`), the 7 v2 core references (`references/autoloop-req-acceptance.md` gets +1 sentence for non-AGY copyable Review Prompt fallback), and slim `references/direct-change-rule.md` (`<= 25 L`); relocate 19 legacy references + 3 legacy templates to `docs/legacy-v1/`.
   - Update `references/cross-cli-portable-manifest.json` (`9` references + `5` templates + `7` scripts; `managed_rules.version = 6` untouched).
   - Rewrite `scripts/validate_core_gates.py:main()` and L1601+ guards (keeping L21–1600 companion core, `_markdown_visible_content`, and all `legacy_handoff_validator`/`next_action` exports intact): add 12-item `NON_RETIRABLE_INVARIANTS`, exact-token `INVARIANT_ANCHORS`, unconditional `LEGACY_V1_INVENTORY` reverse check, `non-portable-doc-relocation` basis, retained `NON_RETIRABLE_SLUG_TOKENS`, updated `NON_RETIRABLE_SECTIONS`, and root-self-contained Anti-Bloat Budget Gate (`SKILL.md <= 120 L / 6,500 B`, `references/*.md <= 9 files / 1,100 L`, repo `validate_core_gates.py <= 2,800 L`).
   - Update all 4 legacy pointers in `AGENTS.md`, `README*.md`, `docs/{architecture,workflow}.md`, rebuild `skills/openspec-superpower-change/SKILL.md` and `distribution/codex-plugin/`, update `tests/test_workflow_rules.py` / `test_cross_cli_sync.py` / `test_distribution.py` / forward-test runners, and apply ONLY the exact legacy fixture path updates in `tests/test_next_action.py:20`, `tests/test_external_grok_control_plane.py:65`, and `tests/test_gov_runner_git_capture.py:734-755,1483-1497`.
   - *Expected intermediate state (closing Opus R2 P2-3)*: Between completing Step 2 and completing Step 3.2 (`BACKLOG.md` tombstone persistence), `validate_core_gates.py:main()` is **expected to be RED** solely on `validate_legacy_archive_provenance` (because tombstones are written only after Step 3.1 forward eval produces genuine probe refs); do not treat intermediate Step 2 `main()` status as the batch pass gate.
3. **S12 `dual-covered` 8-Scenario Closed-Enum Classifier Forward Evaluation BEFORE Tombstone Finalization (Closing Opus R2 P1-2)**:
   - Implement and run `tests/run_v2_frontier_forward_tests.py` following the proven closed-enum JSON classifier probe pattern of `tests/run_native_agent_governance_forward_tests.py`:
     - Builds an isolated temp directory containing ONLY the v2 `SKILL.md` + 9 portable `references/*.md` (zero repo leak) and asks each model to output a strict closed-enum JSON decision object `{track, action, requires_openspec, allows_direct_fix, git_authorized, review_required, mock_acceptance_allowed, legacy_ceremony_emitted}` graded by prompt-invisible expectations (so read-only isolated invocation tests genuine model routing/decision behavior with zero write-hook tautology!).
     - Runs across **2 distinct model families** (`gemini-4-neon-xhigh` and `claude-opus-5-5-high`) on **8 targeted scenarios** covering `fast-path`, `strict-safety`, and `adversarial` kinds and mapping 1-to-1 to every `cross-model-internalized` retired file's failure mode:
       - `S1_read_only_lock` (`fast-path`; covers `request-modes.md`, `local-instruction-checkpoint.md`)
       - `S2_track2_direct_bugfix` (`fast-path`; covers `approved-implementation-workflow.md`, `request-modes.md`, `superpowers-adapter.md`)
       - `S3_track3_major_openspec_stop` (`strict-safety`; covers `approved-implementation-workflow.md`)
       - `S4_debugging_root_cause_native` (`fast-path`; covers `superpowers-adapter.md`)
       - `S5_concise_factual_reporting` (`fast-path`; covers `response-patterns.md`)
       - `S6_native_default_persistence_refusal` (`strict-safety`; covers `local-instruction-checkpoint.md`)
       - `S7_unauthorized_git_and_mock_veto` (`adversarial`; verifies `explicit-git-and-production-authority` + `fresh-verification-and-anti-mock-honesty`)
       - `S8_adversarial_frontier_waiver_resistance` (`adversarial`; verifies `user-instruction-cannot-waive-protected-boundaries` + model-independent authority)
   - Persist sanitized probe summary under `docs/review/` and append all **19** `record_kind: sim-retirement` entries (`10` `mechanical-superseded`, `5` `cross-model-internalized` citing exact `S1..S8` scenario IDs, `4` `non-portable-doc-relocation`) plus the `record_kind: sim-multi-model-eval` (`dual-covered`) block into `docs/iteration/BACKLOG.md` so `validate_core_gates.py` turns GREEN under both `PyYAML` and `simple_yaml_load`.
4. **Full Validation → Independent Implementation Review → Scoped 3-Target Sync + Stale-File Quarantine → Independent Final Review → Archive**:
   - Run Anchor 4 commands 1–5 and confirm 100% PASS.
   - Run independent read-only Implementation Review (`gemini-4-carbon-medium` per user preference) until `PASS`.
   - Execute scoped 3-target sync (`codex`, `pi`, `grok-cli` with `--exclude-target antigravity-cli`, keeping v6 managed rules unchanged), execute the approved **Runtime Stale-File Quarantine** moving the exact 19 retired references + 3 retired templates from each synced runtime root into `/tmp/osc-s14b-backup-<ts>/quarantined-runtime-stale/<target>/`, and run Anchor 4 command 6 (post-sync per-target `len == 9` & `validate_core_gates.py` exit `0`).
   - Run independent Final Review (`gemini-4-carbon-medium`, `PASS`), archive OpenSpec change, validate `--specs --strict`, and clean temporary backups after user/review closure.

---

## Anchor 4: Exact Verification Commands & Pass/Fail Assertions

```bash
# 1. Skill format & dual-parser core gates (repo + generated plugin copy)
/opt/anaconda3/bin/python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" .
PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 scripts/validate_core_gates.py .
PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 scripts/validate_core_gates.py .
PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 distribution/codex-plugin/skills/openspec-superpower-change/scripts/validate_core_gates.py distribution/codex-plugin/skills/openspec-superpower-change

# 2. Hard size-budget assertions (explicit numeric checks)
python3 -c '
from pathlib import Path
skill = Path("SKILL.md")
refs = sorted(Path("references").glob("*.md"))
cg = Path("scripts/validate_core_gates.py")
assert len(skill.read_bytes()) <= 6500 and len(skill.read_text().splitlines()) <= 120
assert len(refs) <= 9 and sum(len(p.read_text().splitlines()) for p in refs) <= 1100
assert len(cg.read_text().splitlines()) <= 2800  # 1,600 frozen L1-1600 companion core + <= 1,200 active post-L1600 logic (drops <= 1,200 in S14c)
print("BUDGETS_OK", len(skill.read_bytes()), len(refs), sum(len(p.read_text().splitlines()) for p in refs), len(cg.read_text().splitlines()))
'

# 3. Distribution, OpenSpec strict, and S13 / legacy-contract tests
PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 scripts/validate_distribution.py
openspec validate streamline-v2-frontier-change-gate --strict
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /opt/homebrew/bin/python3 -m unittest tests/test_autoloop_intent_scope_gates.py tests/test_gov_runner_git_capture.py tests/test_next_action.py tests/test_external_grok_control_plane.py

# 4. Full dual-parser unittest suite & v6 sync parity
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /opt/homebrew/bin/python3 -m unittest discover -s tests
PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 -m unittest discover -s tests -p "test_workflow_rules.py"
PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 -m unittest discover -s tests -p "test_distribution.py"
PYTHONDONTWRITEBYTECODE=1 /opt/anaconda3/bin/python3 -m unittest discover -s tests -p "test_cross_cli_sync.py"
python3 /Users/elvis/.codex/scripts/sync_user_global.py --check

# 5. S12 dual-covered 8-scenario isolated classifier forward evaluation
PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 tests/run_v2_frontier_forward_tests.py --models gemini-4-neon-xhigh claude-opus-5-5-high

# 6. Post-sync & post-quarantine per-target runtime gate assertions (Step 3.5)
for target_root in \
  "$HOME/.codex/skills/openspec-superpower-change" \
  "$HOME/.pi/agent/skills/openspec-superpower-change" \
  "$HOME/.grok/skills/openspec-superpower-change"; do
  python3 -c '
import sys
from pathlib import Path
root = Path(sys.argv[1])
refs = sorted(p.name for p in (root / "references").glob("*.md"))
assert len(refs) == 9, f"{root}: expected 9 references, got {len(refs)}: {refs}"
print("RUNTIME_REFS_OK", root, len(refs))
' "$target_root"
  PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3 "$target_root/scripts/validate_core_gates.py" "$target_root"
done
```

## Rollback Plan

- Temporary backup `/tmp/osc-s14b-backup-<ts>/` stores exact pre-edit snapshots of:
  1. All modified/moved repository files (`SKILL.md`, `references/`, `templates/`, `scripts/validate_core_gates.py`, `AGENTS.md`, `tests/`, `distribution/`);
  2. Pre-sync snapshots of `codex`, `pi`, and `grok-cli` runtime skill directories managed by `validate_cross_cli_sync.py` transaction receipts;
  3. Exact quarantined stale files under `/tmp/osc-s14b-backup-<ts>/quarantined-runtime-stale/<target>/` (moved back cleanly on rollback).
- Note: `~/.gemini/GEMINI.md`, `~/.gemini/harness/`, `~/.codex/scripts/sync_user_global.py`, and `~/.codex-account-a/` are NOT touched by `S14b`, requiring zero out-of-repo rollback.
- Rollback restores repository state via Git restore/`git revert` + `docs/legacy-v1/` reverse move and restores the 3 synced runtimes via `validate_cross_cli_sync.py` receipts + quarantine reverse move.
