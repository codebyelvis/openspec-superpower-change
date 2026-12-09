## MODIFIED Requirements

### Requirement: Provenance-gated rule retirement with repository-anchored exclusions, production validation, and append-only SIM tombstones

`references/self-evolution-rule.md` and `scripts/validate_core_gates.py` SHALL
enforce provenance-gated rule retirement anchored to the 12-item
`NON_RETIRABLE_INVARIANTS` set, retained `NON_RETIRABLE_SLUG_TOKENS`, locked
v2 `NON_RETIRABLE_SECTIONS`, permanent protection of
`references/shared-global-governance.md` (`CCG v7` SSOT), exact-token positive
`INVARIANT_ANCHORS` presence checks, and unconditional repository-root
`LEGACY_V1_INVENTORY` reverse archive provenance checks (`20` legacy references
including `direct-change-rule.md` + `3` legacy templates) defined in
`skill-workflow-governance-v2`.

Retiring governed workflow prose SHALL remain **Major Self-Evolution** requiring
an approved OpenSpec change, structured provenance (`origin_anchor`), structured
proof (`mechanical-superseded` with `>= 1` deterministic validator/test entry,
`cross-model-internalized` with `>= 2` distinct normalized runtimes or model
families citing exact scenario probe refs that test the retired rule's failure
mode, OR `non-portable-doc-relocation` strictly restricted to non-manifest
historical/explanatory docs outside both current and historical portable sets
with existing regular-file `destination_path` under `docs/` and
`manifest_absent_check`), and an append-only `record_kind: sim-retirement` entry
in `docs/iteration/BACKLOG.md` (forbidding `status: promoted`) with an explicit
`reopen_condition`.

`scripts/validate_core_gates.py:main(...)` SHALL execute
`validate_sim_rule_retirement_guard`, `validate_invariant_anchors`,
`validate_ccg_v7_governance`, `validate_reference_links` (across `SKILL.md`,
`references/*.md`, and `templates/*.md`), and `validate_legacy_archive_provenance`
on every validated root and, whenever `(root / "docs" / "iteration" / "BACKLOG.md").is_file()`,
SHALL scan all fenced YAML blocks with `record_kind == "sim-retirement"` or key
`retirement_basis` through `validate_sim_retirement_record` identically under
both `PyYAML` and the dependency-free `simple_yaml_load` fallback.

#### Scenario: Retiring a real protected file, locked section, or line-number anchor fails closed

- **WHEN** a retirement record sets `target_surface` to a line-number anchor (`SKILL.md#L171`), a pathless/traversal anchor, `references/shared-global-governance.md`, a locked v2 governance section (`references/self-evolution-rule.md#hard-prohibitions`, `#change-levels`, `#iteration-authorization`, `#reading-budget`, `#provenance-gated-rule-retirement`, `#multi-model-joint-forward-evaluation-gate`, `references/completion-and-evidence.md#learning-enforcement`), or any slug matching `NON_RETIRABLE_INVARIANTS` or `NON_RETIRABLE_SLUG_TOKENS`
- **THEN** `validate_sim_retirement_record` SHALL reject the record fail-closed regardless of `retirement_evidence`

#### Scenario: Same-runtime alias or same-family tier variants cannot satisfy cross-model internalization

- **WHEN** a `"cross-model-internalized"` record cites `runtime: agy` + `model_family: gemini-4-carbon` in `evidence_1` and `runtime: antigravity-cli` + `model_family: gemini-4-argon` in `evidence_2` (or packs two models into one value like `gemini/claude`)
- **THEN** `validate_sim_retirement_record` SHALL reject the record fail-closed because normalized distinct runtimes and model families are both fewer than 2 (or multi-value syntax is disallowed)
- **AND** new model families such as `deepseek-v4` paired with `gemini-4-neon` SHALL pass without requiring a hardcoded model allowlist

#### Scenario: Production validation rejects a malformed or status-promoted retirement tombstone in BACKLOG.md

- **WHEN** `docs/iteration/BACKLOG.md` contains a fenced YAML block with `record_kind: sim-retirement` (or key `retirement_basis`) that sets `status: promoted` (even with `decision_owner: codex`), uses `non-portable-doc-relocation` on any current or historically portable file (including `references/direct-change-rule.md`), points `destination_path` at a nonexistent file at repo root, or lacks `origin_anchor`/`reopen_condition`
- **THEN** `scripts/validate_core_gates.py:main(...)` SHALL fail closed under both `PyYAML` and `simple_yaml_load`
- **AND** roots without `docs/iteration/BACKLOG.md` (such as generated plugin or runtime skill directories) SHALL continue to pass `validate_core_gates.py`

#### Scenario: Valid dual-YAML retirement tombstones pass and prevent silent resurrection

- **WHEN** a non-invariant prose rule or relocated legacy file has a valid `references/<name>#file` or `<path>#<section-slug>` `target_surface`, `origin_anchor`, valid `mechanical-superseded`, `cross-model-internalized`, or `non-portable-doc-relocation` evidence, explicit `reopen_condition`, `record_kind: sim-retirement`, and an `attempts` entry starting with `retired`
- **THEN** `validate_sim_retirement_record` SHALL accept the record identically under both `PyYAML` and `simple_yaml_load`
- **AND** a fresh Self-Evolution session reading that tombstone without fresh `reopen_condition` failure evidence SHALL NOT silently reinstate the retired prose rule
