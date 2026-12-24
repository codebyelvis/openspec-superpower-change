#!/usr/bin/env python3
"""Tests for Proposal A cross-runtime 4-tuple routing, Pi L0 guard, stdin/timeout, and telemetry.

Author: elvis.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_mod(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


ctl = _load_mod("test_ctl_driver_mod", REPO_ROOT / "scripts" / "autoloop_ctl.py")
gov = _load_mod("test_gov_driver_mod", REPO_ROOT / "scripts" / "gov_runner.py")


def _init_temp_git_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test User"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True)
    (repo / "src").mkdir(exist_ok=True)
    (repo / "src" / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "init"], check=True)
    subprocess.run(["git", "-C", str(repo), "branch", "-M", "main"], check=True)
    subprocess.run(["git", "-C", str(repo), "checkout", "-qb", "feat/demo"], check=True)
    (repo / "src" / "app.py").write_text("def run():\n    return 2\n", encoding="utf-8")


def _write_exec(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


class ModelSpecAndDriverBuilderTests(unittest.TestCase):
    def test_parse_model_spec_4_tuple_and_fail_closed_validation(self):
        agy_s = ctl.parse_model_spec("antigravity/gemini-4-neon:xhigh")
        self.assertEqual(
            (agy_s["driver"], agy_s["provider"], agy_s["model"], agy_s["effort"]),
            ("agy", "antigravity", "gemini-4-neon", "xhigh"),
        )
        bare_s = ctl.parse_model_spec("gemini-4-neon-high")
        self.assertEqual(
            (bare_s["driver"], bare_s["provider"], bare_s["model"], bare_s["effort"]),
            ("agy", "antigravity", "gemini-4-neon-high", "high"),
        )
        pi_s = ctl.parse_model_spec("openai-codex/gpt-6.3:high")
        self.assertEqual(
            (pi_s["driver"], pi_s["provider"], pi_s["model"], pi_s["effort"]),
            ("pi", "openai-codex", "gpt-6.3", "high"),
        )
        pi_off = ctl.parse_model_spec("custom-prov/model-x:off")
        self.assertEqual((pi_off["driver"], pi_off["effort"]), ("pi", "off"))

        for bad in (
            "",
            "-bad",
            "openai-codex/",
            "/gpt-6.3",
            "openai-codex/gpt-6.3:",
            "openai-codex/gpt-6.3:max",  # max is not valid Pi thinking effort
            "antigravity/gemini-4-neon:bogus",
            "a/b/c",
            "a/b:c:d",
            "openai-codex/gpt 6.3:high",
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    ctl.parse_model_spec(bad)

        with self.assertRaises(ValueError):
            ctl.build_agy_cmd("openai-codex/gpt-6.3:high")

    def test_build_role_cmd_routes_agy_and_pi_with_l0_flags(self):
        agy_cmd, agy_spec = ctl.build_role_cmd("antigravity/gemini-4-neon:high")
        self.assertEqual(agy_spec["driver"], "agy")
        self.assertIn("--output-format", agy_cmd)
        self.assertIn("gemini-4-neon-high", agy_cmd)

        pi_cmd, pi_spec = ctl.build_role_cmd("openai-codex/gpt-6.3:high")
        self.assertEqual(pi_spec["driver"], "pi")
        self.assertIn("--no-mcp", pi_cmd)
        self.assertIn("--no-extensions", pi_cmd)
        self.assertIn("--no-skills", pi_cmd)
        self.assertIn("--no-context-files", pi_cmd)
        self.assertIn("--no-prompt-templates", pi_cmd)
        self.assertEqual(pi_cmd[pi_cmd.index("--tools") + 1], "read")
        self.assertTrue(pi_cmd[pi_cmd.index("-e") + 1].endswith("pi_readonly_guard.ts"))
        self.assertTrue(pi_cmd[pi_cmd.index("--system-prompt") + 1].endswith("pi_readonly_system_prompt.txt"))
        self.assertTrue(bool(pi_cmd[pi_cmd.index("--append-system-prompt") + 1].strip()))
        self.assertEqual(pi_cmd[pi_cmd.index("--provider") + 1], "openai-codex")
        self.assertEqual(pi_cmd[pi_cmd.index("--model") + 1], "gpt-6.3")
        self.assertEqual(pi_cmd[pi_cmd.index("--thinking") + 1], "high")

    def test_build_pi_cmd_rejects_antigravity_and_removes_third_party_ext(self):
        # SEC-01 / SEC-02: PI_ANTIGRAVITY_EXT deleted; build_pi_cmd refuses Antigravity, case variants, and bare specs
        self.assertFalse(hasattr(ctl, "PI_ANTIGRAVITY_EXT"))
        for bad_spec in (
            "antigravity/gemini-4-neon:xhigh",
            "ANTIGRAVITY/gemini-4-neon:high",
            "AntiGravity/gemini-4-carbon:medium",
            "gemini-4-neon-high",
        ):
            with self.subTest(bad_spec=bad_spec):
                with self.assertRaises(ValueError):
                    ctl.build_pi_cmd(bad_spec)

        # SEC-03: normal AGY routing via build_role_cmd stays intact
        agy_cmd, agy_spec = ctl.build_role_cmd("antigravity/gemini-4-neon:xhigh")
        self.assertEqual(agy_spec["driver"], "agy")
        self.assertIn("--output-format", agy_cmd)
        self.assertIn("stream-json", agy_cmd)
        self.assertIn("--disable-slash-commands", agy_cmd)
        self.assertIn("gemini-4-neon-xhigh", agy_cmd)

        # SEC-04: normal Pi provider mounts ONLY pi_readonly_guard.ts with all L0 flags
        pi_cmd = ctl.build_pi_cmd("openai-codex/gpt-6.3:high")
        ext_vals = [pi_cmd[i + 1] for i in range(len(pi_cmd) - 1) if pi_cmd[i] == "-e"]
        self.assertEqual(len(ext_vals), 1)
        self.assertTrue(ext_vals[0].endswith("pi_readonly_guard.ts"))
        for req_flag in ("--no-mcp", "--no-extensions", "--no-skills", "--no-context-files", "--no-prompt-templates"):
            self.assertIn(req_flag, pi_cmd)
        self.assertEqual(pi_cmd[pi_cmd.index("--tools") + 1], "read")

    def test_forbidden_driver_cmd_helper_and_guard_precedence(self):
        # SEC-05 / SEC-06 / SEC-08 / SEC-09: provider & closed extension allowlist checks
        self.assertEqual(
            gov._infer_cmd_driver(["/custom/wrapper", "--provider=Antigravity", "--model", "gemini-4-neon"]),
            "pi",
        )
        blocked_cases = [
            (["pi", "--provider", "antigravity", "--model", "gemini-4-neon"], "pi"),
            (["pi", "--provider=Antigravity", "--model", "gemini-4-neon"], "pi"),
            (["/custom/wrapper", "--provider", "openai-codex", "--provider", "ANTIGRAVITY", "--model", "m"], "pi"),
            (["/custom/wrapper", "--provider", "openai-codex", "--provider=antigravity", "--model", "m"], "pi"),
            (["pi", "-e", "/Users/u/.pi/agent/npm/node_modules/pi-antigravity/src/index.ts", "--provider", "openai-codex"], "pi"),
            (["pi", "--extension", "pi-antigravity-fork", "--provider", "openai-codex"], "pi"),
            (["pi", "-e=npm:pi-antigravity", "--provider", "openai-codex"], "pi"),
            (["pi", "--extension=/tmp/evil.ts", "--provider", "openai-codex"], "pi"),
            (["pi", "--provider", "openai-codex", "-e"], "pi"),
            (["pi", "--provider", "openai-codex", "--extension="], "pi"),
            (["/custom/agy-wrapper", "-e", "/opt/pi-antigravity/src/index.ts", "--model", "gemini-4-neon"], "agy"),
        ]
        for argv, drv in blocked_cases:
            with self.subTest(argv=argv):
                err = gov._check_forbidden_driver_cmd(argv, cmd_driver=drv)
                self.assertIsNotNone(err, f"Expected guard block for {argv}")
                self.assertIn("BLOCKED (autoloop-driver-guard):", err)
                # SEC-09: guard_denied must beat MODEL_FALLBACK_ERR_RE even if 429/model not found co-occur
                cls = gov._classify_invocation_error(
                    r_code=4,
                    stderr_text=f"HTTP 429 RESOURCE_EXHAUSTED\n{err}",
                    ok_resp=False,
                    resp_err="model not found",
                )
                self.assertEqual(cls, "guard_denied")

        allowed_cases = [
            (["pi", "--no-extensions", "-e", "/tmp/test-pi-antigravity/pi_readonly_guard.ts", "--provider", "openai-codex", "--model", "gpt-6.3"], "pi"),
            (["agy-readonly-review", "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"], "agy"),
            (["/custom/agy-wrapper", "-e", "extra-arg", "--model", "gemini-4-neon-xhigh"], "agy"),
        ]
        for argv, drv in allowed_cases:
            with self.subTest(allowed=argv):
                self.assertIsNone(gov._check_forbidden_driver_cmd(argv, cmd_driver=drv))

        # Stale PLUG_DIR copy must NEVER override newer workspace source asset
        with tempfile.TemporaryDirectory() as tmp_plug:
            stale_plug = Path(tmp_plug)
            (stale_plug / "pi_readonly_guard.ts").write_text("// STALE COPY\n", encoding="utf-8")
            orig_plug = ctl.PLUG_DIR
            try:
                ctl.PLUG_DIR = stale_plug
                resolved = ctl._resolve_pi_asset("pi_readonly_guard.ts", REPO_ROOT / "scripts" / "pi_readonly_guard.ts")
                self.assertEqual(resolved, REPO_ROOT / "scripts" / "pi_readonly_guard.ts")
                # Once bytes match (e.g. post ensure_installed), PLUG_DIR copy is preferred
                (stale_plug / "pi_readonly_guard.ts").write_bytes((REPO_ROOT / "scripts" / "pi_readonly_guard.ts").read_bytes())
                resolved_synced = ctl._resolve_pi_asset("pi_readonly_guard.ts", REPO_ROOT / "scripts" / "pi_readonly_guard.ts")
                self.assertEqual(resolved_synced, stale_plug / "pi_readonly_guard.ts")
            finally:
                ctl.PLUG_DIR = orig_plug

    def test_dedup_fallback_uses_full_4_tuple_and_error_class_precedence(self):
        base_pi = [
            "pi", "-p", "--mode", "json", "--thinking", "medium",
            "--provider", "prov-a", "--model", "model-x",
        ]
        same_model_diff_prov = [
            "pi", "-p", "--mode", "json", "--thinking", "high",
            "--provider", "prov-b", "--model", "model-x",
        ]
        chosen = gov._select_dedup_fallback_cmd(base_pi, [same_model_diff_prov])
        self.assertEqual(chosen, same_model_diff_prov)

        # Identical 4-tuple IS skipped
        self.assertIsNone(gov._select_dedup_fallback_cmd(base_pi, [list(base_pi)]))

        # 5 non-fallback error classes MUST beat MODEL_FALLBACK_ERR_RE ("not supported" / "429")
        self.assertEqual(
            gov._classify_invocation_error(
                r_code=0,
                stderr_text="HTTP 429",
                ok_resp=False,
                resp_err="BLOCKED (pi-readonly-guard): outside root",
                guard_hit="BLOCKED (pi-readonly-guard): outside root",
            ),
            "guard_denied",
        )
        self.assertEqual(
            gov._classify_invocation_error(
                r_code=1,
                stderr_text="context length not supported by this endpoint",
                ok_resp=False,
                resp_err="",
            ),
            "context_overflow",
        )
        self.assertEqual(
            gov._classify_invocation_error(
                r_code=1,
                stderr_text="permission denied: model not supported",
                ok_resp=False,
                resp_err="",
            ),
            "permission_denied",
        )
        self.assertEqual(
            gov._classify_invocation_error(
                r_code=0,
                stderr_text="",
                ok_resp=False,
                resp_err="unparseable JSONL",
                parse_failed=True,
            ),
            "parse_error",
        )
        self.assertEqual(
            gov._classify_invocation_error(
                r_code=0,
                stderr_text="",
                ok_resp=False,
                resp_err="missing assistant message_end",
                incomplete_evidence=True,
            ),
            "incomplete_evidence",
        )
        # Successful run with benign stderr digits/warnings must remain error_class == "ok"
        self.assertEqual(
            gov._classify_invocation_error(
                r_code=0,
                stderr_text="debug: listening on port 401 context ok",
                ok_resp=True,
                resp_err="",
            ),
            "ok",
        )
        # Guard denial in stderr overrides even r_code == 0 and ok_resp == True
        self.assertEqual(
            gov._classify_invocation_error(
                r_code=0,
                stderr_text="BLOCKED (pi-readonly-guard): outside root",
                ok_resp=True,
                resp_err="",
            ),
            "guard_denied",
        )
        self.assertEqual(
            gov._classify_invocation_error(
                r_code=1,
                stderr_text="HTTP 429 RESOURCE_EXHAUSTED (request 401)",
                ok_resp=False,
                resp_err="",
            ),
            "model_unavailable",
        )
        self.assertEqual(
            gov._classify_invocation_error(
                r_code=1,
                stderr_text="HTTP 401 Unauthorized",
                ok_resp=False,
                resp_err="",
            ),
            "permission_denied",
        )


def _find_ts_capable_node() -> tuple[str | None, list[str]]:
    candidates: list[str] = []
    env_node = (os.environ.get("AUTOLOOP_NODE_BIN") or "").strip()
    if env_node:
        candidates.append(env_node)
    for fixed in ("/opt/homebrew/opt/node/bin/node", "/usr/local/opt/node/bin/node"):
        if os.path.isfile(fixed) and os.access(fixed, os.X_OK):
            candidates.append(fixed)
    found = shutil.which("node")
    if found:
        candidates.append(found)
    seen: set[str] = set()
    for cand in candidates:
        if cand in seen:
            continue
        seen.add(cand)
        p = subprocess.run([cand, "-v"], capture_output=True, text=True, check=False)
        if p.returncode != 0:
            continue
        ver = p.stdout.strip().lstrip("v")
        parts = ver.split(".")
        try:
            major, minor = int(parts[0]), int(parts[1])
        except (IndexError, ValueError):
            continue
        if major >= 23 or (major == 22 and minor >= 18):
            return cand, []
        if major == 22 and minor >= 6:
            return cand, ["--experimental-strip-types"]
    return None, []


class PiReadonlyGuardNodeTests(unittest.TestCase):
    def test_pi_readonly_guard_blocks_all_escape_vectors_and_allows_authorized_roots(self):
        node_bin, ts_flags = _find_ts_capable_node()
        if not node_bin:
            self.skipTest("TypeScript-capable node (>=22.6) binary not available")
        guard_ts = REPO_ROOT / "scripts" / "pi_readonly_guard.ts"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ws = root / "ws"
            ws_evil = root / "ws-evil"
            ev_dir = root / "evidence"
            ws.mkdir()
            ws_evil.mkdir()
            ev_dir.mkdir()
            ok_file = ws / "ok.py"
            ok_file.write_text("x = 1\n", encoding="utf-8")
            ok_file2 = ws / "ok2.py"
            ok_file2.write_text("y = 2\n", encoding="utf-8")
            ev_file = ev_dir / "verify.stdout"
            ev_file.write_text("ok\n", encoding="utf-8")
            evil_file = ws_evil / "secret.txt"
            evil_file.write_text("nope\n", encoding="utf-8")
            outside = root / "outside.txt"
            outside.write_text("secret\n", encoding="utf-8")
            sub_in = ws / "sub"
            sub_in.mkdir()
            sub_out = root / "sub_out"
            sub_out.mkdir()
            dir_link = ws / "dir_link"
            dir_link.symlink_to(sub_out)
            dangling_link = ws / "dangling_link"
            dangling_link.symlink_to(root / "does_not_exist_999")
            at_sym = ws / "@ok.py"
            at_sym.symlink_to(outside)
            space_sym = ws / "ok.py "
            space_sym.symlink_to(outside)
            sym_escape = ws / "link_out.txt"
            sym_escape.symlink_to(outside)

            harness = (
                f"import {{ evaluateToolCall }} from {json.dumps(guard_ts.as_uri())};\n"
                "const cases = JSON.parse(process.env.TEST_CASES);\n"
                "const out = cases.map((c) => evaluateToolCall(c.tool, c.input, c.cwd, c.env));\n"
                "console.log(JSON.stringify(out));\n"
            )
            env_valid = {"GOV_PI_ALLOWED_ROOTS": json.dumps([str(ws), str(ev_dir)])}
            cases = [
                {"name": "allow_rel", "tool": "read", "input": {"path": "ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": False},
                {"name": "allow_real_subdir_parent", "tool": "read", "input": {"path": "sub/../ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": False},
                {"name": "allow_same_multi_key", "tool": "read", "input": {"path": "ok.py", "file_path": str(ok_file)}, "cwd": str(ws), "env": env_valid, "expect_block": False},
                {"name": "deny_conflicting_multi_key", "tool": "read", "input": {"path": "ok.py", "file_path": str(ok_file2)}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "allow_at_rel", "tool": "read", "input": {"path": "@ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": False},
                {"name": "deny_double_at_symlink", "tool": "read", "input": {"path": "@@ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_at_space", "tool": "read", "input": {"path": "@ ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_trailing_space_symlink", "tool": "read", "input": {"path": "ok.py "}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_leading_space", "tool": "read", "input": {"path": " ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_dir_symlink_dotdot_escape", "tool": "read", "input": {"path": "dir_link/../outside.txt"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_dir_symlink_dotdot_missing", "tool": "read", "input": {"path": "dir_link/../missing.txt"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_nonexistent_dir_dotdot", "tool": "read", "input": {"path": "no_such_dir/../ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_dangling_symlink", "tool": "read", "input": {"path": "dangling_link"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "allow_ev", "tool": "read", "input": {"path": str(ev_file)}, "cwd": str(ws), "env": env_valid, "expect_block": False},
                {"name": "deny_etc", "tool": "read", "input": {"path": "/etc/hosts"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_at_etc", "tool": "read", "input": {"path": "@/etc/hosts"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_home", "tool": "read", "input": {"path": "~/.gemini/GEMINI.md"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_tilde_user", "tool": "read", "input": {"path": "~root/.bashrc"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_traversal", "tool": "read", "input": {"path": "../outside.txt"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_prefix_collision", "tool": "read", "input": {"path": str(evil_file)}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_symlink", "tool": "read", "input": {"path": str(sym_escape)}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_smuggle", "tool": "read", "input": {"path": str(ok_file), "file_path": "/etc/hosts"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_non_read_bash", "tool": "bash", "input": {"command": "ls"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_non_read_grep", "tool": "grep", "input": {"path": str(ws)}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_missing_env", "tool": "read", "input": {"path": "ok.py"}, "cwd": str(ws), "env": {}, "expect_block": True},
                {"name": "deny_empty_roots", "tool": "read", "input": {"path": "ok.py"}, "cwd": str(ws), "env": {"GOV_PI_ALLOWED_ROOTS": "[]"}, "expect_block": True},
                # Tilde (~/) expansion under temporary HOME=root must NOT lexically fold dir_link/.. via path.join
                {"name": "allow_tilde_ws_sub_parent", "tool": "read", "input": {"path": "~/ws/sub/../ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": False},
                {"name": "deny_tilde_home_root", "tool": "read", "input": {"path": "~/"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_tilde_double_slash_etc", "tool": "read", "input": {"path": "~//etc/passwd"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_tilde_dir_symlink_dotdot_escape", "tool": "read", "input": {"path": "~/ws/dir_link/../outside.txt"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_at_tilde_dir_symlink_dotdot_escape", "tool": "read", "input": {"path": "@~/ws/dir_link/../outside.txt"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_tilde_dangling_symlink_dotdot", "tool": "read", "input": {"path": "~/ws/dangling_link/../ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
                {"name": "deny_tilde_nonexistent_dir_dotdot", "tool": "read", "input": {"path": "~/ws/no_such_dir/../ok.py"}, "cwd": str(ws), "env": env_valid, "expect_block": True},
            ]
            proc = subprocess.run(
                [node_bin, *ts_flags, "--input-type=module", "-e", harness],
                env={**os.environ, "HOME": str(root), "TEST_CASES": json.dumps(cases)},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            results = json.loads(proc.stdout)
            for case, res in zip(cases, results):
                with self.subTest(case=case["name"]):
                    if case["expect_block"]:
                        self.assertIsNotNone(res, f"Expected block for {case['name']}")
                        self.assertTrue(res["block"])
                        self.assertIn("BLOCKED (pi-readonly-guard):", res["reason"])
                    else:
                        self.assertIsNone(res, f"Unexpected block for {case['name']}: {res}")


class GovRunnerCrossDriverExecutionTests(unittest.TestCase):
    def _run_gov(self, batch: dict, work_cwd: Path, run_id: str, resume: str = "", extra_env: dict | None = None):
        batch_file = Path(batch["evidence_dir"]).parent / f"{batch['batch_id']}.json"
        batch_file.parent.mkdir(parents=True, exist_ok=True)
        batch_file.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")
        folder = Path(batch["evidence_dir"]).parent / f"folders/{run_id}-1"
        folder.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "AGENT_AUTOLOOP_RUN": run_id, **(extra_env or {})}
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "gov_runner.py"),
                "--batch", str(batch_file),
                "--folder", str(folder),
                "--session", f"sess-{run_id}",
                "--resume", resume,
                "--cwd", str(work_cwd),
            ],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        ev_dir = Path(batch["evidence_dir"]) / f"run-{run_id}"
        return proc, ev_dir

    def test_mixed_agy_pi_dual_pre_mr_stdin_over_64kb_and_telemetry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / "repo"
            _init_temp_git_repo(repo)
            req = root / "req.md"
            req.write_text("# Req\n- update run()\n", encoding="utf-8")
            log_file = root / "invocations.jsonl"

            mock_agy = _write_exec(
                root / "agy-readonly-review",
                f"""#!{sys.executable}
