# openspec-superpower-change

[English](README.md) | [简体中文](README_cn.md)

`openspec-superpower-change` v2.0 is a frontier-model, explicit-entry engineering change gate shared across **Codex**, **Pi**, **Antigravity CLI**, and **Grok CLI**. It replaces weak-model prose ceremonies with **Three-Track Routing**, deterministic `/autoloop` verification & read-only review, Four-Hard-Anchor OpenSpec contracts, and bidirectional mechanical invariant enforcement.

Ordinary questions, standalone read-only reviews, and everyday unconstrained edits bypass this Router. When work is explicitly routed here—or touches new capabilities, public contracts, APIs/schemas, security, persistence, migrations, runtime control flow, or workflow governance—the gate enforces hard approval, real-chain evidence, review, and authority boundaries without verbose prose bloat.

## Core Workflow (Three-Track Routing · v2.0)

| Track | Scope | Required Path |
|---|---|---|
| **1 · Read-Only** | Q&A, read-only diagnosis, standalone review (including explicit read-only `backend-architecture-review`) | Stay strictly read-only; zero file edits, zero ceremony, zero silent advisory file persistence |
| **2 · Direct Change** | Localized internal restoration bugfixes, low-impact non-protected config, typo/comment/formatting, non-contractual docs, existing-behavior tests (`CCG-004`) | Direct root-cause fix + regression test + `/autoloop` (`references/autoloop-req-acceptance.md` incl. non-AGY copyable Review Prompt fallback, `references/autoloop-review-hunt.md`); no standalone Plan, Preflight JSON, or 12-part form |
| **3 · Major Gate** | Every scope in `references/openspec-decision-rule.md` (new functionality, public/operator-visible behavior, API/schema/data lifecycle, security/permissions, broad refactors, runtime control flow/routing/tool exposure, skill workflow) | Single-page **Four Hard Anchors** OpenSpec (`references/proposal-workflow.md`; Proposal Review = `CCG-004` Track 3 gate) → explicit user approval → `Single Cohesive Batch` → fresh verification, independent read-only Final Review `PASS`, learning closeout, and OpenSpec archive (`references/completion-and-evidence.md`) |

## Highlights

- **Frontier-lean entry & Anti-Bloat Budget Gate**: `SKILL.md` (`<= 120` lines / `<= 6,500` B), `8` portable `references/*.md` (`7` v2 core + `1` `CCG v7` SSOT, `<= 1,000` lines total), and `scripts/validate_core_gates.py` (`<= 1,200` lines) are mechanically enforced across repository, generated Codex plugin, and synced runtime roots.
- **Bidirectional Invariant Defense (`INVARIANT_ANCHORS` + `LEGACY_V1_INVENTORY`)**: `scripts/validate_core_gates.py` positively verifies exact visible tokens for all **12 `NON_RETIRABLE_INVARIANTS`** inside owned Markdown sections (rejecting HTML-comment or code-fence decoys), enforces active link integrity across `SKILL.md`, `references/*.md`, and `templates/*.md`, and unconditionally validates `docs/legacy-v1/` archive inventory (`20` references + `3` templates) & append-only `BACKLOG.md` `sim-retirement` records.
- **Built-in `/autoloop` & dual-blind `pre-mr` deterministic gate**: Zero-arg requirement matching (`match` with `--stale-days`/`--include-stale` mechanical `skipped_stale` filtering) or session distillation (`init-req`), `allowed_paths` out-of-workspace scope lock, mechanical real-chain anti-mock verification (`verify_mode: auto|real|unit`), host process-group isolation (`start_new_session=True` + `os.killpg`), deterministic vetoes, credential/PEM redaction, non-collapsing `failure_signature`, high-risk path & SQL-diff fast escalation (`mapper/dao/repository/connector/gateway/executor`), 8 conditional hunt lenses (`5` core + `3` extended Pre-MR invariant lenses + Post-Fix Counterfactual Closure), dual-blind + adversarial Arbiter `pre-mr` review (`scripts/pre_mr_review.py`, `--pre-mr-mode auto|dual|single`, pre-indexed `consumer_refs_manifest.json`, repo fact-source grounding, `confidence >= 80` blocking gate, Fail-Closed `govpi` deployment, 60m daemon timeout, sticky & `exit 0` JSON rate-limit fallback), and workspace-fingerprint-verified `agy-readonly-review` (with copyable Review Prompt fallback on non-AGY runtimes).
- **Native `CCG v7` alignment & 4-CLI transactional sync**: Aligns `CCG v7` (`CCG-001..CCG-016`) natively with Three-Track Routing (`CCG-004`/`CCG-014`), separates cross-CLI external Handoff `Codex` `control-plane` ownership from single-session local governed execution (`CCG-001`), aligns `CCG-007` with audited `not-applicable` exclusions and independent Final Review, and syncs via allowlisted `scripts/validate_cross_cli_sync.py`.
- **Cold-path Schema-6 Handoff & Resume Compatibility**: Historical external Handoff and lazy `status.md` resume validation remain mechanically preserved in `scripts/legacy_handoff_validator.py` and `scripts/next_action.py`, with legacy v1 reference prose archived under `docs/legacy-v1/`.

