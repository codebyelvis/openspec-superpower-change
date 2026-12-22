#!/usr/bin/env python3
"""RED/GREEN stdlib tests for S13: autoloop intent provenance, optional path allowlist,
rename/untracked manifest integrity, and data-access fast escalation.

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
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout


def _init_repo(repo: Path) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "dev@example.com")
    _git(repo, "config", "user.name", "dev")
    (repo / "README.md").write_text("init\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-qm", "chore(init): bootstrap repo\n\n- add initial readme")
    return _git(repo, "branch", "--show-current").strip()


def _write_fake_pass_agy(script_path: Path) -> None:
    script_path.write_text(
        "#!/usr/bin/env python3\n"
        "import json\n"
        "print(json.dumps({'event': 'init', 'conversation_id': 'conv-s13-pass'}), flush=True)\n"
        "print(json.dumps({'event': 'result', 'result': {'conversation_id': 'conv-s13-pass', "
        "'status': 'SUCCESS', 'response': 'AUTOLOOP_VERDICT: PASS\\n0 阻塞发现\\nhunt: n/a'}}), flush=True)\n",
        encoding="utf-8",
    )
    script_path.chmod(0o755)


def _run_gov_runner(batch_file: Path, folder: Path, cwd: Path, run_id: str) -> subprocess.CompletedProcess:
    folder.mkdir(parents=True, exist_ok=True)
    return subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/gov_runner.py"),
            "--batch",
            str(batch_file),
            "--folder",
            str(folder),
            "--session",
            f"s-{run_id}",
            "--resume",
            "",
            "--cwd",
            str(cwd),
        ],
        env={**os.environ, "AGENT_AUTOLOOP_RUN": run_id},
        capture_output=True,
        text=True,
        check=True,
    )


class AutoloopIntentScopeGatesTests(unittest.TestCase):
    def test_init_req_renders_intent_split_and_run_surfaces_assumptions(self) -> None:
        ctl = _load_module("autoloop_ctl_s13_1", ROOT / "scripts/autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            state_dir = tmp_p / "state"
            batches_dir = state_dir / "batches"
            batches_dir.mkdir(parents=True)

            # 1. Legacy init-req without provenance flags must stay byte-identical
            with mock.patch.object(ctl, "INDEX_FILE", state_dir / "project-index.json"):
                buf_legacy = io.StringIO()
                with redirect_stdout(buf_legacy):
                    rc = ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo),
                            out_dir="",
                            slug="2026-12-08-legacy",
                            title="旧格式测试",
                            summary="- 只修改订单导出",
                            cmd="python3 -m unittest",
                            accept="2. 业务判据：导出成功。",
                            user_constraints="",
                            assumptions="",
                            allowed_path=[],
                        )
                    )
                self.assertEqual(rc, 0)
                legacy_path = repo / "docs/req/2026-12-08-legacy.md"
                expected_legacy = (
                    '---\nreq_id: 2026-12-08-legacy\nstatus: ready\nverify_cmd: "python3 -m unittest"\n---\n\n'
                    "# 旧格式测试\n\n"
                    "## 需求与边界\n\n- 只修改订单导出\n\n"
                    "## 验收标准\n\n1. 命令验收：`python3 -m unittest` 退出码为 `0`。\n2. 业务判据：导出成功。\n"
                )
                self.assertEqual(legacy_path.read_text(encoding="utf-8"), expected_legacy)
                parsed_legacy = ctl.parse_req_markdown(legacy_path)
                self.assertEqual(parsed_legacy["agent_assumptions"], "")

                # 2. Distilled init-req with both --user-constraints and --assumptions
                buf_split = io.StringIO()
                with redirect_stdout(buf_split):
                    rc = ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo),
                            out_dir="",
                            slug="2026-12-08-split",
                            title="订单导出",
                            summary="- 范围：订单导出模块",
                            cmd="python3 -m unittest",
                            accept="2. 业务判据：导出分页正确。",
                            user_constraints="只改订单导出",
                            assumptions="默认分页 100 条",
                            allowed_path=[],
                        )
                    )
                self.assertEqual(rc, 0)
                split_path = repo / "docs/req/2026-12-08-split.md"
                split_text = split_path.read_text(encoding="utf-8")
                self.assertIn("### 用户原话硬约束\n\n只改订单导出", split_text)
                self.assertIn("### Agent 提炼默认假设\n\n默认分页 100 条", split_text)
                parsed_split = ctl.parse_req_markdown(split_path)
                self.assertEqual(parsed_split["agent_assumptions"], "默认分页 100 条")
                matched = ctl.match_project_req(repo)
                self.assertTrue(matched["matched"])
                self.assertEqual(matched["agent_assumptions"], "默认分页 100 条")

                # 3. Single-sided provenance renders "无" on the empty side
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo),
                            out_dir="",
                            slug="2026-12-08-one-side",
                            title="单边约束",
                            summary="- 范围摘要",
                            cmd="python3 -m unittest",
                            accept="2. 业务判据：ok",
                            user_constraints="不得修改接口签名",
                            assumptions="",
                            allowed_path=[],
                        )
                    )
                one_side_txt = (repo / "docs/req/2026-12-08-one-side.md").read_text(encoding="utf-8")
                self.assertIn("### 用户原话硬约束\n\n不得修改接口签名", one_side_txt)
                self.assertIn("### Agent 提炼默认假设\n\n无", one_side_txt)
                self.assertEqual(ctl.parse_req_markdown(repo / "docs/req/2026-12-08-one-side.md")["agent_assumptions"], "无")

                # 4. cmd_run echoes agent_assumptions in final JSON without changing verdict
                fake_emit = subprocess.CompletedProcess(args=["al"], returncode=0, stdout="ok", stderr="")
                with (
                    mock.patch.object(ctl, "BATCHES_DIR", batches_dir),
                    mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                    mock.patch.object(ctl.subprocess, "run", return_value=fake_emit),
                    mock.patch.object(ctl, "collect_result", return_value={"batch_id": "b1", "verdict": "PASS"}),
                ):
                    run_buf = io.StringIO()
                    with redirect_stdout(run_buf):
                        rc_run = ctl.cmd_run(
                            argparse.Namespace(
                                cwd=str(repo),
                                req=str(split_path),
                                accept="",
                                cmd="",
                                base_ref="",
                                commit_msg_file="",
                                commit_policy="",
                                commit_profile="initial",
                                review_profile="fast",
                                model="",
                                timeout=60,
                                async_mode=False,
                            )
                        )
                    self.assertEqual(rc_run, 0)
                    run_out = json.loads(run_buf.getvalue())
                    self.assertEqual(run_out["verdict"], "PASS")
                    self.assertEqual(run_out["agent_assumptions"], "默认分页 100 条")

    def test_prompts_contain_assumption_and_real_chain_rules(self) -> None:
        ctl = _load_module("autoloop_ctl_s13_2", ROOT / "scripts/autoloop_ctl.py")
        rule_assumption = (
            "- 需求文档中 `### Agent 提炼默认假设` 仅为执行端自填默认值，不是用户授权的需求；"
            "若某条假设与 `### 用户原话硬约束` 冲突，或代码按假设缩窄了用户硬约束，"
            "必须输出 `AUTOLOOP_VERDICT: FAIL` 并给出需求文档对应行。"
        )
        rule_real_chain = (
            "- 仅当验收标准明确要求真实数据源/端到端/真机链路，而 `verify.stdout`/`verify.stderr` 显示只执行了 Mock 或局部单测时，"
            "必须输出 `AUTOLOOP_VERDICT: FAIL` 并指出缺失链路；验收标准未要求时，"
            "在验证摘要追加一行 `验证未覆盖：<一句话>`，不得据此判 `FAIL`。"
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            req_path = repo / "docs/req/2026-12-08-p.md"
            req_path.parent.mkdir(parents=True)
            req_path.write_text(
                '---\nreq_id: 2026-12-08-p\nstatus: ready\nverify_cmd: "python3 -m unittest"\n---\n# T\n## 验收标准\n- ok\n',
                encoding="utf-8",
            )
            batches_dir = tmp_p / "batches"
            batches_dir.mkdir()
            fake_emit = subprocess.CompletedProcess(args=["al"], returncode=0, stdout="ok", stderr="")

            for profile in ("fast", "pre-mr"):
                for old in batches_dir.glob("*.json"):
                    old.unlink()
                with (
                    mock.patch.object(ctl, "BATCHES_DIR", batches_dir),
                    mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                    mock.patch.object(ctl.subprocess, "run", return_value=fake_emit),
                ):
                    with redirect_stdout(io.StringIO()):
                        rc = ctl.cmd_run(
                            argparse.Namespace(
                                cwd=str(repo),
                                req=str(req_path),
                                accept="",
                                cmd="",
                                base_ref="HEAD" if profile == "pre-mr" else "",
                                commit_msg_file="",
                                commit_policy="",
                                commit_profile="initial",
                                review_profile=profile,
                                model="",
                                timeout=60,
                                async_mode=True,
                            )
                        )
                self.assertEqual(rc, 0)
                batch_files = list(batches_dir.glob("*.json"))
                self.assertEqual(len(batch_files), 1)
                prompt = json.loads(batch_files[0].read_text(encoding="utf-8"))["pi_prompt"]
                self.assertIn(rule_assumption, prompt, profile)
                self.assertIn(rule_real_chain, prompt, profile)
                # Both rules must appear before the profile-specific final rule
                final_marker = (
                    "- 每个 `FAIL` 发现必须同时给出本次 Diff 内的准确 `path:line`"
                    if profile == "pre-mr"
                    else "- 仅当 `verify.exit` 为 `0`、需求与验收标准已满足"
                )
                self.assertLess(prompt.index(rule_assumption), prompt.index(final_marker), profile)
                self.assertLess(prompt.index(rule_real_chain), prompt.index(final_marker), profile)

    def test_allowed_paths_raw_parsing_and_entry_validation(self) -> None:
        ctl = _load_module("autoloop_ctl_s13_3", ROOT / "scripts/autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            batches_dir = tmp_p / "batches"
            batches_dir.mkdir()

            # Absent key -> allowed_paths_raw is None
            p_absent = repo / "docs/req/absent.md"
            p_absent.parent.mkdir(parents=True)
            p_absent.write_text(
                '---\nreq_id: absent\nstatus: ready\nverify_cmd: "true"\n---\n# T\n',
                encoding="utf-8",
            )
            self.assertIsNone(ctl.parse_req_markdown(p_absent)["allowed_paths_raw"])

            # Empty array [] -> disabled and valid
            p_empty = repo / "docs/req/empty.md"
            p_empty.write_text(
                '---\nreq_id: empty\nstatus: ready\nverify_cmd: "true"\nallowed_paths: []\n---\n# T\n',
                encoding="utf-8",
            )
            self.assertEqual(ctl.parse_req_markdown(p_empty)["allowed_paths_raw"], "[]")
            self.assertEqual(ctl._validate_allowed_paths("[]"), [])

            # Invalid frontmatter forms must surface raw unstripped text and exit BLOCKED before writing batch/emit
            bad_fm_cases = [
                ("quoted_array", "allowed_paths: '[\"src/**\"]'"),
                ("double_quoted_str", 'allowed_paths: "src/**"'),
                ("empty_str", "allowed_paths:"),
                ("multiline_yaml", "allowed_paths:\n  - src/order/**"),
                ("broken_json", "allowed_paths: [1, 2"),
                ("json_object", 'allowed_paths: {"a": 1}'),
                ("non_string_elem", "allowed_paths: [1]"),
                ("empty_elem", 'allowed_paths: [""]'),
                ("abs_path", 'allowed_paths: ["/etc/passwd"]'),
                ("drive_letter", 'allowed_paths: ["C:/temp/a.py"]'),
                ("backslash", 'allowed_paths: ["src\\\\order\\\\a.py"]'),
                ("dot_seg", 'allowed_paths: ["./src/a.py"]'),
                ("dotdot_seg", 'allowed_paths: ["../x"]'),
                ("interior_dotdot", 'allowed_paths: ["src/../x"]'),
                ("interior_empty_seg", 'allowed_paths: ["src//a.py"]'),
                ("double_trailing_slash", 'allowed_paths: ["src/order//"]'),
                ("partial_globstar", 'allowed_paths: ["a**b"]'),
                ("partial_globstar_seg", 'allowed_paths: ["src/foo**bar/a.py"]'),
            ]
            for label, fm_line in bad_fm_cases:
                req_f = repo / f"docs/req/bad-{label}.md"
                req_f.write_text(
                    f'---\nreq_id: bad-{label}\nstatus: ready\nverify_cmd: "true"\n{fm_line}\n---\n# T\n',
                    encoding="utf-8",
                )
                raw_val = ctl.parse_req_markdown(req_f)["allowed_paths_raw"]
                self.assertIsNotNone(raw_val, label)
                emit_mock = mock.MagicMock()
                with (
                    mock.patch.object(ctl, "BATCHES_DIR", batches_dir),
                    mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                    mock.patch.object(ctl.subprocess, "run", emit_mock),
                ):
                    with self.assertRaises(SystemExit, msg=label) as ctx:
                        ctl.cmd_run(
                            argparse.Namespace(
                                cwd=str(repo),
                                req=str(req_f),
                                accept="",
                                cmd="",
                                base_ref="",
                                commit_msg_file="",
                                commit_policy="",
                                commit_profile="initial",
                                review_profile="fast",
                                model="",
                                timeout=60,
                                async_mode=True,
                            )
                        )
                self.assertIn("BLOCKED", str(ctx.exception), label)
                self.assertEqual(list(batches_dir.glob("*.json")), [], label)
                emit_mock.assert_not_called()

            # init-req --allowed-path validates before writing and persists single-line JSON array
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx.json"),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", tmp_p / "scope-locks"),
            ):
                with self.assertRaises(SystemExit) as ctx_bad:
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo),
                            out_dir="",
                            slug="2026-12-08-bad-init",
                            title="Bad",
                            summary="- x",
                            cmd="true",
                            accept="- ok",
                            user_constraints="",
                            assumptions="",
                            allowed_path=["../escape"],
                        )
                    )
                self.assertIn("BLOCKED", str(ctx_bad.exception))
                self.assertFalse((repo / "docs/req/2026-12-08-bad-init.md").exists())

                with redirect_stdout(io.StringIO()):
                    rc_ok = ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo),
                            out_dir="",
                            slug="2026-12-08-good-init",
                            title="Good",
                            summary="- x",
                            cmd="true",
                            accept="- ok",
                            user_constraints="",
                            assumptions="",
                            allowed_path=["src/order/**", "tests/**/test_order*.py"],
                        )
                    )
                self.assertEqual(rc_ok, 0)
                good_txt = (repo / "docs/req/2026-12-08-good-init.md").read_text(encoding="utf-8")
                self.assertIn('allowed_paths: ["src/order/**", "tests/**/test_order*.py"]', good_txt)

            # OpenSpec change source now enforces allowed_paths validation (MODIFIED spec in Batch 1)
            ch_dir = repo / "openspec/changes/demo-change"
            ch_dir.mkdir(parents=True)
            (ch_dir / "proposal.md").write_text(
                "---\nallowed_paths: not-a-json-array\n---\n# Demo\n",
                encoding="utf-8",
            )
            (ch_dir / "tasks.md").write_text("- [ ] 1.1 todo\n", encoding="utf-8")
            fake_emit = subprocess.CompletedProcess(args=["al"], returncode=0, stdout="ok", stderr="")
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx-os.json"),
                mock.patch.object(ctl, "BATCHES_DIR", batches_dir),
                mock.patch.object(ctl, "APPROVALS_DIR", tmp_p / "approvals-os"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl.subprocess, "run", return_value=fake_emit),
                mock.patch.object(ctl, "default_req_dir", return_value=tmp_p / "empty-req-dir"),
            ):
                with self.assertRaises(SystemExit) as ctx_bad_os:
                    ctl.cmd_run(
                        argparse.Namespace(
                            cwd=str(repo),
                            req="",
                            accept="",
                            cmd="python3 -m unittest",
                            base_ref="",
                            commit_msg_file="",
                            commit_policy="",
                            commit_profile="initial",
                            review_profile="fast",
                            model="",
                            timeout=60,
                            async_mode=True,
                        )
                    )
            self.assertIn("invalid allowed_paths", str(ctx_bad_os.exception))

            # Valid OpenSpec allowed_paths requires approval first, then binds scope lock & batch payload
            (ch_dir / "proposal.md").write_text(
                '---\nallowed_paths: ["src/core/**"]\n---\n# Demo\n',
                encoding="utf-8",
            )
            approvals_os = tmp_p / "approvals-os"
            locks_os = tmp_p / "locks-os"
            with (
                mock.patch.object(ctl, "INDEX_FILE", tmp_p / "idx-os.json"),
                mock.patch.object(ctl, "BATCHES_DIR", batches_dir),
                mock.patch.object(ctl, "APPROVALS_DIR", approvals_os),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", locks_os),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl.subprocess, "run", return_value=fake_emit),
                mock.patch.object(ctl, "default_req_dir", return_value=tmp_p / "empty-req-dir"),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_approve_change(
                        argparse.Namespace(
                            cwd=str(repo),
                            change_id="demo-change",
                            change_dir="",
                            reference="user approved demo-change",
                            source="user-cli",
                        )
                    )
                    rc_os = ctl.cmd_run(
                        argparse.Namespace(
                            cwd=str(repo),
                            req="",
                            accept="",
                            cmd="",
                            base_ref="",
                            commit_msg_file="",
                            commit_policy="",
                            commit_profile="initial",
                            review_profile="fast",
                            model="",
                            timeout=60,
                            async_mode=True,
                        )
                    )
            self.assertEqual(rc_os, 0)
            os_batch = json.loads(list(batches_dir.glob("*.json"))[0].read_text(encoding="utf-8"))
            self.assertEqual(os_batch["allowed_paths"], ["src/core/**"])
            self.assertTrue(os_batch["is_track3_contract"])

    def test_path_glob_semantics(self) -> None:
        runner = _load_module("gov_runner_s13_glob", ROOT / "scripts/gov_runner.py")
        m = runner._path_glob_match
        # src/**/*.py -> zero or more directories
        self.assertTrue(m("src/app.py", "src/**/*.py"))
        self.assertTrue(m("src/a/b.py", "src/**/*.py"))
        self.assertFalse(m("other/app.py", "src/**/*.py"))
        self.assertFalse(m("src/app.txt", "src/**/*.py"))
        # *.md -> single segment only
        self.assertTrue(m("README.md", "*.md"))
        self.assertFalse(m("references/x.md", "*.md"))
        # src/*.py -> must not cross /
        self.assertTrue(m("src/app.py", "src/*.py"))
        self.assertFalse(m("src/auth/jwt.py", "src/*.py"))
        # **/OrderMapper.xml
        self.assertTrue(m("OrderMapper.xml", "**/OrderMapper.xml"))
        self.assertTrue(m("a/b/OrderMapper.xml", "**/OrderMapper.xml"))
        self.assertFalse(m("a/b/UserMapper.xml", "**/OrderMapper.xml"))
        # src/order/** and src/order/
        self.assertTrue(m("src/order/a.java", "src/order/**"))
        self.assertTrue(m("src/order/a/b.java", "src/order/**"))
        self.assertFalse(m("src/orders/a.java", "src/order/**"))
        self.assertTrue(m("src/order/a.java", "src/order/"))
        self.assertFalse(m("src/orders/a.java", "src/order/"))
        # Trailing-slash with wildcards
        self.assertTrue(m("packages/a/src/x.ts", "packages/*/src/"))
        self.assertTrue(m("packages/a/src/sub/x.ts", "packages/*/src/"))
        self.assertFalse(m("packages/a/b/src/x.ts", "packages/*/src/"))
        self.assertTrue(m("mapper/A.xml", "**/mapper/"))
        self.assertTrue(m("m/mapper/A.xml", "**/mapper/"))
        self.assertTrue(m("m/mapper/sub/B.xml", "**/mapper/"))
        self.assertTrue(m("src/a.py", "src/**/"))
        self.assertTrue(m("src/x/y/z.py", "src/**/"))
        # ? must not match /
        self.assertTrue(m("src/ab.py", "src/a?.py"))
        self.assertFalse(m("src/a/b.py", "src/a?.py"))

    def test_allowed_paths_veto_rename_untracked_exempt_and_fail_closed(self) -> None:
        ctl = _load_module("autoloop_ctl_s13_5", ROOT / "scripts/autoloop_ctl.py")
        runner = _load_module("gov_runner_s13_5", ROOT / "scripts/gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            fake_agy = tmp_p / "fake-agy.py"
            _write_fake_pass_agy(fake_agy)

            # Case 1: Subdirectory --cwd + symlinked --req + untracked req exempt + sibling untracked leak vetoed
            repo = tmp_p / "repo-sub"
            _init_repo(repo)
            sub_dir = repo / "sub"
            (sub_dir / "src").mkdir(parents=True)
            (sub_dir / "docs/req").mkdir(parents=True)
            (repo / "other").mkdir(parents=True)
            req_real = sub_dir / "docs/req/2026-12-08-sub.md"
            req_real.write_text(
                '---\nreq_id: 2026-12-08-sub\nstatus: ready\nverify_cmd: "printf \'Ran 1 test in 0.01s\\n\'"\n'
                'allowed_paths: ["sub/src/**"]\n---\n# Sub\n',
                encoding="utf-8",
            )
            # Symlink pointing to req_real to test symlink resolution (like /tmp -> /private/tmp on macOS)
            req_link_dir = tmp_p / "sym-root"
            os.symlink(str(repo), str(req_link_dir))
            req_via_symlink = req_link_dir / "sub/docs/req/2026-12-08-sub.md"

            (sub_dir / "src/new.py").write_text("x = 1\n", encoding="utf-8")
            (repo / "other/leak.py").write_text("leak = 1\n", encoding="utf-8")

            # Use cmd_run (async mocked emit; real git runs passthrough) to build the exact batch payload from subdirectory cwd + symlinked req
            batches_dir = tmp_p / "batches-sub"
            batches_dir.mkdir()
            real_subproc_run = subprocess.run

            def _passthrough_git_mock_emit(cmd, *args, **kwargs):
                if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "git":
                    return real_subproc_run(cmd, *args, **kwargs)
                return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="ok", stderr="")

            with (
                mock.patch.object(ctl, "BATCHES_DIR", batches_dir),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", tmp_p / "scope-locks"),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl.subprocess, "run", side_effect=_passthrough_git_mock_emit),
            ):
                with redirect_stdout(io.StringIO()):
                    rc = ctl.cmd_run(
                        argparse.Namespace(
                            cwd=str(sub_dir),
                            req=str(req_via_symlink),
                            accept="",
                            cmd="",
                            base_ref="",
                            commit_msg_file="",
                            commit_policy="",
                            commit_profile="initial",
                            review_profile="fast",
                            model="",
                            timeout=60,
                            async_mode=True,
                        )
                    )
            self.assertEqual(rc, 0)
            batch_file = list(batches_dir.glob("*.json"))[0]
            batch = json.loads(batch_file.read_text(encoding="utf-8"))
            self.assertEqual(batch["allowed_paths"], ["sub/src/**"])
            self.assertEqual(batch["allowed_paths_exempt"], ["sub/docs/req/2026-12-08-sub.md"])

            # Patch batch runner paths to isolated temp dirs and execute gov_runner
            ev_leak = tmp_p / "ev-leak"
            batch.update(
                {
                    "ledger_dir": str(tmp_p / "ledger-leak"),
                    "evidence_dir": str(ev_leak),
                    "stop_cmd": ["true"],
                    "pi_cmd": [sys.executable, str(fake_agy), "--model", "gemini-4-carbon-medium", "--output-format", "stream-json"],
                }
            )
            batch_file.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")
            _run_gov_runner(batch_file, tmp_p / "701-1", sub_dir, "701")

            changed_txt = (ev_leak / "run-701/attempt-1/git.changed_files.txt").read_text(encoding="utf-8")
            self.assertIn("?\tsub/docs/req/2026-12-08-sub.md", changed_txt)
            self.assertIn("?\tsub/src/new.py", changed_txt)
            self.assertIn("?\tother/leak.py", changed_txt)
            rc_leak = json.loads((ev_leak / "run-701/receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc_leak["verdict"], "FAIL")
            self.assertFalse(rc_leak["cli_launched"])
            self.assertEqual(rc_leak["failure_kind"], "scope_violation")
            self.assertEqual(rc_leak["allowed_paths"], ["sub/src/**"])
            self.assertTrue(any("other/leak.py" in e for e in rc_leak["veto_errors"]))
            self.assertFalse(any("sub/docs/req/2026-12-08-sub.md" in e for e in rc_leak["veto_errors"]))
            self.assertFalse(any("sub/src/new.py" in e for e in rc_leak["veto_errors"]))

            # Remove sibling leak -> now only in-scope file + exempt req file remain -> PASS
            (repo / "other/leak.py").unlink()
            ev_ok = tmp_p / "ev-ok"
            batch["evidence_dir"] = str(ev_ok)
            batch["ledger_dir"] = str(tmp_p / "ledger-ok")
            batch["batch_id"] = "b-sub-ok"
            batch_file.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")
            _run_gov_runner(batch_file, tmp_p / "702-1", sub_dir, "702")
            rc_ok = json.loads((ev_ok / "run-702/receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc_ok["verdict"], "PASS")
            self.assertTrue(rc_ok["cli_launched"])
            self.assertEqual(rc_ok["allowed_paths"], ["sub/src/**"])

            # Case 2: Out-of-scope deletion and rename fail; in-scope rename passes
            raw_r = tmp_p / "raw-rename"
            raw_r.mkdir()
            (raw_r / "verify.exit").write_text("0\n", encoding="utf-8")
            (raw_r / "git.changed_files.txt").write_text(
                "R100\tsrc/order/a.py\tsrc/order/b.py\nM\tsrc/order/c.py\n?\tdocs/req/x.md\n",
                encoding="utf-8",
            )
            errs_in = runner.evaluate_deterministic_vetoes(
                {"review_profile": "fast", "allowed_paths": ["src/order/"], "allowed_paths_exempt": ["docs/req/x.md"]},
                {"base_status": "resolved", "working_dirty": True, "untracked_count": 1, "truncated": False, "branch_diff_bytes": 10},
                raw_r,
            )
            self.assertEqual(errs_in, [])

            (raw_r / "git.changed_files.txt").write_text(
                "D\tsrc/user/old.py\nR100\tsrc/other/from.py\tsrc/order/to.py\n",
                encoding="utf-8",
            )
            errs_out = runner.evaluate_deterministic_vetoes(
                {"review_profile": "fast", "allowed_paths": ["src/order/**"], "allowed_paths_exempt": []},
                {"base_status": "resolved", "working_dirty": True, "untracked_count": 0, "truncated": False, "branch_diff_bytes": 10},
                raw_r,
            )
            self.assertEqual(len(errs_out), 1)
            self.assertTrue(errs_out[0].startswith("越界修改（allowed_paths）："))
            self.assertIn("src/other/from.py", errs_out[0])
            self.assertIn("src/user/old.py", errs_out[0])

            # Case 3: Non-Git directory with non-empty allowed_paths fails closed with scope_violation
            non_git = tmp_p / "non-git-dir"
            non_git.mkdir()
            ev_ng = tmp_p / "ev-ng"
            b_ng = tmp_p / "b-ng.json"
            b_ng.write_text(
                json.dumps(
                    {
                        "batch_id": "b-ng",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "fast",
                        "allowed_paths": ["src/**"],
                        "allowed_paths_exempt": [],
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(non_git),
                        "verify_command": "printf 'Ran 1 test in 0.01s\\n'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "ledger-ng"),
                        "evidence_dir": str(ev_ng),
                        "stop_cmd": ["true"],
                        "pi_cmd": [sys.executable, str(fake_agy)],
                        "pi_prompt": "p {RAW} {CWD}",
                    }
                ),
                encoding="utf-8",
            )
            _run_gov_runner(b_ng, tmp_p / "703-1", non_git, "703")
            rc_ng = json.loads((ev_ng / "run-703/receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc_ng["verdict"], "FAIL")
            self.assertFalse(rc_ng["cli_launched"])
            self.assertEqual(rc_ng["failure_kind"], "scope_violation")
            self.assertTrue(any("缺少 git.changed_files.txt" in e for e in rc_ng["veto_errors"]))

            # Case 4: empty_test_execution takes precedence over scope_violation
            b_prio = tmp_p / "b-prio.json"
            ev_prio = tmp_p / "ev-prio"
            b_prio.write_text(
                json.dumps(
                    {
                        "batch_id": "b-prio",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "fast",
                        "allowed_paths": ["src/**"],
                        "allowed_paths_exempt": [],
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(non_git),
                        "verify_command": "printf 'Ran 0 tests in 0.001s\\n'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "ledger-prio"),
                        "evidence_dir": str(ev_prio),
                        "stop_cmd": ["true"],
                        "pi_cmd": [sys.executable, str(fake_agy)],
                        "pi_prompt": "p {RAW} {CWD}",
                    }
                ),
                encoding="utf-8",
            )
            _run_gov_runner(b_prio, tmp_p / "704-1", non_git, "704")
            rc_prio = json.loads((ev_prio / "run-704/receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc_prio["failure_kind"], "empty_test_execution")

    def test_committed_rename_source_survives_working_overwrite(self) -> None:
        runner = _load_module("gov_runner_s13_6", ROOT / "scripts/gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo-ren"
            base = _init_repo(repo)
            (repo / "src/auth").mkdir(parents=True)
            (repo / "src/order").mkdir(parents=True)
            (repo / "src/auth/A.py").write_text("def token():\n    return 'secret'\n", encoding="utf-8")
            (repo / "src/order/keep.py").write_text("def keep():\n    return 1\n", encoding="utf-8")
            _git(repo, "add", ".")
            _git(repo, "commit", "-qm", "feat: add auth and order")

            _git(repo, "checkout", "-qb", "feat/ren", base)
            _git(repo, "mv", "src/auth/A.py", "src/order/A.py")
            _git(repo, "mv", "src/order/keep.py", "src/order/kept.py")
            _git(repo, "commit", "-qm", "refactor: move files into order")

            # Working tree modifies src/order/A.py (overwriting destination key of committed rename),
            # while src/order/kept.py is NOT touched in working tree (must not get duplicate D row)
            (repo / "src/order/A.py").write_text("def token():\n    return 'changed'\n", encoding="utf-8")

            raw = tmp_p / "raw"
            raw.mkdir()
            (raw / "verify.exit").write_text("0\n", encoding="utf-8")
            snap = runner.capture_git_snapshot(str(repo), raw, base_ref=base, review_profile="fast")
            lines = (raw / "git.changed_files.txt").read_text(encoding="utf-8").splitlines()
            self.assertIn("D\tsrc/auth/A.py", lines)
            self.assertIn("M\tsrc/order/A.py", lines)
            # Non-overwritten rename keeps single R line, no duplicate D row for src/order/keep.py
            self.assertNotIn("D\tsrc/order/keep.py", lines)
            self.assertTrue(any(ln.startswith("R") and "src/order/keep.py\tsrc/order/kept.py" in ln for ln in lines))

            # Both allowlist and escalation must see src/auth/A.py
            errs = runner.evaluate_deterministic_vetoes(
                {"review_profile": "fast", "allowed_paths": ["src/order/**"], "allowed_paths_exempt": []},
                snap,
                raw,
            )
            self.assertEqual(len(errs), 1)
            self.assertIn("src/auth/A.py", errs[0])
            escalated = runner._detect_escalated_paths_from_changed_file(raw / "git.changed_files.txt")
            self.assertIn("src/auth/A.py", escalated)

    def test_data_access_paths_escalate_including_impl_and_test_paths_do_not(self) -> None:
        runner = _load_module("gov_runner_s13_7", ROOT / "scripts/gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            changed_pos = tmp_p / "pos.txt"
            changed_pos.write_text(
                "\n".join(
                    [
                        "M\tsrc/main/resources/mapper/OrderMapper.xml",
                        "M\tsrc/main/java/x/OrderDaoImpl.java",
                        "M\tsrc/main/java/x/infra/FooRepositoryImpl.java",
                        "M\tapp/connectors/kingbase_client.py",
                        "M\tsrc/main/java/x/ItemDao.java",
                        "M\tsrc/main/java/x/DataConnector.java",
                        "M\tsrc/repositories/user.py",
                        "M\tsrc/daos/order.py",
                        "M\tsrc/mappers/row.py",
                        "M\tsrc/app.py",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            escalated = runner._detect_escalated_paths_from_changed_file(changed_pos)
            self.assertEqual(
                escalated,
                sorted(
                    [
                        "src/main/resources/mapper/OrderMapper.xml",
                        "src/main/java/x/OrderDaoImpl.java",
                        "src/main/java/x/infra/FooRepositoryImpl.java",
                        "app/connectors/kingbase_client.py",
                        "src/main/java/x/ItemDao.java",
                        "src/main/java/x/DataConnector.java",
                        "src/repositories/user.py",
                        "src/daos/order.py",
                        "src/mappers/row.py",
                    ]
                ),
            )
            self.assertNotIn("src/app.py", escalated)

            changed_neg = tmp_p / "neg.txt"
            changed_neg.write_text(
                "\n".join(
                    [
                        "M\tsrc/test/java/x/OrderMapperTest.java",
                        "M\tdocs/dao.md",
                        "M\ttests/test_repository_impl.py",
                        "M\tfixtures/connector_stub.py",
                        "M\tREADME.md",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            self.assertEqual(runner._detect_escalated_paths_from_changed_file(changed_neg), [])

    def test_scope_lock_blocks_widening_or_deletion_and_allows_update_scope(self) -> None:
        ctl = _load_module("autoloop_ctl_s13_lock", ROOT / "scripts/autoloop_ctl.py")
        runner = _load_module("gov_runner_s13_lock", ROOT / "scripts/gov_runner.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            _init_repo(repo)
            state_root = tmp_p / "state"
            batches_dir = state_root / "batches"
            locks_dir = state_root / "scope-locks"
            batches_dir.mkdir(parents=True)
            real_subproc_run = subprocess.run

            def _passthrough_git(cmd, *args, **kwargs):
                if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "git":
                    return real_subproc_run(cmd, *args, **kwargs)
                return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="ok", stderr="")

            with (
                mock.patch.object(ctl, "STATE_ROOT", state_root),
                mock.patch.object(ctl, "INDEX_FILE", state_root / "project-index.json"),
                mock.patch.object(ctl, "BATCHES_DIR", batches_dir),
                mock.patch.object(ctl, "SCOPE_LOCKS_DIR", locks_dir),
                mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                mock.patch.object(ctl.subprocess, "run", side_effect=_passthrough_git),
            ):
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo),
                            out_dir="",
                            slug="2026-12-08-locked",
                            title="Locked Scope",
                            summary="- only order",
                            cmd="python3 -m unittest",
                            accept="2. ok",
                            user_constraints="只改订单模块",
                            assumptions="无",
                            allowed_path=["src/order/**"],
                            verify_mode="",
                            real_evidence_pattern="",
                        )
                    )
                req_path = repo / "docs/req/2026-12-08-locked.md"
                lock_files = list(locks_dir.glob("*.json"))
                self.assertEqual(len(lock_files), 1)
                lock_obj = json.loads(lock_files[0].read_text(encoding="utf-8"))
                self.assertEqual(lock_obj["locked_allowed_paths"], ["src/order/**"])

                # Tamper 1: widen allowed_paths in req.md before run -> BLOCKED
                orig_txt = req_path.read_text(encoding="utf-8")
                req_path.write_text(orig_txt.replace('["src/order/**"]', '["src/**"]'), encoding="utf-8")
                with self.assertRaises(SystemExit) as ctx_wide:
                    ctl.cmd_run(
                        argparse.Namespace(
                            cwd=str(repo), req=str(req_path), accept="", cmd="", base_ref="",
                            commit_msg_file="", commit_policy="", commit_profile="initial",
                            review_profile="fast", model="", timeout=60, async_mode=True,
                        )
                    )
                self.assertIn("scope_allowlist_tampered", str(ctx_wide.exception))

                # Tamper 2: remove allowed_paths line entirely -> BLOCKED
                req_path.write_text(
                    "\n".join(ln for ln in orig_txt.splitlines() if not ln.startswith("allowed_paths:")) + "\n",
                    encoding="utf-8",
                )
                with self.assertRaises(SystemExit) as ctx_del:
                    ctl.cmd_run(
                        argparse.Namespace(
                            cwd=str(repo), req=str(req_path), accept="", cmd="", base_ref="",
                            commit_msg_file="", commit_policy="", commit_profile="initial",
                            review_profile="fast", model="", timeout=60, async_mode=True,
                        )
                    )
                self.assertIn("scope_allowlist_tampered", str(ctx_del.exception))

                # Restore original -> run succeeds with locked status
                req_path.write_text(orig_txt, encoding="utf-8")
                with redirect_stdout(io.StringIO()):
                    rc = ctl.cmd_run(
                        argparse.Namespace(
                            cwd=str(repo), req=str(req_path), accept="", cmd="", base_ref="",
                            commit_msg_file="", commit_policy="", commit_profile="initial",
                            review_profile="fast", model="", timeout=60, async_mode=True,
                        )
                    )
                self.assertEqual(rc, 0)
                batch_locked = json.loads(list(batches_dir.glob("*.json"))[0].read_text(encoding="utf-8"))
                self.assertEqual(batch_locked["scope_lock_status"], "locked")
                self.assertEqual(batch_locked["scope_lock_sha256"], lock_obj["locked_sha256"])

                # update-scope requires non-empty --confirm-reason
                with self.assertRaises(SystemExit):
                    ctl.cmd_update_scope(
                        argparse.Namespace(req=str(req_path), allowed_path=["src/order/**", "src/shared/**"], confirm_reason="")
                    )
                with redirect_stdout(io.StringIO()):
                    rc_upd = ctl.cmd_update_scope(
                        argparse.Namespace(
                            req=str(req_path),
                            allowed_path=["src/order/**", "src/shared/**"],
                            confirm_reason="用户确认需要同步改共享 DTO",
                        )
                    )
                self.assertEqual(rc_upd, 0)
                for bf in batches_dir.glob("*.json"):
                    bf.unlink()
                with redirect_stdout(io.StringIO()):
                    rc_after = ctl.cmd_run(
                        argparse.Namespace(
                            cwd=str(repo), req=str(req_path), accept="", cmd="", base_ref="",
                            commit_msg_file="", commit_policy="", commit_profile="initial",
                            review_profile="fast", model="", timeout=60, async_mode=True,
                        )
                    )
                self.assertEqual(rc_after, 0)
                batch_upd = json.loads(list(batches_dir.glob("*.json"))[0].read_text(encoding="utf-8"))
                self.assertEqual(batch_upd["scope_lock_status"], "user_updated")
                self.assertIn("用户确认需要同步改共享 DTO", batch_upd["pi_prompt"])

                # gov_runner double-check catches batch/lock tampering
                raw_t = tmp_p / "raw-tamper"
                raw_t.mkdir()
                (raw_t / "verify.exit").write_text("0\n", encoding="utf-8")
                (raw_t / "git.changed_files.txt").write_text("M\tsrc/order/a.py\n", encoding="utf-8")
                tampered_batch = dict(batch_upd)
                tampered_batch["allowed_paths"] = ["src/**"]
                errs = runner.evaluate_deterministic_vetoes(
                    tampered_batch,
                    {"base_status": "resolved", "working_dirty": True, "untracked_count": 0, "truncated": False, "branch_diff_bytes": 10},
                    raw_t,
                )
                self.assertTrue(any("scope_lock_tampered" in e for e in errs), errs)

                # R2 P3-2: subset re-init on the SAME req slug preserves prior update_history
                with redirect_stdout(io.StringIO()):
                    ctl.cmd_init_req(
                        argparse.Namespace(
                            cwd=str(repo),
                            out_dir="",
                            slug="2026-12-08-locked",
                            title="Locked Scope",
                            summary="Scope narrow re-init",
                            cmd="printf 'Ran 1 test in 0.01s\\n'",
                            accept="2. pass",
                            user_constraints="只改订单模块",
                            assumptions="无",
                            allowed_path=["src/order/**"],
                            verify_mode="",
                            real_evidence_pattern="",
                        )
                    )
                reinit_lock = ctl._load_scope_lock(req_path)
                self.assertEqual(reinit_lock["origin"], "init-req")
                self.assertEqual(len(reinit_lock["update_history"]), 1)

                # Final Review R1 P2-1 (Path 2): run after subset init-req MUST still surface inherited update_history
                batches_reinit = tmp_p / "batches-reinit"
                batches_reinit.mkdir()
                with mock.patch.object(ctl, "BATCHES_DIR", batches_reinit), redirect_stdout(io.StringIO()):
                    self.assertEqual(
                        ctl.cmd_run(
                            argparse.Namespace(
                                cwd=str(repo),
                                req=str(req_path),
                                accept="",
                                cmd="",
                                base_ref="",
                                commit_msg_file="",
                                commit_policy="",
                                commit_profile="initial",
                                review_profile="fast",
                                model="",
                                timeout=60,
                                async_mode=True,
                            )
                        ),
                        0,
                    )
                batch_reinit = json.loads(list(batches_reinit.glob("*.json"))[0].read_text(encoding="utf-8"))
                self.assertEqual(batch_reinit["scope_lock_status"], "user_updated")
                self.assertIn("用户确认需要同步改共享 DTO", batch_reinit["pi_prompt"])

                # Final Review R1 P2-1 (Path 1): update-scope clearing allowed_paths (omitting --allowed-path) MUST still audit to reviewer & keep user_updated
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(
                        ctl.cmd_update_scope(
                            argparse.Namespace(
                                req=str(req_path),
                                allowed_path=[],
                                confirm_reason="用户确认放开本次目录白名单限制",
                            )
                        ),
                        0,
                    )
                batches_cleared = tmp_p / "batches-cleared"
                batches_cleared.mkdir()
                with mock.patch.object(ctl, "BATCHES_DIR", batches_cleared), redirect_stdout(io.StringIO()):
                    self.assertEqual(
                        ctl.cmd_run(
                            argparse.Namespace(
                                cwd=str(repo),
                                req=str(req_path),
                                accept="",
                                cmd="",
                                base_ref="",
                                commit_msg_file="",
                                commit_policy="",
                                commit_profile="initial",
                                review_profile="fast",
                                model="",
                                timeout=60,
                                async_mode=True,
                            )
                        ),
                        0,
                    )
                batch_cleared = json.loads(list(batches_cleared.glob("*.json"))[0].read_text(encoding="utf-8"))
                self.assertEqual(batch_cleared["allowed_paths"], [])
                self.assertEqual(batch_cleared["scope_lock_status"], "user_updated")
                self.assertEqual(batch_cleared["scope_lock_origin"], "user-confirmed-update")
                self.assertTrue(batch_cleared["scope_lock_path"])
                self.assertTrue(batch_cleared["scope_lock_sha256"])
                self.assertIn("用户确认需要同步改共享 DTO", batch_cleared["pi_prompt"])
                self.assertIn("用户确认放开本次目录白名单限制", batch_cleared["pi_prompt"])
                # Verify gov_runner accepts cleared lock SHA-256 without false scope_violation
                raw_cl = tmp_p / "raw-cleared"
                raw_cl.mkdir()
                (raw_cl / "verify.exit").write_text("0\n", encoding="utf-8")
                (raw_cl / "git.changed_files.txt").write_text("M\tsrc/shared/util.py\n", encoding="utf-8")
                self.assertEqual(
                    runner.evaluate_deterministic_vetoes(
                        batch_cleared,
                        {"base_status": "resolved", "working_dirty": True, "untracked_count": 0, "truncated": False, "branch_diff_bytes": 10},
                        raw_cl,
                    ),
                    [],
                )

                # R2 P3-3: APFS case-insensitive path variant resolves to the same canonical lock key
                if sys.platform == "darwin":
                    alt_case = req_path.parent.parent / "REQ" / req_path.name.upper()
                    if alt_case.exists():
                        self.assertEqual(ctl._scope_lock_path(alt_case), ctl._scope_lock_path(req_path))

                # R2 P3-1: corrupted lock file fails closed instead of silently re-locking
                lock_file = ctl._scope_lock_path(req_path)
                lock_file.write_text("{corrupted-json", encoding="utf-8")
                with self.assertRaises(SystemExit) as cm_corrupt:
                    ctl._load_scope_lock(req_path)
                self.assertIn("scope_allowlist_tampered", str(cm_corrupt.exception))

                # R2 P2-1: TOFU lock surfaces scope_lock_origin in batch & reviewer prompt
                tofu_req = repo / "docs/req/2026-12-08-tofu-check.md"
                tofu_req.write_text(
                    '---\nreq_id: 2026-12-08-tofu-check\nstatus: ready\nverify_cmd: "printf \'Ran 1 test in 0.01s\\n\'"\n'
                    'allowed_paths: ["src/order/**"]\n---\n# TOFU\n',
                    encoding="utf-8",
                )
                batches_tofu = tmp_p / "batches-tofu"
                batches_tofu.mkdir()
                with (
                    mock.patch.object(ctl, "BATCHES_DIR", batches_tofu),
                    mock.patch.object(ctl, "ensure_installed", return_value={"ok": True}),
                    mock.patch.object(ctl.subprocess, "run", side_effect=_passthrough_git),
                    redirect_stdout(io.StringIO()),
                ):
                    self.assertEqual(
                        ctl.cmd_run(
                            argparse.Namespace(
                                cwd=str(repo),
                                req=str(tofu_req),
                                accept="",
                                cmd="",
                                base_ref="",
                                commit_msg_file="",
                                commit_policy="",
                                commit_profile="initial",
                                review_profile="fast",
                                model="",
                                timeout=60,
                                async_mode=True,
                            )
                        ),
                        0,
                    )
                batch_tofu = json.loads(list(batches_tofu.glob("*.json"))[0].read_text(encoding="utf-8"))
                self.assertEqual(batch_tofu["scope_lock_origin"], "first-run-tofu")
                self.assertIn("first-run-tofu", batch_tofu["pi_prompt"])

    def test_real_chain_gate_vetoes_hollow_or_mock_and_overrides_unverified_pass(self) -> None:
        ctl = _load_module("autoloop_ctl_s13_real", ROOT / "scripts/autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo-real"
            _init_repo(repo)
            (repo / "src").mkdir()
            (repo / "src/query.py").write_text("def run(): return 1\n", encoding="utf-8")

            # Auto-detection respects explicit demand, per-clause negation, multi-clause mixed rules, and verify_mode=unit
            self.assertTrue(ctl._detect_real_chain_requirement("", "2. 连接真实数据源 Kingbase 实查返回 3 行", ""))
            self.assertFalse(ctl._detect_real_chain_requirement("", "2. 真实数据源连接不通，Mock 临时验证通过", ""))
            self.assertFalse(ctl._detect_real_chain_requirement("", "2. 普通单测断言通过", ""))
            self.assertTrue(ctl._detect_real_chain_requirement("real", "2. 普通单测断言通过", ""))
            # R2 P2-2: Chinese/English negation forms must NOT false-trigger real-chain gate
            self.assertFalse(ctl._detect_real_chain_requirement("", "2. 仅调整导出列顺序，无需真实数据库", ""))
            self.assertFalse(ctl._detect_real_chain_requirement("", "2. 不涉及真实链路；先不用连真实数据库", ""))
            self.assertFalse(ctl._detect_real_chain_requirement("", "2. Export CSV columns; no real database needed", ""))
            # Explicit opt-out verify_mode=unit disables even when acceptance mentions real datasource
            self.assertFalse(ctl._detect_real_chain_requirement("unit", "2. 连接真实数据源查数", ""))
            # R2 P2-2 reverse: waiver on one bullet does NOT silence an explicit positive demand on another bullet
            self.assertTrue(
                ctl._detect_real_chain_requirement("", "1. 格式导出（仅需单测）\n2. 必须连接真实数据源查数验证", "")
            )
            # Explicit user constraint waiver overrides acceptance prose when user constraints carry no positive demand
            self.assertFalse(
                ctl._detect_real_chain_requirement("", "2. 必须连接真实数据源查数验证", "本次仅跑单测，不要求真实数据源")
            )

            # R2 P3-6: bullet prefix and fullwidth colon are accepted for REAL_CHAIN_EVIDENCE
            runner_rc = _load_module("gov_runner_s13_real_re", ROOT / "scripts/gov_runner.py")
            self.assertTrue(runner_rc._has_verified_real_chain_evidence("AUTOLOOP_VERDICT: PASS\n- REAL_CHAIN_EVIDENCE：VERIFIED (rows=3)"))
            self.assertFalse(runner_rc._has_verified_real_chain_evidence("AUTOLOOP_VERDICT: PASS\n- REAL_CHAIN_EVIDENCE：MISSING (mock only)"))

            # Fake reviewer 1: says PASS without REAL_CHAIN_EVIDENCE -> must be overridden to FAIL
            fake_bare_pass = tmp_p / "fake-bare-pass.py"
            _write_fake_pass_agy(fake_bare_pass)

            # Fake reviewer 2: says PASS WITH REAL_CHAIN_EVIDENCE: VERIFIED -> must PASS
            fake_verified_pass = tmp_p / "fake-verified-pass.py"
            fake_verified_pass.write_text(
                "#!/usr/bin/env python3\n"
                "import json\n"
                "print(json.dumps({'event': 'init', 'conversation_id': 'conv-real-ok'}), flush=True)\n"
                "print(json.dumps({'event': 'result', 'result': {'conversation_id': 'conv-real-ok', "
                "'status': 'SUCCESS', 'response': 'AUTOLOOP_VERDICT: PASS\\n0 阻塞发现\\nREAL_CHAIN_EVIDENCE: VERIFIED (kingbase_rows=5)'}}), flush=True)\n",
                encoding="utf-8",
            )
            fake_verified_pass.chmod(0o755)

            def _make_batch(bid: str, v_cmd: str, reviewer_script: Path, pattern: str = "") -> tuple[Path, Path]:
                ev = tmp_p / f"ev-{bid}"
                bf = tmp_p / f"b-{bid}.json"
                bf.write_text(
                    json.dumps(
                        {
                            "batch_id": bid,
                            "mode": "pi-accept",
                            "reviewer_driver": "agy",
                            "review_profile": "fast",
                            "model_explicit": False,
                            "require_real_chain": True,
                            "real_evidence_pattern": pattern,
                            "hunt_ref": str((ROOT / "references/autoloop-review-hunt.md").resolve()),
                            "hunt_dir": str((ROOT / "references").resolve()),
                            "allow_rerun": False,
                            "expected_resume": None,
                            "verify_cwd": str(repo),
                            "verify_command": v_cmd,
                            "capture_git_diff": True,
                            "ledger_dir": str(tmp_p / f"ledger-{bid}"),
                            "evidence_dir": str(ev),
                            "stop_cmd": ["true"],
                            "pi_cmd": [sys.executable, str(reviewer_script), "--model", "gemini-4-neon-high", "--output-format", "stream-json"],
                            "escalated_pi_cmd": [sys.executable, str(reviewer_script), "--model", "claude-opus-5-5-high", "--output-format", "stream-json"],
                            "pi_prompt": "fast prompt {RAW} {CWD}",
                        }
                    ),
                    encoding="utf-8",
                )
                return bf, ev

            # 1. Hollow verify command -> pre-reviewer deterministic FAIL (mock_only_verification)
            bf1, ev1 = _make_batch("hollow", "printf 'Ran 1 test in 0.01s\\n'", fake_verified_pass)
            _run_gov_runner(bf1, tmp_p / "901-1", repo, "901")
            rc1 = json.loads((ev1 / "run-901/receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc1["verdict"], "FAIL")
            self.assertFalse(rc1["cli_launched"])
            self.assertEqual(rc1["failure_kind"], "mock_only_verification")

            # 2. Missing real_evidence_pattern -> pre-reviewer deterministic FAIL
            bf2, ev2 = _make_batch(
                "nopat",
                f"{sys.executable} -c \"print('Ran 1 test in 0.01s'); print('ok_local')\"",
                fake_verified_pass,
                pattern=r"kingbase_rows=[1-9]\d*",
            )
            _run_gov_runner(bf2, tmp_p / "902-1", repo, "902")
            rc2 = json.loads((ev2 / "run-902/receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc2["verdict"], "FAIL")
            self.assertFalse(rc2["cli_launched"])
            self.assertEqual(rc2["failure_kind"], "mock_only_verification")

            # 3. Real evidence matches, but reviewer omits REAL_CHAIN_EVIDENCE -> post-reviewer deterministic override to FAIL
            bf3, ev3 = _make_batch(
                "barepass",
                f"{sys.executable} -c \"print('Ran 1 test in 0.01s'); print('kingbase_rows=5')\"",
                fake_bare_pass,
                pattern=r"kingbase_rows=[1-9]\d*",
            )
            _run_gov_runner(bf3, tmp_p / "903-1", repo, "903")
            rc3 = json.loads((ev3 / "run-903/receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc3["verdict"], "FAIL")
            self.assertTrue(rc3["cli_launched"])
            self.assertEqual(rc3["failure_kind"], "mock_only_verification")
            self.assertFalse(rc3["real_chain_evidence_verified"])

            # 4. Real evidence matches AND reviewer emits REAL_CHAIN_EVIDENCE: VERIFIED -> PASS + auto-escalated model
            bf4, ev4 = _make_batch(
                "verified",
                f"{sys.executable} -c \"print('Ran 1 test in 0.01s'); print('kingbase_rows=5')\"",
                fake_verified_pass,
                pattern=r"kingbase_rows=[1-9]\d*",
            )
            _run_gov_runner(bf4, tmp_p / "904-1", repo, "904")
            rc4 = json.loads((ev4 / "run-904/receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc4["verdict"], "PASS")
            self.assertTrue(rc4["real_chain_evidence_verified"])
            argv4 = json.loads((ev4 / "run-904/attempt-1/cli.argv.json").read_text(encoding="utf-8"))
            self.assertIn("claude-opus-5-5-high", argv4)
            # Final Review R1 P2-2: require_real_chain escalation in fast mode MUST append hunt checklist addendum
            self.assertIn("autoloop-review-hunt.md", argv4[-1])
            self.assertIn("条件猎杀清单", argv4[-1])

    def test_models_config_convergence_and_transient_fallback_retry(self) -> None:
        ctl = _load_module("autoloop_ctl_s13_models", ROOT / "scripts/autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            cfg_file = tmp_p / "models.json"
            cfg_file.write_text(
                json.dumps(
                    {
                        "fast": "antigravity/gemini-4-neon:high",
                        "fast_escalated": "antigravity/claude-opus-5-5:high",
                        "pre_mr": "antigravity/claude-opus-5-5:high",
                        "fallback": "antigravity/gemini-4-neon:xhigh",
                    }
                ),
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"HARNESS_MODELS_CONFIG": str(cfg_file)}):
                cfg = ctl.load_models_config()
            self.assertEqual(cfg["fast"], "antigravity/gemini-4-neon:high")
            self.assertEqual(cfg["pre_mr"], "antigravity/claude-opus-5-5:high")
            self.assertEqual(cfg["fallback"], "antigravity/gemini-4-neon:xhigh")

            # Transient 429 on primary model falls back to fallback_pi_cmd and passes
            repo = tmp_p / "repo-fb"
            _init_repo(repo)
            (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
            fake_429 = tmp_p / "fake-429.py"
            fake_429.write_text(
                "#!/usr/bin/env python3\nimport sys\nsys.stderr.write('HTTP 429 RESOURCE_EXHAUSTED\\n')\nsys.exit(1)\n",
                encoding="utf-8",
            )
            fake_429.chmod(0o755)
            fake_ok = tmp_p / "fake-ok.py"
            _write_fake_pass_agy(fake_ok)

            ev_fb = tmp_p / "ev-fb"
            bf_fb = tmp_p / "b-fb.json"
            bf_fb.write_text(
                json.dumps(
                    {
                        "batch_id": "b-fb",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "fast",
                        "model_explicit": False,
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "printf 'Ran 1 test in 0.01s\\n'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "ledger-fb"),
                        "evidence_dir": str(ev_fb),
                        "stop_cmd": ["true"],
                        "pi_cmd": [sys.executable, str(fake_429), "--model", "claude-opus-5-5-high", "--output-format", "stream-json"],
                        "fallback_pi_cmd": [sys.executable, str(fake_ok), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                        "pi_prompt": "p {RAW} {CWD}",
                    }
                ),
                encoding="utf-8",
            )
            _run_gov_runner(bf_fb, tmp_p / "905-1", repo, "905")
            rc_fb = json.loads((ev_fb / "run-905/receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc_fb["verdict"], "PASS")
            self.assertTrue((ev_fb / "run-905/attempt-1/cli.primary.stderr").is_file())

    @unittest.skipIf(sys.version_info < (3, 10), "validate_cross_cli_sync.py uses Python 3.10+ Path.stat(follow_symlinks=False)")
    def test_cross_cli_sync_exclude_target_not_applicable_end_to_end(self) -> None:
        sync_mod = _load_module("val_sync_s13", ROOT / "scripts/validate_cross_cli_sync.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            manifest_path = ROOT / "references/cross-cli-portable-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            brief_src = tmp_p / "brief-src"
            brief_src.mkdir()
            for skill in manifest["skills"]:
                if skill["source_alias"] != "brief":
                    continue
                for item in skill["files"]:
                    fp = brief_src / item["path"]
                    fp.parent.mkdir(parents=True, exist_ok=True)
                    fp.write_text(f"# fixture {item['path']}\n", encoding="utf-8")

            managed_body = (ROOT / manifest["managed_rules"]["source"]).read_text(encoding="utf-8").strip()
            rule_ver = manifest["managed_rules"]["version"]
            rule_block = (
                f"<!-- CROSS_CLI_GOVERNANCE_BEGIN version={rule_ver} -->\n"
                + managed_body
                + f"\n<!-- CROSS_CLI_GOVERNANCE_END version={rule_ver} -->\n"
            )

            # Create ONLY codex, pi, grok-cli runtimes (deliberately NO antigravity-cli runtime!)
            rt = tmp_p / "runtimes"
            specs = {
                "codex": (rt / "codex/skills", rt / "codex/AGENTS.md"),
                "pi": (rt / "pi/skills", rt / "pi/APPEND_SYSTEM.md"),
                "grok": (rt / "grok/skills", rt / "grok/AGENTS.md"),
            }
            for skills_root, rule_file in specs.values():
                skills_root.mkdir(parents=True)
                rule_file.write_text("# native\n\n" + rule_block, encoding="utf-8")
                for skill in manifest["skills"]:
                    src_root = ROOT if skill["source_alias"] == "openspec" else brief_src
                    for item in skill["files"]:
                        dst = skills_root / skill["name"] / item["path"]
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        # Make selected file slightly stale to verify actual mutation
                        if skill["name"] == "openspec-superpower-change" and item["path"] == "templates/req-template.md":
                            dst.write_text("stale\n", encoding="utf-8")
                        else:
                            dst.write_bytes((src_root / item["path"]).read_bytes())

            sync_dir = tmp_p / "sync-tx"
            sync_dir.mkdir(mode=0o700)
            plan_path = sync_dir / "plan.json"
            tx_root = sync_dir / "tx"
            bk_root = sync_dir / "bk"
            tx_root.mkdir(mode=0o700)
            bk_root.mkdir(mode=0o700)

            # R2 P3-4: Reject --exclude-target in non-scoped v1 plan mode
            rc_v1_excl = sync_mod.main(
                [
                    "plan",
                    "--manifest", str(manifest_path),
                    "--openspec-source", str(ROOT),
                    "--brief-source", str(brief_src),
                    "--codex-skills-root", str(specs["codex"][0]),
                    "--codex-rule-file", str(specs["codex"][1]),
                    "--pi-skills-root", str(specs["pi"][0]),
                    "--pi-rule-file", str(specs["pi"][1]),
                    "--grok-skills-root", str(specs["grok"][0]),
                    "--grok-rule-file", str(specs["grok"][1]),
                    "--exclude-target", "antigravity-cli",
                    "--exclude-reason", "explicitly excluded: test",
                    "--exclude-evidence", "ok",
                    "--exclude-resume", "manual",
                    "--output", str(plan_path),
                ]
            )
            self.assertNotEqual(rc_v1_excl, 0)

            # Reject excluding codex or missing reason
            rc_bad = sync_mod.main(
                [
                    "plan",
                    "--manifest", str(manifest_path),
                    "--openspec-source", str(ROOT),
                    "--brief-source", str(brief_src),
                    "--codex-skills-root", str(specs["codex"][0]),
                    "--codex-rule-file", str(specs["codex"][1]),
                    "--pi-skills-root", str(specs["pi"][0]),
                    "--pi-rule-file", str(specs["pi"][1]),
                    "--grok-skills-root", str(specs["grok"][0]),
                    "--grok-rule-file", str(specs["grok"][1]),
                    "--exclude-target", "antigravity-cli",
                    "--select-file", "openspec-superpower-change:templates/req-template.md",
                    "--output", str(plan_path),
                ]
            )
            self.assertNotEqual(rc_bad, 0)

            # Valid exclusion of antigravity-cli
            with redirect_stdout(io.StringIO()):
                rc_plan = sync_mod.main(
                    [
                        "plan",
                        "--manifest", str(manifest_path),
                        "--openspec-source", str(ROOT),
                        "--brief-source", str(brief_src),
                        "--codex-skills-root", str(specs["codex"][0]),
                        "--codex-rule-file", str(specs["codex"][1]),
                        "--pi-skills-root", str(specs["pi"][0]),
                        "--pi-rule-file", str(specs["pi"][1]),
                        "--grok-skills-root", str(specs["grok"][0]),
                        "--grok-rule-file", str(specs["grok"][1]),
                        "--exclude-target", "antigravity-cli",
                        "--exclude-reason", "explicitly excluded: decoupled to AGY Harness 2.0",
                        "--exclude-evidence", "check_harness.py PASS",
                        "--exclude-resume", "re-enable only if returning to manifest sync",
                        "--select-file", "openspec-superpower-change:templates/req-template.md",
                        "--output", str(plan_path),
                    ]
                )
            self.assertEqual(rc_plan, 0)
            plan_data = json.loads(plan_path.read_text(encoding="utf-8"))
            self.assertEqual(plan_data["targets"]["antigravity-cli"]["selection"], "not-applicable")
            self.assertEqual(plan_data["selection"]["excluded_targets"], ["antigravity-cli"])

            # Direct apply on excluded target must fail closed
            rc_excl_apply = sync_mod.main(
                [
                    "apply",
                    "--target", "antigravity-cli",
                    "--plan", str(plan_path),
                    "--backup-root", str(bk_root),
                    "--transaction-receipt", str(tx_root / "antigravity-cli.json"),
                ]
            )
            self.assertNotEqual(rc_excl_apply, 0)

            # verify-prestate --target all covers only active 3 targets
            buf_pre = io.StringIO()
            with redirect_stdout(buf_pre):
                rc_pre = sync_mod.main(["verify-prestate", "--plan", str(plan_path), "--target", "all"])
            self.assertEqual(rc_pre, 0)
            self.assertEqual(json.loads(buf_pre.getvalue())["targets"], ["codex", "pi", "grok-cli"])

            # Complete transaction across codex -> pi -> grok-cli
            grok_inspect = sync_dir / "grok-inspect.json"
            grok_inspect.write_text(
                json.dumps(
                    {
                        "skills": [
                            {"name": "openspec-superpower-change", "source": {"type": "user", "path": str((specs["grok"][0] / "openspec-superpower-change/SKILL.md").resolve())}},
                            {"name": "codex-brief-antigravity-review", "source": {"type": "user", "path": str((specs["grok"][0] / "codex-brief-antigravity-review/SKILL.md").resolve())}},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            grok_inspect.chmod(0o600)

            for tid in ("codex", "pi", "grok-cli"):
                rcpt = tx_root / f"{tid}.json"
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(sync_mod.main(["apply", "--target", tid, "--plan", str(plan_path), "--backup-root", str(bk_root), "--transaction-receipt", str(rcpt)]), 0)
                    self.assertEqual(sync_mod.main(["verify", "--target", tid, "--plan", str(plan_path), "--transaction-receipt", str(rcpt)]), 0)
                    disc_args = ["verify-discovery", "--target", tid, "--plan", str(plan_path), "--transaction-receipt", str(rcpt)]
                    if tid == "grok-cli":
                        disc_args.extend(["--inspect-json", str(grok_inspect), "--consume"])
                    self.assertEqual(sync_mod.main(disc_args), 0)
                    self.assertEqual(sync_mod.main(["commit-target", "--target", tid, "--plan", str(plan_path), "--transaction-receipt", str(rcpt)]), 0)

            buf_all = io.StringIO()
            with redirect_stdout(buf_all):
                rc_all = sync_mod.main(["verify-all", "--plan", str(plan_path), "--transaction-root", str(tx_root)])
            self.assertEqual(rc_all, 0)
            all_res = json.loads(buf_all.getvalue())
            self.assertEqual(all_res["targets"], ["codex", "pi", "grok-cli"])
            self.assertEqual(all_res["not_applicable_targets"], ["antigravity-cli"])


class AutoloopMatchStaleFilterTests(unittest.TestCase):
    def test_match_skips_missing_workdir_and_expired_reqs_while_preserving_fresh_and_opt_in(self):
        ctl = _load_module("autoloop_ctl_stale", ROOT / "scripts/autoloop_ctl.py")
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            req_dir = proj / "docs" / "req"
            req_dir.mkdir(parents=True)
            valid_dir = proj / "sub"
            valid_dir.mkdir()

            missing_dir = Path(tmp) / "removed-worktree" / "app"
            stale_missing = req_dir / "2026-12-15-missing-wt.md"
            stale_missing.write_text(
                "---\n"
                "req_id: 2026-12-15-missing-wt\n"
                "status: ready\n"
                f'verify_cmd: "cd {missing_dir} && echo ok"\n'
                "---\n\n# Missing worktree\n\n## 验收标准\n\n- ok\n",
                encoding="utf-8",
            )

            stale_old = req_dir / "2026-11-01-old-req.md"
            stale_old.write_text(
                "---\n"
                "req_id: 2026-11-01-old-req\n"
                "status: ready\n"
                'verify_cmd: "cd \\"$HOME/some-var-path\\" && echo ok"\n'
                "---\n\n# Old req\n\n## 验收标准\n\n- ok\n",
                encoding="utf-8",
            )
            old_ts = time.time() - 12 * 86400
            os.utime(stale_old, (old_ts, old_ts))

            orig_index = ctl.INDEX_FILE
            ctl.INDEX_FILE = Path(tmp) / "index.json"
            try:
                # 1. Both candidates are stale -> fallback to DISTILL_FROM_CURRENT_SESSION with skipped_stale details
                res_none = ctl.match_project_req(proj)
                self.assertFalse(res_none["matched"])
                self.assertEqual(res_none["fallback"], "DISTILL_FROM_CURRENT_SESSION")
                skipped_ids = {item["req_id"]: item["reasons"] for item in res_none.get("skipped_stale", [])}
                self.assertIn("2026-12-15-missing-wt", skipped_ids)
                self.assertTrue(any("missing_verify_workdir" in r for r in skipped_ids["2026-12-15-missing-wt"]))
                self.assertIn("2026-11-01-old-req", skipped_ids)
                self.assertTrue(any("expired_mtime" in r for r in skipped_ids["2026-11-01-old-req"]))
                # Variable-containing cd path must NOT trigger missing_verify_workdir false positive
                self.assertFalse(any("missing_verify_workdir" in r for r in skipped_ids["2026-11-01-old-req"]))

                # 2. --include-stale opt-in still returns newest non-terminal req
                res_inc = ctl.match_project_req(proj, include_stale=True)
                self.assertTrue(res_inc["matched"])
                self.assertEqual(res_inc["req_id"], "2026-12-15-missing-wt")

                # 3. Adding a fresh valid req with existing cd path skips stale ones and matches fresh req
                fresh_req = req_dir / "2026-12-15-fresh-valid.md"
                fresh_req.write_text(
                    "---\n"
                    "req_id: 2026-12-15-fresh-valid\n"
                    "status: ready\n"
                    f'verify_cmd: "cd {valid_dir} && echo ok"\n'
                    "---\n\n# Fresh valid\n\n## 验收标准\n\n- ok\n",
                    encoding="utf-8",
                )
                # Ensure stale_missing has newer mtime than fresh_req so skip-and-continue is exercised
                future_ts = time.time() + 5
                os.utime(stale_missing, (future_ts, future_ts))

                res_fresh = ctl.match_project_req(proj)
                self.assertTrue(res_fresh["matched"])
                self.assertEqual(res_fresh["req_id"], "2026-12-15-fresh-valid")
                self.assertEqual(len(res_fresh.get("skipped_stale", [])), 1)
                self.assertEqual(res_fresh["skipped_stale"][0]["req_id"], "2026-12-15-missing-wt")
            finally:
                ctl.INDEX_FILE = orig_index


if __name__ == "__main__":
    unittest.main()