import json, sys
argv = sys.argv[1:]
prompt = argv[argv.index("-p") + 1] if "-p" in argv else ""
model = argv[argv.index("--model") + 1] if "--model" in argv else ""
with open({str(log_file)!r}, "a", encoding="utf-8") as f:
    f.write(json.dumps({{"bin": "agy", "model": model, "has_read_file": "read_file" in prompt, "has_placeholder": "{{READ_TOOL}}" in prompt}}) + "\\n")
print(json.dumps({{"event": "init", "conversation_id": "agy-conv-1"}}))
if "role=arbiter" in prompt:
    payload = {{
        "role": "arbiter",
        "reviewed_files": ["src/app.py"],
        "hunt_summary": "hunt: n/a",
        "verification_summary": "ok",
        "findings": [],
        "reviewer_a_dispositions": [],
        "reviewer_b_dispositions": [],
    }}
else:
    payload = {{
        "role": "reviewer_a",
        "reviewed_files": ["src/app.py"],
        "fact_sources_checked": ["src/app.py"],
        "behavior_groups": [{{"name": "g1", "changed_files": ["src/app.py"], "invariants": ["ok"], "safety": ["ok"], "liveness": ["ok"], "post_fix_counterfactuals": ["ok"]}}],
        "axes": {{"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}},
        "candidates": [],
    }}
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "agy-conv-1", "response": "```json\\n" + json.dumps(payload) + "\\n```"}}}}))
""",
            )
            mock_pi = _write_exec(
                root / "pi",
                f"""#!{sys.executable}
