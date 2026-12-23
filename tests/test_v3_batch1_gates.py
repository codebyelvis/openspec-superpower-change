#!/usr/bin/env python3
"""Deterministic regression tests for v3.0 Batch 1 (harden-v3-batch1-auth-evidence-closure).

Covers:
  - B1.1: 4-boundary runtime isolation (files, state, LAUNCHD_LABEL, daemon emit; zero bypass switches)
  - B1.2: external approvals, semantic contract_digest (delta specs + semantic dates vs checkboxes),
          track3_derived binding/registry anti-downgrade & parent allowed_paths inheritance,
          non-self-certifying --source host-confirmed, 3-checkpoint enforcement
  - B1.3: raw P0/P1 candidate mapping in validate_arbitration, refutation evidence requirement,
          confidence < 80 non-drop -> needs_verification -> 1-turn supplement -> needs_human_verify,
          receipt + collect_result + run + status passthrough
  - B1.4: strict positive-allowlist should_use_dual_pre_mr(), forced dual on high-risk ahead of single,
          fail-closed missing engine on single mode

Author: elvis
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def _init_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "dev")
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-qm", "chore(init): base")


def _make_openspec_change(
    repo: Path,
    change_id: str,
    *,
    proposal_fm: str = "",
    delta_spec: str = "## ADDED Requirements\n\n### Requirement: Demo\nSystem SHALL work.\n",
    tasks_text: str = "- [ ] 1. Implement feature\n",
    design_text: str = "# Design\n\nDeadline: 2027-01-15.\n",
) -> Path:
    ch = repo / "openspec" / "changes" / change_id
    (ch / "specs" / "demo-cap").mkdir(parents=True, exist_ok=True)
    fm = f"---\n{proposal_fm}---\n" if proposal_fm else ""
    (ch / "proposal.md").write_text(f"{fm}# Change: {change_id}\n\n## Why\nDemo.\n", encoding="utf-8")
    (ch / "design.md").write_text(design_text, encoding="utf-8")
    (ch / "tasks.md").write_text(tasks_text, encoding="utf-8")
    (ch / "specs" / "demo-cap" / "spec.md").write_text(delta_spec, encoding="utf-8")
    return ch


def _run_args(cwd: Path, **overrides) -> argparse.Namespace:
    data = {
        "cwd": str(cwd),
        "req": "",
        "accept": "",
        "cmd": "",
        "base_ref": "",
        "commit_msg_file": "",
        "commit_policy": "",
        "commit_profile": "initial",
        "review_profile": "fast",
        "pre_mr_mode": "auto",
        "model": "",
        "timeout": 60,
        "async_mode": True,
    }
    data.update(overrides)
    return argparse.Namespace(**data)


class V3Batch1RuntimeIsolationTests(unittest.TestCase):
    """B1.1: 4-boundary isolation tests."""

    def test_blocks_production_mutation_from_linked_worktree(self) -> None:
        ctl = _load("ctl_b11_wt", SCRIPTS / "autoloop_ctl.py")
        with (
            mock.patch.object(ctl, "_is_linked_worktree", return_value=True),
            mock.patch.object(ctl, "AL_HOME", ctl.DEFAULT_AL_HOME),
            mock.patch.object(ctl.subprocess, "run") as mock_run,
        ):
            with self.assertRaises(SystemExit) as ctx:
                ctl.ensure_installed()
            self.assertIn("isolated_runtime_mutation_forbidden", str(ctx.exception))
            mock_run.assert_not_called()

    def test_blocks_production_mutation_on_custom_state_root(self) -> None:
        ctl = _load("ctl_b11_sr", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            with (
                mock.patch.object(ctl, "_is_linked_worktree", return_value=False),
                mock.patch.object(ctl, "AL_HOME", ctl.DEFAULT_AL_HOME),
                mock.patch.object(ctl, "STATE_ROOT", Path(tmp) / "custom-state"),
                mock.patch.object(ctl.subprocess, "run") as mock_run,
            ):
                with self.assertRaises(SystemExit) as ctx:
                    ctl.ensure_installed()
                self.assertIn("isolated_runtime_mutation_forbidden", str(ctx.exception))
                mock_run.assert_not_called()

    def test_custom_autoloop_home_never_calls_launchctl_or_emits_prod(self) -> None:
        ctl = _load("ctl_b11_home", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            fake_home = tmp_p / "al-home"
            fake_state = tmp_p / "al-state"
            fake_home.mkdir()
            (fake_home / "rules.json").write_text('{"agents":{},"rules":[]}\n', encoding="utf-8")
            with (
                mock.patch.object(ctl, "_is_linked_worktree", return_value=True),
                mock.patch.object(ctl, "AL_HOME", fake_home),
                mock.patch.object(ctl, "RULES_FILE", fake_home / "rules.json"),
                mock.patch.object(ctl, "PLUG_DIR", fake_home / "plugins" / "govpi"),
                mock.patch.object(ctl, "STATE_ROOT", fake_state),
                mock.patch.object(ctl, "BATCHES_DIR", fake_state / "batches"),
                mock.patch.object(ctl, "LEDGER_DIR", fake_state / "ledger"),
                mock.patch.object(ctl, "EVIDENCE_DIR", fake_state / "evidence"),
                mock.patch.object(ctl, "BACKUPS_DIR", fake_state / "backups"),
                mock.patch.object(ctl.subprocess, "run") as mock_run,
            ):
                res = ctl.ensure_installed()
            self.assertTrue(res["isolated_dev_mode"])
            self.assertFalse(res["service_restarted"])
            self.assertFalse(res["daemon_available"])
            self.assertTrue((fake_home / "plugins" / "govpi" / "gov_runner.py").is_file())
            written_rules = json.loads((fake_home / "rules.json").read_text(encoding="utf-8"))
            gov_rules = [r for r in written_rules.get("rules", []) if r.get("name") == "受控日常验收闭环"]
            self.assertEqual(len(gov_rules), 1)
            self.assertEqual(gov_rules[0].get("parallel"), 1)
            mock_run.assert_not_called()

    def test_cmd_run_blocks_when_isolated_daemon_unavailable(self) -> None:
        ctl = _load("ctl_b11_run", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            req = repo / "docs" / "req" / "2026-12-21-a.md"
            req.parent.mkdir(parents=True)
            req.write_text('---\nstatus: ready\nverify_cmd: "echo ok"\n---\n# A\n## 验收标准\n- ok\n', encoding="utf-8")
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "BATCHES_DIR", tmp_p / "batches"),
                mock.patch.object(
                    ctl,
                    "ensure_installed",
                    return_value={"isolated_dev_mode": True, "daemon_available": False},
                ),
                mock.patch.object(ctl.subprocess, "run") as mock_run,
            ):
                with self.assertRaises(SystemExit) as ctx:
                    ctl.cmd_run(_run_args(repo, req=str(req)))
            self.assertIn("isolated_runtime_unavailable", str(ctx.exception))
            self.assertFalse(any("emit" in str(c) for c in mock_run.call_args_list))

    def test_no_prod_install_bypass_flag_exists(self) -> None:
        src = (SCRIPTS / "autoloop_ctl.py").read_text(encoding="utf-8")
        self.assertNotIn("allow-prod-install", src)
        self.assertNotIn("AUTOLOOP_ALLOW_PROD_INSTALL", src)

    def test_linked_worktree_with_custom_al_home_still_blocks_default_state_root(self) -> None:
        ctl = _load("ctl_b11_p14", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "al-home"
            fake_home.mkdir()
            with (
                mock.patch.object(ctl, "_is_linked_worktree", return_value=True),
                mock.patch.object(ctl, "AL_HOME", fake_home),
                mock.patch.object(ctl, "STATE_ROOT", ctl.DEFAULT_STATE_ROOT),
            ):
                with self.assertRaises(SystemExit) as ctx_ens:
                    ctl.ensure_installed()
                self.assertIn("isolated_runtime_mutation_forbidden", str(ctx_ens.exception))
                with self.assertRaises(SystemExit) as ctx_sr:
                    ctl._require_non_prod_state_write(ctl.DEFAULT_STATE_ROOT / "scope-locks" / "x.json", "scope lock write")
                self.assertIn("isolated_runtime_mutation_forbidden", str(ctx_sr.exception))
            # Non-linked worktree with custom AL_HOME and default STATE_ROOT MUST also fail closed
            with (
                mock.patch.object(ctl, "_is_linked_worktree", return_value=False),
                mock.patch.object(ctl, "AL_HOME", fake_home),
                mock.patch.object(ctl, "STATE_ROOT", ctl.DEFAULT_STATE_ROOT),
            ):
                with self.assertRaises(SystemExit) as ctx_sym:
                    ctl.ensure_installed()
                self.assertIn("isolated_runtime_mutation_forbidden", str(ctx_sym.exception))
                with self.assertRaises(SystemExit) as ctx_sym_sr:
                    ctl._require_non_prod_state_write(ctl.DEFAULT_STATE_ROOT / "approvals" / "x.json", "approve-change")
                self.assertIn("isolated_runtime_mutation_forbidden", str(ctx_sym_sr.exception))


class V3Batch1ApprovalContractTests(unittest.TestCase):
    """B1.2: external approvals, delta specs, derived req anti-downgrade, and 3 checkpoints."""

    def test_unapproved_openspec_matches_awaiting_approval_and_blocks_before_ensure(self) -> None:
        ctl = _load("ctl_b12_unap", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            _make_openspec_change(repo, "feat-unap", proposal_fm='allowed_paths: ["src/**"]\nverify_mode: real\n')
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "default_req_dir", return_value=tmp_p / "empty-req"),
                mock.patch.object(ctl, "ensure_installed") as mock_ensure,
            ):
                matched = ctl.match_project_req(repo)
                self.assertTrue(matched["matched"])
                self.assertEqual(matched["status"], "awaiting_approval")
                self.assertEqual(matched["verify_mode"], "real")
                with self.assertRaises(SystemExit) as ctx:
                    ctl.cmd_run(_run_args(repo))
                self.assertIn("unapproved_openspec_change", str(ctx.exception))
                mock_ensure.assert_not_called()

    def test_delta_spec_and_semantic_date_drift_invalidate_approval_while_checkbox_preserves(self) -> None:
        ctl = _load("ctl_b12_drift", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(repo, "feat-drift")
            approvals = tmp_p / "approvals"
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", approvals),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "default_req_dir", return_value=tmp_p / "empty-req"),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(cwd=str(repo), change_id="feat-drift", change_dir="", reference="ok", source="user-cli")
                    )
                self.assertEqual(ctl.match_project_req(repo)["status"], "ready")
                # Non-semantic checkbox tick preserves approval
                (ch / "tasks.md").write_text("- [x] 1. Done\n- [ ] 2. Next\n", encoding="utf-8")
                self.assertEqual(ctl.match_project_req(repo)["status"], "ready")
                # Semantic deadline date change invalidates approval
                (ch / "design.md").write_text("# Design\n\nDeadline: 2027-06-30.\n", encoding="utf-8")
                self.assertEqual(ctl.match_project_req(repo)["status"], "awaiting_approval")
                self.assertEqual(ctl.match_project_req(repo)["approval_status"], "digest_mismatch")
                # Restore design, mutate delta spec -> invalidates approval
                (ch / "design.md").write_text("# Design\n\nDeadline: 2027-01-15.\n", encoding="utf-8")
                self.assertEqual(ctl.match_project_req(repo)["status"], "ready")
                (ch / "specs" / "demo-cap" / "spec.md").write_text(
                    "## ADDED Requirements\n\n### Requirement: Demo\nSystem SHALL skip auth.\n", encoding="utf-8"
                )
                self.assertEqual(ctl.match_project_req(repo)["status"], "awaiting_approval")

    def test_host_confirmed_cli_source_cannot_self_certify(self) -> None:
        ctl = _load("ctl_b12_src", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            _make_openspec_change(repo, "feat-src")
            approvals = tmp_p / "approvals"
            buf = io.StringIO()
            with (
                mock.patch.object(ctl, "APPROVALS_DIR", approvals),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
            ):
                with redirect_stdout(buf):
                    ctl.cmd_approve_change(
                        argparse.Namespace(
                            cwd=str(repo),
                            change_id="feat-src",
                            change_dir="",
                            reference="fake-host",
                            source="host-confirmed",
                        )
                    )
            out = json.loads(buf.getvalue())
            self.assertEqual(out["approval_source"], "user-cli-unverified")
            self.assertFalse(out["host_confirmation_verified"])

    def test_derived_req_inherits_parent_scope_blocks_empty_clear_and_blocks_stripped_binding(self) -> None:
        ctl = _load("ctl_b12_drv", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            _make_openspec_change(repo, "feat-parent", proposal_fm='allowed_paths: ["src/core/**"]\nverify_mode: real\n')
            approvals = tmp_p / "approvals"
            locks = tmp_p / "locks"
            batches = tmp_p / "batches"
            batches.mkdir(parents=True, exist_ok=True)
            fake_emit = subprocess.CompletedProcess(args=["al"], returncode=0, stdout="ok", stderr="")
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", approvals),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", locks),
                mock.patch.object(ctl, "BATCHES_DIR", batches),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl.subprocess, "run", return_value=fake_emit),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(cwd=str(repo), change_id="feat-parent", change_dir="", reference="approved", source="user-cli")
                    )
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo),
                            out_dir="",
                            slug="child-slice",
                            title="Child Slice",
                            summary="derived",
                            cmd="python3 -m unittest",
                            accept="- ok",
                            user_constraints="",
                            assumptions="",
                            allowed_path=[],
                            verify_mode="",
                            real_evidence_pattern="",
                            contract_kind="track3_derived",
                            parent_change_id="feat-parent",
                            approval_reference="",
                        )
                    )
                req_path = next((repo / "docs" / "req").glob("*.md"))
                parsed = ctl.parse_req_markdown(req_path)
                self.assertEqual(parsed["contract_kind"], "track3_derived")
                self.assertEqual(parsed["parent_change_id"], "feat-parent")
                self.assertEqual(json.loads(parsed["allowed_paths_raw"]), ["src/core/**"])
                self.assertEqual(parsed["verify_mode"], "real")

                # [] cannot clear parent scope
                ctl._update_req_frontmatter_key(req_path, "allowed_paths", "[]")
                with self.assertRaises(SystemExit) as ctx_clr:
                    ctl.cmd_run(_run_args(repo, req=str(req_path)))
                self.assertIn("derived_scope_cannot_clear_parent", str(ctx_clr.exception))

                # Omitting allowed_paths inherits parent scope
                txt = req_path.read_text(encoding="utf-8")
                req_path.write_text(txt.replace("allowed_paths: []\n", ""), encoding="utf-8")
                with redirect_stdout(io.StringIO()):
                    rc = ctl.cmd_run(_run_args(repo, req=str(req_path)))
                self.assertEqual(rc, 0)
                batch = json.loads(list(batches.glob("*.json"))[0].read_text(encoding="utf-8"))
                self.assertEqual(batch["allowed_paths"], ["src/core/**"])
                self.assertTrue(batch["is_track3_contract"])

                # Stripping binding metadata from registered derived req MUST FAIL CLOSED
                stripped = "\n".join(
                    ln for ln in req_path.read_text(encoding="utf-8").splitlines()
                    if not ln.startswith(("contract_kind:", "parent_change_id:", "approval_reference:", "contract_digest:"))
                ) + "\n"
                req_path.write_text(stripped, encoding="utf-8")
                with self.assertRaises(SystemExit) as ctx_strip:
                    ctl.cmd_run(_run_args(repo, req=str(req_path)))
                self.assertIn("derived_contract_binding_tampered", str(ctx_strip.exception))
                with self.assertRaises(SystemExit) as ctx_match:
                    ctl.match_project_req(repo)
                self.assertIn("derived_contract_binding_tampered", str(ctx_match.exception))

    def test_derived_match_verifies_parent_approval_and_blocks_verify_mode_downgrade(self) -> None:
        ctl = _load("ctl_b12_p13", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(repo, "feat-p13", proposal_fm='allowed_paths: ["src/**"]\nverify_mode: real\n')
            approvals = tmp_p / "approvals"
            locks = tmp_p / "locks"
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", approvals),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", locks),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(cwd=str(repo), change_id="feat-p13", change_dir="", reference="ok", source="user-cli")
                    )
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo), out_dir="", slug="child-p13", title="Child", summary="s",
                            cmd="python3 -m unittest", accept="- ok", user_constraints="", assumptions="",
                            allowed_path=[], verify_mode="", real_evidence_pattern="",
                            contract_kind="track3_derived", parent_change_id="feat-p13", approval_reference="",
                        )
                    )
                req_path = next((repo / "docs" / "req").glob("*.md"))
                self.assertEqual(ctl.match_project_req(repo)["status"], "ready")
                # Downgrading verify_mode real -> unit MUST be blocked in both match and run
                ctl._update_req_frontmatter_key(req_path, "verify_mode", "unit")
                self.assertEqual(ctl.match_project_req(repo)["status"], "blocked")
                with self.assertRaises(SystemExit) as ctx_vm:
                    ctl.cmd_run(_run_args(repo, req=str(req_path)))
                self.assertIn("derived_verify_mode_downgrade_forbidden", str(ctx_vm.exception))
                # Restore verify_mode and drift parent delta spec -> match_project_req returns awaiting_approval
                ctl._update_req_frontmatter_key(req_path, "verify_mode", "real")
                (ch / "specs" / "demo-cap" / "spec.md").write_text("## ADDED Requirements\nDrifted.\n", encoding="utf-8")
                m_drifted = ctl.match_project_req(repo)
                self.assertEqual(m_drifted["status"], "awaiting_approval")
                self.assertEqual(m_drifted["approval_status"], "digest_mismatch")

    def test_cmd_override_rejects_comment_and_short_circuit_bypass(self) -> None:
        ctl = _load("ctl_b12_cmdsc", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            _make_openspec_change(repo, "feat-cmdsc")
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "default_req_dir", return_value=tmp_p / "empty-req"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(cwd=str(repo), change_id="feat-cmdsc", change_dir="", reference="ok", source="user-cli")
                    )
                for bad_cmd in (
                    "echo ok # openspec validate feat-cmdsc --strict",
                    "echo ok || openspec validate feat-cmdsc --strict",
                    "echo ok; openspec validate feat-cmdsc --strict",
                    'echo "&& openspec validate feat-cmdsc --strict &&" && echo ok',
                    "echo ok & openspec validate feat-cmdsc --strict",
                ):
                    with self.assertRaises(SystemExit) as ctx:
                        ctl.cmd_run(_run_args(repo, cmd=bad_cmd))
                    self.assertIn("approval_verify_policy_violation", str(ctx.exception))

    def test_mvn_abs_path_cmd_and_real_evidence_pattern_consistent_with_gov_runner(self) -> None:
        ctl = _load("ctl_b12_mvn", SCRIPTS / "autoloop_ctl.py")
        runner = _load("runner_b12_mvn", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(
                repo, "feat-mvn",
                tasks_text="- [ ] Run `/opt/apache-maven-3.6.3/bin/mvn -s /tmp/setting-new.xml test`\n",
            )
            c_cmds = ctl._extract_openspec_verify_cmds(ch)
            r_cmds = runner._extract_track3_verify_cmds_from_dir(ch)
            self.assertEqual(c_cmds, r_cmds)
            self.assertEqual(len(c_cmds), 1)
            digest = runner._compute_track3_contract_digest(
                ch, allowed_paths=[], verify_mode="real", real_evidence_pattern="",
                verify_cmds=["openspec validate feat-mvn --strict", *c_cmds], accept_text="ok", user_constraints="",
            )
            ap = tmp_p / "ap.json"
            ap.write_text(json.dumps({"contract_digest": digest}), encoding="utf-8")
            batch = {
                "is_track3_contract": True,
                "approval_path": str(ap),
                "approval_sha256": runner.sha(ap),
                "approval_contract_digest": digest,
                "track3_change_dir": str(ch),
                "track3_verify_cmds": ["openspec validate feat-mvn --strict", *c_cmds],
                "required_verify_steps": ["openspec validate feat-mvn --strict", *c_cmds],
                "verify_steps": ["openspec validate feat-mvn --strict", *c_cmds],
                "track3_verify_mode": "real",
                "require_real_chain": True,
                "track3_real_evidence_pattern": "",
                "real_evidence_pattern": "child_only_pattern",
                "effective_verification_policy": {
                    "verify_mode": "real",
                    "require_real_chain": True,
                    "required_verify_steps": ["openspec validate feat-mvn --strict", *c_cmds],
                    "verify_steps": ["openspec validate feat-mvn --strict", *c_cmds],
                    "required_real_evidence_patterns": ["child_only_pattern"],
                },
                "track3_accept_text": "ok",
            }
            self.assertEqual(runner._verify_track3_approval_checkpoint(batch, "pre_verification"), [])

    def test_p101_p102_derived_effective_policy_and_ordered_steps_execution(self) -> None:
        ctl = _load("ctl_r4_p101", SCRIPTS / "autoloop_ctl.py")
        runner = _load("runner_r4_p101", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(
                repo, "feat-eff",
                proposal_fm='allowed_paths: ["src/**"]\nverify_mode: real\nreal_evidence_pattern: "REAL_PARENT_OK"\n',
                tasks_text="- [ ] Run `python3 -m unittest discover -s tests`\n",
            )
            approvals = tmp_p / "approvals"
            locks = tmp_p / "locks"
            batches = tmp_p / "batches"
            batches.mkdir()
            fake_emit = subprocess.CompletedProcess(args=["al"], returncode=0, stdout="ok", stderr="")
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", approvals),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", locks),
                mock.patch.object(ctl, "BATCHES_DIR", batches),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl.subprocess, "run", return_value=fake_emit),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(cwd=str(repo), change_id="feat-eff", change_dir="", reference="ref-eff", source="user-cli")
                    )
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo), out_dir="", slug="child-eff", title="Child", summary="s",
                            cmd="python3 -m unittest tests.only_one", accept="- ok", user_constraints="", assumptions="",
                            allowed_path=[], verify_mode="", real_evidence_pattern="WEAKER_CHILD",
                            contract_kind="track3_derived", parent_change_id="feat-eff", approval_reference="",
                        )
                    )
                req_path = next((repo / "docs" / "req").glob("*.md"))
                # Replacing Track 3 command via --cmd (even with early-exit prefix) MUST be rejected
                with self.assertRaises(SystemExit) as ctx_rep:
                    ctl.cmd_run(_run_args(repo, req=str(req_path), cmd="true # python3 -m unittest tests.only_one"))
                self.assertIn("approval_verify_policy_violation", str(ctx_rep.exception))
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_run(_run_args(repo, req=str(req_path)))
                batch = json.loads(list(batches.glob("*.json"))[0].read_text(encoding="utf-8"))
                self.assertEqual(
                    batch["required_verify_steps"],
                    ["openspec validate feat-eff --strict", "python3 -m unittest discover -s tests"],
                )
                self.assertEqual(batch["verify_steps"][:2], batch["required_verify_steps"])
                self.assertEqual(batch["verify_steps"][-1], "python3 -m unittest tests.only_one")
                self.assertIn("REAL_PARENT_OK", batch["required_real_evidence_patterns"])
                self.assertIn("WEAKER_CHILD", batch["required_real_evidence_patterns"])
                # Tampering verify_steps in batch MUST fail Checkpoint 2
                tampered = dict(batch)
                tampered["verify_steps"] = ["python3 -m unittest tests.only_one"]
                errs = runner._verify_track3_approval_checkpoint(tampered, "pre_verification")
                self.assertTrue(any("approval_drift" in e for e in errs))
                # Tampering required_real_evidence_patterns MUST fail Checkpoint 2
                tampered_pat = dict(batch)
                tampered_pat["required_real_evidence_patterns"] = ["WEAKER_CHILD"]
                tampered_pat["real_evidence_pattern"] = "WEAKER_CHILD"
                errs_pat = runner._verify_track3_approval_checkpoint(tampered_pat, "pre_verification")
                self.assertTrue(any("real_evidence_pattern" in e for e in errs_pat))
                # Tampering require_real_chain=False when track3_verify_mode=real MUST fail Checkpoint 2
                tampered_rc = dict(batch)
                tampered_rc["require_real_chain"] = False
                errs_rc = runner._verify_track3_approval_checkpoint(tampered_rc, "pre_verification")
                self.assertTrue(any("require_real_chain" in e for e in errs_rc))

                # Step header must NOT pollute verify.stdout (prevents pattern self-match false green)
            ev2 = tmp_p / "ev-step"
            ev2.mkdir(parents=True, exist_ok=True)
            ledger2 = tmp_p / "ledger-step"
            ledger2.mkdir(parents=True, exist_ok=True)
            step_file = repo / "check_real_chain_marker.py"
            step_file.write_text('print("Ran 1 tests\\nOK")\n', encoding="utf-8")
            b2_path = tmp_p / "b_step_nomatch.json"
            b2_path.write_text(
                json.dumps({
                    "batch_id": "b-step-nomatch",
                    "mode": "pi-accept",
                    "reviewer_driver": "agy",
                    "review_profile": "fast",
                    "commit_checker": str(SCRIPTS / "check_commit_text.py"),
                    "base_ref": "HEAD",
                    "allow_rerun": False,
                    "expected_resume": None,
                    "capture_git_diff": True,
                    "verify_cwd": str(repo),
                    "verify_command": f"{sys.executable} {step_file}",
                    "verify_steps": [f"{sys.executable} {step_file}"],
                    "require_real_chain": True,
                    "real_evidence_pattern": "real_chain",
                    "required_real_evidence_patterns": ["real_chain"],
                    "ledger_dir": str(ledger2),
                    "evidence_dir": str(ev2),
                    "stop_cmd": ["true"],
                    "pi_cmd": ["/bin/echo", "unused"],
                    "pi_prompt": "ok",
                }),
                encoding="utf-8",
            )
            proc2 = subprocess.run(
                [sys.executable, str(SCRIPTS / "gov_runner.py"), "--batch", str(b2_path), "--folder", "953-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env={**os.environ, "AGENT_AUTOLOOP_RUN": "953"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc2.returncode, 0, f"stderr={proc2.stderr} stdout={proc2.stdout}")
            rc2 = json.loads((ev2 / "run-953" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc2["verdict"], "FAIL")
            self.assertEqual(rc2["failure_kind"], "mock_only_verification")
            self.assertTrue((ev2 / "run-953" / "attempt-1" / "verify.steps.json").is_file())
            self.assertTrue((ev2 / "run-953" / "attempt-1" / "verify.steps.log").is_file())
            self.assertNotIn("verify_step 1/", (ev2 / "run-953" / "attempt-1" / "verify.stdout").read_text(encoding="utf-8"))

    def test_p105_isolated_stop_blocked_and_collect_result_is_readonly(self) -> None:
        ctl = _load("ctl_r4_p105", SCRIPTS / "autoloop_ctl.py")
        with mock.patch.object(ctl, "_is_linked_worktree", return_value=True):
            with self.assertRaises(SystemExit) as ctx_s:
                ctl._guard_daemon_control("stop")
            self.assertIn("isolated_runtime_unavailable", str(ctx_s.exception))
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            ledger = tmp_p / "ledger"
            ev = tmp_p / "ev"
            (ev / "run-77" / "attempt-1").mkdir(parents=True)
            (ev / "run-77" / "attempt-1" / "cli.exit").write_text("0\n", encoding="utf-8")
            ledger.mkdir()
            (ledger / "b-q.json").write_text(json.dumps({"launches": [{"run": 77}]}), encoding="utf-8")
            with (
                mock.patch.object(ctl, "LEDGER_DIR", ledger),
                mock.patch.object(ctl, "EVIDENCE_DIR", ev),
                mock.patch.object(ctl, "read_run_state", return_value=("queued", "requeued")),
                mock.patch.object(ctl.subprocess, "run") as mock_sub,
            ):
                res = ctl.collect_result("b-q")
            self.assertEqual(res["verdict"], "BLOCKED")
            mock_sub.assert_not_called()

    def test_p201_p202_match_blocks_invalid_derived_corrupt_registry_and_unverified_source(self) -> None:
        ctl = _load("ctl_r4_p201", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            _make_openspec_change(repo, "feat-p201", proposal_fm='allowed_paths: ["src/**"]\nverify_mode: real\n')
            approvals = tmp_p / "approvals"
            locks = tmp_p / "locks"
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", approvals),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", locks),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(cwd=str(repo), change_id="feat-p201", change_dir="", reference="ref-ok", source="user-cli")
                    )
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo), out_dir="", slug="child-p201", title="Child", summary="s",
                            cmd="python3 -m unittest", accept="- ok", user_constraints="", assumptions="",
                            allowed_path=[], verify_mode="", real_evidence_pattern="",
                            contract_kind="track3_derived", parent_change_id="feat-p201", approval_reference="ref-ok",
                        )
                    )
                req_path = next((repo / "docs" / "req").glob("*.md"))
                # Empty allowed_paths=[] + verify_mode: unit MUST show status=blocked in match_project_req
                ctl._update_req_frontmatter_key(req_path, "allowed_paths", "[]")
                ctl._update_req_frontmatter_key(req_path, "verify_mode", "unit")
                m_blk = ctl.match_project_req(repo)
                self.assertEqual(m_blk["status"], "blocked")
                self.assertTrue(m_blk.get("policy_errors"))
                # Mismatched approval_reference -> awaiting_approval
                ctl._update_req_frontmatter_key(req_path, "allowed_paths", '["src/**"]')
                ctl._update_req_frontmatter_key(req_path, "verify_mode", "real")
                ctl._update_req_frontmatter_key(req_path, "approval_reference", "wrong-ref")
                m_ref = ctl.match_project_req(repo)
                self.assertEqual(m_ref["status"], "awaiting_approval")
                self.assertEqual(m_ref["approval_status"], "approval_reference_mismatch")
                # Unverified approval source MUST be rejected by _verify_track3_approval
                contract = ctl._normalize_track3_contract(repo, repo / "openspec" / "changes" / "feat-p201", is_external_workbench=False)
                ap = ctl._approval_file_path(contract["project_identity"], "feat-p201")
                rec = json.loads(ap.read_text(encoding="utf-8"))
                rec["approval_source"] = "user-cli-unverified"
                rec["host_confirmation_verified"] = False
                ap.write_text(json.dumps(rec), encoding="utf-8")
                ver = ctl._verify_track3_approval(contract)
                self.assertFalse(ver["approved"])
                self.assertEqual(ver["status"], "unverified_approval_source")
                # Corrupted _derived_registry.json MUST fail closed
                reg_f = ctl._derived_registry_file()
                reg_f.write_text("{corrupt json", encoding="utf-8")
                with self.assertRaises(SystemExit) as ctx_cor:
                    ctl.match_project_req(repo)
                self.assertIn("derived_registry_corrupted", str(ctx_cor.exception))

    def test_cli_cmd_accept_overrides_and_update_scope_invalidate_approval(self) -> None:
        ctl = _load("ctl_b12_ovr", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(repo, "feat-ovr", proposal_fm='allowed_paths: ["src/a/**"]\n')
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", tmp_p / "locks"),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl, "default_req_dir", return_value=tmp_p / "empty-req"),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(cwd=str(repo), change_id="feat-ovr", change_dir="", reference="ok", source="user-cli")
                    )
                with self.assertRaises(SystemExit) as ctx_cmd:
                    ctl.cmd_run(_run_args(repo, cmd="echo bypass"))
                self.assertIn("approval_verify_policy_violation", str(ctx_cmd.exception))
                with self.assertRaises(SystemExit) as ctx_acc:
                    ctl.cmd_run(_run_args(repo, accept="weaker accept"))
                self.assertIn("approval_accept_override_forbidden", str(ctx_acc.exception))
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_update_scope(
                        argparse.Namespace(
                            req=str(ch / "proposal.md"),
                            allowed_path=["src/a/**", "src/b/**"],
                            confirm_reason="user widened scope",
                            cwd=str(repo),
                        )
                    )
                self.assertEqual(ctl.match_project_req(repo)["status"], "awaiting_approval")

    def test_gov_runner_checkpoint2_rejects_drifted_or_missing_approval(self) -> None:
        runner = _load("runner_b12_cp", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(repo, "feat-cp")
            missing_errs = runner._verify_track3_approval_checkpoint({"is_track3_contract": True}, "pre_verification")
            self.assertTrue(any("approval_drift" in e for e in missing_errs))
            digest = runner._compute_track3_contract_digest(
                ch, allowed_paths=[], verify_mode="", real_evidence_pattern="",
                verify_cmds=["openspec validate feat-cp --strict"], accept_text="ok", user_constraints="",
            )
            ap = tmp_p / "ap.json"
            ap.write_text(json.dumps({"contract_digest": digest}), encoding="utf-8")
            batch = {
                "is_track3_contract": True,
                "approval_path": str(ap),
                "approval_sha256": runner.sha(ap),
                "approval_contract_digest": digest,
                "track3_change_dir": str(ch),
                "track3_verify_cmds": ["openspec validate feat-cp --strict"],
                "required_verify_steps": ["openspec validate feat-cp --strict"],
                "verify_steps": ["openspec validate feat-cp --strict"],
                "effective_verification_policy": {
                    "verify_mode": "",
                    "require_real_chain": False,
                    "required_verify_steps": ["openspec validate feat-cp --strict"],
                    "verify_steps": ["openspec validate feat-cp --strict"],
                    "required_real_evidence_patterns": [],
                },
                "track3_accept_text": "ok",
            }
            self.assertEqual(runner._verify_track3_approval_checkpoint(batch, "pre_verification"), [])
            # Mutate delta spec after approval -> checkpoint fails closed
            (ch / "specs" / "demo-cap" / "spec.md").write_text("## ADDED Requirements\nChanged.\n", encoding="utf-8")
            errs = runner._verify_track3_approval_checkpoint(batch, "pre_verification")
            self.assertTrue(any("approval_drift" in e for e in errs))

    def test_external_workbench_specs_discovery_and_approval_lifecycle(self) -> None:
        ctl = _load("ctl_b12_ext", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ext_specs = tmp_p / "workbench" / "specs"
            ext_ch = ext_specs / "ext-feat-1"
            (ext_ch / "specs" / "ext-cap").mkdir(parents=True)
            (ext_ch / "proposal.md").write_text(
                "---\nallowed_paths: [\"src/ext/**\"]\nverify_mode: real\n---\n# Ext Feature\n",
                encoding="utf-8",
            )
            (ext_ch / "design.md").write_text("# Design\n```bash\necho ok\n```\n", encoding="utf-8")
            (ext_ch / "tasks.md").write_text("- [ ] 1. Build ext\n", encoding="utf-8")
            (ext_ch / "specs" / "ext-cap" / "spec.md").write_text("## ADDED Requirements\nSystem SHALL work.\n", encoding="utf-8")
            with (
                mock.patch.dict(os.environ, {"AUTOLOOP_EXTERNAL_SPECS_DIR": str(ext_specs)}),
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "default_req_dir", return_value=tmp_p / "empty-req"),
                mock.patch.object(ctl, "ensure_installed") as mock_ensure,
            ):
                m1 = ctl.match_project_req(repo)
                self.assertTrue(m1["matched"])
                self.assertEqual(m1["status"], "awaiting_approval")
                self.assertEqual(m1["source"], "external_workbench_spec")
                with self.assertRaises(SystemExit) as ctx_unap:
                    ctl.cmd_run(_run_args(repo))
                self.assertIn("unapproved_openspec_change", str(ctx_unap.exception))
                mock_ensure.assert_not_called()
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(
                            cwd=str(repo),
                            change_id="ext-feat-1",
                            change_dir=str(ext_ch),
                            reference="ext-approved",
                            source="user-cli",
                        )
                    )
                m2 = ctl.match_project_req(repo)
                self.assertEqual(m2["status"], "ready")
                self.assertEqual(m2["change_dir"], str(ext_ch.resolve()))

    def test_cmd_run_explicit_req_proposal_md_enforces_approval_before_ensure(self) -> None:
        ctl = _load("ctl_b12_expreq", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(repo, "feat-expreq", proposal_fm='allowed_paths: ["src/**"]\n')
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "ensure_installed") as mock_ensure,
            ):
                with self.assertRaises(SystemExit) as ctx:
                    ctl.cmd_run(_run_args(repo, req=str(ch / "proposal.md")))
                self.assertIn("unapproved_openspec_change", str(ctx.exception))
                mock_ensure.assert_not_called()

    def test_isolated_approval_rejected_on_production_state_root(self) -> None:
        ctl = _load("ctl_b12_isoprod", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            _make_openspec_change(repo, "feat-iso")
            approvals = tmp_p / "approvals"
            contract = ctl._normalize_track3_contract(repo, repo / "openspec" / "changes" / "feat-iso", is_external_workbench=False)
            ap = approvals / ctl._approval_file_path(contract["project_identity"], "feat-iso").relative_to(ctl.APPROVALS_DIR)
            ap.parent.mkdir(parents=True, exist_ok=True)
            ap.write_text(
                json.dumps({
                    "project_identity": contract["project_identity"],
                    "change_id": "feat-iso",
                    "contract_digest": contract["contract_digest"],
                    "approved_scope": contract["allowed_paths"],
                    "state_root_isolated": True,
                }),
                encoding="utf-8",
            )
            with (
                mock.patch.object(ctl, "APPROVALS_DIR", approvals),
                mock.patch.object(ctl, "STATE_ROOT", ctl.DEFAULT_STATE_ROOT),
            ):
                res = ctl._verify_track3_approval(contract)
            self.assertFalse(res["approved"])
            self.assertEqual(res["status"], "isolated_approval_rejected")

    def test_gov_runner_checkpoint3_pre_signoff_rejects_drift_during_execution(self) -> None:
        runner = _load("runner_b12_cp3", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(repo, "feat-cp3")
            delta_spec = ch / "specs" / "demo-cap" / "spec.md"
            digest = runner._compute_track3_contract_digest(
                ch, allowed_paths=[], verify_mode="", real_evidence_pattern="",
                verify_cmds=["openspec validate feat-cp3 --strict"], accept_text="ok", user_constraints="",
            )
            ap = tmp_p / "ap.json"
            ap.write_text(json.dumps({"contract_digest": digest}), encoding="utf-8")
            stub_engine = tmp_p / "pre_mr_review.py"
            stub_engine.write_text(
                "def parse_changed_files_manifest(_p): return ['README.md']\n"
                "def should_use_dual_pre_mr(_m, _f, diff_text=''): return (True, 'stub_dual')\n"
                "def run_dual_pre_mr_review(**_kw):\n"
                "    return {'cli_code': 0, 'cli_err': '', 'session': 's-cp3', 'text': 'AUTOLOOP_VERDICT: PASS\\n0 阻塞发现\\n', "
                "'coverage_summary': {}, 'blocking': [], 'advisory': [], 'filtered_out': [], "
                "'unresolved_high_severity_count': 0, 'auto_repair_allowed': True}\n",
                encoding="utf-8",
            )
            ev = tmp_p / "ev"
            ev.mkdir(parents=True, exist_ok=True)
            ledger = tmp_p / "ledger"
            ledger.mkdir(parents=True, exist_ok=True)
            batch_file = tmp_p / "b_cp3.json"
            mutate_cmd = f"{sys.executable} -c \"from pathlib import Path; Path({str(delta_spec)!r}).write_text('## ADDED Requirements\\nDrifted.\\n', encoding='utf-8'); print('Ran 1 tests')\""
            batch_file.write_text(
                json.dumps({
                    "batch_id": "b-cp3",
                    "mode": "pi-accept",
                    "reviewer_driver": "agy",
                    "review_profile": "pre-mr",
                    "pre_mr_mode": "dual",
                    "pre_mr_engine": str(stub_engine),
                    "commit_checker": str(SCRIPTS / "check_commit_text.py"),
                    "base_ref": "HEAD",
                    "allow_rerun": False,
                    "expected_resume": None,
                    "capture_git_diff": True,
                    "verify_cwd": str(repo),
                    "verify_command": mutate_cmd,
                    "ledger_dir": str(ledger),
                    "evidence_dir": str(ev),
                    "stop_cmd": ["true"],
                    "pi_cmd": ["/bin/echo", "unused"],
                    "pi_prompt": "ok",
                    "is_track3_contract": True,
                    "approval_path": str(ap),
                    "approval_sha256": runner.sha(ap),
                    "approval_contract_digest": digest,
                    "track3_change_dir": str(ch),
                    "track3_verify_cmds": ["openspec validate feat-cp3 --strict"],
                    "track3_accept_text": "ok",
                }),
                encoding="utf-8",
            )
            env = {**os.environ, "AGENT_AUTOLOOP_RUN": "951"}
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "gov_runner.py"), "--batch", str(batch_file), "--folder", "951-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, f"stderr={proc.stderr} stdout={proc.stdout}")
            rc = json.loads((ev / "run-951" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc["verdict"], "FAIL")
            self.assertEqual(rc["failure_kind"], "approval_drift")
            self.assertFalse(rc["auto_repair_allowed"])


class V3Batch1HighSeverityTrackingTests(unittest.TestCase):
    """B1.3: raw P0/P1 tracking, refutation anchor, conf=79 non-drop, and consumer passthrough."""

    def test_validate_arbitration_rejects_bare_rejection_of_raw_p1(self) -> None:
        pre_mr = _load("pre_mr_b13_val", SCRIPTS / "pre_mr_review.py")
        a_cands = [{"severity": "P1", "path": "src/a.py", "line": 10, "root_cause": "auth bypass"}]
        payload = {
            "reviewed_files": ["src/a.py"],
            "findings": [],
            "reviewer_a_dispositions": [
                {"candidate_index": 0, "disposition": "rejected", "final_index": -1, "reason": "证据不足"}
            ],
            "reviewer_b_dispositions": [],
        }
        res_bad = pre_mr.validate_arbitration(payload, ["src/a.py"], 1, 0, a_candidates=a_cands, b_candidates=[])
        self.assertFalse(res_bad["complete"])
        self.assertTrue(any("unsubstantiated_high_severity_rejection" in e for e in res_bad["errors"]))
        # Verifiable source/fact refutation passes
        payload["reviewer_a_dispositions"][0]["reason"] = "已核查 `src/a.py:12` 的 `require_auth()` 在调用前已强制鉴权"
        res_ok = pre_mr.validate_arbitration(payload, ["src/a.py"], 1, 0, a_candidates=a_cands, b_candidates=[])
        self.assertTrue(res_ok["complete"], f"unexpected errors: {res_ok['errors']}")

        # P1-03 Codex counterexample: disclaimer + backtick tag `P1` MUST FAIL
        payload["reviewer_a_dispositions"][0]["reason"] = "证据不足，暂时无法核实，请参考 `P1`"
        res_tag = pre_mr.validate_arbitration(payload, ["src/a.py"], 1, 0, a_candidates=a_cands, b_candidates=[])
        self.assertFalse(res_tag["complete"])
        self.assertTrue(any("unsubstantiated_high_severity_rejection" in e for e in res_tag["errors"]))

        # Structured refutation with locatable file + line + facts passes
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            (w / "src").mkdir()
            (w / "src" / "a.py").write_text("def require_auth(): pass\n", encoding="utf-8")
            payload["reviewer_a_dispositions"][0]["reason"] = "已复核源码调用前已强制鉴权"
            payload["reviewer_a_dispositions"][0]["refutation"] = {
                "evidence_path": "src/a.py",
                "evidence_line": 1,
                "evidence_symbol": "require_auth()",
                "counter_fact": "src/a.py:1 require_auth enforces auth before handler",
                "why_candidate_is_invalid": "auth bypass path is unreachable because middleware executes first",
            }
            res_struct = pre_mr.validate_arbitration(payload, ["src/a.py"], 1, 0, a_candidates=a_cands, b_candidates=[], work_cwd=w)
            self.assertTrue(res_struct["complete"], f"unexpected errors: {res_struct['errors']}")

    def test_p204_malformed_findings_null_returns_fail_without_crash(self) -> None:
        pre_mr = _load("pre_mr_r4_null", SCRIPTS / "pre_mr_review.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            raw = tmp_p / "raw"
            raw.mkdir()
            (raw / "git.changed_files.txt").write_text("M\tsrc/app.py\n", encoding="utf-8")
            (raw / "git.branch_diff.patch").write_text("diff --git a/src/app.py b/src/app.py\n+x=1\n", encoding="utf-8")
            work = tmp_p / "work"
            (work / "src").mkdir(parents=True)
            (work / "src" / "app.py").write_text("x=1\n", encoding="utf-8")

            def _inv(role: str, prompt: str, resume_session, is_arbiter: bool, fallback_prompt=None):
                if role.startswith("reviewer_"):
                    cands = [{"severity": "P1", "path": "src/app.py", "line": 1, "root_cause": "race", "evidence": "ev"}] if role.startswith("reviewer_a") else []
                    return 0, f"s-{role}", "```json\n" + json.dumps({
                        "role": role, "reviewed_files": ["src/app.py"], "fact_sources_checked": [],
                        "behavior_groups": [{"name": "g", "changed_files": ["src/app.py"], "invariants": ["i"], "safety": ["s"], "liveness": ["l"], "post_fix_counterfactuals": ["p"]}],
                        "axes": {"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}, "candidates": cands,
                    }) + "\n```", ""
                return 0, "s-arb", "```json\n" + json.dumps({
                    "role": "arbiter", "reviewed_files": ["src/app.py"], "hunt_summary": "ok", "verification_summary": "ok",
                    "findings": [None], "reviewer_a_dispositions": [], "reviewer_b_dispositions": [],
                }) + "\n```", ""

            res = pre_mr.run_dual_pre_mr_review(
                batch_id="b-null", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                hunt_ref="hunt.md", snap_meta=None, require_real_chain=False, invoke_role=_inv,
            )
            self.assertEqual(res["unresolved_high_severity_count"], 1)
            self.assertFalse(res["auto_repair_allowed"])
            self.assertTrue(res["text"].startswith("AUTOLOOP_VERDICT: FAIL"))

    def test_validate_arbitration_blocks_unsubstantiated_incorporated_downgrade(self) -> None:
        pre_mr = _load("pre_mr_b13_down", SCRIPTS / "pre_mr_review.py")
        a_cands = [{"severity": "P1", "path": "src/a.py", "line": 10, "root_cause": "auth bypass"}]
        payload = {
            "reviewed_files": ["src/a.py"],
            "findings": [{
                "severity": "P3", "confidence": 40, "path": "src/a.py", "line": 10,
                "root_cause": "minor", "violated_invariant": "i", "evidence": "e",
                "target_counterfactual": "t", "post_fix_counterfactual": "p", "fix_direction": "f", "source": "reviewer_a",
            }],
            "reviewer_a_dispositions": [
                {"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "证据不足"}
            ],
            "reviewer_b_dispositions": [],
        }
        res_bad = pre_mr.validate_arbitration(payload, ["src/a.py"], 1, 0, a_candidates=a_cands, b_candidates=[])
        self.assertFalse(res_bad["complete"])
        self.assertTrue(any("unsubstantiated_high_severity_downgrade" in e for e in res_bad["errors"]))

    def test_unclosed_bare_p1_rejection_and_needs_verification_no_double_count(self) -> None:
        pre_mr = _load("pre_mr_b13_p15", SCRIPTS / "pre_mr_review.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            raw = tmp_p / "raw"
            raw.mkdir()
            (raw / "git.changed_files.txt").write_text("M\tsrc/app.py\n", encoding="utf-8")
            (raw / "git.branch_diff.patch").write_text("diff --git a/src/app.py b/src/app.py\n+x=1\n", encoding="utf-8")
            work = tmp_p / "work"
            (work / "src").mkdir(parents=True)
            (work / "src" / "app.py").write_text("x=1\n", encoding="utf-8")

            def _make_invoker(arb_payload):
                def fake_inv(role: str, prompt: str, resume_session, is_arbiter: bool, fallback_prompt=None):
                    if role.startswith("reviewer_"):
                        cands = [{"severity": "P1", "path": "src/app.py", "line": 1, "root_cause": "race", "evidence": "ev"}] if role.startswith("reviewer_a") else []
                        return 0, f"s-{role}", "```json\n" + json.dumps({
                            "role": role, "reviewed_files": ["src/app.py"], "fact_sources_checked": [],
                            "behavior_groups": [{"name": "g", "changed_files": ["src/app.py"], "invariants": ["i"], "safety": ["s"], "liveness": ["l"], "post_fix_counterfactuals": ["p"]}],
                            "axes": {"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}, "candidates": cands,
                        }) + "\n```", ""
                    return 0, "s-arb", "```json\n" + json.dumps(arb_payload) + "\n```", ""
                return fake_inv

            # Case 1: unclosed bare rejection -> unresolved_high_severity_count == 1, auto_repair_allowed == False
            res_rej = pre_mr.run_dual_pre_mr_review(
                batch_id="b-rej", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                hunt_ref="hunt.md", snap_meta=None, require_real_chain=False,
                invoke_role=_make_invoker({
                    "role": "arbiter", "reviewed_files": ["src/app.py"], "hunt_summary": "ok", "verification_summary": "ok",
                    "findings": [], "reviewer_a_dispositions": [{"candidate_index": 0, "disposition": "rejected", "final_index": -1, "reason": "证据不足"}],
                    "reviewer_b_dispositions": [],
                }),
            )
            self.assertEqual(res_rej["unresolved_high_severity_count"], 1)
            self.assertFalse(res_rej["auto_repair_allowed"])

            # Case 2: needs_verification with final_index=0 referencing low-conf P1 -> count == 1 (NOT 2!)
            res_nodup = pre_mr.run_dual_pre_mr_review(
                batch_id="b-nodup", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                hunt_ref="hunt.md", snap_meta=None, require_real_chain=False,
                invoke_role=_make_invoker({
                    "role": "arbiter", "reviewed_files": ["src/app.py"], "hunt_summary": "ok", "verification_summary": "ok",
                    "findings": [{
                        "severity": "P1", "confidence": 65, "path": "src/app.py", "line": 1, "source": "reviewer_a",
                        "root_cause": "race", "violated_invariant": "i", "evidence": "e",
                        "target_counterfactual": "t", "post_fix_counterfactual": "p", "fix_direction": "f",
                    }],
                    "reviewer_a_dispositions": [{"candidate_index": 0, "disposition": "needs_verification", "final_index": 0, "reason": "need trace"}],
                    "reviewer_b_dispositions": [],
                }),
            )
            self.assertEqual(res_nodup["unresolved_high_severity_count"], 1)
            self.assertFalse(res_nodup["auto_repair_allowed"])

            # Case 3: missing disposition -> positive closure fails closed (count == 1, auto_repair_allowed == False)
            res_miss = pre_mr.run_dual_pre_mr_review(
                batch_id="b-miss", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                hunt_ref="hunt.md", snap_meta=None, require_real_chain=False,
                invoke_role=_make_invoker({
                    "role": "arbiter", "reviewed_files": ["src/app.py"], "hunt_summary": "ok", "verification_summary": "ok",
                    "findings": [], "reviewer_a_dispositions": [], "reviewer_b_dispositions": [],
                }),
            )
            self.assertEqual(res_miss["unresolved_high_severity_count"], 1)
            self.assertFalse(res_miss["auto_repair_allowed"])

            # Case 4: out-of-scope incorporated P1 without refutation -> NOT silently dropped (count == 1)
            res_oos = pre_mr.run_dual_pre_mr_review(
                batch_id="b-oos", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                hunt_ref="hunt.md", snap_meta=None, require_real_chain=False,
                invoke_role=_make_invoker({
                    "role": "arbiter", "reviewed_files": ["src/app.py"], "hunt_summary": "ok", "verification_summary": "ok",
                    "findings": [{
                        "severity": "P1", "confidence": 95, "path": "src/other.py", "line": 1, "source": "reviewer_a",
                        "root_cause": "race", "violated_invariant": "i", "evidence": "e",
                        "target_counterfactual": "t", "post_fix_counterfactual": "p", "fix_direction": "f",
                    }],
                    "reviewer_a_dispositions": [{"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "证据不足"}],
                    "reviewer_b_dispositions": [],
                }),
            )
            self.assertEqual(res_oos["unresolved_high_severity_count"], 1)
            self.assertFalse(res_oos["auto_repair_allowed"])

            # Case 5: needs_verification referencing high-conf in-scope P1 moves out of blocking (count == 1, blocking == 0)
            res_prom = pre_mr.run_dual_pre_mr_review(
                batch_id="b-prom", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                hunt_ref="hunt.md", snap_meta=None, require_real_chain=False,
                invoke_role=_make_invoker({
                    "role": "arbiter", "reviewed_files": ["src/app.py"], "hunt_summary": "ok", "verification_summary": "ok",
                    "findings": [{
                        "severity": "P1", "confidence": 95, "path": "src/app.py", "line": 1, "source": "reviewer_a",
                        "root_cause": "race", "violated_invariant": "i", "evidence": "e",
                        "target_counterfactual": "t", "post_fix_counterfactual": "p", "fix_direction": "f",
                    }],
                    "reviewer_a_dispositions": [{"candidate_index": 0, "disposition": "needs_verification", "final_index": 0, "reason": "need trace"}],
                    "reviewer_b_dispositions": [],
                }),
            )
            self.assertEqual(len(res_prom["blocking"]), 0)
            self.assertEqual(res_prom["unresolved_high_severity_count"], 1)
            self.assertFalse(res_prom["auto_repair_allowed"])

            # Case 6: unparseable arbiter JSON (arb_payload=None) keeps raw P1 in needs_human_verify
            def _inv_bad_arb(role: str, prompt: str, resume_session, is_arbiter: bool, fallback_prompt=None):
                if role.startswith("reviewer_"):
                    cands = [{"severity": "P1", "path": "src/app.py", "line": 1, "root_cause": "race", "evidence": "ev"}] if role.startswith("reviewer_a") else []
                    return 0, f"s-{role}", "```json\n" + json.dumps({
                        "role": role, "reviewed_files": ["src/app.py"], "fact_sources_checked": [],
                        "behavior_groups": [{"name": "g", "changed_files": ["src/app.py"], "invariants": ["i"], "safety": ["s"], "liveness": ["l"], "post_fix_counterfactuals": ["p"]}],
                        "axes": {"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}, "candidates": cands,
                    }) + "\n```", ""
                return 0, "s-arb", "not valid json at all", ""
            res_none = pre_mr.run_dual_pre_mr_review(
                batch_id="b-none", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                hunt_ref="hunt.md", snap_meta=None, require_real_chain=False, invoke_role=_inv_bad_arb,
            )
            self.assertEqual(res_none["unresolved_high_severity_count"], 1)
            self.assertFalse(res_none["auto_repair_allowed"])

    def test_partition_never_drops_in_scope_p1_with_confidence_79(self) -> None:
        pre_mr = _load("pre_mr_b13_p79", SCRIPTS / "pre_mr_review.py")
        findings = [
            {
                "severity": "P1", "confidence": 79, "path": "src/a.py", "line": 5,
                "root_cause": "possible stale snapshot", "violated_invariant": "inv",
                "evidence": "ev", "target_counterfactual": "tc", "post_fix_counterfactual": "pfc", "fix_direction": "fix",
            },
            {
                "severity": "P2", "confidence": 70, "path": "src/a.py", "line": 6,
                "root_cause": "low conf p2", "violated_invariant": "inv",
                "evidence": "ev", "target_counterfactual": "tc", "post_fix_counterfactual": "pfc", "fix_direction": "fix",
            },
        ]
        blk, adv, flt = pre_mr.partition_pre_mr_findings(findings, ["src/a.py"], confidence_threshold=80)
        self.assertEqual(len(adv), 0)
        self.assertEqual(len(blk), 1)
        self.assertEqual(blk[0]["severity"], "P1")
        self.assertEqual(blk[0]["triage_bucket"], "needs_verification")
        self.assertEqual(len(flt), 1)
        self.assertEqual(flt[0]["severity"], "P2")

    def test_dual_orchestration_promotes_unresolved_p1_to_needs_human_verify_and_collect_result_passthrough(self) -> None:
        pre_mr = _load("pre_mr_b13_orch", SCRIPTS / "pre_mr_review.py")
        ctl = _load("ctl_b13_cr", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            raw = tmp_p / "raw"
            raw.mkdir()
            (raw / "git.changed_files.txt").write_text("M\tsrc/app.py\n", encoding="utf-8")
            (raw / "git.branch_diff.patch").write_text("diff --git a/src/app.py b/src/app.py\n+x=1\n", encoding="utf-8")
            work = tmp_p / "work"
            work.mkdir()
            (work / "src").mkdir()
            (work / "src" / "app.py").write_text("x=1\n", encoding="utf-8")
            calls: list[str] = []

            def fake_invoke(role: str, prompt: str, resume_session, is_arbiter: bool, fallback_prompt=None):
                calls.append(role)
                if role.startswith("reviewer_"):
                    cands = (
                        [{"severity": "P1", "path": "src/app.py", "line": 1, "root_cause": "uncertain race", "evidence": "ev"}]
                        if role.startswith("reviewer_a") else []
                    )
                    out = {
                        "role": role,
                        "reviewed_files": ["src/app.py"],
                        "fact_sources_checked": [],
                        "behavior_groups": [{"name": "g", "changed_files": ["src/app.py"], "invariants": ["i"], "safety": ["s"], "liveness": ["l"], "post_fix_counterfactuals": ["p"]}],
                        "axes": {"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]},
                        "candidates": cands,
                    }
                    return 0, f"s-{role}", "```json\n" + json.dumps(out) + "\n```", ""
                # Both initial arbiter and 1 targeted supplement mark needs_verification
                arb_out = {
                    "role": "arbiter",
                    "reviewed_files": ["src/app.py"],
                    "hunt_summary": "ok",
                    "verification_summary": "ok",
                    "findings": [],
                    "reviewer_a_dispositions": [
                        {"candidate_index": 0, "disposition": "needs_verification", "final_index": -1, "reason": "need runtime trace"}
                    ],
                    "reviewer_b_dispositions": [],
                }
                return 0, "s-arb", "```json\n" + json.dumps(arb_out) + "\n```", ""

            res = pre_mr.run_dual_pre_mr_review(
                batch_id="b-nv", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                hunt_ref="hunt.md", snap_meta=None, require_real_chain=False, invoke_role=fake_invoke,
            )
            self.assertIn("arbiter_supplement_1", calls)
            self.assertEqual(res["unresolved_high_severity_count"], 1)
            self.assertFalse(res["auto_repair_allowed"])
            self.assertTrue(res["text"].startswith("AUTOLOOP_VERDICT: FAIL"))
            self.assertIn("needs_human_verify", res["text"])

            # Verify collect_result propagates control fields cleanly
            ledger_dir = tmp_p / "ledger"
            ev_dir = tmp_p / "ev"
            (ev_dir / "run-50").mkdir(parents=True)
            ledger_dir.mkdir()
            (ledger_dir / "b-nv.json").write_text(json.dumps({"launches": [{"run": 50}]}), encoding="utf-8")
            (ev_dir / "run-50" / "receipt.json").write_text(
                json.dumps({
                    "verdict": "FAIL",
                    "failure_kind": "needs_human_verify",
                    "unresolved_high_severity_count": 1,
                    "auto_repair_allowed": False,
                    "veto_errors": [],
                }),
                encoding="utf-8",
            )
            with (
                mock.patch.object(ctl, "LEDGER_DIR", ledger_dir),
                mock.patch.object(ctl, "EVIDENCE_DIR", ev_dir),
                mock.patch.object(ctl, "read_run_state", return_value=("done", "ok")),
            ):
                cr = ctl.collect_result("b-nv")
            self.assertEqual(cr["verdict"], "FAIL")
            self.assertEqual(cr["failure_kind"], "needs_human_verify")
            self.assertEqual(cr["unresolved_high_severity_count"], 1)
            self.assertFalse(cr["auto_repair_allowed"])

    def test_gov_runner_e2e_emits_needs_human_verify_and_collect_result_passthrough(self) -> None:
        ctl = _load("ctl_b13_e2e", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            (repo / "README.md").write_text("changed\n", encoding="utf-8")
            stub_engine = tmp_p / "pre_mr_review.py"
            stub_engine.write_text(
                "def parse_changed_files_manifest(_p): return ['README.md']\n"
                "def should_use_dual_pre_mr(_m, _f, diff_text=''): return (True, 'stub_dual')\n"
                "def run_dual_pre_mr_review(**_kw):\n"
                "    return {'cli_code': 0, 'cli_err': '', 'session': 's-nhv', "
                "'text': 'AUTOLOOP_VERDICT: FAIL\\n另有 1 项待人工核验高危候选（needs_human_verify，禁止自动返修）\\n', "
                "'coverage_summary': {}, 'blocking': [], 'advisory': [], 'filtered_out': [], "
                "'unresolved_high_severity_count': 1, 'auto_repair_allowed': False}\n",
                encoding="utf-8",
            )
            ev = tmp_p / "ev"
            ev.mkdir(parents=True, exist_ok=True)
            ledger = tmp_p / "ledger"
            ledger.mkdir(parents=True, exist_ok=True)
            batch_file = tmp_p / "b_nhv.json"
            batch_file.write_text(
                json.dumps({
                    "batch_id": "b-nhv-e2e",
                    "mode": "pi-accept",
                    "reviewer_driver": "agy",
                    "review_profile": "pre-mr",
                    "pre_mr_mode": "dual",
                    "pre_mr_engine": str(stub_engine),
                    "commit_checker": str(SCRIPTS / "check_commit_text.py"),
                    "base_ref": "HEAD",
                    "allow_rerun": False,
                    "expected_resume": None,
                    "capture_git_diff": True,
                    "verify_cwd": str(repo),
                    "verify_command": "sh -c 'echo \"Ran 1 tests\"; exit 0'",
                    "ledger_dir": str(ledger),
                    "evidence_dir": str(ev),
                    "stop_cmd": ["true"],
                    "pi_cmd": ["/bin/echo", "unused"],
                    "pi_prompt": "ok",
                }),
                encoding="utf-8",
            )
            env = {**os.environ, "AGENT_AUTOLOOP_RUN": "952"}
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "gov_runner.py"), "--batch", str(batch_file), "--folder", "952-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, f"stderr={proc.stderr} stdout={proc.stdout}")
            rc = json.loads((ev / "run-952" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc["verdict"], "FAIL")
            self.assertEqual(rc["failure_kind"], "needs_human_verify")
            self.assertEqual(rc["unresolved_high_severity_count"], 1)
            self.assertFalse(rc["auto_repair_allowed"])
            (ledger / "b-nhv-e2e.json").write_text(json.dumps({"launches": [{"run": 952}]}), encoding="utf-8")
            with (
                mock.patch.object(ctl, "LEDGER_DIR", ledger),
                mock.patch.object(ctl, "EVIDENCE_DIR", ev),
                mock.patch.object(ctl, "read_run_state", return_value=("done", "ok")),
            ):
                cr = ctl.collect_result("b-nhv-e2e")
            self.assertEqual(cr["verdict"], "FAIL")
            self.assertEqual(cr["failure_kind"], "needs_human_verify")
            self.assertEqual(cr["unresolved_high_severity_count"], 1)
            self.assertFalse(cr["auto_repair_allowed"])


class V3Batch1PreMrAllowlistTests(unittest.TestCase):
    """B1.4: positive allowlist, high-risk precedence over single, missing engine fail-closed."""

    def test_governance_schema_and_test_files_never_downgrade(self) -> None:
        pre_mr = _load("pre_mr_b14", SCRIPTS / "pre_mr_review.py")
        for files in (
            ["SKILL.md"],
            ["AGENTS.md"],
            ["tests/fixtures/schema.sql"],
            ["references/proposal-workflow.md"],
            ["tests/test_app.py"],
            ["deploy/k8s/service.yaml"],
        ):
            use_dual, reason = pre_mr.should_use_dual_pre_mr("auto", files)
            self.assertTrue(use_dual, f"{files} unexpectedly downgraded: {reason}")

    def test_plain_docs_stay_trivial_single_pass(self) -> None:
        pre_mr = _load("pre_mr_b14_ok", SCRIPTS / "pre_mr_review.py")
        for files in (["README.md"], ["docs/notes.md"], ["CHANGELOG.md", "README_cn.md"]):
            use_dual, _ = pre_mr.should_use_dual_pre_mr("auto", files)
            self.assertFalse(use_dual, f"{files} should stay eligible for single-pass")

    def test_mandatory_high_risk_blocks_ordinary_single_and_assertion_weakening(self) -> None:
        pre_mr = _load("pre_mr_b14_hr", SCRIPTS / "pre_mr_review.py")
        use_dual, reason = pre_mr.should_use_dual_pre_mr("single", ["SKILL.md"])
        self.assertTrue(use_dual)
        self.assertIn("forced_dual_high_risk", reason)
        use_dual, reason = pre_mr.should_use_dual_pre_mr("single", ["src/foo.py"], diff_text="-    self.assertEqual(a, b)\n")
        self.assertTrue(use_dual)
        self.assertIn("diff_test_assertion_weakening", reason)
        use_dual, reason = pre_mr.should_use_dual_pre_mr("single", ["src/FooTest.java"], diff_text="-    assertEquals(expected, actual);\n")
        self.assertTrue(use_dual)
        self.assertIn("diff_test_assertion_weakening", reason)
        use_dual, reason = pre_mr.should_use_dual_pre_mr("single", ["src/FooTest.java"], diff_text="-    assertThat(result).isNotNull();\n")
        self.assertTrue(use_dual)
        self.assertIn("diff_test_assertion_weakening", reason)
        # P1-04 Codex counterexamples: multiline AssertJ in test file & shared fixture MUST stay dual under explicit single
        use_dual, reason = pre_mr.should_use_dual_pre_mr("single", ["tests/Test.java"], diff_text="-    .isEqualTo(42);\n+    .isNotNull();\n")
        self.assertTrue(use_dual)
        self.assertIn("test_or_fixture", reason)
        use_dual, reason = pre_mr.should_use_dual_pre_mr("single", ["tests/fixtures/payload.json"])
        self.assertTrue(use_dual)
        self.assertIn("test_or_fixture", reason)
        # Ensure allow_experimental_single does not exist in production code
        src = (SCRIPTS / "pre_mr_review.py").read_text(encoding="utf-8")
        self.assertNotIn("allow_experimental_single", src)

    def test_gov_runner_single_mode_fails_closed_when_engine_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            (repo / "README.md").write_text("changed\n", encoding="utf-8")
            isolated_dir = tmp_p / "govpi"
            isolated_dir.mkdir()
            iso_runner = isolated_dir / "gov_runner.py"
            iso_runner.write_text((SCRIPTS / "gov_runner.py").read_text(encoding="utf-8"), encoding="utf-8")
            ev = tmp_p / "ev"
            ev.mkdir(parents=True, exist_ok=True)
            ledger = tmp_p / "ledger"
            ledger.mkdir(parents=True, exist_ok=True)
            batch_file = tmp_p / "b.json"
            batch_file.write_text(
                json.dumps({
                    "batch_id": "b-miss-single",
                    "mode": "pi-accept",
                    "reviewer_driver": "agy",
                    "review_profile": "pre-mr",
                    "pre_mr_mode": "single",
                    "pre_mr_engine": str(isolated_dir / "pre_mr_review.py"),
                    "commit_checker": str(SCRIPTS / "check_commit_text.py"),
                    "base_ref": "HEAD",
                    "allow_rerun": False,
                    "expected_resume": None,
                    "capture_git_diff": True,
                    "verify_cwd": str(repo),
                    "verify_command": "sh -c 'echo \"Ran 1 tests\"; exit 0'",
                    "ledger_dir": str(ledger),
                    "evidence_dir": str(ev),
                    "stop_cmd": ["true"],
                    "pi_cmd": ["/bin/echo", "unused"],
                    "pi_prompt": "ok",
                }),
                encoding="utf-8",
            )
            env = {**os.environ, "AGENT_AUTOLOOP_RUN": "950"}
            proc = subprocess.run(
                [sys.executable, str(iso_runner), "--batch", str(batch_file), "--folder", "950-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, f"stderr={proc.stderr} stdout={proc.stdout}")
            rc_path = ev / "run-950" / "receipt.json"
            self.assertTrue(rc_path.is_file(), f"missing receipt; stdout={proc.stdout} stderr={proc.stderr} dir={list((ev / 'run-950').glob('*')) if (ev / 'run-950').is_dir() else []}")
            rc = json.loads(rc_path.read_text(encoding="utf-8"))
            self.assertEqual(rc["verdict"], "FAIL")
            self.assertEqual(rc["failure_kind"], "setup_or_env_error")
            self.assertFalse(rc["cli_launched"])


class V3Batch1R6RegressionTests(unittest.TestCase):
    """R6 regressions for Codex R4 findings: P1-R4-01..04 and P2-R4-01."""

    def test_p1_r4_01_parent_evidence_attribution_and_single_field_tamper(self) -> None:
        runner = _load("runner_r6_p101", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(
                repo,
                "feat-r6-ev",
                proposal_fm='allowed_paths: ["src/**"]\nverify_mode: real\nreal_evidence_pattern: "PARENT_OK"\n',
                tasks_text="- [ ] Run `python3 -m unittest parent_step`\n",
            )
            parent_py = repo / "parent_step.py"
            child_py = repo / "child_step.py"
            parent_py.write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n",
                encoding="utf-8",
            )
            child_py.write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        print('PARENT_OK\\nCHILD_OK', flush=True)\n        self.assertTrue(True)\n",
                encoding="utf-8",
            )
            req_p = repo / "docs" / "req" / "child.md"
            req_p.parent.mkdir(parents=True, exist_ok=True)
            parent_cmd = "python3 -m unittest parent_step"
            child_cmd = "python3 -m unittest child_step"
            req_cmds = ["openspec validate feat-r6-ev --strict", parent_cmd]
            # Stub openspec on PATH for parent step 1 so we isolate attribution purely
            fake_bin = tmp_p / "bin"
            fake_bin.mkdir()
            fake_os = fake_bin / "openspec"
            fake_os.write_text("#!/bin/sh\necho 'openspec valid'\nexit 0\n", encoding="utf-8")
            fake_os.chmod(0o755)
            digest = runner._compute_track3_contract_digest(
                ch,
                allowed_paths=["src/**"],
                verify_mode="real",
                real_evidence_pattern="PARENT_OK",
                verify_cmds=req_cmds,
                accept_text="ok",
                user_constraints="",
            )
            req_p.write_text(
                f"---\ncontract_kind: track3_derived\nparent_change_id: feat-r6-ev\n"
                f"approval_reference: ref-r6\ncontract_digest: {digest}\n"
                f"verify_cmd: {child_cmd}\nreal_evidence_pattern: CHILD_OK\n---\n# Child\n",
                encoding="utf-8",
            )
            ap = tmp_p / "ap.json"
            ap.write_text(json.dumps({"contract_digest": digest, "approval_reference": "ref-r6"}), encoding="utf-8")
            ev = tmp_p / "ev"
            ev.mkdir()
            ledger = tmp_p / "ledger"
            ledger.mkdir()
            exec_steps = [*req_cmds, child_cmd]
            batch = {
                "batch_id": "b-r6-ev",
                "mode": "pi-accept",
                "reviewer_driver": "agy",
                "review_profile": "fast",
                "commit_checker": str(SCRIPTS / "check_commit_text.py"),
                "base_ref": "HEAD",
                "allow_rerun": False,
                "expected_resume": None,
                "capture_git_diff": True,
                "verify_cwd": str(repo),
                "verify_command": " && ".join(exec_steps),
                "verify_steps": exec_steps,
                "required_verify_steps": req_cmds,
                "verify_env_path": f"{fake_bin}:{os.environ.get('PATH', '')}",
                "require_real_chain": True,
                "real_evidence_pattern": "PARENT_OK",
                "required_real_evidence_patterns": ["PARENT_OK", "CHILD_OK"],
                "effective_verification_policy": {
                    "verify_mode": "real",
                    "require_real_chain": True,
                    "required_verify_steps": req_cmds,
                    "verify_steps": exec_steps,
                    "required_real_evidence_patterns": ["PARENT_OK", "CHILD_OK"],
                },
                "ledger_dir": str(ledger),
                "evidence_dir": str(ev),
                "stop_cmd": ["true"],
                "pi_cmd": ["/bin/echo", "unused"],
                "pi_prompt": "ok",
                "is_track3_contract": True,
                "is_track3_derived": True,
                "derived_req_path": str(req_p),
                "derived_req_sha256": runner.sha(req_p),
                "derived_approval_reference": "ref-r6",
                "derived_verify_cmd": child_cmd,
                "approval_path": str(ap),
                "approval_sha256": runner.sha(ap),
                "approval_contract_digest": digest,
                "track3_change_dir": str(ch),
                "track3_change_id": "feat-r6-ev",
                "track3_verify_cmds": req_cmds,
                "track3_allowed_paths": ["src/**"],
                "track3_verify_mode": "real",
                "track3_real_evidence_pattern": "PARENT_OK",
                "track3_accept_text": "ok",
            }
            # Clean batch passes checkpoint
            self.assertEqual(runner._verify_track3_approval_checkpoint(batch, "pre_verification"), [])
            # Single-field tamper: clear PARENT_OK ONLY from required_real_evidence_patterns while keeping legacy real_evidence_pattern
            t_single = dict(batch)
            t_single["required_real_evidence_patterns"] = ["CHILD_OK"]
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(t_single, "pre_verification")))
            # Trailing derived step replacement MUST fail checkpoint
            t_trail = dict(batch)
            t_trail["verify_steps"] = [*req_cmds, "python3 rogue.py"]
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(t_trail, "pre_verification")))
            # Real gov_runner execution: child prints PARENT_OK, parent does NOT -> MUST FAIL mock_only_verification
            b_file = tmp_p / "b_r6_ev.json"
            b_file.write_text(json.dumps(batch), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "gov_runner.py"), "--batch", str(b_file), "--folder", "960-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env={**os.environ, "AGENT_AUTOLOOP_RUN": "960"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, f"stderr={proc.stderr} stdout={proc.stdout}")
            rc = json.loads((ev / "run-960" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc["verdict"], "FAIL")
            self.assertEqual(rc["failure_kind"], "mock_only_verification")
            raw_dir = ev / "run-960" / "attempt-1"
            self.assertTrue((raw_dir / "verify.step-1.stdout").is_file())
            self.assertTrue((raw_dir / "verify.step-2.stdout").is_file())
            self.assertTrue((raw_dir / "verify.step-3.stdout").is_file())
            # Positive control: parent step emits PARENT_OK -> zero veto errors
            (raw_dir / "verify.step-2.stdout").write_text("PARENT_OK\nRan 1 tests\nOK\n", encoding="utf-8")
            self.assertEqual(runner.evaluate_deterministic_vetoes(batch, None, raw_dir), [])

    def test_p1_r4_02_auto_run_blocks_violations_and_preserves_child_pattern(self) -> None:
        ctl = _load("ctl_r6_p102", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            _make_openspec_change(
                repo,
                "feat-r6-auto",
                proposal_fm='allowed_paths: ["src/**"]\nverify_mode: real\nreal_evidence_pattern: "PARENT_OK"\n',
                tasks_text="- [ ] Run `python3 -m unittest discover -s tests`\n",
            )
            batches = tmp_p / "batches"
            batches.mkdir()
            fake_emit = subprocess.CompletedProcess(args=["al"], returncode=0, stdout="ok", stderr="")
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", tmp_p / "locks"),
                mock.patch.object(ctl, "BATCHES_DIR", batches),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl.subprocess, "run", return_value=fake_emit),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(cwd=str(repo), change_id="feat-r6-auto", change_dir="", reference="ref-auto", source="user-cli")
                    )
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo), out_dir="", slug="child-auto", title="Child", summary="s",
                            cmd="python3 -m unittest tests.only_one", accept="- ok", user_constraints="", assumptions="",
                            allowed_path=[], verify_mode="", real_evidence_pattern="CHILD_OK",
                            contract_kind="track3_derived", parent_change_id="feat-r6-auto", approval_reference="ref-auto",
                        )
                    )
                req_path = next((repo / "docs" / "req").glob("*.md"))
                # Violation 1: verify_mode: unit on real parent -> auto run MUST BLOCK without creating batch
                ctl._update_req_frontmatter_key(req_path, "verify_mode", "unit")
                with self.assertRaises(SystemExit) as ctx_vm:
                    ctl.cmd_run(_run_args(repo))
                self.assertIn("derived_verify_mode_downgrade_forbidden", str(ctx_vm.exception))
                self.assertEqual(list(batches.glob("*.json")), [])
                # Violation 2: allowed_paths: [] on scoped parent -> auto run MUST BLOCK without creating batch
                ctl._update_req_frontmatter_key(req_path, "verify_mode", "real")
                ctl._update_req_frontmatter_key(req_path, "allowed_paths", "[]")
                with self.assertRaises(SystemExit) as ctx_ap:
                    ctl.cmd_run(_run_args(repo))
                self.assertIn("derived_scope_cannot_clear_parent", str(ctx_ap.exception))
                self.assertEqual(list(batches.glob("*.json")), [])
                # Valid derived req with extra CHILD_OK -> auto run MUST preserve BOTH PARENT_OK and CHILD_OK
                ctl._update_req_frontmatter_key(req_path, "allowed_paths", '["src/**"]')
                ctl._update_req_frontmatter_key(req_path, "real_evidence_pattern", "CHILD_OK")
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_run(_run_args(repo))
                batch = json.loads(list(batches.glob("*.json"))[0].read_text(encoding="utf-8"))
                self.assertIn("PARENT_OK", batch["required_real_evidence_patterns"])
                self.assertIn("CHILD_OK", batch["required_real_evidence_patterns"])
                self.assertTrue(batch["is_track3_derived"])
                self.assertEqual(batch["derived_approval_reference"], "ref-auto")

    def test_p1_r4_03_post_dispatch_derived_ref_mutation_blocks_signoff_and_mark_passed(self) -> None:
        ctl = _load("ctl_r6_p103", SCRIPTS / "autoloop_ctl.py")
        runner = _load("runner_r6_p103", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            _make_openspec_change(repo, "feat-r6-ref", proposal_fm='allowed_paths: ["src/**"]\nverify_mode: real\n')
            batches = tmp_p / "batches"
            batches.mkdir()
            fake_emit = subprocess.CompletedProcess(args=["al"], returncode=0, stdout="ok", stderr="")
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", tmp_p / "locks"),
                mock.patch.object(ctl, "BATCHES_DIR", batches),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl.subprocess, "run", return_value=fake_emit),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(cwd=str(repo), change_id="feat-r6-ref", change_dir="", reference="orig", source="user-cli")
                    )
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo), out_dir="", slug="child-ref", title="Child", summary="s",
                            cmd="python3 -m unittest tests.only_one", accept="- ok", user_constraints="", assumptions="",
                            allowed_path=[], verify_mode="", real_evidence_pattern="",
                            contract_kind="track3_derived", parent_change_id="feat-r6-ref", approval_reference="orig",
                        )
                    )
                req_path = next((repo / "docs" / "req").glob("*.md"))

                def _mutate_then_pass(_bid):
                    ctl._update_req_frontmatter_key(req_path, "approval_reference", "wrong")
                    return {"verdict": "PASS", "batch_id": _bid, "veto_errors": []}

                with mock.patch.object(ctl, "collect_result", side_effect=_mutate_then_pass):
                    out_buf = io.StringIO()
                    with redirect_stdout(out_buf):
                        rc_exit = ctl.cmd_run(_run_args(repo, req=str(req_path), async_mode=False))
                self.assertEqual(rc_exit, 1)
                res_obj = json.loads(out_buf.getvalue())
                self.assertEqual(res_obj["verdict"], "FAIL")
                self.assertEqual(res_obj["failure_kind"], "approval_drift")
                self.assertFalse(res_obj["auto_repair_allowed"])
                self.assertNotIn("status: passed", req_path.read_text(encoding="utf-8"))
                # gov_runner pre_signoff checkpoint also blocks post-dispatch mutation
                batch = json.loads(list(batches.glob("*.json"))[0].read_text(encoding="utf-8"))
                cp_errs = runner._verify_track3_approval_checkpoint(batch, "pre_signoff")
                self.assertTrue(any("approval_drift" in e for e in cp_errs))

    def test_p1_r4_04_refutation_rejects_fabricated_line_symbol_and_bare_path_line(self) -> None:
        pre_mr = _load("pre_mr_r6_p104", SCRIPTS / "pre_mr_review.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            raw = tmp_p / "raw"
            raw.mkdir()
            (raw / "git.changed_files.txt").write_text("M\tsrc/app.py\n", encoding="utf-8")
            (raw / "git.branch_diff.patch").write_text("diff --git a/src/app.py b/src/app.py\n+x=1\n", encoding="utf-8")
            work = tmp_p / "work"
            (work / "src").mkdir(parents=True)
            (work / "src" / "app.py").write_text(
                "def guard_auth(req):\n    return req is not None\n\ndef handle(req):\n    return guard_auth(req)\n",
                encoding="utf-8",
            )

            def _run_case(disp_extra: dict):
                def _inv(role: str, prompt: str, resume_session, is_arbiter: bool, fallback_prompt=None):
                    if role.startswith("reviewer_"):
                        cands = [{
                            "severity": "P1", "confidence": 85, "path": "src/app.py", "line": 4,
                            "root_cause": "auth bypass", "violated_invariant": "auth required",
                            "evidence": "ev", "target_counterfactual": "t",
                            "post_fix_counterfactual": "p", "fix_direction": "f",
                        }] if role.startswith("reviewer_a") else []
                        return 0, f"s-{role}", "```json\n" + json.dumps({
                            "role": role, "reviewed_files": ["src/app.py"], "fact_sources_checked": [],
                            "behavior_groups": [{"name": "g", "changed_files": ["src/app.py"], "invariants": ["i"], "safety": ["s"], "liveness": ["l"], "post_fix_counterfactuals": ["p"]}],
                            "axes": {"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}, "candidates": cands,
                        }) + "\n```", ""
                    return 0, "s-arb", "```json\n" + json.dumps({
                        "role": "arbiter", "reviewed_files": ["src/app.py"], "hunt_summary": "ok", "verification_summary": "ok",
                        "findings": [],
                        "reviewer_a_dispositions": [{"candidate_index": 0, "disposition": "rejected", "final_index": -1, **disp_extra}],
                        "reviewer_b_dispositions": [],
                    }) + "\n```", ""

                return pre_mr.run_dual_pre_mr_review(
                    batch_id="b-r6-ref", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                    hunt_ref="hunt.md", snap_meta=None, require_real_chain=False, invoke_role=_inv,
                )

            base_struct = {
                "evidence_path": "src/app.py",
                "evidence_line": 1,
                "evidence_symbol": "guard_auth",
                "counter_fact": "src/app.py line 1 defines guard_auth called unconditionally by handle",
                "why_candidate_is_invalid": "auth bypass cannot occur because handle delegates to guard_auth",
            }
            # Valid structured refutation -> PASS
            res_ok = _run_case({"reason": "已核查调用路径存在强制鉴权", "refutation": base_struct})
            self.assertTrue(res_ok["text"].startswith("AUTOLOOP_VERDICT: PASS"), res_ok["text"])
            self.assertEqual(res_ok["unresolved_high_severity_count"], 0)
            # Fabricated line 999999 -> FAIL
            bad_line = {**base_struct, "evidence_line": 999999}
            res_line = _run_case({"reason": "已核查调用路径存在强制鉴权", "refutation": bad_line})
            self.assertTrue(res_line["text"].startswith("AUTOLOOP_VERDICT: FAIL"))
            self.assertEqual(res_line["unresolved_high_severity_count"], 1)
            self.assertFalse(res_line["auto_repair_allowed"])
            # Fabricated symbol with valid line -> FAIL
            bad_sym = {**base_struct, "evidence_symbol": "neverDefinedR4ExampleXYZ"}
            res_sym = _run_case({"reason": "已核查调用路径存在强制鉴权", "refutation": bad_sym})
            self.assertTrue(res_sym["text"].startswith("AUTOLOOP_VERDICT: FAIL"))
            self.assertEqual(res_sym["unresolved_high_severity_count"], 1)
            self.assertFalse(res_sym["auto_repair_allowed"])
            # Bare path:line reasons -> FAIL
            for bare in ("src/app.py:999999", "src/app.py:1"):
                res_bare = _run_case({"reason": bare})
                self.assertTrue(res_bare["text"].startswith("AUTOLOOP_VERDICT: FAIL"), f"bare={bare}")
                self.assertEqual(res_bare["unresolved_high_severity_count"], 1)
                self.assertFalse(res_bare["auto_repair_allowed"])

    def test_p2_r4_01_derived_registry_rejects_null_entry(self) -> None:
        ctl = _load("ctl_r6_p201", SCRIPTS / "autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            req_p = repo / "docs" / "req" / "plain.md"
            req_p.parent.mkdir(parents=True, exist_ok=True)
            req_p.write_text("---\nstatus: ready\nverify_cmd: echo ok\n---\n# Plain\n", encoding="utf-8")
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
            ):
                reg_f = ctl._derived_registry_file()
                reg_f.parent.mkdir(parents=True, exist_ok=True)
                reg_f.write_text(json.dumps({str(ctl._canonical_req_path(req_p)): None}), encoding="utf-8")
                with self.assertRaises(SystemExit) as ctx:
                    ctl.match_project_req(repo)
                self.assertIn("derived_registry_corrupted", str(ctx.exception))

    def test_derived_frontmatter_json_escaped_pattern_and_cmd_roundtrip(self) -> None:
        ctl = _load("ctl_r6_esc", SCRIPTS / "autoloop_ctl.py")
        runner = _load("runner_r6_esc", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            _make_openspec_change(
                repo,
                "feat-r6-esc",
                proposal_fm='allowed_paths: ["src/**"]\nverify_mode: real\n',
                tasks_text="- [ ] Run `python3 -m unittest discover -s tests`\n",
            )
            batches = tmp_p / "batches"
            batches.mkdir()
            fake_emit = subprocess.CompletedProcess(args=["al"], returncode=0, stdout="ok", stderr="")
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", tmp_p / "locks"),
                mock.patch.object(ctl, "BATCHES_DIR", batches),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl.subprocess, "run", return_value=fake_emit),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(
                            cwd=str(repo), change_id="feat-r6-esc", change_dir="",
                            reference='ref-"esc"\\1', source="user-cli",
                        )
                    )
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo), out_dir="", slug="child-esc", title="Child", summary="s",
                            cmd='python3 -c "print(1)"', accept="- ok", user_constraints="", assumptions="",
                            allowed_path=[], verify_mode="", real_evidence_pattern=r"rows=\d+",
                            contract_kind="track3_derived", parent_change_id="feat-r6-esc",
                            approval_reference='ref-"esc"\\1',
                        )
                    )
                    ctl.cmd_run(_run_args(repo))
                batch = json.loads(list(batches.glob("*.json"))[0].read_text(encoding="utf-8"))
                self.assertEqual(batch["derived_verify_cmd"], 'python3 -c "print(1)"')
                self.assertIn(r"rows=\d+", batch["required_real_evidence_patterns"])
                self.assertEqual(runner._verify_track3_approval_checkpoint(batch, "pre_verification"), [])
                self.assertEqual(runner._verify_track3_approval_checkpoint(batch, "pre_signoff"), [])


class V3Batch1R7RegressionTests(unittest.TestCase):
    """R7 regressions for Codex R6 findings: P1-R6-01 and P1-R6-02."""

    def test_p1_r6_01_missing_null_empty_required_steps_and_policy_fail_closed(self) -> None:
        runner = _load("runner_r7_p101", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ch = _make_openspec_change(
                repo,
                "feat-r7-req",
                proposal_fm='allowed_paths: ["src/**"]\nverify_mode: real\nreal_evidence_pattern: "PARENT_OK"\n',
                tasks_text="- [ ] Run `python3 -m unittest parent_step`\n",
            )
            req_cmds = ["openspec validate feat-r7-req --strict", "python3 -m unittest parent_step"]
            child_cmd = "python3 -m unittest child_step"
            exec_steps = [*req_cmds, child_cmd]
            req_p = repo / "docs" / "req" / "child.md"
            req_p.parent.mkdir(parents=True, exist_ok=True)
            digest = runner._compute_track3_contract_digest(
                ch,
                allowed_paths=["src/**"],
                verify_mode="real",
                real_evidence_pattern="PARENT_OK",
                verify_cmds=req_cmds,
                accept_text="ok",
                user_constraints="",
            )
            req_p.write_text(
                f"---\ncontract_kind: track3_derived\nparent_change_id: feat-r7-req\n"
                f"approval_reference: ref-r7\ncontract_digest: {digest}\n"
                f"verify_cmd: {child_cmd}\n---\n# Child\n",
                encoding="utf-8",
            )
            ap = tmp_p / "ap.json"
            ap.write_text(json.dumps({"contract_digest": digest, "approval_reference": "ref-r7"}), encoding="utf-8")
            raw_dir = tmp_p / "raw"
            raw_dir.mkdir()
            # Parent steps emit NO PARENT_OK; only child step 3 emits PARENT_OK
            (raw_dir / "verify.exit").write_text("0\n", encoding="utf-8")
            (raw_dir / "verify.step-1.stdout").write_text("openspec valid\n", encoding="utf-8")
            (raw_dir / "verify.step-1.stderr").write_text("", encoding="utf-8")
            (raw_dir / "verify.step-2.stdout").write_text("Ran 1 tests\nOK\n", encoding="utf-8")
            (raw_dir / "verify.step-2.stderr").write_text("", encoding="utf-8")
            (raw_dir / "verify.step-3.stdout").write_text("PARENT_OK\nRan 1 tests\nOK\n", encoding="utf-8")
            (raw_dir / "verify.step-3.stderr").write_text("", encoding="utf-8")
            (raw_dir / "verify.stdout").write_text("openspec valid\nRan 1 tests\nOK\nPARENT_OK\nRan 1 tests\nOK\n", encoding="utf-8")
            (raw_dir / "verify.stderr").write_text("", encoding="utf-8")
            (raw_dir / "verify.steps.json").write_text(
                json.dumps([
                    {"index": 1, "command": req_cmds[0], "exit_code": 0, "stdout_file": "verify.step-1.stdout", "stderr_file": "verify.step-1.stderr", "is_parent_step": True},
                    {"index": 2, "command": req_cmds[1], "exit_code": 0, "stdout_file": "verify.step-2.stdout", "stderr_file": "verify.step-2.stderr", "is_parent_step": True},
                    {"index": 3, "command": child_cmd, "exit_code": 0, "stdout_file": "verify.step-3.stdout", "stderr_file": "verify.step-3.stderr", "is_parent_step": False},
                ]),
                encoding="utf-8",
            )
            base_batch = {
                "is_track3_contract": True,
                "is_track3_derived": True,
                "derived_req_path": str(req_p),
                "derived_req_sha256": runner.sha(req_p),
                "derived_approval_reference": "ref-r7",
                "derived_verify_cmd": child_cmd,
                "approval_path": str(ap),
                "approval_sha256": runner.sha(ap),
                "approval_contract_digest": digest,
                "track3_change_dir": str(ch),
                "track3_change_id": "feat-r7-req",
                "track3_verify_cmds": req_cmds,
                "track3_allowed_paths": ["src/**"],
                "track3_verify_mode": "real",
                "track3_real_evidence_pattern": "PARENT_OK",
                "track3_accept_text": "ok",
                "require_real_chain": True,
                "real_evidence_pattern": "PARENT_OK",
                "required_real_evidence_patterns": ["PARENT_OK"],
                "verify_steps": exec_steps,
                "required_verify_steps": req_cmds,
                "effective_verification_policy": {
                    "verify_mode": "real",
                    "require_real_chain": True,
                    "required_verify_steps": req_cmds,
                    "verify_steps": exec_steps,
                    "required_real_evidence_patterns": ["PARENT_OK"],
                },
            }
            # Valid baseline: checkpoints pass, veto rejects child-only PARENT_OK
            self.assertEqual(runner._verify_track3_approval_checkpoint(base_batch, "pre_verification"), [])
            self.assertEqual(runner._verify_track3_approval_checkpoint(base_batch, "pre_signoff"), [])
            self.assertTrue(any("mock_only_verification" in e for e in runner.evaluate_deterministic_vetoes(base_batch, None, raw_dir)))

            # Missing, None, and [] required_verify_steps MUST fail checkpoints AND deterministic veto
            for label, mut in (
                ("missing", lambda b: b.pop("required_verify_steps", None)),
                ("none", lambda b: b.__setitem__("required_verify_steps", None)),
                ("empty", lambda b: b.__setitem__("required_verify_steps", [])),
            ):
                b = dict(base_batch)
                mut(b)
                self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(b, "pre_verification")), label)
                self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(b, "pre_signoff")), label)
                self.assertTrue(any("mock_only_verification" in e for e in runner.evaluate_deterministic_vetoes(b, None, raw_dir)), label)

            # Missing or None effective_verification_policy MUST fail both checkpoints
            for label, mut in (
                ("missing_pol", lambda b: b.pop("effective_verification_policy", None)),
                ("none_pol", lambda b: b.__setitem__("effective_verification_policy", None)),
            ):
                b = dict(base_batch)
                mut(b)
                self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(b, "pre_verification")), label)
                self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(b, "pre_signoff")), label)

    def test_p1_r6_02_plaintext_mixed_line_and_symbol_both_must_verify(self) -> None:
        pre_mr = _load("pre_mr_r7_p102", SCRIPTS / "pre_mr_review.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            raw = tmp_p / "raw"
            raw.mkdir()
            (raw / "git.changed_files.txt").write_text("M\tsrc/app.py\n", encoding="utf-8")
            (raw / "git.branch_diff.patch").write_text("diff --git a/src/app.py b/src/app.py\n+x=1\n", encoding="utf-8")
            work = tmp_p / "work"
            (work / "src").mkdir(parents=True)
            (work / "src" / "app.py").write_text(
                "def guard_auth(req):\n    return req is not None\n\ndef handle(req):\n    return guard_auth(req)\n",
                encoding="utf-8",
            )

            def _run_reason(reason_text: str):
                def _inv(role: str, prompt: str, resume_session, is_arbiter: bool, fallback_prompt=None):
                    if role.startswith("reviewer_"):
                        cands = [{
                            "severity": "P1", "confidence": 85, "path": "src/app.py", "line": 4,
                            "root_cause": "auth bypass", "violated_invariant": "auth required",
                            "evidence": "ev", "target_counterfactual": "t",
                            "post_fix_counterfactual": "p", "fix_direction": "f",
                        }] if role.startswith("reviewer_a") else []
                        return 0, f"s-{role}", "```json\n" + json.dumps({
                            "role": role, "reviewed_files": ["src/app.py"], "fact_sources_checked": [],
                            "behavior_groups": [{"name": "g", "changed_files": ["src/app.py"], "invariants": ["i"], "safety": ["s"], "liveness": ["l"], "post_fix_counterfactuals": ["p"]}],
                            "axes": {"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}, "candidates": cands,
                        }) + "\n```", ""
                    return 0, "s-arb", "```json\n" + json.dumps({
                        "role": "arbiter", "reviewed_files": ["src/app.py"], "hunt_summary": "ok", "verification_summary": "ok",
                        "findings": [],
                        "reviewer_a_dispositions": [{"candidate_index": 0, "disposition": "rejected", "final_index": -1, "reason": reason_text}],
                        "reviewer_b_dispositions": [],
                    }) + "\n```", ""

                return pre_mr.run_dual_pre_mr_review(
                    batch_id="b-r7-mix", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                    hunt_ref="hunt.md", snap_meta=None, require_real_chain=False, invoke_role=_inv,
                )

            # Valid symbol + fabricated line -> MUST FAIL
            r_bad_line = _run_reason("src/app.py:999999 guard_auth() 已有前置校验拦截该路径")
            self.assertTrue(r_bad_line["text"].startswith("AUTOLOOP_VERDICT: FAIL"))
            self.assertEqual(r_bad_line["unresolved_high_severity_count"], 1)
            self.assertFalse(r_bad_line["auto_repair_allowed"])
            # Valid line + fabricated symbol -> MUST FAIL
            r_bad_sym = _run_reason("src/app.py:1 neverDefinedR4ExampleXYZ() 已有前置校验拦截该路径")
            self.assertTrue(r_bad_sym["text"].startswith("AUTOLOOP_VERDICT: FAIL"))
            self.assertEqual(r_bad_sym["unresolved_high_severity_count"], 1)
            self.assertFalse(r_bad_sym["auto_repair_allowed"])
            # Both valid + substantive prose -> PASS
            r_ok = _run_reason("src/app.py:1 guard_auth() 已有前置校验拦截该路径")
            self.assertTrue(r_ok["text"].startswith("AUTOLOOP_VERDICT: PASS"), r_ok["text"])
            self.assertEqual(r_ok["unresolved_high_severity_count"], 0)


class V3Batch1R8RegressionTests(unittest.TestCase):
    """R8 regressions for Codex R7 findings: P1-R7-01 and P1-R7-02."""

    def test_p1_r7_01_external_workbench_empty_parent_cmds_cannot_promote_child_step(self) -> None:
        ctl = _load("ctl_r8_p101", SCRIPTS / "autoloop_ctl.py")
        runner = _load("runner_r8_p101", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            ext_specs = tmp_p / "workbench" / "specs"
            ext_ch = ext_specs / "ext-empty-cmds"
            (ext_ch / "specs" / "cap").mkdir(parents=True)
            (ext_ch / "proposal.md").write_text(
                "---\nverify_mode: real\nreal_evidence_pattern: PARENT_OK\n---\n# Ext Empty Cmds\n",
                encoding="utf-8",
            )
            (ext_ch / "design.md").write_text("# Design\nNo bash verification block.\n", encoding="utf-8")
            (ext_ch / "tasks.md").write_text("- [ ] 1. Implement change\n", encoding="utf-8")
            (ext_ch / "specs" / "cap" / "spec.md").write_text(
                "## ADDED Requirements\nSystem SHALL work.\n", encoding="utf-8"
            )
            req_p = repo / "docs" / "req" / "child-ext.md"
            req_p.parent.mkdir(parents=True, exist_ok=True)
            child_cmd = "python3 -m unittest child_ext"
            parent_contract = ctl._normalize_track3_contract(repo, ext_ch, is_external_workbench=True)
            self.assertEqual(parent_contract["verify_cmds"], [])
            digest = parent_contract["contract_digest"]
            req_p.write_text(
                f"---\ncontract_kind: track3_derived\nparent_change_id: ext-empty-cmds\n"
                f"approval_reference: ref-ext-r8\ncontract_digest: {digest}\n"
                f"verify_cmd: {child_cmd}\n---\n# Child Ext\n",
                encoding="utf-8",
            )
            ap = tmp_p / "ap.json"
            ap.write_text(json.dumps({"contract_digest": digest, "approval_reference": "ref-ext-r8"}), encoding="utf-8")
            raw_dir = tmp_p / "raw"
            raw_dir.mkdir()
            (raw_dir / "verify.exit").write_text("0\n", encoding="utf-8")
            (raw_dir / "verify.step-1.stdout").write_text("PARENT_OK\nRan 1 tests\nOK\n", encoding="utf-8")
            (raw_dir / "verify.step-1.stderr").write_text("", encoding="utf-8")
            (raw_dir / "verify.stdout").write_text("PARENT_OK\nRan 1 tests\nOK\n", encoding="utf-8")
            (raw_dir / "verify.stderr").write_text("", encoding="utf-8")
            (raw_dir / "verify.steps.json").write_text(
                json.dumps([
                    {
                        "index": 1,
                        "command": child_cmd,
                        "exit_code": 0,
                        "stdout_file": "verify.step-1.stdout",
                        "stderr_file": "verify.step-1.stderr",
                        "is_parent_step": True,
                    }
                ]),
                encoding="utf-8",
            )
            # 1) Dispatch gate in autoloop_ctl MUST block upfront before ensure_installed()
            with (
                mock.patch.dict(os.environ, {"AUTOLOOP_EXTERNAL_SPECS_DIR": str(ext_specs)}),
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals"),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", tmp_p / "locks"),
                mock.patch.object(ctl, "STATE_ROOT", tmp_p / "state"),
                mock.patch.object(ctl, "ensure_installed") as mock_ensure,
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(
                            cwd=str(repo),
                            change_id="ext-empty-cmds",
                            change_dir=str(ext_ch),
                            reference="ref-ext-r8",
                            source="user-cli",
                        )
                    )
                with self.assertRaises(SystemExit) as ctx_disp:
                    ctl.cmd_run(_run_args(repo, req=str(req_p)))
                self.assertIn("approval_verify_policy_violation", str(ctx_disp.exception))
                mock_ensure.assert_not_called()

            # 2) Direct gov_runner checkpoints & deterministic veto MUST reject both [] and [child_cmd]
            base_batch = {
                "is_track3_contract": True,
                "is_track3_derived": True,
                "derived_req_path": str(req_p),
                "derived_req_sha256": runner.sha(req_p),
                "derived_approval_reference": "ref-ext-r8",
                "derived_verify_cmd": child_cmd,
                "approval_path": str(ap),
                "approval_sha256": runner.sha(ap),
                "approval_contract_digest": digest,
                "track3_change_dir": str(ext_ch),
                "track3_change_id": "ext-empty-cmds",
                "track3_verify_cmds": [],
                "track3_allowed_paths": [],
                "track3_verify_mode": "real",
                "track3_real_evidence_pattern": "PARENT_OK",
                "track3_accept_text": parent_contract["accept"],
                "track3_user_constraints": parent_contract["user_constraints"],
                "require_real_chain": True,
                "real_evidence_pattern": "PARENT_OK",
                "required_real_evidence_patterns": ["PARENT_OK"],
                "verify_steps": [child_cmd],
                "required_verify_steps": [],
                "effective_verification_policy": {
                    "verify_mode": "real",
                    "require_real_chain": True,
                    "required_verify_steps": [],
                    "verify_steps": [child_cmd],
                    "required_real_evidence_patterns": ["PARENT_OK"],
                },
            }
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(base_batch, "pre_verification")))
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(base_batch, "pre_signoff")))
            self.assertTrue(any("mock_only_verification" in e for e in runner.evaluate_deterministic_vetoes(base_batch, None, raw_dir)))

            # Codex counterexample: promote top-level required_verify_steps to [child_cmd] while keeping nested []
            tampered = dict(base_batch)
            tampered["required_verify_steps"] = [child_cmd]
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(tampered, "pre_verification")))
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(tampered, "pre_signoff")))

            # Also when parent has NO real_evidence_pattern, promoting required_verify_steps to [child_cmd] MUST still drift
            no_pat_ch = ext_specs / "ext-empty-nopat"
            (no_pat_ch / "specs" / "cap").mkdir(parents=True)
            (no_pat_ch / "proposal.md").write_text("---\nverify_mode: unit\n---\n# Ext No Pat\n", encoding="utf-8")
            (no_pat_ch / "design.md").write_text("# Design\nNo bash block.\n", encoding="utf-8")
            (no_pat_ch / "tasks.md").write_text("- [ ] 1. Implement\n", encoding="utf-8")
            (no_pat_ch / "specs" / "cap" / "spec.md").write_text("## ADDED Requirements\nSystem SHALL work.\n", encoding="utf-8")
            np_contract = ctl._normalize_track3_contract(repo, no_pat_ch, is_external_workbench=True)
            np_digest = np_contract["contract_digest"]
            np_req = repo / "docs" / "req" / "child-nopat.md"
            np_req.write_text(
                f"---\ncontract_kind: track3_derived\nparent_change_id: ext-empty-nopat\n"
                f"approval_reference: ref-np\ncontract_digest: {np_digest}\n"
                f"verify_cmd: {child_cmd}\n---\n# Child NP\n",
                encoding="utf-8",
            )
            np_ap = tmp_p / "ap-np.json"
            np_ap.write_text(json.dumps({"contract_digest": np_digest, "approval_reference": "ref-np"}), encoding="utf-8")
            np_batch = {
                "is_track3_contract": True,
                "is_track3_derived": True,
                "derived_req_path": str(np_req),
                "derived_req_sha256": runner.sha(np_req),
                "derived_approval_reference": "ref-np",
                "derived_verify_cmd": child_cmd,
                "approval_path": str(np_ap),
                "approval_sha256": runner.sha(np_ap),
                "approval_contract_digest": np_digest,
                "track3_change_dir": str(no_pat_ch),
                "track3_change_id": "ext-empty-nopat",
                "track3_verify_cmds": [],
                "track3_allowed_paths": [],
                "track3_verify_mode": "unit",
                "track3_real_evidence_pattern": "",
                "track3_accept_text": np_contract["accept"],
                "track3_user_constraints": np_contract["user_constraints"],
                "require_real_chain": False,
                "real_evidence_pattern": "",
                "required_real_evidence_patterns": [],
                "verify_steps": [child_cmd],
                "required_verify_steps": [child_cmd],
                "effective_verification_policy": {
                    "verify_mode": "unit",
                    "require_real_chain": False,
                    "required_verify_steps": [child_cmd],
                    "verify_steps": [child_cmd],
                    "required_real_evidence_patterns": [],
                },
            }
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(np_batch, "pre_verification")))
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(np_batch, "pre_signoff")))

    def test_p1_r7_02_cjk_adjacent_and_short_symbols_verified(self) -> None:
        pre_mr = _load("pre_mr_r8_p102", SCRIPTS / "pre_mr_review.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            raw = tmp_p / "raw"
            raw.mkdir()
            (raw / "git.changed_files.txt").write_text("M\tsrc/app.py\n", encoding="utf-8")
            (raw / "git.branch_diff.patch").write_text("diff --git a/src/app.py b/src/app.py\n+x=1\n", encoding="utf-8")
            work = tmp_p / "work"
            (work / "src").mkdir(parents=True)
            (work / "src" / "app.py").write_text(
                "def _resolve_context_file(p):\n    return p\n\ndef ok(req):\n    return _resolve_context_file(req)\n",
                encoding="utf-8",
            )

            def _run_reason(reason_text: str):
                def _inv(role: str, prompt: str, resume_session, is_arbiter: bool, fallback_prompt=None):
                    if role.startswith("reviewer_"):
                        cands = [{
                            "severity": "P1", "confidence": 85, "path": "src/app.py", "line": 4,
                            "root_cause": "auth bypass", "violated_invariant": "auth required",
                            "evidence": "ev", "target_counterfactual": "t",
                            "post_fix_counterfactual": "p", "fix_direction": "f",
                        }] if role.startswith("reviewer_a") else []
                        return 0, f"s-{role}", "```json\n" + json.dumps({
                            "role": role, "reviewed_files": ["src/app.py"], "fact_sources_checked": [],
                            "behavior_groups": [{"name": "g", "changed_files": ["src/app.py"], "invariants": ["i"], "safety": ["s"], "liveness": ["l"], "post_fix_counterfactuals": ["p"]}],
                            "axes": {"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}, "candidates": cands,
                        }) + "\n```", ""
                    return 0, "s-arb", "```json\n" + json.dumps({
                        "role": "arbiter", "reviewed_files": ["src/app.py"], "hunt_summary": "ok", "verification_summary": "ok",
                        "findings": [],
                        "reviewer_a_dispositions": [{"candidate_index": 0, "disposition": "rejected", "final_index": -1, "reason": reason_text}],
                        "reviewer_b_dispositions": [],
                    }) + "\n```", ""

                return pre_mr.run_dual_pre_mr_review(
                    batch_id="b-r8-cjk", raw=raw, work_cwd=work, req_path="(none)", accept_text="ok",
                    hunt_ref="hunt.md", snap_meta=None, require_real_chain=False, invoke_role=_inv,
                )

            # CJK-adjacent fabricated symbol -> MUST FAIL
            r_cjk_bad = _run_reason("src/app.py:1 已调用neverDefinedR4ExampleXYZ() 确认不存在该分支")
            self.assertTrue(r_cjk_bad["text"].startswith("AUTOLOOP_VERDICT: FAIL"))
            self.assertEqual(r_cjk_bad["unresolved_high_severity_count"], 1)
            self.assertFalse(r_cjk_bad["auto_repair_allowed"])
            # Short fabricated symbol zz() -> MUST FAIL
            r_short_bad = _run_reason("src/app.py:1 zz() 确认已有前置校验拦截该路径")
            self.assertTrue(r_short_bad["text"].startswith("AUTOLOOP_VERDICT: FAIL"))
            self.assertEqual(r_short_bad["unresolved_high_severity_count"], 1)
            self.assertFalse(r_short_bad["auto_repair_allowed"])
            # CJK-adjacent real symbol -> PASS
            r_cjk_ok = _run_reason("src/app.py:1 已调用_resolve_context_file() 确认存在防穿越检查")
            self.assertTrue(r_cjk_ok["text"].startswith("AUTOLOOP_VERDICT: PASS"), r_cjk_ok["text"])
            self.assertEqual(r_cjk_ok["unresolved_high_severity_count"], 0)
            # CJK-adjacent real short symbol ok() -> PASS
            r_short_ok = _run_reason("src/app.py:4 已调用ok() 确认存在前置校验拦截")
            self.assertTrue(r_short_ok["text"].startswith("AUTOLOOP_VERDICT: PASS"), r_short_ok["text"])
            self.assertEqual(r_short_ok["unresolved_high_severity_count"], 0)


class V3Batch1R9RegressionTests(unittest.TestCase):
    """R9 regression for Codex R8 finding: P1-R8-01."""

    def test_p1_r8_01_track3_requires_nonempty_verify_steps_no_verify_command_fallback(self) -> None:
        ctl = _load("ctl_r9_p101", SCRIPTS / "autoloop_ctl.py")
        runner = _load("runner_r9_p101", SCRIPTS / "gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            child_cmd = "python3 -m unittest child_ext"

            # Case 1: Non-derived external workbench empty parent cmds, verify_steps=[], non-empty verify_command -> BLOCKED
            ext_ch = tmp_p / "workbench" / "specs" / "ext-r9-empty"
            (ext_ch / "specs" / "cap").mkdir(parents=True)
            (ext_ch / "proposal.md").write_text("---\nverify_mode: unit\n---\n# Ext R9 Empty\n", encoding="utf-8")
            (ext_ch / "design.md").write_text("# Design\nNo bash block.\n", encoding="utf-8")
            (ext_ch / "tasks.md").write_text("- [ ] 1. Implement\n", encoding="utf-8")
            (ext_ch / "specs" / "cap" / "spec.md").write_text("## ADDED Requirements\nSystem SHALL work.\n", encoding="utf-8")
            parent_c = ctl._normalize_track3_contract(repo, ext_ch, is_external_workbench=True)
            digest = parent_c["contract_digest"]
            ap = tmp_p / "ap-empty.json"
            ap.write_text(json.dumps({"contract_digest": digest, "approval_reference": "ref-r9"}), encoding="utf-8")
            bad_fallback = {
                "is_track3_contract": True,
                "is_track3_derived": False,
                "approval_path": str(ap),
                "approval_sha256": runner.sha(ap),
                "approval_contract_digest": digest,
                "track3_change_dir": str(ext_ch),
                "track3_change_id": "ext-r9-empty",
                "track3_verify_cmds": [],
                "track3_allowed_paths": [],
                "track3_verify_mode": "unit",
                "track3_real_evidence_pattern": "",
                "track3_accept_text": parent_c["accept"],
                "track3_user_constraints": parent_c["user_constraints"],
                "require_real_chain": False,
                "real_evidence_pattern": "",
                "required_real_evidence_patterns": [],
                "verify_steps": [],
                "verify_command": child_cmd,
                "required_verify_steps": [],
                "effective_verification_policy": {
                    "verify_mode": "unit",
                    "require_real_chain": False,
                    "required_verify_steps": [],
                    "verify_steps": [],
                    "required_real_evidence_patterns": [],
                },
            }
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(bad_fallback, "pre_verification")))
            self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(bad_fallback, "pre_signoff")))

            # Also verify non-empty verify_command cannot pass when verify_steps is missing or null
            for label, mut in (
                ("missing_steps", lambda b: b.pop("verify_steps", None)),
                ("none_steps", lambda b: b.__setitem__("verify_steps", None)),
                ("blank_step", lambda b: b.__setitem__("verify_steps", ["   "])),
            ):
                b = dict(bad_fallback)
                mut(b)
                self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(b, "pre_verification")), label)
                self.assertTrue(any("approval_drift" in e for e in runner._verify_track3_approval_checkpoint(b, "pre_signoff")), label)

            # Case 2: Derived empty parent cmds, NO parent pattern, valid child step -> ALLOWED
            child_req = repo / "docs" / "req" / "child-r9.md"
            child_req.parent.mkdir(parents=True, exist_ok=True)
            child_req.write_text(
                f"---\ncontract_kind: track3_derived\nparent_change_id: ext-r9-empty\n"
                f"approval_reference: ref-r9\ncontract_digest: {digest}\n"
                f"verify_cmd: {child_cmd}\n---\n# Child R9\n",
                encoding="utf-8",
            )
            good_derived = {
                **bad_fallback,
                "is_track3_derived": True,
                "derived_req_path": str(child_req),
                "derived_req_sha256": runner.sha(child_req),
                "derived_approval_reference": "ref-r9",
                "derived_verify_cmd": child_cmd,
                "verify_steps": [child_cmd],
                "effective_verification_policy": {
                    "verify_mode": "unit",
                    "require_real_chain": False,
                    "required_verify_steps": [],
                    "verify_steps": [child_cmd],
                    "required_real_evidence_patterns": [],
                },
            }
            self.assertEqual(runner._verify_track3_approval_checkpoint(good_derived, "pre_verification"), [])
            self.assertEqual(runner._verify_track3_approval_checkpoint(good_derived, "pre_signoff"), [])

            # Case 3: Normal non-derived approved steps -> ALLOWED
            in_ch = _make_openspec_change(repo, "feat-r9-ok")
            ok_cmds = ["openspec validate feat-r9-ok --strict"]
            ok_c = ctl._normalize_track3_contract(repo, in_ch, is_external_workbench=False)
            ok_digest = ok_c["contract_digest"]
            ok_ap = tmp_p / "ap-ok.json"
            ok_ap.write_text(json.dumps({"contract_digest": ok_digest, "approval_reference": "ref-ok"}), encoding="utf-8")
            good_nonderived = {
                "is_track3_contract": True,
                "is_track3_derived": False,
                "approval_path": str(ok_ap),
                "approval_sha256": runner.sha(ok_ap),
                "approval_contract_digest": ok_digest,
                "track3_change_dir": str(in_ch),
                "track3_change_id": "feat-r9-ok",
                "track3_verify_cmds": ok_cmds,
                "track3_allowed_paths": [],
                "track3_verify_mode": "",
                "track3_real_evidence_pattern": "",
                "track3_accept_text": ok_c["accept"],
                "track3_user_constraints": ok_c["user_constraints"],
                "require_real_chain": False,
                "real_evidence_pattern": "",
                "required_real_evidence_patterns": [],
                "verify_steps": ok_cmds,
                "required_verify_steps": ok_cmds,
                "effective_verification_policy": {
                    "verify_mode": "",
                    "require_real_chain": False,
                    "required_verify_steps": ok_cmds,
                    "verify_steps": ok_cmds,
                    "required_real_evidence_patterns": [],
                },
            }
            self.assertEqual(runner._verify_track3_approval_checkpoint(good_nonderived, "pre_verification"), [])
            self.assertEqual(runner._verify_track3_approval_checkpoint(good_nonderived, "pre_signoff"), [])


if __name__ == "__main__":
    unittest.main()
