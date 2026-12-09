# Self-Evolution Rule & Iteration Protocol

Use this reference when improving, refactoring, testing, retiring rules in, or iterating on `openspec-superpower-change` itself (including fixed iteration commands `迭代优化skill`, `迭代优化这个skill`, `iterate this skill`, `optimize skill closed loop`).

## Change levels

| Level | Examples | OpenSpec | Backup | Forward-test | Direct edit |
|---|---|---:|---:|---:|---:|
| Patch | typo, formatting, broken link, minor wording | No | Yes | Optional | Yes |
| Minor | cold refactor, validation fixture, test/doc polish | Usually no | Yes | Recommended | Yes with report |
| Major | trigger scope, routing, OpenSpec boundary, evidence/completion rules, rule retirement | Yes | Yes | Required | No before `已批准 <change-id>` |

If unsure whether a change is Minor or Major, treat it as Major. Major changes start with a Review Draft + strictly validated OpenSpec change (`openspec validate <change-id> --strict`) and stop until explicit `已批准 <change-id>`.

## Hard prohibitions

- **Never** self-modify without creating a temporary structured **backup** **before** **self-evolution** edits (outside every skill discovery directory; keep until validation, sync, and rollback decisions finish, then clean up—never leave `.bak.*` or `*.backup*` under `${CODEX_HOME:-$HOME/.codex}/skills/`).
- Never weaken Non-Negotiables, bypass OpenSpec approval for Major self-evolution, remove verification-before-completion, or remove slice verification & completion-and-evidence signoff conditions.
- Never silently broaden the skill trigger scope, install third-party plugins, alter unrelated skills, or mutate production business projects.
- Never sync to GitHub or push without explicit user approval (except the exact single-round lease in `## Iteration Authorization` below).
- **Never sync** **credentials**, auth, **tokens**, sessions, history, logs, caches, model settings, hooks, MCP secrets, CLI binaries, or CLI-native config outside managed blocks.

## Iteration Authorization

固定迭代口令是对本仓库一轮 push 的明确批准。按本节执行时，口令仅为本 skill 仓库的一个 Patch / Minor 切片授予编辑、验证、本地运行时同步、提交和当前分支 push 租约；验证与所需同步通过后才提交、推送，推送成功后删除临时备份。一轮结束即终止，其他路径的 push 禁令不变。

| Level / approval | Authorized next action |
|---|---|
| Patch / Minor | One slice: edit, validate, local sync, commit and push this repository's current branch. |
| Major without `已批准 <change-id>` | OpenSpec change draft and review plan only; stop awaiting approval. No implementation. |
| Major with `已批准 <change-id>` | Implement only the specific approved OpenSpec change and scoped contract. |

Never push another repository.
No force-push, history rewriting, or remote branch deletion.
The command does not approve a Major change-id that does not yet exist.

## Reading Budget

Load only the references matching the current decision; never preload all `references/*.md` at entry. Verify cwd matches `git rev-parse --show-toplevel` (edit source root only; never edit generated `distribution/` or runtime copies directly).

| Current decision | Allowed reads |
|---|---|
| Start / resume iteration | `SKILL.md`, `references/self-evolution-rule.md`, `docs/iteration/{BACKLOG,CURRENT}.md` |
| Classify & implement slice | Active contract, affected files, and matching `SKILL.md` row only |
| Portable sync | `references/cross-cli-sync.md`, `references/cross-cli-portable-manifest.json` |
| Evaluate completion | `references/completion-and-evidence.md` |

## One-round sequence