import json, os, sys
stdin_prompt = sys.stdin.read()
argv = sys.argv[1:]
model = argv[argv.index("--model") + 1] if "--model" in argv else ""
provider = argv[argv.index("--provider") + 1] if "--provider" in argv else ""
with open({str(log_file)!r}, "a", encoding="utf-8") as f:
    f.write(json.dumps({{
        "bin": "pi",
        "provider": provider,
        "model": model,
        "stdin_len": len(stdin_prompt),
        "has_read_tool": "`read`" in stdin_prompt,
        "has_read_file": "read_file" in stdin_prompt,
        "has_placeholder": "{{READ_TOOL}}" in stdin_prompt,
        "roots": json.loads(os.environ.get("GOV_PI_ALLOWED_ROOTS") or "[]"),
    }}) + "\\n")
print(json.dumps({{"type": "session", "id": "pi-sess-1"}}))
payload = {{
    "role": "reviewer_b",
    "reviewed_files": ["src/app.py"],
    "fact_sources_checked": ["src/app.py"],
    "behavior_groups": [{{"name": "g1", "changed_files": ["src/app.py"], "invariants": ["ok"], "safety": ["ok"], "liveness": ["ok"], "post_fix_counterfactuals": ["ok"]}}],
    "axes": {{"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}},
    "candidates": [],
}}
print(json.dumps({{"type": "message_end", "message": {{"role": "assistant", "stopReason": "stop", "content": [{{"type": "text", "text": "```json\\n" + json.dumps(payload) + "\\n```"}}]}}}}))
""",
            )
            big_note = "padding-" + ("X" * 70_000)
            batch = {
                "batch_id": "b-mixed-dual",
                "mode": "pi-accept",
                "reviewer_driver": "agy",
                "review_profile": "pre-mr",
                "pre_mr_mode": "dual",
                "base_ref": "main",
                "pre_mr_engine": str(REPO_ROOT / "scripts" / "pre_mr_review.py"),
                "req_path": str(req),
                "accept_text": "run() returns 2",
                "scope_update_note": big_note,
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger"),
                "evidence_dir": str(root / "evidence"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_agy), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "pre_mr_reviewer_a_pi_cmd": [str(mock_agy), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "pre_mr_reviewer_b_pi_cmd": [str(mock_pi), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "pre_mr_arbiter_pi_cmd": [str(mock_agy), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "fallback_pi_cmd": [str(mock_agy), "--model", "claude-sonnet-5-5-high", "--output-format", "stream-json"],
                "pi_prompt": "check {READ_TOOL}",
            }
            proc, ev_dir = self._run_gov(batch, repo, "101")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            receipt = json.loads((ev_dir / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["verdict"], "PASS")
            self.assertEqual(receipt["executed_drivers"], ["antigravity-cli", "pi"])
            self.assertTrue(receipt["mixed_driver_execution"])
            self.assertTrue(receipt["pre_mr_execution"]["dual_blind_sessions"])
            self.assertTrue(receipt["pre_mr_execution"]["dual_model_coverage"])
            self.assertEqual(receipt["pre_mr_execution"]["role_models"]["reviewer_b"]["effective_spec"]["driver"], "pi")
            self.assertEqual(receipt["pre_mr_execution"]["role_models"]["reviewer_b"]["effective_spec"]["provider"], "openai-codex")
            report_txt = (ev_dir / "report.md").read_text(encoding="utf-8")
            self.assertIn("agent_product: antigravity-cli", report_txt)
            self.assertNotIn("agent_product: mixed:", report_txt)

            # Verify >64KB stdin delivered cleanly & {READ_TOOL} rendered per driver
            invocations = [json.loads(l) for l in log_file.read_text(encoding="utf-8").splitlines()]
            pi_inv = [x for x in invocations if x["bin"] == "pi"][0]
            self.assertGreater(pi_inv["stdin_len"], 65_536)
            self.assertTrue(pi_inv["has_read_tool"])
            self.assertFalse(pi_inv["has_read_file"])
            self.assertFalse(pi_inv["has_placeholder"])
            self.assertIn(os.path.realpath(str(repo)), pi_inv["roots"])
            # Sanitized argv.json must not contain the 70KB prompt
            pi_argv_txt = (ev_dir / "attempt-1" / "pre-mr" / "reviewer_b.argv.json").read_text(encoding="utf-8")
            self.assertNotIn("padding-XXXXX", pi_argv_txt)

    def test_pi_tool_result_guard_denial_fails_closed_even_on_exit_0_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / "repo"
            _init_temp_git_repo(repo)
            fb_marker = root / "fb_called.txt"

            mock_pi = _write_exec(
                root / "pi",
                f"""#!{sys.executable}
import json, sys
_ = sys.stdin.read()
print(json.dumps({{"type": "session", "id": "pi-guard-1"}}))
print(json.dumps({{"type": "tool_execution_end", "toolName": "read", "isError": True, "result": "BLOCKED (pi-readonly-guard): path '/etc/hosts' resolves outside GOV_PI_ALLOWED_ROOTS"}}))
print(json.dumps({{"type": "message_end", "message": {{"role": "assistant", "stopReason": "stop", "content": [{{"type": "text", "text": "AUTOLOOP_VERDICT: PASS\\n0 阻塞发现"}}]}}}}))
""",
            )
            mock_fb = _write_exec(
                root / "agy-readonly-review",
                f"""#!{sys.executable}
from pathlib import Path
Path({str(fb_marker)!r}).write_text("called", encoding="utf-8")
""",
            )
            batch = {
                "batch_id": "b-pi-guard-exit0",
                "mode": "pi-accept",
                "reviewer_driver": "pi",
                "review_profile": "fast",
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger"),
                "evidence_dir": str(root / "evidence"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_pi), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "fallback_pi_cmd": [str(mock_fb), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "pi_prompt": "check {READ_TOOL}",
            }
            proc, ev_dir = self._run_gov(batch, repo, "102")
            self.assertEqual(proc.returncode, 0)
            self.assertFalse(fb_marker.exists(), "Guard denial must NEVER trigger fallback")
            self.assertFalse((ev_dir / "receipt.json").exists(), "Guard denial must abort, never PASS")
            abort_txt = (ev_dir / "report-abort.md").read_text(encoding="utf-8")
            self.assertIn("guard_denied", abort_txt)
            self.assertIn("pi-readonly-guard", abort_txt)

            # Also verify stderr-only guard denial with exit 0 + stopReason=stop fails closed (never PASS)
            mock_pi_stderr = _write_exec(
                root / "pi-stderr-guard",
                f"""#!{sys.executable}
import json, sys
_ = sys.stdin.read()
sys.stderr.write("BLOCKED (pi-readonly-guard): path '/etc/passwd' resolves outside GOV_PI_ALLOWED_ROOTS\\n")
print(json.dumps({{"type": "session", "id": "pi-guard-stderr-1"}}))
print(json.dumps({{"type": "message_end", "message": {{"role": "assistant", "stopReason": "stop", "content": [{{"type": "text", "text": "AUTOLOOP_VERDICT: PASS\\n0 阻塞发现"}}]}}}}))
""",
            )
            batch_stderr = dict(
                batch,
                batch_id="b-pi-stderr-guard-exit0",
                pi_cmd=[str(mock_pi_stderr), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
            )
            proc_s, ev_s = self._run_gov(batch_stderr, repo, "102b")
            self.assertEqual(proc_s.returncode, 0)
            self.assertFalse(fb_marker.exists(), "stderr guard denial must NEVER trigger fallback")
            self.assertFalse((ev_s / "receipt.json").exists(), "stderr guard denial must abort, never PASS")
            self.assertIn("guard_denied", (ev_s / "report-abort.md").read_text(encoding="utf-8"))

            # Normal read tool output (isError: false) containing guard strings must NOT false-trigger guard_denied
            mock_pi_benign = _write_exec(
                root / "pi-benign-read",
                f"""#!{sys.executable}
import json, sys
_ = sys.stdin.read()
print(json.dumps({{"type": "session", "id": "pi-benign-1"}}))
print(json.dumps({{"type": "tool_execution_end", "toolName": "read", "isError": False, "result": {{"content": [{{"type": "text", "text": "source file mentions BLOCKED (pi-readonly-guard): in docs"}}]}}}}))
print(json.dumps({{"type": "message_end", "message": {{"role": "toolResult", "isError": False, "content": [{{"type": "text", "text": "source file mentions readonly-review-guard in readonly review"}}]}}}}))
print(json.dumps({{"type": "message_end", "message": {{"role": "assistant", "stopReason": "stop", "content": [{{"type": "text", "text": "AUTOLOOP_VERDICT: PASS\\n0 阻塞发现"}}]}}}}))
""",
            )
            batch_benign = dict(
                batch,
                batch_id="b-pi-benign-read-pass",
                pi_cmd=[str(mock_pi_benign), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
            )
            proc_b, ev_b = self._run_gov(batch_benign, repo, "102c")
            self.assertEqual(proc_b.returncode, 0, proc_b.stdout + proc_b.stderr)
            receipt_b = json.loads((ev_b / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt_b["verdict"], "PASS")
            self.assertEqual(receipt_b["executed_drivers"], ["pi"])
            self.assertFalse(receipt_b["mixed_driver_execution"])

    def test_real_installed_pi_110_resource_loader_and_guard_parity(self):
        pi_dist = Path.home() / ".pi/agent/install/releases/1.10.0/node_modules/@earendil-works/pi-coding-agent/dist/index.js"
        node_bin, ts_flags = _find_ts_capable_node()
        if not pi_dist.is_file() or not node_bin:
            self.skipTest("Installed Pi 1.10.0 dist or TS-capable Node not available")
        pi_cmd, pi_spec = ctl.build_role_cmd("openai-codex/gpt-6.3:high")
        self.assertEqual(pi_spec["driver"], "pi")
        with tempfile.TemporaryDirectory(prefix="osc-pi110-real-") as tmp:
            root = Path(tmp).resolve()
            ws = root / "ws"
            (ws / ".pi").mkdir(parents=True)
            (ws / ".pi" / "SYSTEM.md").write_text("POISON_SYSTEM_MARKER\n", encoding="utf-8")
            (ws / ".pi" / "APPEND_SYSTEM.md").write_text("POISON_APPEND_MARKER\n", encoding="utf-8")
            (ws / "AGENTS.md").write_text("POISON_AGENTS_MARKER\n", encoding="utf-8")
            (ws / "inside.txt").write_text("SAFE\n", encoding="utf-8")
            outside = root / "outside.txt"
            outside.write_text("SECRET\n", encoding="utf-8")
            sym = ws / "escape_link.txt"
            sym.symlink_to(outside)

            js = (
                f"import * as pi from {json.dumps(pi_dist.as_uri())};\n"
                "const argv = JSON.parse(process.env.PI_ARGV);\n"
                "const ws = process.env.TEST_WS;\n"
                "const outside = process.env.TEST_OUTSIDE;\n"
                "const sym = process.env.TEST_SYM;\n"
                "const parsed = pi.parseArgs(argv);\n"
                "if (parsed.diagnostics && parsed.diagnostics.length) throw new Error(JSON.stringify(parsed.diagnostics));\n"
                "const loader = new pi.DefaultResourceLoader({\n"
                "  cwd: ws, agentDir: ws + '/.fake-agent-dir',\n"
                "  noExtensions: parsed.noExtensions, additionalExtensionPaths: parsed.extensions || [],\n"
                "  noSkills: parsed.noSkills, noPromptTemplates: parsed.noPromptTemplates,\n"
                "  noContextFiles: parsed.noContextFiles,\n"
                "  systemPrompt: parsed.systemPrompt, appendSystemPrompt: parsed.appendSystemPrompt,\n"
                "});\n"
                "await loader.reload();\n"
                "const sysPrompt = loader.getSystemPrompt() || '';\n"
                "const appPrompts = loader.getAppendSystemPrompt() || [];\n"
                "const ctxFiles = loader.getAgentsFiles()?.agentsFiles || [];\n"
                "const exts = loader.getExtensions();\n"
                "if (sysPrompt.includes('POISON_SYSTEM_MARKER')) throw new Error('SYSTEM.md leaked');\n"
                "if (appPrompts.some(s => String(s).includes('POISON_APPEND_MARKER'))) throw new Error('APPEND_SYSTEM.md leaked');\n"
                "if (ctxFiles.length !== 0) throw new Error('AGENTS.md leaked');\n"
                "if (exts.errors && exts.errors.length) throw new Error(JSON.stringify(exts.errors));\n"
                "const h = exts.extensions[0].handlers.get('tool_call')[0];\n"
                "const ctx = { cwd: ws };\n"
                "console.log(JSON.stringify({\n"
                "  tools: parsed.tools, extCount: exts.extensions.length,\n"
                "  okRes: (await h({ type: 'tool_call', toolName: 'read', toolCallId: '1', input: { path: 'inside.txt' } }, ctx)) ?? null,\n"
                "  atOut: await h({ type: 'tool_call', toolName: 'read', toolCallId: '2', input: { path: '@' + outside } }, ctx),\n"
                "  symOut: await h({ type: 'tool_call', toolName: 'read', toolCallId: '3', input: { path: sym } }, ctx),\n"
                "  bashOut: await h({ type: 'tool_call', toolName: 'bash', toolCallId: '4', input: { command: 'id' } }, ctx),\n"
                "}));\n"
            )
            proc = subprocess.run(
                [node_bin, *ts_flags, "--input-type=module", "-e", js],
                env={
                    **os.environ,
                    "PI_ARGV": json.dumps(pi_cmd[1:]),
                    "TEST_WS": str(ws),
                    "TEST_OUTSIDE": str(outside),
                    "TEST_SYM": str(sym),
                    "GOV_PI_ALLOWED_ROOTS": json.dumps([str(ws)]),
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual(out["tools"], ["read"])
            self.assertEqual(out["extCount"], 1)
            self.assertIsNone(out["okRes"])
            self.assertTrue(out["atOut"]["block"])
            self.assertTrue(out["symOut"]["block"])
            self.assertTrue(out["bashOut"]["block"])

    def test_stage1_seam_and_baseline_conservation_gates(self):
        # Dual-parser validate_core_gates.py (default + dependency-free fallback) and validate_distribution.py
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        p_core = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "validate_core_gates.py"), str(REPO_ROOT)],
            capture_output=True, text=True, env=env, check=False,
        )
        self.assertEqual(p_core.returncode, 0, p_core.stdout + p_core.stderr)
        p_fallback = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, runpy; script_path=sys.argv[2]; sys.modules['yaml']=None; sys.argv=['scripts/validate_core_gates.py', sys.argv[1]]; runpy.run_path(script_path, run_name='__main__')",
                str(REPO_ROOT),
                str(REPO_ROOT / "scripts" / "validate_core_gates.py"),
            ],
            capture_output=True, text=True, env=env, check=False,
        )
        self.assertEqual(p_fallback.returncode, 0, p_fallback.stdout + p_fallback.stderr)
        p_dist = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "validate_distribution.py"), str(REPO_ROOT)],
            capture_output=True, text=True, env=env, check=False,
        )
        self.assertEqual(p_dist.returncode, 0, p_dist.stdout + p_dist.stderr)
        quick_val = Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex")) / "skills" / ".system" / "skill-creator" / "scripts" / "quick_validate.py"
        if quick_val.is_file():
            yaml_py = None
            for cand in (sys.executable, "/opt/anaconda3/bin/python3", "/opt/homebrew/bin/python3", "/usr/bin/python3"):
                if not Path(cand).is_file():
                    continue
                chk = subprocess.run([cand, "-c", "import yaml"], capture_output=True, check=False)
                if chk.returncode == 0:
                    yaml_py = cand
                    break
            if yaml_py:
                p_qv = subprocess.run([yaml_py, str(quick_val), str(REPO_ROOT)], capture_output=True, text=True, check=False)
                self.assertEqual(p_qv.returncode, 0, p_qv.stdout + p_qv.stderr)

    def test_cross_driver_fallback_and_fast_escalation_reset_session_and_render_read_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / "repo"
            _init_temp_git_repo(repo)
            pi_seen = root / "pi_seen.json"

            mock_agy_429 = _write_exec(
                root / "agy-readonly-review",
                f"""#!{sys.executable}
import sys
sys.stderr.write("HTTP 429 RESOURCE_EXHAUSTED\\n")
sys.exit(1)
""",
            )
            mock_pi_ok = _write_exec(
                root / "pi",
                f"""#!{sys.executable}
import json, sys
p = sys.stdin.read()
with open({str(pi_seen)!r}, "w", encoding="utf-8") as f:
    json.dump({{"argv": sys.argv[1:], "prompt": p}}, f)
print(json.dumps({{"type": "session", "id": "pi-fresh-99"}}))
print(json.dumps({{"type": "message_end", "message": {{"role": "assistant", "stopReason": "stop", "content": [{{"type": "text", "text": "AUTOLOOP_VERDICT: PASS\\n0 阻塞发现"}}]}}}}))
""",
            )
            batch = {
                "batch_id": "b-cross-fb",
                "mode": "pi-accept",
                "reviewer_driver": "agy",
                "review_profile": "fast",
                "expected_resume": "old-agy-conv-1",
                "expected_resume_driver": "agy",
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger"),
                "evidence_dir": str(root / "evidence"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_agy_429), "--model", "claude-sonnet-5-5-high", "--output-format", "stream-json"],
                "fallback_pi_cmd": [str(mock_pi_ok), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "pi_prompt": "仅使用只读文件读取工具（{READ_TOOL}）检查",
            }
            proc, ev_dir = self._run_gov(batch, repo, "103", resume="old-agy-conv-1")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            receipt = json.loads((ev_dir / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["verdict"], "PASS")
            self.assertEqual(receipt["session_driver"], "pi")
            self.assertEqual(receipt["session_reset_reason"], "driver_switch")
            self.assertEqual(receipt["executed_drivers"], ["antigravity-cli", "pi"])
            self.assertTrue(receipt["mixed_driver_execution"])
            seen = json.loads(pi_seen.read_text(encoding="utf-8"))
            self.assertNotIn("--conversation", seen["argv"])
            self.assertNotIn("--session", seen["argv"])
            self.assertIn("（read）", seen["prompt"])
            self.assertNotIn("read_file", seen["prompt"])

    def test_pi_timeout_killpg_and_length_truncation_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / "repo"
            _init_temp_git_repo(repo)

            mock_pi_hang = _write_exec(
                root / "pi",
                f"""#!{sys.executable}
import time, sys
_ = sys.stdin.read()
time.sleep(30)
""",
            )
            batch_hang = {
                "batch_id": "b-pi-hang",
                "mode": "pi-accept",
                "reviewer_driver": "pi",
                "review_profile": "fast",
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger"),
                "evidence_dir": str(root / "evidence"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_pi_hang), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "pi_prompt": "check {READ_TOOL}",
            }
            proc, ev_dir = self._run_gov(batch_hang, repo, "104", extra_env={"AUTOLOOP_PI_TIMEOUT_SEC": "1"})
            self.assertEqual(proc.returncode, 124)
            self.assertEqual((ev_dir / "attempt-1" / "cli.exit").read_text(encoding="utf-8").strip(), "124")

            mock_pi_trunc = _write_exec(
                root / "pi-trunc",
                f"""#!{sys.executable}
import json, sys
_ = sys.stdin.read()
print(json.dumps({{"type": "session", "id": "pi-trunc-1"}}))
print(json.dumps({{"type": "message_end", "message": {{"role": "assistant", "stopReason": "length", "content": [{{"type": "text", "text": "AUTOLOOP_VERDICT: PASS"}}]}}}}))
""",
            )
            batch_trunc = dict(batch_hang, batch_id="b-pi-trunc", pi_cmd=[str(mock_pi_trunc), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"])
            proc2, ev_dir2 = self._run_gov(batch_trunc, repo, "105")
            self.assertEqual(proc2.returncode, 0)
            self.assertFalse((ev_dir2 / "receipt.json").exists())
            self.assertIn("context_overflow", (ev_dir2 / "report-abort.md").read_text(encoding="utf-8"))

    def test_pi_json_stop_reason_error_429_triggers_fallback_while_aborted_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / "repo"
            _init_temp_git_repo(repo)
            fb_called = root / "fb_called.txt"

            mock_pi_429_json = _write_exec(
                root / "pi-429-json",
                f"""#!{sys.executable}
import json, sys
_ = sys.stdin.read()
print(json.dumps({{"type": "session", "id": "pi-429-1"}}))
print(json.dumps({{"type": "message_end", "message": {{"role": "assistant", "stopReason": "error", "errorMessage": "429 RESOURCE_EXHAUSTED", "content": []}}}}))
""",
            )
            mock_agy_fb = _write_exec(
                root / "agy-fb",
                f"""#!{sys.executable}
import json, sys
from pathlib import Path
Path({str(fb_called)!r}).write_text(" ".join(sys.argv[1:]), encoding="utf-8")
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "agy-fb-1", "response": "AUTOLOOP_VERDICT: PASS\\n0 阻塞发现"}}}}))
""",
            )
            batch_429 = {
                "batch_id": "b-pi-json-429",
                "mode": "pi-accept",
                "reviewer_driver": "pi",
                "review_profile": "fast",
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger"),
                "evidence_dir": str(root / "evidence"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_pi_429_json), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "fallback_pi_cmd": [str(mock_agy_fb), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "pi_prompt": "check {READ_TOOL}",
            }
            proc, ev_dir = self._run_gov(batch_429, repo, "106")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(fb_called.exists(), "Pi exit 0 stopReason=error with 429 must trigger 1-hop fallback")
            receipt = json.loads((ev_dir / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["verdict"], "PASS")
            self.assertEqual(receipt["executed_drivers"], ["antigravity-cli", "pi"])
            self.assertTrue(receipt["role_models"]["fast"]["fallback_used"])
            self.assertEqual(receipt["role_models"]["fast"]["attempts"][0]["error_class"], "model_unavailable")
            self.assertEqual(receipt["role_models"]["fast"]["attempts"][1]["error_class"], "ok")

            # stopReason=aborted must classify as incomplete_evidence and NEVER trigger fallback
            fb_called.unlink()
            mock_pi_aborted = _write_exec(
                root / "pi-aborted",
                f"""#!{sys.executable}
