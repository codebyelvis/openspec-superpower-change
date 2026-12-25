# Cross-CLI Skill Synchronization

Use this reference after any validated change to portable runtime files in `references/cross-cli-portable-manifest.json` or the shared global governance block (`references/shared-global-governance.md`). README, changelog, test, or archived OpenSpec-only changes do not trigger runtime sync.

## Sync Completion Rule

- A portable skill or managed-rule optimization remains **incomplete** until every declared required runtime (`codex`, `pi`, `antigravity-cli`, `grok-cli`) passes synchronization, validation, discovery, parity, and final Review via `scripts/validate_cross_cli_sync.py`.
- `not-applicable` is valid only for an uninstalled, unsupported, or explicitly excluded non-`codex` target (`--exclude-target`) with Codex owner, reason, evidence, and resume condition; failure or staleness is always `BLOCKED`.
- **Forbidden Sensitive Data**: Never sync credentials, **auth**, tokens, sessions, history, logs, caches, model/settings files, hooks, MCP **secrets**, CLI binaries, `.env`, or private keys—all native runtime config outside managed blocks remains **excluded**. Diagnostics report only path and category, never secret values.

## Runtime Surfaces & Canonical Bindings

| Target | Skill Root | Global Rule File (canonical binding) |
|---|---|---|
| `codex` | `${CODEX_HOME:-$HOME/.codex}/skills` | `${CODEX_HOME:-$HOME/.codex}/AGENTS.md` |
| `pi` | `${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/skills` | `${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/APPEND_SYSTEM.md` |
| `antigravity-cli` | `${ANTIGRAVITY_CLI_HOME:-$HOME/.gemini/antigravity-cli}/skills` | `$HOME/.gemini/GEMINI.md` |
| `grok-cli` | `${GROK_HOME:-$HOME/.grok}/skills` | `${GROK_HOME:-$HOME/.grok}/AGENTS.md` |

## Scope-Bound Plan Mode (Schema v2)

`plan` defaults to schema v1 (full manifest + managed rule). Passing one or more selectors switches to schema v2 (valid for `managed_rules.version` in `{6, 7, 8}` in exact order `codex`, `pi`, `antigravity-cli`, `grok-cli`):

```text
--select-file <skill-name>:<portable-relative-path>   # repeatable
--select-managed-rule
--exclude-target <pi|antigravity-cli|grok-cli>        # requires --exclude-reason/--exclude-evidence/--exclude-resume
```

Unselected manifest files and unselected managed rules become `assertions` (verified at canonical parity pre-apply without being mutated). Only bytes inside the single versioned managed-rule marker block may change; native CLI rules outside it stay byte-identical.

## Safe Sync & Checklist Sequence

1. **Pre-Sync Gate**: Source repo passes `quick_validate.py`, dual-parser `scripts/validate_core_gates.py`, `scripts/validate_distribution.py`, tests, and Implementation Review `PASS`; audit sources for forbidden secrets/private paths.
2. **Plan & Review**: Generate path/hash-only plan (`scripts/validate_cross_cli_sync.py plan ...`) and inspect plan digest + target pre-states.
3. **Transactional Apply (One Target at a Time)**: Apply each required target with mode `0600` backup & durable receipt stored outside every skill discovery root; failure restores that target's verified preimage and stops before later targets.
4. **Post-Sync Verification & Discovery**:
   - Run `scripts/validate_cross_cli_sync.py verify-all`, `quick_validate.py`, and each synced target's `scripts/validate_core_gates.py <target_root>`.
   - **Pi**: deterministic root/closure checks never invoke Pi unless an isolated temp-HOME read-only probe is explicitly requested.
   - **Antigravity CLI**: deterministic root, closure, and validator checks (when active).
   - **Grok CLI**: deterministic checks plus `grok inspect --json` path verification (`0600` temp output removed immediately).
   - When a Major change removes files from `cross-cli-portable-manifest.json`, execute the explicitly approved reversible stale-file quarantine into `/tmp/.../quarantined-runtime-stale/<target>/` **before** `plan`/`apply` so no stale-file violation window occurs, then confirm per-target file counts & `validate_core_gates.py` exit `0`.
5. **Final Review & Cleanup**: Complete independent Final Review (`CCG-007`), then clean temporary backups once rollback is no longer needed.
