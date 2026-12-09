# S14c Review Draft: `upgrade-ccg-v7-and-complete-v2-slimming` (`draft-v2`)

Author: elvis. Date: 2026-12-09. Change Level: **Major Self-Evolution** (Proposal-Only — ZERO source or runtime edits prior to `已批准 upgrade-ccg-v7-and-complete-v2-slimming`).

## 1. Executive Summary

`S14c` (`draft-v2`) closes every residual technical debt deferred from `S14b` (`271ee13`) and resolves all `3×P1 + 2×P2 + 1×Observation` findings from Proposal Review R1 ([2026-12-09-S14c-proposal-review-r1.md](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/docs/review/2026-12-09-S14c-proposal-review-r1.md)):
1. **Frozen Verbatim Managed Rules `CCG v6 → v7`**: Freezes exact English paragraphs for `CCG-001`, `CCG-004`, `CCG-007`, and `CCG-014` in `design.md` §2.1 (with the other 12 clauses byte-identical to `CCG v6`), keeps synthetic `v6` test compatibility, enforces `V7_MANAGED_RULE_BODIES` (5 IDs) + `V7_NATIVE_CONSUMPTION_BODIES` (2 full paragraphs), and fails closed on `version >= 8`.
2. **Retire Temporary Bridge (`9 → 8` Portable References)**: Relocates `references/direct-change-rule.md` → `docs/legacy-v1/references/direct-change-rule.md` (`LEGACY_V1_REFERENCES` `19 → 20`), deletes dead `DIRECT_CHANGE_STUB_MAX_LINES`, tightens `PORTABLE_REFS_MAX_FILES` `9 → 8` & `PORTABLE_REFS_MAX_LINES` `1,100 → 1,000`, and records its `mechanical-superseded` `sim-retirement` tombstone in `docs/iteration/BACKLOG.md`.
3. **Full Active Template Link & Terminology Alignment**: Fixes the dead link in `templates/learning-candidate-template.md:38-39` (`../references/completion-and-evidence.md#learning-enforcement`), aligns `templates/tasks-template.md:11-22` to v2.0, and extends `validate_reference_links` to scan `SKILL.md`, `references/*.md`, AND `templates/*.md`.
4. **Relocate Frozen L21–1600 Shared Core + Cold CLI Branches (`validate_core_gates.py` `2,780 → ~1,150 <= 1,200` L)**: Moves the exact `75,245`-byte companion-identical core (plus required `PurePosixPath`/`yaml` imports) and 52-line cold CLI branches (`L2719–2770`) into `scripts/legacy_handoff_validator.py` with an honest `L6-9` docstring and zero edits to `codex-brief-antigravity-review`.
5. **Pre-Quarantined Coordinated Host Rollout & S12 `--slice S14c` Eval**: Extends `tests/run_v2_frontier_forward_tests.py` with `--slice S14c` + 4 frozen `CCG v7` scenarios (`s9..s12`, non-clobbering same-day `S14b` evidence); pre-quarantines stale `direct-change-rule.md` before transactional 3-target sync (`--select-managed-rule` + exact 10 `--select-file` entries + `--exclude-target antigravity-cli`); upgrades `~/.codex-account-a/AGENTS.md` + `/Users/elvis/.codex/scripts/sync_user_global.py:19-20` to `version=7`; verifies `verify-all`, `codex-account-a` mode/outside-byte parity, per-target dual-parser `validate_core_gates.py`, and `sync_user_global.py --check`.

## 2. R1 Finding Closure Map (`draft-v1 → draft-v2`)

| R1 Finding | Resolution in `draft-v2` |
|---|---|
| `P1-1` Unfrozen `CCG v7` text | Froze verbatim `CCG-001`, `CCG-004`, `CCG-007`, `CCG-014` in `design.md` §2.1 and locked other 12 clauses byte-identical to `v6`. |
| `P1-2` 1,200-L zero headroom + missing `yaml`/`PurePosixPath` imports | Delegated `L2719–2770` cold CLI branches to `legacy_handoff_validator.run_legacy_cli_checks(args)` (`~1,150 <= 1,200` L, ~50 L headroom); added `PurePosixPath` + `yaml` fallback imports above `START =` and explicit `75,245` B `# END_SHARED_HANDOFF_CORE` boundary + truthful docstring. |
| `P1-3` Post-apply quarantine window + missing `verify-all` / `codex-account-a` checks | Moved stale `direct-change-rule.md` quarantine **before** `validate_cross_cli_sync.py` `plan`/`apply`; listed exact 10 `--select-file` entries and added `verify-all` + `codex-account-a` `0o644` & inside/outside SHA-256 assertions in Anchor 4 Command 6. |
| `P2-1` Anchor 1 eval-runner ambiguity & same-day overwrite | Locked sole reuse of `tests/run_v2_frontier_forward_tests.py` with `--slice S14c` (writing `2026-12-09-S14c-eval-agy-{gemini,claude}.md`), removed `direct-change-rule.md`, and froze `s9..s12` scenarios. |
| `P2-2` `version >= 8` fail-closed & live vs fixture tests | Added `version < 6` passthrough + `version >= 8` `ValueError` fail-closed in `validate_managed_rule_semantics`, and separated synthetic `v6` fixtures (unchanged) from live repo assertions (`v7`). |
| `Observation-1` Dead constant, auto-derivation & spec title note | Deleted `DIRECT_CHANGE_STUB_MAX_LINES`, kept `HISTORICAL_PORTABLE_V1_PATHS` auto-derived, and documented OpenSpec `--strict` scenario-title retention rule in `design.md` §2.3. |

## 3. Proposal Artifacts

- [proposal.md](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/proposal.md)
- [design.md](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/design.md)
- [tasks.md](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/tasks.md)
- [skill-workflow-governance-v2 delta spec](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/specs/skill-workflow-governance-v2/spec.md)
- [skill-workflow-governance delta spec](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/openspec/changes/upgrade-ccg-v7-and-complete-v2-slimming/specs/skill-workflow-governance/spec.md)
- [Proposal Review R1](file:///Users/elvis/file/develop/opensource/openspec-superpower-change/docs/review/2026-12-09-S14c-proposal-review-r1.md)

## 4. Approval Command (After Strict Validation & Independent Proposal Review R2 PASS)

```text
已批准 upgrade-ccg-v7-and-complete-v2-slimming
```