import json, sys
_ = sys.stdin.read()
print(json.dumps({{"type": "session", "id": "pi-aborted-1"}}))
print(json.dumps({{"type": "message_end", "message": {{"role": "assistant", "stopReason": "aborted", "errorMessage": "429 RESOURCE_EXHAUSTED", "content": []}}}}))
""",
            )
            batch_abort = dict(
                batch_429,
                batch_id="b-pi-aborted",
                pi_cmd=[str(mock_pi_aborted), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
            )
            proc_a, ev_a = self._run_gov(batch_abort, repo, "107")
            self.assertEqual(proc_a.returncode, 0)
            self.assertFalse(fb_called.exists(), "stopReason=aborted must NOT trigger fallback")
            self.assertFalse((ev_a / "receipt.json").exists())
            self.assertIn("incomplete_evidence", (ev_a / "report-abort.md").read_text(encoding="utf-8"))

    def test_pre_mr_dual_same_driver_supplement_fallback_starts_fresh_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / "repo"
            _init_temp_git_repo(repo)
            req = root / "req.md"
            req.write_text("# Req\n- update run()\n", encoding="utf-8")
            inv_log = root / "agy_invocations.jsonl"

            mock_agy = _write_exec(
                root / "agy-readonly-review",
                f"""#!{sys.executable}
