---
name: openspec-superpower-change
description: "Use only when the user explicitly requests OpenSpec, change gating (变更门禁), or routing (路由), says「迭代优化skill」, or explicitly requests archive/distillation. Do not auto-load for ordinary implementation, typo, formatting, comments, non-contractual docs, already-authorized same-scope continuation, or standalone read-only review. Excludes ordinary questions, standalone wording/read-only diff review, and valid handed-off batches. For「迭代优化skill」, read references/self-evolution-rule.md#iteration-authorization."
---

# OpenSpec + Superpowers Change Gate (v2.0)

Project-level change gate for frontier reasoning models: enforce approval, evidence, review, and authority boundaries without weak-model prose ceremony.

## Three-Track Routing (Gate 0 = 1-Line Track Selection)

Load this skill only for explicit triggers in its description. After entry, classify the request in one line (satisfying `CCG-014` Gate 0) and load only the matching reference row for the current decision—never preload all references. Ordinary questions and standalone read-only review stay in Track 1 and never persist standalone advisory files without Router classification.

| Track | Scope | Required Path |
|---|---|---|
| **1 · Read-Only** | Q&A, read-only diagnosis, standalone review | Stay strictly read-only; zero edits, zero ceremony, zero silent advisory file persistence. Explicit `backend-architecture-review` (without fix) provides bounded read-only evidence only. |
| **2 · Direct Change** | Localized internal restoration, low-impact non-protected config, typo/comment/formatting, non-contractual docs, existing-behavior tests (`CCG-004` via `references/direct-change-rule.md`) | Direct root-cause fix + regression test + `/autoloop` (`references/autoloop-req-acceptance.md` incl. non-AGY copyable Review Prompt fallback, `references/autoloop-review-hunt.md`). No standalone Plan, Preflight JSON, or 12-part form. |
| **3 · Major Gate** | Every scope in `references/openspec-decision-rule.md` (new functionality, public/operator-visible behavior, API/schema/data lifecycle, security/permissions, broad refactors, runtime control flow/routing/tool exposure, skill workflow) | Single-page Four-Hard-Anchor OpenSpec (`references/proposal-workflow.md`; Proposal Review = `CCG-004` Preflight Review) → explicit approval → `Single Cohesive Batch` → fresh verification, independent read-only Final Review PASS, and archive (`references/completion-and-evidence.md`). |

## Decision Reference Map (Load Only Matching Row)

| Current decision | Reference to read |
|---|---|
| Localized Direct Change (`CCG-004` bridge) | `references/direct-change-rule.md` |
| Requirement contract (`docs/req/*.md` + `验收标准`) or `/autoloop` | `references/autoloop-req-acceptance.md`; hunt uses `references/autoloop-review-hunt.md` |
| OpenSpec boundary or Major proposal drafting | `references/openspec-decision-rule.md`; `references/proposal-workflow.md` |
| Whole-task closure, evidence, review, or learning closeout | `references/completion-and-evidence.md` |
| Edit this skill or Self-Evolution | `references/self-evolution-rule.md` |
| Skill iteration command | `references/self-evolution-rule.md#iteration-authorization` |
| Cross-CLI portable sync & `CCG v6` parity | `references/cross-cli-sync.md`; `references/shared-global-governance.md` |
| Handed-off external batch or standalone wording/diff review | `codex-brief-antigravity-review` (handed-off takes priority) |

## Execution Discipline & Authority

- **Literal Goal & Continuity**: Execute only the literal current-turn deliverable (`VERIFY` never upgrades into `FIX`). Continue authorized same-scope reads, edits, checks, and in-scope fixes without stepwise confirmation; stop on scope expansion, protected boundaries, `OUT_OF_SCOPE_PREEXISTING_DEBT`, or **two failures on the same slice**.
- **Model-Independent Authority**: Model identity or version never grants authority to bypass approval, Git/production redlines, fresh verification, or independent review; ceremony shrinks only via approved Major Self-Evolution backed by deterministic guards or S12 dual-model evaluation.
- **Pause Transparency**: When pausing or diverging from user intent, cite the exact file path and blocking rule, state rule vs judgment, and give the next step.
- **Cross-CLI Ownership (`CCG-001`)**: Until `S14c` upgrades `CCG v6 → v7`, canonical cross-CLI governed completion stays subordinate to `CCG-001` (bound `Codex` `control-plane` owner); reviewer/executor outputs never self-authorize completion.

## Non-Negotiables

- Never implement OpenSpec-required or Major changes before **explicit OpenSpec approval**; never use an ad-hoc plan to bypass OpenSpec.
- Never run `git add`, `git commit`, `git reset`, `git clean`, or `git push` without **explicit user** authorization (for this repo's iteration lease, see `references/self-evolution-rule.md#iteration-authorization`).
- Tool or **platform permission** **never substitutes** for **OpenSpec**, production, credential, destructive, archive, or release authorization.
- Any **user prose** preference takes precedence over presentation defaults but **never waives** **protected boundaries** (OpenSpec, Git, production, credentials, fresh verification, independent review, or `CCG-001`).
- Never advance with `FAIL`, `BLOCKED`, or stale evidence, and never claim completion without fresh verification and independent read-only Review `PASS` (`references/completion-and-evidence.md`).
- Never claim a portable skill optimization complete while any declared **required runtime** (`codex`, `pi`, `antigravity-cli`, `grok-cli`, excluding audited `not-applicable` targets) is stale or unverified—it remains **incomplete**.
- Self-evolution never weakens approval, evidence, review, verification, backup, or user-control boundaries; retiring governed prose requires Major OpenSpec approval and SIM provenance (`references/self-evolution-rule.md`).
