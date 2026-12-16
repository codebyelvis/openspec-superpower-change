# Architecture

`openspec-superpower-change` v2.0 is a frontier-model project change gate composed of a lean `SKILL.md` (`<= 120` lines / `<= 6,500` B), `8` progressively loaded portable references (`<= 1,000` lines total), deterministic runtime scripts (`validate_core_gates.py <= 1,200` L), and cold legacy v1 archives.

## Components

| Component | Purpose |
|---|---|
| `SKILL.md` | Explicit-entry trigger metadata, Three-Track Routing (`Track 1` / `Track 2` / `Track 3`), and locked Non-Negotiables |
| `references/` | `7` v2 core references (`openspec-decision-rule`, `proposal-workflow`, `autoloop-req-acceptance`, `autoloop-review-hunt`, `completion-and-evidence`, `self-evolution-rule`, `cross-cli-sync`) + `1` `CCG v7` SSOT (`shared-global-governance`) + portable manifest (`version=7`) |
| `scripts/` | Deterministic `/autoloop` & `pre-mr` engine (`autoloop_ctl.py`, `gov_runner.py`, `pre_mr_review.py`, `check_commit_text.py`), v2 core gate validator (`validate_core_gates.py <= 1,200` L), cold legacy handoff/core/CLI validator (`legacy_handoff_validator.py`), advisory `next_action.py`, 4-CLI transactional sync (`validate_cross_cli_sync.py`), and distribution builders/validators |
| `templates/` | OpenSpec (`proposal`, `design`, `tasks`), `/autoloop` (`req`), and SIM learning-candidate templates (link-checked by `validate_reference_links`) |
| `docs/legacy-v1/` | Archived v1 references (`20`, including retired `direct-change-rule.md`) and templates (`3`) retained solely for auditability and cold schema-6 compatibility |
| `docs/` | Project-level workflow, distribution, iteration ledgers (`BACKLOG.md`, `CURRENT.md`, `LOG.md`), and review evidence |

## Design Choice

v2.0 enforces approval, evidence, real-chain honesty, independent read-only review, and Git/production authority through deterministic scripts and bidirectional invariant checks (`INVARIANT_ANCHORS` + `LEGACY_V1_INVENTORY` + Anti-Bloat Budget Gate) rather than verbose weak-model prose ceremonies.