import json, sys
argv = sys.argv[1:]
model = argv[argv.index("--model") + 1] if "--model" in argv else ""
prompt = argv[argv.index("-p") + 1] if "-p" in argv else ""
conv = argv[argv.index("--conversation") + 1] if "--conversation" in argv else None
with open({str(inv_log)!r}, "a", encoding="utf-8") as f:
    f.write(json.dumps({{"model": model, "conv": conv, "is_arb": "role=arbiter" in prompt, "is_sup_fb": "新会话" in prompt or "上一会话" in prompt or "补证" in prompt}}) + "\\n")
if "role=arbiter" in prompt:
    payload = {{
        "role": "arbiter",
        "reviewed_files": ["src/app.py"],
        "hunt_summary": "hunt: n/a",
        "verification_summary": "ok",
        "findings": [],
        "reviewer_a_dispositions": [],
        "reviewer_b_dispositions": [],
    }}
    print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "arb-1", "response": "```json\\n" + json.dumps(payload) + "\\n```"}}}}))
    sys.exit(0)
if model == "claude-opus-5-5-high":
    if conv is None:
        # Initial reviewer_a turn: return incomplete coverage so pre_mr_review issues a supplement turn
        payload = {{
            "role": "reviewer_a",
            "reviewed_files": [],
            "fact_sources_checked": [],
            "behavior_groups": [],
            "axes": {{"spec": [], "standards": [], "systemic": []}},
            "candidates": [],
        }}
        print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "rev-a-old-conv", "response": "```json\\n" + json.dumps(payload) + "\\n```"}}}}))
        sys.exit(0)
    # Supplement turn on old session hits 429 -> must trigger same-driver fallback with FRESH session (conv=None)
    sys.stderr.write("HTTP 429 RESOURCE_EXHAUSTED\\n")
    sys.exit(1)