## Built-in `/autoloop` Closed-Loop & Pre-MR Gate

```bash
# 1. Auto-match pending docs/req/*.md or active OpenSpec change (auto-skips stale >7d or missing-workdir reqs into skipped_stale; override via --stale-days / --include-stale)
python3 scripts/autoloop_ctl.py match --cwd "$PWD"

# 2. If unmatched, persist requirement & acceptance criteria distilled from the session
python3 scripts/autoloop_ctl.py init-req \
  --cwd "$PWD" --slug "<slug>" --title "<title>" \
  --summary "<scope & non-goals>" --cmd "<verify command>" --accept "<criteria>"

# 3. Run default fast closed-loop (auto-escalates to -high + conditional hunt lenses on .sql/auth/security/migration/mapper/dao/repository/connector/gateway/executor or SQL diff patterns)
python3 scripts/autoloop_ctl.py run --cwd "$PWD"

# 4. Run strict pre-mr signoff (dual-blind + adversarial Arbiter with 8 conditional hunt lenses; --pre-mr-mode auto|dual|single)
python3 scripts/autoloop_ctl.py run \
  --cwd "$PWD" --base-ref "origin/<target_branch>" \
  --commit-msg-file /private/tmp/commit_msg.txt --review-profile pre-mr --pre-mr-mode auto
```

## Architecture & Responsibility Map

| Capability | Responsibility | Owned By |
|---|---|---|
| Local project rules | Repository constraints, review artifacts, commit conventions | Project `AGENTS.md` / local docs |
| OpenSpec | Single authoritative change contract, scenarios, approval state, Four Hard Anchors | `openspec/`, `references/openspec-decision-rule.md`, `references/proposal-workflow.md` |
| Daily `/autoloop` & `pre-mr` gate | Requirement match/distill, stale filter, path scope lock, host verification, real-chain honesty, isolated single/dual-blind + Arbiter read-only review | `scripts/autoloop_ctl.py`, `scripts/gov_runner.py`, `scripts/pre_mr_review.py`, `scripts/check_commit_text.py`, `references/autoloop-req-acceptance.md`, `references/autoloop-review-hunt.md` |
| Completion, Evidence & Learning | Fresh verification, anti-mock honesty, Review closure, `Confirmation Lease`, `Learning Candidate Pipeline`, `Project Learning Closeout` (`#learning-enforcement`) | `references/completion-and-evidence.md` |
| Self-Evolution & Cross-CLI Sync | Patch/Minor/Major gates, `#iteration-authorization`, SIM provenance retirement, S12 multi-model forward eval, 4-CLI sync & `CCG v7` | `references/self-evolution-rule.md`, `references/cross-cli-sync.md`, `references/shared-global-governance.md` |
| Cold Legacy Handoff & Resume | Schema-6 Handoff, schema-2 evidence manifests, lazy `status.md` resume, advisory next-action | `scripts/legacy_handoff_validator.py`, `scripts/next_action.py`, `docs/legacy-v1/` |
| Companion & Specialist Reviews | Standalone wording/diff review & external batch review; explicit read-only backend architecture audits | `codex-brief-antigravity-review`; `backend-architecture-review` |
| openspec-superpower-change | Explicit entry gate, Three-Track Routing, locked Non-Negotiables | `SKILL.md` |

## Repository Structure

