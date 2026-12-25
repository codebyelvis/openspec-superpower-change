# Tasks: <change-id>

## 1. Proposal and contract

- [ ] 1.1 Validate affected specs and active changes
- [ ] 1.2 Write or update spec deltas and Four Hard Anchors in `design.md`
- [ ] 1.3 Pass `openspec validate <change-id> --strict` and independent Proposal Review `PASS`

## 2. Implementation (Strictly Post-Approval)

- [ ] 2.1 Execute `Single Cohesive Batch` strictly inside Anchor 1 allowed scope
- [ ] 2.2 Record inline RED-to-GREEN proof for behavioral or validator fixes

## 3. Verification and closeout

- [ ] 3.1 Run all Anchor 4 verification commands and record fresh outputs/counts
- [ ] 3.2 Run independent read-only Implementation Review (`PASS`); fix, re-verify, and re-review any actionable findings
- [ ] 3.3 Run required cross-CLI runtime sync (if portable files changed) and independent read-only Final Review (`PASS`)
- [ ] 3.4 Reconcile `tasks.md`, archive via `openspec archive <change-id>`, and pass `openspec validate --specs --strict`
- [ ] 3.5 Record residual risks and explicit Git state in the completion report