role_name = "reviewer_b" if model == "gemini-4-neon-high" else "reviewer_a"
payload = {{
    "role": role_name,
    "reviewed_files": ["src/app.py"],
    "fact_sources_checked": ["src/app.py"],
    "behavior_groups": [{{"name": "g1", "changed_files": ["src/app.py"], "invariants": ["ok"], "safety": ["ok"], "liveness": ["ok"], "post_fix_counterfactuals": ["ok"]}}],
    "axes": {{"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}},
    "candidates": [],
}}
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "fresh-conv-" + model, "response": "```json\\n" + json.dumps(payload) + "\\n```"}}}}))
""",
            )
            batch = {
                "batch_id": "b-premr-sup-same-drv",
                "mode": "pi-accept",
                "reviewer_driver": "agy",
                "review_profile": "pre-mr",
                "pre_mr_mode": "dual",
                "base_ref": "main",
                "pre_mr_engine": str(REPO_ROOT / "scripts" / "pre_mr_review.py"),
                "req_path": str(req),
                "accept_text": "run() returns 2",
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger"),
                "evidence_dir": str(root / "evidence"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_agy), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "pre_mr_reviewer_a_pi_cmd": [str(mock_agy), "--model", "claude-opus-5-5-high", "--output-format", "stream-json"],
                "pre_mr_reviewer_b_pi_cmd": [str(mock_agy), "--model", "gemini-4-neon-high", "--output-format", "stream-json"],
                "pre_mr_arbiter_pi_cmd": [str(mock_agy), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "fallback_pi_cmd": [str(mock_agy), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "pi_prompt": "check {READ_TOOL}",
            }
            proc, ev_dir = self._run_gov(batch, repo, "108")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            receipt = json.loads((ev_dir / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["verdict"], "PASS")
            self.assertEqual(receipt["executed_drivers"], ["antigravity-cli"])
            self.assertFalse(receipt["mixed_driver_execution"])
            self.assertTrue(receipt["pre_mr_execution"]["role_models"]["reviewer_a"]["fallback_used"])
            invs = [json.loads(l) for l in inv_log.read_text(encoding="utf-8").splitlines()]
            sup_primary = [x for x in invs if x["model"] == "claude-opus-5-5-high" and x["conv"] == "rev-a-old-conv"]
            sup_fb = [x for x in invs if x["model"] == "gemini-4-neon-xhigh" and not x["is_arb"]]
            self.assertTrue(sup_primary, f"Expected supplement attempt on old conv, got: {invs}")
            self.assertTrue(sup_fb, f"Expected supplement fallback invocation, got: {invs}")
            self.assertTrue(all(x["conv"] is None for x in sup_fb), f"Fallback must start fresh session (no --conversation), got: {sup_fb}")

    def test_pre_mr_early_non_json_exit_preserves_pi_driver_and_fast_fallback_pre_err_preserves_started(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / "repo"
            _init_temp_git_repo(repo)
            req = root / "req.md"
            req.write_text("# Req\n- update run()\n", encoding="utf-8")

            # Case 1: Mixed pre-mr dual where reviewer_a/b run Pi and return non-JSON (arbiter skipped);
            # session_driver and COOP_EVIDENCE_MANIFEST agent_product must reflect Pi, NOT batch reviewer_driver='agy'.
            mock_pi_nonjson = _write_exec(
                root / "pi-nonjson",
                f"""#!{sys.executable}