```text
.
├── SKILL.md                                  # v2.0 entry gate (<= 120 L / <= 6,500 B)
├── references/                               # 8 portable references (<= 1,000 L total)
│   ├── openspec-decision-rule.md             # Track 3 OpenSpec boundary
│   ├── proposal-workflow.md                  # Four Hard Anchors proposal (Anchor-at-Ends, counterexamples, consumer symmetry)
│   ├── autoloop-req-acceptance.md            # /autoloop contract (Bias-to-Execute) + non-AGY prompt fallback
│   ├── autoloop-review-hunt.md               # 5 core + 3 extended Pre-MR conditional read-only hunt lenses
│   ├── completion-and-evidence.md            # Evidence, anti-mock honesty, closure & #learning-enforcement
│   ├── self-evolution-rule.md                # Change levels, #iteration-authorization, SIM & S12 gates
│   ├── cross-cli-sync.md                     # 4-CLI sync & discovery checklist
│   ├── shared-global-governance.md           # CCG v7 managed block (CCG-001..CCG-016)
│   └── cross-cli-portable-manifest.json      # Portable allowlist manifest (version=7)
├── scripts/
│   ├── autoloop_ctl.py                       # match (stale filter) / init-req / run / status / ensure / update-scope
│   ├── gov_runner.py                         # host-side isolated verifier & single/dual-blind review runner
│   ├── pre_mr_review.py                      # dual-blind + adversarial Arbiter Pre-MR review engine
│   ├── check_commit_text.py                  # portable commit & added-diff hygiene gate
│   ├── next_action.py                        # read-only advisory transition query
│   ├── validate_core_gates.py                # v2 invariant anchors, anti-bloat & SIM/S12 gate validator
│   ├── legacy_handoff_validator.py           # cold-path schema-6/resume/rebind validator module
│   ├── validate_cross_cli_sync.py            # 4-CLI transactional plan/apply/verify-all
│   ├── build_codex_plugin.py                 # Codex plugin distribution generator
│   ├── build_skillsmp_adapter.py             # SkillsMP compatibility adapter generator
│   └── validate_distribution.py              # package, plugin & adapter validator
├── distribution/codex-plugin/                # generated Codex plugin distribution
├── skills/openspec-superpower-change/        # generated SkillsMP catalog adapter
├── templates/                                # 5 active templates (OpenSpec, req, learning candidate)
├── tests/                                    # stdlib unit, sync, distribution, runner & forward-eval tests
└── docs/
    ├── legacy-v1/                            # archived v1 references (20) & templates (3)
    ├── diagrams/                             # terminal-flow-diagram blueprints
    ├── iteration/                            # BACKLOG.md, CURRENT.md, LOG.md, upstream-notes.md
    ├── distribution.md
    ├── architecture.md
    └── workflow.md
```

## Installation & Distribution

The repository root is the canonical Agent Skill source. Copy or link into your runtime skills directory:

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
cp -R openspec-superpower-change "${CODEX_HOME:-$HOME/.codex}/skills/openspec-superpower-change"
```

See [Distribution and installation](docs/distribution.md) for Agent Skills/GitHub, skills.sh, SkillsMP, Pi/npm, and Codex plugin paths. Rebuild generated adapters from the canonical source with `python3 scripts/build_codex_plugin.py .` and `python3 scripts/build_skillsmp_adapter.py .`. Third-party search refresh is asynchronous and is not guaranteed by generation, installation, or npm publication.

## Validation

Run static, distribution, and dual-parser test validation after editing the skill:

```bash
/usr/bin/python3 -m py_compile scripts/*.py
"${PYTHON_BIN:-python3}" "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" .
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py .
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_distribution.py .
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Current governed status uses schema 6 with an immutable Reviewer Assignment (cold-path validation via `scripts/legacy_handoff_validator.py`). Validate its schema-2 evidence manifests, read-only next-action transitions, or project session resume checkpoints with:

```bash
# Full external Handoff status (+ --previous-status mandatory for complete)
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py . \
  --status /project/docs/agent-collab/<change-id>/status.md \
  --artifact-root /project

# Read-only advisory next-action query
PYTHONDONTWRITEBYTECODE=1 python3 scripts/next_action.py \
  --status /project/docs/agent-collab/<change-id>/status.md

# Local/external project session resume checkpoint
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py . \
  --resume-status /project/docs/agent-collab/<change-id>/status.md \
  --artifact-root /project
```

Frozen schema-4/schema-5 records are legacy audit/drain inputs only. Inventory them separately; never pass them to current `--status` validation or migrate them into schema 6:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/validate_core_gates.py . \
  --legacy-inventory-root /project \
  --legacy-inventory-output /private/tmp/legacy-drain.json
```

`quick_validate.py` requires PyYAML; set `PYTHON_BIN` accordingly. The project validator and test suite exercise both PyYAML and the dependency-free fallback. Portable core-skill changes must additionally run `scripts/validate_cross_cli_sync.py` across required runtimes (`codex`, `pi`, `antigravity-cli`, `grok-cli`, honoring audited `not-applicable` exclusions).

## Maintenance Notes

- Update both `README.md` and `README_cn.md` for every user-visible repository change.
- Never weaken the 12 `NON_RETIRABLE_INVARIANTS`, approval gates, anti-mock real-chain evidence, independent read-only review, or Git/production redlines.
- Retiring governed workflow prose requires Major OpenSpec approval, SIM `origin_anchor` provenance, and append-only `BACKLOG.md` `sim-retirement` tombstones (`references/self-evolution-rule.md`).
- Never sync runtime and open-source copies with directory-level overwrites; use `references/cross-cli-sync.md` and `scripts/validate_cross_cli_sync.py`.

## License

MIT. See [LICENSE](LICENSE).