1. Resume unfinished `docs/iteration/CURRENT.md` first; otherwise pick the requested slice or highest-priority unblocked `docs/iteration/BACKLOG.md` item. Read prior `attempts`/`root_cause` for touched mechanisms, record pre-edit `predicted` and post-verify `observed`, and append attempts on closeout (`predicted`/`observed`/`attempts` are optimizer memory only—never completion authority).
2. Rules marked `retired` in `BACKLOG.md` are revisited only when fresh failure evidence triggers their `reopen_condition` (never silently resurrected); retiring governed prose stays **Major Self-Evolution**.
3. Create temporary structured backup before edits, implement strictly inside authorized scope, run `quick_validate.py` (PyYAML), `scripts/validate_core_gates.py` (dual-parser fallback + PyYAML), and affected/full `unittest`.
4. Major portable prose changes must satisfy `## Multi-Model Joint Forward Evaluation Gate` (`sim-multi-model-eval` under `dual-covered` or user-approved `single-model-waived`) before Implementation Review, followed by required `references/cross-cli-sync.md` sync and independent Final Review.
5. On PASS: update `CHANGELOG.md` / `BACKLOG.md` / `LOG.md`, clear `CURRENT.md`, execute authorized slice commit/push (iteration lease only), remove temporary backup, and report files, validations, sync results, commit, and rollback path.

## Provenance-Gated Rule Retirement

Retiring governed skill or workflow prose remains **Major Self-Evolution** requiring an approved OpenSpec change (`已批准 <change-id>`), independent Implementation Review, required cross-CLI sync, and independent Final Review. Every retirement must satisfy:

1. **Invariant & Anchor Protection**: Express `target_surface` as `<project-relative-path>#<section-slug>` (or original `references/<name>#file` for archived legacy files; never pathless aliases or line-number anchors). Never retire `NON_RETIRABLE_INVARIANTS`, `NON_RETIRABLE_SECTIONS`, `Non-Negotiables`, `CCG-*`, `validator-locked` slugs, or `references/shared-global-governance.md` (until `S14c`). `scripts/validate_core_gates.py` enforces positive exact-token `INVARIANT_ANCHORS` and unconditional `LEGACY_V1_INVENTORY` reverse checks on every run.
2. **SIM Provenance (`origin_anchor`)**: Cite a verifiable BACKLOG entry, commit, archived OpenSpec change, or `CHANGELOG.md` entry naming the prior failure mode.
3. **Structured Proof (`retirement_basis`)**:
   - `mechanical-superseded`: `>= 1` entry naming deterministic `validator_or_test` + `negative_case`; OR
   - `cross-model-internalized`: `>= 2` entries (`runtime`, `model_family`, `probe_ref`) across `>= 2` distinct normalized runtimes or model families citing exact scenario probes that exercise the retired rule's failure mode; OR
   - `non-portable-doc-relocation`: strictly restricted to non-manifest historical/explanatory docs absent from `references/cross-cli-portable-manifest.json`, with `destination_path` (under `docs/legacy-v1/` or `docs/`) and `manifest_absent_check`.
4. **Append-Only SIM Tombstone**: Record in `docs/iteration/BACKLOG.md` using `record_kind: sim-retirement` (never `status: promoted`), `attempts` with `observed` starting with `retired`, and explicit `reopen_condition`.

## Multi-Model Joint Forward Evaluation Gate

For **Major Self-Evolution** modifying portable behavioral prose (`SKILL.md`, `references/*.md`, or `templates/*.md` in `references/cross-cli-portable-manifest.json`), record a dual-YAML `record_kind: sim-multi-model-eval` block in `docs/iteration/BACKLOG.md` (never `status: promoted`; Patch/Minor and non-behavioral script/test edits exempt):

1. **`dual-covered` (default)**: Run identical `fast-path`, `strict-safety`, and `adversarial` scenarios across `>= 2` distinct normalized `runtime` or `model_family` values (open-world normalization, no closed allowlist); every scenario on every model must report `verdict: PASS`.
2. **`single-model-waived` (outage fallback)**: Allowed only when a second runtime/model family is genuinely unavailable and explicitly user-approved (`waiver_owner: user`, `waiver_reason`, relative `waiver_record_ref`, `followup_recheck_condition`, plus `>= 1` full-scenario `PASS` run). Agents never self-waive.