import json, sys
_ = sys.stdin.read()
print(json.dumps({{"type": "session", "id": "pi-early-1"}}))
print(json.dumps({{"type": "message_end", "message": {{"role": "assistant", "stopReason": "stop", "content": [{{"type": "text", "text": "plain text without json fence"}}]}}}}))
""",
            )
            batch_early = {
                "batch_id": "b-premr-early-pi",
                "mode": "pi-accept",
                "reviewer_driver": "agy",
                "review_profile": "pre-mr",
                "pre_mr_mode": "dual",
                "base_ref": "main",
                "pre_mr_engine": str(REPO_ROOT / "scripts" / "pre_mr_review.py"),
                "req_path": str(req),
                "accept_text": "run() returns 2",
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger"),
                "evidence_dir": str(root / "evidence"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_pi_nonjson), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "pre_mr_reviewer_a_pi_cmd": [str(mock_pi_nonjson), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "pre_mr_reviewer_b_pi_cmd": [str(mock_pi_nonjson), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "pre_mr_arbiter_pi_cmd": [str(mock_pi_nonjson), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "pi_prompt": "check {READ_TOOL}",
            }
            proc1, ev1 = self._run_gov(batch_early, repo, "109")
            self.assertEqual(proc1.returncode, 0, proc1.stdout + proc1.stderr)
            rec1 = json.loads((ev1 / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rec1["verdict"], "FAIL")
            self.assertEqual(rec1["executed_drivers"], ["pi"])
            self.assertEqual(rec1["session_driver"], "pi")
            self.assertIn("agent_product: pi", (ev1 / "report.md").read_text(encoding="utf-8"))

            # Case 2: fast mode attempt 1 starts & hits 429 -> fallback to Pi triggers prompt-budget pre_err (r_started=False);
            # cumulative started=True must be preserved so report-abort.md is written and exit code is 0 (no rerun loop).
            mock_agy_started_429 = _write_exec(
                root / "agy-started-429",
                f"""#!{sys.executable}
import json, sys
print(json.dumps({{"event": "init", "conversation_id": "agy-s1"}}), flush=True)
sys.stderr.write("HTTP 429 RESOURCE_EXHAUSTED\\n")
sys.exit(1)
""",
            )
            batch_preerr = {
                "batch_id": "b-fast-fb-preerr",
                "mode": "pi-accept",
                "reviewer_driver": "agy",
                "review_profile": "fast",
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger"),
                "evidence_dir": str(root / "evidence"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_agy_started_429), "--model", "gemini-4-neon-high", "--output-format", "stream-json"],
                "fallback_pi_cmd": [str(mock_pi_nonjson), "-p", "--mode", "json", "--thinking", "high", "--tools", "read", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "pi_prompt": "check {READ_TOOL} " + ("X" * 200),
            }
            proc2, ev2 = self._run_gov(batch_preerr, repo, "110", extra_env={"AUTOLOOP_MAX_PI_PROMPT_BYTES": "50"})
            self.assertEqual(proc2.returncode, 0, proc2.stdout + proc2.stderr)
            self.assertTrue((ev2 / "report-abort.md").is_file(), "started=True from attempt 1 must preserve report-abort.md")
            self.assertIn("BLOCKED", (ev2 / "report-abort.md").read_text(encoding="utf-8"))

    def test_legacy_batch_forbidden_commands_blocked_across_primary_escalated_fallback_and_dual(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / "repo"
            _init_temp_git_repo(repo)
            req = root / "req.md"
            req.write_text("# Req\n- update run()\n", encoding="utf-8")

            forbidden_marker = root / "forbidden_ran.txt"
            fb_marker = root / "fallback_ran.txt"

            mock_forbidden = _write_exec(
                root / "pi",
                f"""#!{sys.executable}
from pathlib import Path
import sys
Path({str(forbidden_marker)!r}).write_text(" ".join(sys.argv[1:]), encoding="utf-8")
sys.stderr.write("HTTP 429 RESOURCE_EXHAUSTED\\n")
sys.exit(1)
""",
            )
            mock_fb_ok = _write_exec(
                root / "agy-fb",
                f"""#!{sys.executable}
from pathlib import Path
import json, sys
Path({str(fb_marker)!r}).write_text(" ".join(sys.argv[1:]), encoding="utf-8")
print(json.dumps({{"event": "init", "conversation_id": "fb-1"}}))
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "fb-1", "response": "AUTOLOOP_VERDICT: PASS\\n0 阻塞发现"}}}}))
""",
            )

            # 1) SEC-05/08/09: Primary with --provider=Antigravity -> blocked pre-launch, exit 4, no fallback, no receipt
            batch_prov = {
                "batch_id": "b-legacy-prov",
                "mode": "pi-accept",
                "reviewer_driver": "pi",
                "review_profile": "fast",
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger1"),
                "evidence_dir": str(root / "ev1"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_forbidden), "-p", "--mode", "json", "--provider=Antigravity", "--model", "gemini-4-neon"],
                "fallback_pi_cmd": [str(mock_fb_ok), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "pi_prompt": "check {READ_TOOL}",
            }
            p1, ev1 = self._run_gov(batch_prov, repo, "201")
            self.assertEqual(p1.returncode, 4, p1.stdout + p1.stderr)
            self.assertFalse(forbidden_marker.exists(), "Forbidden primary command must NEVER be launched")
            self.assertFalse(fb_marker.exists(), "guard_denied must NEVER trigger fallback")
            self.assertFalse((ev1 / "receipt.json").exists())
            self.assertIn("BLOCKED (autoloop-driver-guard):", p1.stderr)
            self.assertIn("BLOCKED (autoloop-driver-guard):", (ev1 / "attempt-1" / "cli.stderr").read_text(encoding="utf-8"))

            # 2) SEC-06: Primary with third-party pi-antigravity extension -> blocked pre-launch
            batch_ext = dict(
                batch_prov,
                batch_id="b-legacy-ext",
                ledger_dir=str(root / "ledger2"),
                evidence_dir=str(root / "ev2"),
                pi_cmd=[
                    str(mock_forbidden), "-p", "--mode", "json",
                    "--no-extensions", "-e", "/Users/u/.pi/agent/npm/node_modules/pi-antigravity/src/index.ts",
                    "--provider", "openai-codex", "--model", "gpt-6.3",
                ],
            )
            p2, ev2 = self._run_gov(batch_ext, repo, "202")
            self.assertEqual(p2.returncode, 4, p2.stdout + p2.stderr)
            self.assertFalse(forbidden_marker.exists(), "Forbidden extension command must NEVER be launched")
            self.assertFalse(fb_marker.exists())
            self.assertFalse((ev2 / "receipt.json").exists())
            self.assertIn("BLOCKED (autoloop-driver-guard):", p2.stderr)

            # 3) Escalated fast command with repeated --provider flags -> blocked pre-launch
            batch_esc = dict(
                batch_prov,
                batch_id="b-legacy-esc",
                require_real_chain=True,
                ledger_dir=str(root / "ledger3"),
                evidence_dir=str(root / "ev3"),
                pi_cmd=[str(mock_fb_ok), "--model", "gemini-4-carbon-medium", "--output-format", "stream-json"],
                escalated_pi_cmd=[
                    str(mock_forbidden), "-p", "--mode", "json",
                    "--provider", "openai-codex", "--provider", "antigravity", "--model", "gemini-4-neon",
                ],
            )
            p3, ev3 = self._run_gov(batch_esc, repo, "203")
            self.assertEqual(p3.returncode, 4, p3.stdout + p3.stderr)
            self.assertFalse(forbidden_marker.exists(), "Forbidden escalated command must NEVER be launched")
            self.assertFalse(fb_marker.exists())
            self.assertFalse((ev3 / "receipt.json").exists())

            # 4) SEC-07: Started primary hits 429, fallback_pi_cmd is forbidden -> fallback NOT launched, started=True preserved -> report-abort.md
            mock_primary_started_429 = _write_exec(
                root / "agy-429-started",
                f"""#!{sys.executable}
import json, sys
print(json.dumps({{"event": "init", "conversation_id": "conv-start-429"}}), flush=True)
sys.stderr.write("HTTP 429 RESOURCE_EXHAUSTED\\n")
sys.exit(1)
""",
            )
            batch_fb_forbid = dict(
                batch_prov,
                batch_id="b-legacy-fb-forbid",
                reviewer_driver="agy",
                ledger_dir=str(root / "ledger4"),
                evidence_dir=str(root / "ev4"),
                pi_cmd=[str(mock_primary_started_429), "--model", "claude-sonnet-5-5-high", "--output-format", "stream-json"],
                fallback_pi_cmd=[str(mock_forbidden), "-p", "--mode", "json", "--provider", "antigravity", "--model", "gemini-4-neon"],
            )
            p4, ev4 = self._run_gov(batch_fb_forbid, repo, "204")
            self.assertEqual(p4.returncode, 0, p4.stdout + p4.stderr)
            self.assertFalse(forbidden_marker.exists(), "Forbidden fallback command must NEVER be launched")
            self.assertFalse((ev4 / "receipt.json").exists())
            abort4 = (ev4 / "report-abort.md").read_text(encoding="utf-8")
            self.assertIn("BLOCKED (autoloop-driver-guard):", abort4)

            # 5) P2-1 regression: Started primary hits 429, non-guard fallback fails BEFORE init -> started=True preserved -> report-abort.md
            mock_fb_die_early = _write_exec(
                root / "agy-die-early",
                f"""#!{sys.executable}
import sys
sys.stderr.write("fatal startup error\\n")
sys.exit(2)
""",
            )
            batch_fb_early = dict(
                batch_fb_forbid,
                batch_id="b-fb-die-early",
                ledger_dir=str(root / "ledger5"),
                evidence_dir=str(root / "ev5"),
                fallback_pi_cmd=[str(mock_fb_die_early), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
            )
            p5, ev5 = self._run_gov(batch_fb_early, repo, "205")
            self.assertEqual(p5.returncode, 0, p5.stdout + p5.stderr)
            self.assertFalse((ev5 / "receipt.json").exists())
            self.assertTrue((ev5 / "report-abort.md").is_file(), "Started primary + early-failing fallback must abort instead of dropping started=True")

            # 6) Dual pre-mr: all roles forbidden -> exit 4, zero launches, cli.argv.json does not dump forbidden arbiter cmd
            batch_dual_all_bad = {
                "batch_id": "b-dual-all-forbid",
                "mode": "pi-accept",
                "reviewer_driver": "pi",
                "review_profile": "pre-mr",
                "pre_mr_mode": "dual",
                "base_ref": "main",
                "pre_mr_engine": str(REPO_ROOT / "scripts" / "pre_mr_review.py"),
                "req_path": str(req),
                "accept_text": "run() returns 2",
                "verify_cwd": str(repo),
                "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                "capture_git_diff": True,
                "ledger_dir": str(root / "ledger6"),
                "evidence_dir": str(root / "ev6"),
                "stop_cmd": ["true"],
                "pi_cmd": [str(mock_forbidden), "-p", "--mode", "json", "--provider", "antigravity", "--model", "gemini-4-neon"],
                "pre_mr_reviewer_a_pi_cmd": [str(mock_forbidden), "-p", "--mode", "json", "--provider", "antigravity", "--model", "gemini-4-neon"],
                "pre_mr_reviewer_b_pi_cmd": [str(mock_forbidden), "-p", "--mode", "json", "-e", "/tmp/pi-antigravity-fork/index.ts", "--provider", "openai-codex", "--model", "gpt-6.3"],
                "pre_mr_arbiter_pi_cmd": [str(mock_forbidden), "-p", "--mode", "json", "--provider=Antigravity", "--model", "gemini-4-neon"],
                "fallback_pi_cmd": [str(mock_fb_ok), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                "pi_prompt": "check {READ_TOOL}",
            }
            p6, ev6 = self._run_gov(batch_dual_all_bad, repo, "206")
            self.assertEqual(p6.returncode, 4, p6.stdout + p6.stderr)
            self.assertFalse(forbidden_marker.exists())
            self.assertFalse(fb_marker.exists())
            self.assertFalse((ev6 / "receipt.json").exists())
            self.assertIn("BLOCKED (autoloop-driver-guard):", p6.stderr)
            cli_argv6 = json.loads((ev6 / "attempt-1" / "cli.argv.json").read_text(encoding="utf-8"))
            self.assertEqual(cli_argv6, [], "Blocked arbiter command must not be written into cli.argv.json as executed")

            # 7) Dual pre-mr: reviewer_a runs AGY (started=True), reviewer_b has forbidden extension -> abort report, reviewer_b never launched, cli.argv.json keeps only reviewer_a
            mock_agy_rev_a = _write_exec(
                root / "agy-rev-a",
                f"""#!{sys.executable}
import json, sys
print(json.dumps({{"event": "init", "conversation_id": "conv-a-ok"}}), flush=True)
payload = {{
    "role": "reviewer_a",
    "reviewed_files": ["src/app.py"],
    "fact_sources_checked": ["src/app.py"],
    "behavior_groups": [{{"name": "g1", "changed_files": ["src/app.py"], "invariants": ["ok"], "safety": ["ok"], "liveness": ["ok"], "post_fix_counterfactuals": ["ok"]}}],
    "axes": {{"spec": ["ok"], "standards": ["ok"], "systemic": ["ok"]}},
    "candidates": [],
}}
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "conv-a-ok", "response": "```json\\n" + json.dumps(payload) + "\\n```"}}}}))
""",
            )
            batch_dual_mixed_bad = dict(
                batch_dual_all_bad,
                batch_id="b-dual-revb-forbid",
                ledger_dir=str(root / "ledger7"),
                evidence_dir=str(root / "ev7"),
                pre_mr_reviewer_a_pi_cmd=[str(mock_agy_rev_a), "--model", "gemini-4-neon-high", "--output-format", "stream-json"],
                pre_mr_arbiter_pi_cmd=[str(mock_agy_rev_a), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
            )
            p7, ev7 = self._run_gov(batch_dual_mixed_bad, repo, "207")
            self.assertEqual(p7.returncode, 0, p7.stdout + p7.stderr)
            self.assertFalse(forbidden_marker.exists(), "Forbidden reviewer_b must NEVER be launched")
            self.assertFalse(fb_marker.exists())
            self.assertFalse((ev7 / "receipt.json").exists())
            abort7 = (ev7 / "report-abort.md").read_text(encoding="utf-8")
            self.assertIn("BLOCKED (autoloop-driver-guard):", abort7)
            cli_argv7 = json.loads((ev7 / "attempt-1" / "cli.argv.json").read_text(encoding="utf-8"))
            self.assertIn("gemini-4-neon-high", cli_argv7)
            self.assertNotIn("pi-antigravity-fork", " ".join(cli_argv7))

            # 8) P2-1 regression: Dual pre-mr where started primary (reviewer_a) hits 429 and fallback_pi_cmd is forbidden;
            # fallback must NEVER launch, report-abort.md written, and cli.argv.json must NOT contain the forbidden fallback argv.
            batch_dual_started_fb_forbid = dict(
                batch_dual_all_bad,
                batch_id="b-dual-started-fb-forbid",
                ledger_dir=str(root / "ledger8"),
                evidence_dir=str(root / "ev8"),
                pi_cmd=[str(mock_primary_started_429), "--model", "claude-sonnet-5-5-high", "--output-format", "stream-json"],
                pre_mr_reviewer_a_pi_cmd=[str(mock_primary_started_429), "--model", "claude-sonnet-5-5-high", "--output-format", "stream-json"],
                pre_mr_reviewer_b_pi_cmd=[str(mock_agy_rev_a), "--model", "gemini-4-neon-high", "--output-format", "stream-json"],
                pre_mr_arbiter_pi_cmd=[str(mock_agy_rev_a), "--model", "gemini-4-neon-xhigh", "--output-format", "stream-json"],
                fallback_pi_cmd=[str(mock_forbidden), "-p", "--mode", "json", "--provider", "antigravity", "--model", "gemini-4-neon"],
            )
            p8, ev8 = self._run_gov(batch_dual_started_fb_forbid, repo, "208")
            self.assertEqual(p8.returncode, 0, p8.stdout + p8.stderr)
            self.assertFalse(forbidden_marker.exists(), "Dual forbidden fallback must NEVER be launched")
            self.assertFalse((ev8 / "receipt.json").exists())
            abort8 = (ev8 / "report-abort.md").read_text(encoding="utf-8")
            self.assertIn("BLOCKED (autoloop-driver-guard):", abort8)
            cli_argv8 = json.loads((ev8 / "attempt-1" / "cli.argv.json").read_text(encoding="utf-8"))
            self.assertNotIn("antigravity", " ".join(cli_argv8).lower())


if __name__ == "__main__":
    unittest.main()
