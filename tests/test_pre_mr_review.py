#!/usr/bin/env python3
"""Unit & integration tests for Pre-MR Dual-Blind + Adversarial Arbiter Review Engine.

Author: elvis
"""
from __future__ import annotations

import importlib.util
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pre_mr = _load("pre_mr_review", SCRIPTS_DIR / "pre_mr_review.py")
gov_runner = _load("gov_runner", SCRIPTS_DIR / "gov_runner.py")
autoloop_ctl = _load("autoloop_ctl", SCRIPTS_DIR / "autoloop_ctl.py")


def _sample_candidate(path: str = "src/OrderGateway.java", line: int = 42, severity: str = "P1", confidence: int = 92) -> dict:
    return {
        "severity": severity,
        "confidence": confidence,
        "path": path,
        "line": line,
        "root_cause": "快照覆盖回退未校验签发世代绑定导致跨代混入",
        "violated_invariant": "旧计划仅允许消费签发世代可证明的绑定关系",
        "evidence": "partitionExists=false 时改查最新表分区并仅凭旧目录键放行",
        "target_counterfactual": "目标分支缺快照时返回 EMPTY，不会发布新世代关系",
        "post_fix_counterfactual": "覆盖前、覆盖后与局部刷新均须拒绝无证明绑定",
        "fix_direction": "精确分区消失且旧包缺绑定证据时受控返回来源未就绪",
    }


def _sample_blind_payload(files: list[str], candidates: list[dict]) -> dict:
    return {
        "role": "reviewer_a",
        "reviewed_files": list(files),
        "fact_sources_checked": ["AGENTS.md", "docs/engineering-invariants.md"],
        "behavior_groups": [
            {
                "name": "query-fallback",
                "changed_files": list(files),
                "invariants": ["世代一致性不变量"],
                "safety": ["禁止跨世代绑定混入"],
                "liveness": ["合法精确分区查询正常推进"],
                "post_fix_counterfactuals": ["整表覆盖与局部刷新均验证闭合"],
            }
        ],
        "axes": {
            "spec": ["核对需求与世代规范"],
            "standards": ["核对工程不变量"],
            "systemic": ["核对跨步与重试闭环"],
        },
        "candidates": candidates,
    }


def _init_git_repo(repo: Path) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "elvis@example.com"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "elvis"], check=True)
    (repo / "src").mkdir()
    (repo / "src" / "OrderGateway.java").write_text("class OrderGateway { int v = 1; }\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "chore(init): init\n\n- init"], check=True)
    base_branch = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"], text=True).strip()
    subprocess.run(["git", "-C", str(repo), "checkout", "-qb", "fix/dual-test"], check=True)
    (repo / "src" / "OrderGateway.java").write_text("class OrderGateway { int v = 2; }\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "fix(api): update gateway\n\n- update v"], check=True)
    return base_branch


class PreMrReviewUnitTests(unittest.TestCase):
    def test_manifest_parsing_and_dual_mode_routing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cf = Path(tmp) / "git.changed_files.txt"
            cf.write_text(
                "M\tsrc/OrderGateway.java\n"
                "R100\tsrc/Old.java\tsrc/New.java\n"
                "A\tdocs/notes.md\n"
                "?\tsrc/OrderGateway.java\n",
                encoding="utf-8",
            )
            files = pre_mr.parse_changed_files_manifest(cf)
            self.assertEqual(files, ["docs/notes.md", "src/New.java", "src/Old.java", "src/OrderGateway.java"])

        use_dual, _ = pre_mr.should_use_dual_pre_mr("auto", ["docs/a.md", "tests/test_a.py"])
        self.assertTrue(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("auto", ["docs/a.md", "README.md"])
        self.assertFalse(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("auto", ["src/OrderGateway.java"])
        self.assertTrue(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("dual", ["docs/a.md"])
        self.assertTrue(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("single", ["src/OrderGateway.java"])
        self.assertTrue(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("single", ["README.md"])
        self.assertFalse(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("", ["README.md"])
        self.assertFalse(use_dual)

    def test_repo_context_discovery_collects_instructions_and_spec_docs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text("# root\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "engineering-invariants.md").write_text("# inv\n", encoding="utf-8")
            (root / "docs" / "random-meeting.md").write_text("# noise\n", encoding="utf-8")
            (root / "mod" / "docs").mkdir(parents=True)
            (root / "mod" / "AGENTS.md").write_text("# mod\n", encoding="utf-8")
            (root / "mod" / "docs" / "order-query-rules.md").write_text("# rules\n", encoding="utf-8")
            (root / "mod" / "src").mkdir(parents=True)
            (root / "mod" / "src" / "OrderQueryGateway.java").write_text("class OrderQueryGateway {}\n", encoding="utf-8")

            ctx = pre_mr.discover_repo_context_manifest(root, ["mod/src/OrderQueryGateway.java"])
            self.assertEqual(ctx["instruction_files"], ["AGENTS.md", "mod/AGENTS.md"])
            self.assertIn("mod/docs/order-query-rules.md", ctx["fact_source_docs"])
            self.assertIn("docs/engineering-invariants.md", ctx["fact_source_docs"])
            self.assertNotIn("docs/random-meeting.md", ctx["fact_source_docs"])

    def test_consumer_refs_manifest_indexes_changed_symbols(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            raw = Path(tmp) / "raw"
            (root / "src").mkdir(parents=True)
            raw.mkdir()
            (root / "src" / "OrderQueryGateway.java").write_text(
                "public class OrderQueryGateway { void partitionExists() {} }\n",
                encoding="utf-8",
            )
            (root / "src" / "CallerService.java").write_text(
                "class CallerService { OrderQueryGateway gw; void go() { gw.partitionExists(); } }\n",
                encoding="utf-8",
            )
            (raw / "git.diff.patch").write_text(
                "diff --git a/src/OrderQueryGateway.java b/src/OrderQueryGateway.java\n"
                "+++ b/src/OrderQueryGateway.java\n"
                "@@ -1 +1 @@\n"
                "+public class OrderQueryGateway { void partitionExists() {} }\n",
                encoding="utf-8",
            )
            refs = pre_mr.build_consumer_refs_manifest(root, raw, ["src/OrderQueryGateway.java"])
            self.assertIn("OrderQueryGateway", refs["indexed_symbols"])
            self.assertIn("OrderQueryGateway", refs["references"])
            self.assertTrue(any("CallerService.java" in h for h in refs["references"]["OrderQueryGateway"]))

    def test_blind_validation_and_arbitration_validation_and_filtering(self) -> None:
        files = ["src/A.java", "src/B.java"]
        good = _sample_blind_payload(files, [_sample_candidate("src/A.java", 10, "P1", 90)])
        self.assertTrue(pre_mr.validate_blind_review(good, files)["complete"])

        missing_file = _sample_blind_payload(["src/A.java"], [])
        val_miss = pre_mr.validate_blind_review(missing_file, files)
        self.assertFalse(val_miss["complete"])
        self.assertEqual(val_miss["missing_reviewed_files"], ["src/B.java"])

        arb_ok = {
            "role": "arbiter",
            "reviewed_files": files,
            "hunt_summary": "all checked",
            "verification_summary": "ok",
            "findings": [_sample_candidate("src/A.java", 10, "P1", 90)],
            "reviewer_a_dispositions": [{"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "confirmed"}],
            "reviewer_b_dispositions": [{"candidate_index": 0, "disposition": "rejected", "final_index": -1, "reason": "false positive"}],
        }
        self.assertTrue(pre_mr.validate_arbitration(arb_ok, files, 1, 1)["complete"])

        arb_drop = dict(arb_ok, reviewer_b_dispositions=[])
        self.assertFalse(pre_mr.validate_arbitration(arb_drop, files, 1, 1)["complete"])

        findings = [
            _sample_candidate("src/A.java", 10, "P1", 95),
            _sample_candidate("src/A.java", 20, "P2", 75),
            _sample_candidate("src/A.java", 30, "P3", 95),
            _sample_candidate("src/Untouched.java", 5, "P1", 99),
        ]
        blocking, filtered = pre_mr.filter_blocking_findings(findings, files, confidence_threshold=80)
        self.assertEqual(len(blocking), 1)
        self.assertEqual(blocking[0]["line"], 10)
        self.assertEqual(len(filtered), 3)

    def test_dual_orchestration_with_supplement_fallback_prompt_and_contract_guardrails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            raw = Path(tmp) / "raw"
            raw.mkdir()
            (raw / "git.changed_files.txt").write_text("M\tsrc/A.java\nM\tsrc/B.java\n", encoding="utf-8")

            captured_calls: list[dict] = []

            def fake_invoke(role: str, prompt: str, resume: str | None, is_arbiter: bool, fallback_prompt: str | None = None):
                captured_calls.append({"role": role, "prompt": prompt, "resume": resume, "is_arbiter": is_arbiter, "fallback_prompt": fallback_prompt})
                if role == "reviewer_a":
                    bad = _sample_blind_payload(["src/A.java"], [_sample_candidate("src/A.java", 10, "P1", 91)])
                    return 0, "sess-a", f"```json\n{json.dumps(bad, ensure_ascii=False)}\n```", ""
                if role == "reviewer_a_supplement_1":
                    good = _sample_blind_payload(["src/A.java", "src/B.java"], [_sample_candidate("src/A.java", 10, "P1", 91)])
                    return 0, "sess-a", f"```json\n{json.dumps(good, ensure_ascii=False)}\n```", ""
                if role == "reviewer_b":
                    good_b = _sample_blind_payload(
                        ["src/A.java", "src/B.java"],
                        [
                            _sample_candidate("src/A.java", 10, "P1", 88),
                            _sample_candidate("src/B.java", 20, "P2", 85),
                        ],
                    )
                    return 0, "sess-b", f"```json\n{json.dumps(good_b, ensure_ascii=False)}\n```", ""
                if role == "arbiter":
                    arb = {
                        "role": "arbiter",
                        "reviewed_files": ["src/A.java", "src/B.java"],
                        "hunt_summary": "snapshot_lifecycle_isolation=FAIL",
                        "verification_summary": "pytest 10/10",
                        "findings": [{**_sample_candidate("src/A.java", 10, "P1", 94), "source": "both"}],
                        "reviewer_a_dispositions": [
                            {"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "verified"}
                        ],
                        "reviewer_b_dispositions": [
                            {"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "same root cause"},
                            {"candidate_index": 1, "disposition": "rejected", "final_index": -1, "reason": "unreachable in code"},
                        ],
                    }
                    return 0, "sess-arb", f"```json\n{json.dumps(arb, ensure_ascii=False)}\n```", ""
                raise AssertionError(f"unexpected role {role}")

            res = pre_mr.run_dual_pre_mr_review(
                batch_id="b-test",
                raw=raw,
                work_cwd=root,
                req_path="req.md",
                accept_text="accept",
                hunt_ref="hunt.md",
                snap_meta={"requested_base_ref": "origin/main", "merge_base_sha": "aaa", "head_sha": "bbb"},
                require_real_chain=False,
                invoke_role=fake_invoke,
                user_constraints="禁止修改公共接口",
                agent_assumptions="默认仅改模块 A",
                scope_update_note="- 范围锁来源（scope_lock_origin）：`first-run-tofu`",
            )
            self.assertEqual(res["cli_code"], 0)
            self.assertTrue(res["text"].startswith("AUTOLOOP_VERDICT: FAIL"))
            self.assertIn("`src/A.java:10`", res["text"])
            self.assertIn("驳回 `1`", res["text"])

            # Verify contract guardrails reached both blind reviewers and arbiter
            for role_name in ("reviewer_a", "reviewer_b", "arbiter"):
                c = next(x for x in captured_calls if x["role"] == role_name)
                self.assertIn("Agent 提炼默认假设", c["prompt"])
                self.assertIn("禁止修改公共接口", c["prompt"])
                self.assertIn("first-run-tofu", c["prompt"])

            # Verify supplement received a self-contained fallback_prompt with full context + schema
            sup_call = next(x for x in captured_calls if x["role"] == "reviewer_a_supplement_1")
            self.assertIsNotNone(sup_call["fallback_prompt"])
            self.assertIn("git.branch_diff.patch", sup_call["fallback_prompt"])
            self.assertIn("behavior_groups", sup_call["fallback_prompt"])
            self.assertIn("上一轮草稿", sup_call["fallback_prompt"])

    def test_high_risk_escalation_catches_gateway_executor_and_sql_diff(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            (raw / "git.changed_files.txt").write_text(
                "M\tsvc/src/main/java/com/example/query/OrderQueryGateway.java\n"
                "M\tsvc/src/main/java/com/example/query/BatchQueryExecutor.java\n"
                "M\tdocs/guide.md\n",
                encoding="utf-8",
            )
            paths = gov_runner._detect_escalated_paths_from_changed_file(raw / "git.changed_files.txt")
            self.assertEqual(len(paths), 2)

            (raw / "git.diff.patch").write_text(
                "diff --git a/src/OrdinaryHelper.java b/src/OrdinaryHelper.java\n"
                "--- a/src/OrdinaryHelper.java\n"
                "+++ b/src/OrdinaryHelper.java\n"
                "@@ -1,2 +1,4 @@\n"
                "+@Transactional(isolation = Isolation.REPEATABLE_READ)\n"
                "+String sql = \"SELECT id FROM t_items\";\n"
                "diff --git a/docs/readme.md b/docs/readme.md\n"
                "+++ b/docs/readme.md\n"
                "+SELECT id FROM t_items\n",
                encoding="utf-8",
            )
            diff_hits = gov_runner._detect_escalated_paths_from_diff(raw)
            self.assertEqual(diff_hits, ["src/OrdinaryHelper.java"])

    def test_gov_runner_dual_pre_mr_fails_closed_when_engine_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            base_branch = _init_git_repo(repo)
            # Copy gov_runner.py into an isolated directory WITHOUT pre_mr_review.py
            isolated_dir = tmp_p / "govpi"
            isolated_dir.mkdir()
            iso_runner = isolated_dir / "gov_runner.py"
            iso_runner.write_text((SCRIPTS_DIR / "gov_runner.py").read_text(encoding="utf-8"), encoding="utf-8")

            ev_dir = tmp_p / "ev"
            ledger_dir = tmp_p / "ledger"
            batch_file = tmp_p / "batch.json"
            batch_file.write_text(
                json.dumps(
                    {
                        "batch_id": "b-missing-engine",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "pre-mr",
                        "pre_mr_mode": "auto",
                        "pre_mr_engine": str(isolated_dir / "pre_mr_review.py"),
                        "commit_checker": str(SCRIPTS_DIR / "check_commit_text.py"),
                        "base_ref": base_branch,
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "sh -c 'echo \"Ran 1 tests\"; exit 0'",
                        "capture_git_diff": True,
                        "ledger_dir": str(ledger_dir),
                        "evidence_dir": str(ev_dir),
                        "stop_cmd": ["true"],
                        "pi_cmd": ["/bin/false"],
                        "pi_prompt": "legacy",
                    }
                ),
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["AGENT_AUTOLOOP_RUN"] = "902"
            subprocess.run(
                [sys.executable, str(iso_runner), "--batch", str(batch_file), "--folder", "902-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )
            receipt = json.loads((ev_dir / "run-902" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["verdict"], "FAIL")
            self.assertEqual(receipt["failure_kind"], "setup_or_env_error")
            self.assertFalse(receipt["cli_launched"])
            self.assertEqual(receipt["pre_mr_execution"]["effective_mode"], "engine_missing_fail_closed")

    def test_gov_runner_end_to_end_dual_pre_mr_and_json_result_rate_limit_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            base_branch = _init_git_repo(repo)

            # Primary model returns exit 0 with status=ERROR 429 on arbiter -> must fallback cleanly!
            fake_agy = tmp_p / "fake-agy.py"
            fake_agy.write_text(
                "#!/usr/bin/env python3\n"
                "import json, sys\n"
                "prompt = sys.argv[-1]\n"
                "model = sys.argv[sys.argv.index('--model') + 1]\n"
                "if 'role=arbiter' in prompt:\n"
                "    if model == 'gemini-4-neon-xhigh':\n"
                "        print(json.dumps({'event':'init','conversation_id':'conv-arb-429'}))\n"
                "        print(json.dumps({'event':'result','result':{'status':'ERROR','conversation_id':'conv-arb-429','error':'429 RESOURCE_EXHAUSTED'}}))\n"
                "        sys.exit(0)\n"
                "    out = {'role':'arbiter','reviewed_files':['src/OrderGateway.java'],'hunt_summary':'all PASS','verification_summary':'ok','findings':[],'reviewer_a_dispositions':[],'reviewer_b_dispositions':[]}\n"
                "    cid = 'conv-arb-fb'\n"
                "elif 'role=reviewer_a' in prompt:\n"
                "    out = {'role':'reviewer_a','reviewed_files':['src/OrderGateway.java'],'fact_sources_checked':[],'behavior_groups':[{'name':'g','changed_files':['src/OrderGateway.java'],'invariants':['i'],'safety':['s'],'liveness':['l'],'post_fix_counterfactuals':['p']}],'axes':{'spec':['ok'],'standards':['ok'],'systemic':['ok']},'candidates':[]}\n"
                "    cid = 'conv-a'\n"
                "else:\n"
                "    out = {'role':'reviewer_b','reviewed_files':['src/OrderGateway.java'],'fact_sources_checked':[],'behavior_groups':[{'name':'g','changed_files':['src/OrderGateway.java'],'invariants':['i'],'safety':['s'],'liveness':['l'],'post_fix_counterfactuals':['p']}],'axes':{'spec':['ok'],'standards':['ok'],'systemic':['ok']},'candidates':[]}\n"
                "    cid = 'conv-b'\n"
                "print(json.dumps({'event':'init','conversation_id':cid}))\n"
                "print(json.dumps({'event':'result','result':{'status':'SUCCESS','conversation_id':cid,'response':'```json\\n'+json.dumps(out)+'\\n```'}}))\n",
                encoding="utf-8",
            )
            fake_agy.chmod(fake_agy.stat().st_mode | stat.S_IEXEC)

            ev_dir = tmp_p / "ev"
            ledger_dir = tmp_p / "ledger"
            batch_file = tmp_p / "batch.json"
            batch_file.write_text(
                json.dumps(
                    {
                        "batch_id": "b-dual-e2e",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "pre-mr",
                        "pre_mr_mode": "auto",
                        "pre_mr_engine": str(SCRIPTS_DIR / "pre_mr_review.py"),
                        "base_ref": base_branch,
                        "req_path": "",
                        "accept_text": "verify pass",
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "sh -c 'echo \"Ran 1 tests\"; exit 0'",
                        "capture_git_diff": True,
                        "ledger_dir": str(ledger_dir),
                        "evidence_dir": str(ev_dir),
                        "stop_cmd": ["true"],
                        "pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                        "pre_mr_reviewer_pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                        "pre_mr_arbiter_pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                        "fallback_pi_cmd": [str(fake_agy), "--model", "claude-sonnet-5-5-high"],
                        "pi_prompt": "legacy",
                    }
                ),
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["AGENT_AUTOLOOP_RUN"] = "901"
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(batch_file), "--folder", "901-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )
            receipt = json.loads((ev_dir / "run-901" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["verdict"], "PASS")
            self.assertEqual(receipt["pre_mr_execution"]["effective_mode"], "dual-arbiter")
            self.assertTrue((ev_dir / "run-901" / "attempt-1" / "pre-mr" / "arbiter.primary.stderr").is_file())
            cli_argv = json.loads((ev_dir / "run-901" / "attempt-1" / "cli.argv.json").read_text(encoding="utf-8"))
            self.assertIn("claude-sonnet-5-5-high", cli_argv)

    def test_ensure_installed_deploys_pre_mr_engine_and_raises_daemon_timeout(self) -> None:
        src_text = (SCRIPTS_DIR / "autoloop_ctl.py").read_text(encoding="utf-8")
        self.assertIn("PRE_MR_SRC = SCRIPTS_DIR / \"pre_mr_review.py\"", src_text)
        self.assertIn("PLUG_DIR / \"pre_mr_review.py\"", src_text)
        self.assertIn("\"timeout\": 60", src_text)
        self.assertIn("review_wait_buffer = 2400 if review_profile == \"pre-mr\" else 360", src_text)

    def test_gov_runner_single_pass_exit0_json_429_fallback_and_supplement_sticky_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            base_branch = _init_git_repo(repo)

            fake_agy = tmp_p / "fake-agy-sticky.py"
            fake_agy.write_text(
                "#!/usr/bin/env python3\n"
                "import json, sys\n"
                "args = sys.argv[1:]\n"
                "model = args[args.index('--model') + 1]\n"
                "conv = args[args.index('--conversation') + 1] if '--conversation' in args else ''\n"
                "prompt = args[-1]\n"
                "if 'profile=fast' in prompt:\n"
                "    if model == 'gemini-4-carbon-medium':\n"
                "        print(json.dumps({'event':'init','conversation_id':'c-429'}))\n"
                "        print(json.dumps({'event':'result','result':{'status':'ERROR','conversation_id':'c-429','error':'503 capacity unavailable'}}))\n"
                "        sys.exit(0)\n"
                "    print(json.dumps({'event':'init','conversation_id':'c-fb'}))\n"
                "    print(json.dumps({'event':'result','result':{'status':'SUCCESS','conversation_id':'c-fb','response':'AUTOLOOP_VERDICT: PASS\\n0 阻塞发现\\n验证摘要：ok'}}))\n"
                "    sys.exit(0)\n"
                "if 'role=reviewer_a' in prompt and not conv:\n"
                "    if model == 'gemini-4-neon-xhigh':\n"
                "        print(json.dumps({'event':'init','conversation_id':'ca-429'}))\n"
                "        print(json.dumps({'event':'result','result':{'status':'ERROR','conversation_id':'ca-429','error':'429 RESOURCE_EXHAUSTED'}}))\n"
                "        sys.exit(0)\n"
                "    out = {'role':'reviewer_a','reviewed_files':[],'fact_sources_checked':[],'behavior_groups':[],'axes':{'spec':['ok'],'standards':['ok'],'systemic':['ok']},'candidates':[]}\n"
                "    print(json.dumps({'event':'init','conversation_id':'ca-fb'}))\n"
                "    print(json.dumps({'event':'result','result':{'status':'SUCCESS','conversation_id':'ca-fb','response':'```json\\n'+json.dumps(out)+'\\n```'}}))\n"
                "    sys.exit(0)\n"
                "if conv == 'ca-fb':\n"
                "    assert model == 'claude-sonnet-5-5-high', f'expected sticky fallback model, got {model}'\n"
                "    out = {'role':'reviewer_a','reviewed_files':['src/OrderGateway.java'],'fact_sources_checked':[],'behavior_groups':[{'name':'g','changed_files':['src/OrderGateway.java'],'invariants':['i'],'safety':['s'],'liveness':['l'],'post_fix_counterfactuals':['p']}],'axes':{'spec':['ok'],'standards':['ok'],'systemic':['ok']},'candidates':[]}\n"
                "    print(json.dumps({'event':'init','conversation_id':'ca-fb'}))\n"
                "    print(json.dumps({'event':'result','result':{'status':'SUCCESS','conversation_id':'ca-fb','response':'```json\\n'+json.dumps(out)+'\\n```'}}))\n"
                "    sys.exit(0)\n"
                "if 'role=arbiter' in prompt:\n"
                "    out = {'role':'arbiter','reviewed_files':['src/OrderGateway.java'],'hunt_summary':'ok','verification_summary':'ok','findings':[],'reviewer_a_dispositions':[],'reviewer_b_dispositions':[]}\n"
                "    cid = 'carb'\n"
                "else:\n"
                "    out = {'role':'reviewer_b','reviewed_files':['src/OrderGateway.java'],'fact_sources_checked':[],'behavior_groups':[{'name':'g','changed_files':['src/OrderGateway.java'],'invariants':['i'],'safety':['s'],'liveness':['l'],'post_fix_counterfactuals':['p']}],'axes':{'spec':['ok'],'standards':['ok'],'systemic':['ok']},'candidates':[]}\n"
                "    cid = 'cb'\n"
                "print(json.dumps({'event':'init','conversation_id':cid}))\n"
                "print(json.dumps({'event':'result','result':{'status':'SUCCESS','conversation_id':cid,'response':'```json\\n'+json.dumps(out)+'\\n```'}}))\n",
                encoding="utf-8",
            )
            fake_agy.chmod(fake_agy.stat().st_mode | stat.S_IEXEC)

            # 1) Single-pass exit-0 JSON 503 fallback
            ev1 = tmp_p / "ev1"
            b1 = tmp_p / "b1.json"
            b1.write_text(
                json.dumps(
                    {
                        "batch_id": "b-single-fb",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "fast",
                        "base_ref": base_branch,
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "sh -c 'echo \"Ran 1 tests\"; exit 0'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "l1"),
                        "evidence_dir": str(ev1),
                        "stop_cmd": ["true"],
                        "pi_cmd": [str(fake_agy), "--model", "gemini-4-carbon-medium"],
                        "escalated_pi_cmd": [str(fake_agy), "--model", "gemini-4-carbon-medium"],
                        "fallback_pi_cmd": [str(fake_agy), "--model", "claude-sonnet-5-5-high"],
                        "pi_prompt": "profile=fast {RAW} {CWD}",
                    }
                ),
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["AGENT_AUTOLOOP_RUN"] = "903"
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b1), "--folder", "903-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )
            rc1 = json.loads((ev1 / "run-903" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc1["verdict"], "PASS")
            self.assertTrue((ev1 / "run-903" / "attempt-1" / "cli.primary.stderr").is_file())

            # 2) Dual-mode sticky fallback model across supplement turn
            ev2 = tmp_p / "ev2"
            b2 = tmp_p / "b2.json"
            b2.write_text(
                json.dumps(
                    {
                        "batch_id": "b-sticky-sup",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "pre-mr",
                        "pre_mr_mode": "dual",
                        "pre_mr_engine": str(SCRIPTS_DIR / "pre_mr_review.py"),
                        "base_ref": base_branch,
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "sh -c 'echo \"Ran 1 tests\"; exit 0'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "l2"),
                        "evidence_dir": str(ev2),
                        "stop_cmd": ["true"],
                        "pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                        "pre_mr_reviewer_pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                        "pre_mr_arbiter_pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                        "fallback_pi_cmd": [str(fake_agy), "--model", "claude-sonnet-5-5-high"],
                        "pi_prompt": "legacy",
                    }
                ),
                encoding="utf-8",
            )
            env["AGENT_AUTOLOOP_RUN"] = "904"
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b2), "--folder", "904-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )
            rc2 = json.loads((ev2 / "run-904" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc2["verdict"], "PASS")

    def test_triage_partition_validation_and_advisory_pass_rendering(self) -> None:
        files = ["src/A.java", "src/B.java"]

        # Invalid enum values fail schema validation so supplement retry catches malformed triage
        bad_triage = _sample_candidate("src/A.java", 10, "P2", 85)
        bad_triage.update({"introduced_by_mr": "unknown", "likelihood": "rare", "recommended_action": "ignore", "triage_reason": "   "})
        bad_payload = _sample_blind_payload(files, [bad_triage])
        val_bad = pre_mr.validate_blind_review(bad_payload, files)
        self.assertFalse(val_bad["complete"])
        err_blob = "\n".join(val_bad["errors"])
        self.assertIn("introduced_by_mr invalid", err_blob)
        self.assertIn("likelihood invalid", err_blob)
        self.assertIn("recommended_action invalid", err_blob)
        self.assertIn("triage_reason must be non-empty", err_blob)

        # Partition policy:
        # 1) P1 always blocks even if likelihood=very_low + defer_with_note
        p1_low = {**_sample_candidate("src/A.java", 10, "P1", 92), "introduced_by_mr": "new", "likelihood": "very_low", "recommended_action": "defer_with_note", "triage_reason": "高危权限边界不能静默放过"}
        # 2) P2 high/fix_now blocks
        p2_high = {**_sample_candidate("src/A.java", 20, "P2", 88), "introduced_by_mr": "new", "likelihood": "high", "recommended_action": "fix_now", "triage_reason": "常规路径高发缺陷"}
        # 3) P2 confirm_product blocks even if low likelihood
        p2_confirm = {**_sample_candidate("src/A.java", 25, "P2", 86), "introduced_by_mr": "existing_new_path", "likelihood": "low", "recommended_action": "confirm_product", "triage_reason": "需人工确认业务规则"}
        # 4) Legacy P2 without triage fields defaults fail-closed to blocking
        p2_legacy = _sample_candidate("src/A.java", 30, "P2", 84)
        # 5) P2 very_low + defer_with_note -> advisory (non-blocking PASS)
        p2_defer = {**_sample_candidate("src/B.java", 40, "P2", 86), "introduced_by_mr": "new", "likelihood": "very_low", "recommended_action": "defer_with_note", "triage_reason": "极端并发窗口且改造成本高，留档暂缓"}
        # 6) P2 low + accept_as_is -> advisory (non-blocking PASS)
        p2_accept = {**_sample_candidate("src/B.java", 50, "P2", 82), "introduced_by_mr": "existing_new_path", "likelihood": "low", "recommended_action": "accept_as_is", "triage_reason": "沿用既有兼容设计，记录影响"}
        # 7) P3 / low-confidence / out-of-scope -> filtered_out
        p3_item = {**_sample_candidate("src/B.java", 60, "P3", 95), "likelihood": "low", "recommended_action": "defer_with_note"}
        low_conf = {**_sample_candidate("src/B.java", 70, "P2", 70), "likelihood": "high", "recommended_action": "fix_now"}
        out_scope = {**_sample_candidate("src/Other.java", 5, "P1", 95), "likelihood": "high", "recommended_action": "fix_now"}

        blocking, advisory, filtered = pre_mr.partition_pre_mr_findings(
            [p1_low, p2_high, p2_confirm, p2_legacy, p2_defer, p2_accept, p3_item, low_conf, out_scope],
            files,
            confidence_threshold=80,
        )
        self.assertEqual([x["line"] for x in blocking], [10, 20, 30, 25])
        self.assertEqual([x["line"] for x in advisory], [50, 40])
        self.assertEqual([x["line"] for x in filtered], [60, 70, 5])

        # Backward-compatible 2-tuple filter_blocking_findings merges advisory + filtered_out
        blk2, flt2 = pre_mr.filter_blocking_findings([p2_defer, p2_high], files, confidence_threshold=80)
        self.assertEqual([x["line"] for x in blk2], [20])
        self.assertEqual([x["line"] for x in flt2], [40])
        self.assertTrue(any("advisory_low_likelihood_p2:very_low:defer_with_note" in r for r in flt2[0]["filter_reasons"]))

        # End-to-end dual review with ONLY advisory P2s -> AUTOLOOP_VERDICT: PASS + triage table + MR risk-note draft
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            raw = Path(tmp) / "raw"
            raw.mkdir()
            (raw / "git.changed_files.txt").write_text("M\tsrc/A.java\nM\tsrc/B.java\n", encoding="utf-8")

            def fake_invoke(role: str, prompt: str, resume: str | None, is_arbiter: bool, fallback_prompt: str | None = None):
                if role == "reviewer_a":
                    return 0, "sa", f"```json\n{json.dumps(_sample_blind_payload(files, [p2_accept]), ensure_ascii=False)}\n```", ""
                if role == "reviewer_b":
                    return 0, "sb", f"```json\n{json.dumps(_sample_blind_payload(files, [p2_defer]), ensure_ascii=False)}\n```", ""
                if role == "arbiter":
                    arb = {
                        "role": "arbiter",
                        "reviewed_files": files,
                        "hunt_summary": "risk_triage=PASS",
                        "verification_summary": "unit tests 12/12",
                        "findings": [{**p2_accept, "source": "reviewer_a"}, {**p2_defer, "source": "reviewer_b"}],
                        "reviewer_a_dispositions": [{"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "valid low-likelihood tradeoff"}],
                        "reviewer_b_dispositions": [{"candidate_index": 0, "disposition": "incorporated", "final_index": 1, "reason": "valid very-low concurrency edge"}],
                    }
                    return 0, "sarb", f"```json\n{json.dumps(arb, ensure_ascii=False)}\n```", ""
                raise AssertionError(f"unexpected role {role}")

            res = pre_mr.run_dual_pre_mr_review(
                batch_id="b-advisory-pass",
                raw=raw,
                work_cwd=root,
                req_path="req.md",
                accept_text="accept",
                hunt_ref="hunt.md",
                snap_meta={"requested_base_ref": "origin/main", "merge_base_sha": "aaa", "head_sha": "bbb"},
                require_real_chain=False,
                invoke_role=fake_invoke,
            )
            self.assertEqual(res["cli_code"], 0)
            self.assertTrue(res["text"].startswith("AUTOLOOP_VERDICT: PASS"))
            self.assertEqual(len(res["blocking"]), 0)
            self.assertEqual(len(res["advisory"]), 2)
            self.assertIn("逐条分拣评估表", res["text"])
            self.assertIn("MR 残余风险留档草案", res["text"])
            self.assertIn("本次明确不改", res["text"])
            self.assertIn("暂缓解决（低频边界）", res["text"])
            self.assertIn("非阻断", res["text"])
            arb_saved = json.loads((raw / "pre-mr" / "arbiter.json").read_text(encoding="utf-8"))
            self.assertEqual(len(arb_saved["advisory"]), 2)
            cov_saved = json.loads((raw / "pre-mr" / "coverage_report.json").read_text(encoding="utf-8"))
            self.assertEqual(cov_saved["arbiter"]["advisory_count"], 2)

    def test_autoloop_ctl_role_level_model_resolution_precedence_and_explicit_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            cfg_file = tmp_p / "models.json"
            cfg_file.write_text(
                json.dumps(
                    {
                        "fast": "antigravity/gemini-4-carbon:medium",
                        "fast_escalated": "antigravity/gemini-4-neon:high",
                        "pre_mr": "antigravity/gemini-4-neon:xhigh",
                        "pre_mr_reviewer_a": "antigravity/gemini-4-neon:high",
                        "pre_mr_reviewer_b": "antigravity/claude-opus-5-5:high",
                        "fallback": "antigravity/claude-sonnet-5-5:high",
                    }
                ),
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"HARNESS_MODELS_CONFIG": str(cfg_file)}):
                loaded = autoloop_ctl.load_models_config()
            self.assertEqual(loaded["pre_mr_reviewer_a"], "antigravity/gemini-4-neon:high")
            self.assertEqual(loaded["pre_mr_reviewer_b"], "antigravity/claude-opus-5-5:high")

            resolved = autoloop_ctl.resolve_pre_mr_role_models(loaded, explicit_model="")
            self.assertEqual(resolved["reviewer_a"], "antigravity/gemini-4-neon:high")
            self.assertEqual(resolved["reviewer_b"], "antigravity/claude-opus-5-5:high")
            self.assertEqual(resolved["arbiter"], "antigravity/gemini-4-neon:xhigh")
            self.assertEqual(resolved["reviewer_legacy"], "antigravity/gemini-4-neon:xhigh")

            # Legacy pre_mr_reviewer fallback when a/b omitted
            legacy_cfg = {
                **autoloop_ctl.DEFAULT_MODELS,
                "pre_mr": "antigravity/gemini-4-neon:xhigh",
                "pre_mr_reviewer": "antigravity/claude-sonnet-5-5:high",
            }
            resolved_legacy = autoloop_ctl.resolve_pre_mr_role_models(legacy_cfg, explicit_model="")
            self.assertEqual(resolved_legacy["reviewer_a"], "antigravity/claude-sonnet-5-5:high")
            self.assertEqual(resolved_legacy["reviewer_b"], "antigravity/claude-sonnet-5-5:high")
            self.assertEqual(resolved_legacy["arbiter"], "antigravity/gemini-4-neon:xhigh")

            # Explicit --model overrides all roles uniformly
            resolved_override = autoloop_ctl.resolve_pre_mr_role_models(loaded, explicit_model="antigravity/claude-opus-5-5:high")
            self.assertEqual(resolved_override["reviewer_a"], "antigravity/claude-opus-5-5:high")
            self.assertEqual(resolved_override["reviewer_b"], "antigravity/claude-opus-5-5:high")
            self.assertEqual(resolved_override["arbiter"], "antigravity/claude-opus-5-5:high")
            self.assertEqual(resolved_override["reviewer_legacy"], "antigravity/claude-opus-5-5:high")

    def test_gov_runner_heterogeneous_role_dispatch_dedup_fallback_and_cumulative_telemetry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            repo = tmp_p / "repo"
            base_branch = _init_git_repo(repo)
            call_log = tmp_p / "calls.jsonl"

            fake_agy = tmp_p / "fake-agy-hetero.py"
            fake_agy.write_text(
                "#!/usr/bin/env python3\n"
                "import json, os, sys\n"
                "args = sys.argv[1:]\n"
                "model = args[args.index('--model') + 1]\n"
                "conv = args[args.index('--conversation') + 1] if '--conversation' in args else ''\n"
                "prompt = args[-1]\n"
                "with open(os.environ['CALL_LOG'], 'a', encoding='utf-8') as f:\n"
                "    f.write(json.dumps({'model': model, 'conv': conv, 'head': prompt[:80]}) + '\\n')\n"
                "mode = os.environ.get('TEST_MODE', 'dual_dedup')\n"
                "if mode == 'guard_deny' and 'role=reviewer_b' in prompt:\n"
                "    sys.stderr.write('BLOCKED (agy-readonly-review): readonly-review-guard denied tool\\n')\n"
                "    sys.exit(2)\n"
                "if mode == 'single_fb':\n"
                "    if model == 'gemini-4-neon-xhigh':\n"
                "        sys.stderr.write('429 RESOURCE_EXHAUSTED\\n')\n"
                "        sys.exit(1)\n"
                "    print(json.dumps({'event':'init','conversation_id':'cs-fb'}))\n"
                "    print(json.dumps({'event':'result','result':{'status':'SUCCESS','conversation_id':'cs-fb','response':'AUTOLOOP_VERDICT: PASS\\n0 阻塞发现\\n验证摘要：ok'}}))\n"
                "    sys.exit(0)\n"
                "if 'role=reviewer_a' in prompt:\n"
                "    assert model == 'gemini-4-neon-high', f'reviewer_a expected neon-high, got {model}'\n"
                "    out = {'role':'reviewer_a','reviewed_files':['src/OrderGateway.java'],'fact_sources_checked':[],'behavior_groups':[{'name':'g','changed_files':['src/OrderGateway.java'],'invariants':['i'],'safety':['s'],'liveness':['l'],'post_fix_counterfactuals':['p']}],'axes':{'spec':['ok'],'standards':['ok'],'systemic':['ok']},'candidates':[]}\n"
                "    cid = 'ca'\n"
                "elif 'role=reviewer_b' in prompt and not conv:\n"
                "    if model == 'claude-sonnet-5-5-high':\n"
                "        sys.stderr.write('429 RESOURCE_EXHAUSTED\\n')\n"
                "        sys.exit(1)\n"
                "    assert model == 'gemini-4-neon-xhigh', f'reviewer_b dedup fallback expected neon-xhigh, got {model}'\n"
                "    out = {'role':'reviewer_b','reviewed_files':[],'fact_sources_checked':[],'behavior_groups':[],'axes':{'spec':['ok'],'standards':['ok'],'systemic':['ok']},'candidates':[]}\n"
                "    cid = 'cb-fb'\n"
                "elif conv == 'cb-fb':\n"
                "    assert model == 'gemini-4-neon-xhigh', f'reviewer_b supplement expected sticky neon-xhigh, got {model}'\n"
                "    out = {'role':'reviewer_b','reviewed_files':['src/OrderGateway.java'],'fact_sources_checked':[],'behavior_groups':[{'name':'g','changed_files':['src/OrderGateway.java'],'invariants':['i'],'safety':['s'],'liveness':['l'],'post_fix_counterfactuals':['p']}],'axes':{'spec':['ok'],'standards':['ok'],'systemic':['ok']},'candidates':[]}\n"
                "    cid = 'cb-fb'\n"
                "elif 'role=arbiter' in prompt:\n"
                "    assert model == 'gemini-4-neon-xhigh', f'arbiter expected neon-xhigh, got {model}'\n"
                "    out = {'role':'arbiter','reviewed_files':['src/OrderGateway.java'],'hunt_summary':'ok','verification_summary':'ok','findings':[],'reviewer_a_dispositions':[],'reviewer_b_dispositions':[]}\n"
                "    cid = 'carb'\n"
                "else:\n"
                "    raise AssertionError(f'unexpected prompt: {prompt[:80]}')\n"
                "print(json.dumps({'event':'init','conversation_id':cid}))\n"
                "print(json.dumps({'event':'result','result':{'status':'SUCCESS','conversation_id':cid,'response':'```json\\n'+json.dumps(out)+'\\n```'}}))\n",
                encoding="utf-8",
            )
            fake_agy.chmod(fake_agy.stat().st_mode | stat.S_IEXEC)

            # 1) Dual heterogeneous dispatch + reviewer_b==fallback dedup to pre_mr + supplement cumulative fallback_used=True
            ev1 = tmp_p / "ev1"
            b1 = tmp_p / "b1.json"
            b1.write_text(
                json.dumps(
                    {
                        "batch_id": "b-hetero-dual",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "pre-mr",
                        "pre_mr_mode": "dual",
                        "pre_mr_engine": str(SCRIPTS_DIR / "pre_mr_review.py"),
                        "base_ref": base_branch,
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "sh -c 'echo \"Ran 1 tests\"; exit 0'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "l1"),
                        "evidence_dir": str(ev1),
                        "stop_cmd": ["true"],
                        "pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                        "pre_mr_reviewer_pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                        "pre_mr_reviewer_a_pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-high"],
                        "pre_mr_reviewer_b_pi_cmd": [str(fake_agy), "--model", "claude-sonnet-5-5-high"],
                        "pre_mr_arbiter_pi_cmd": [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                        "fallback_pi_cmd": [str(fake_agy), "--model", "claude-sonnet-5-5-high"],
                        "pi_prompt": "legacy",
                    }
                ),
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["CALL_LOG"] = str(call_log)
            env["TEST_MODE"] = "dual_dedup"
            env["AGENT_AUTOLOOP_RUN"] = "911"
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b1), "--folder", "911-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )
            rc1 = json.loads((ev1 / "run-911" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc1["verdict"], "PASS")
            rm = rc1["pre_mr_execution"]["role_models"]
            self.assertEqual({k: rm["reviewer_a"][k] for k in ("configured", "effective", "fallback_used")}, {"configured": "gemini-4-neon-high", "effective": "gemini-4-neon-high", "fallback_used": False})
            self.assertEqual({k: rm["reviewer_b"][k] for k in ("configured", "effective", "fallback_used")}, {"configured": "claude-sonnet-5-5-high", "effective": "gemini-4-neon-xhigh", "fallback_used": True})
            self.assertEqual({k: rm["arbiter"][k] for k in ("configured", "effective", "fallback_used")}, {"configured": "gemini-4-neon-xhigh", "effective": "gemini-4-neon-xhigh", "fallback_used": False})
            self.assertTrue(rc1["pre_mr_execution"]["dual_blind_sessions"])
            self.assertFalse(rc1["pre_mr_execution"]["dual_model_coverage"])
            self.assertGreaterEqual(len(rm["reviewer_b"]["attempts"]), 2)

            # 2) Guard denial must fail closed without attempting fallback
            call_log.write_text("", encoding="utf-8")
            ev2 = tmp_p / "ev2"
            b2 = tmp_p / "b2.json"
            b2_data = json.loads(b1.read_text(encoding="utf-8"))
            b2_data.update({"batch_id": "b-hetero-guard", "ledger_dir": str(tmp_p / "l2"), "evidence_dir": str(ev2)})
            b2.write_text(json.dumps(b2_data), encoding="utf-8")
            env["TEST_MODE"] = "guard_deny"
            env["AGENT_AUTOLOOP_RUN"] = "912"
            proc_guard = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b2), "--folder", "912-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_guard.returncode, 0)
            self.assertTrue((ev2 / "run-912" / "report-abort.md").is_file())
            guard_calls = [json.loads(ln) for ln in call_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
            b_calls = [c for c in guard_calls if "role=reviewer_b" in c["head"]]
            self.assertEqual(len(b_calls), 1, f"guard denial must not fallback: {b_calls}")

            # 3) pre_mr_mode=single on non-high-risk docs repo records role_models.single with fallback telemetry
            single_repo = tmp_p / "single-repo"
            single_repo.mkdir()
            def _sgit(*a: str) -> None:
                subprocess.run(["git", "-C", str(single_repo), *a], check=True, capture_output=True)
            _sgit("init", "-q")
            _sgit("config", "user.email", "dev@example.com")
            _sgit("config", "user.name", "dev")
            (single_repo / "README.md").write_text("base\n", encoding="utf-8")
            _sgit("add", "README.md")
            _sgit("commit", "-qm", "chore(init): base\n\n- initialize readme")
            _sgit("branch", "-M", "main")
            _sgit("checkout", "-qb", "feat/doc-only")
            (single_repo / "README.md").write_text("updated\n", encoding="utf-8")
            _sgit("add", "README.md")
            _sgit("commit", "-qm", "docs(readme): update readme\n\n- clarify documentation")
            ev3 = tmp_p / "ev3"
            b3 = tmp_p / "b3.json"
            b3_data = json.loads(b1.read_text(encoding="utf-8"))
            b3_data.update(
                {
                    "batch_id": "b-hetero-single",
                    "pre_mr_mode": "single",
                    "base_ref": "main",
                    "verify_cwd": str(single_repo),
                    "ledger_dir": str(tmp_p / "l3"),
                    "evidence_dir": str(ev3),
                    "pi_prompt": "profile=pre-mr single {RAW} {CWD}",
                }
            )
            b3.write_text(json.dumps(b3_data), encoding="utf-8")
            env["TEST_MODE"] = "single_fb"
            env["AGENT_AUTOLOOP_RUN"] = "913"
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b3), "--folder", "913-1", "--session", "s1", "--resume", "", "--cwd", str(single_repo)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )
            rc3 = json.loads((ev3 / "run-913" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc3["verdict"], "PASS", f"rc3={rc3}")
            single_rm = rc3["pre_mr_execution"]["role_models"]["single"]
            self.assertEqual(
                {k: single_rm[k] for k in ("configured", "effective", "fallback_used")},
                {"configured": "gemini-4-neon-xhigh", "effective": "claude-sonnet-5-5-high", "fallback_used": True},
            )
            self.assertEqual(len(single_rm["attempts"]), 2)

            # 4) Cross-family-first fallback: claude-opus-5-5 skips same-family claude-sonnet-5-5 and picks gemini-4-neon-xhigh
            chosen = gov_runner._select_dedup_fallback_cmd(
                [str(fake_agy), "--model", "claude-opus-5-5-high"],
                [
                    [str(fake_agy), "--model", "claude-sonnet-5-5-high"],
                    [str(fake_agy), "--model", "gemini-4-neon-xhigh"],
                ],
            )
            self.assertIsNotNone(chosen)
            self.assertEqual(gov_runner._extract_model_arg(chosen), "gemini-4-neon-xhigh")
            # And when no cross-family candidate exists, falls back to distinct same-family model
            chosen_same = gov_runner._select_dedup_fallback_cmd(
                [str(fake_agy), "--model", "claude-opus-5-5-high"],
                [[str(fake_agy), "--model", "claude-sonnet-5-5-high"]],
            )
            self.assertIsNotNone(chosen_same)
            self.assertEqual(gov_runner._extract_model_arg(chosen_same), "claude-sonnet-5-5-high")

            # 5) mode="stub" must not raise UnboundLocalError on effective_pi_cmd
            stub_cli = tmp_p / "fake-stub-cli.py"
            stub_cli.write_text(
                "#!/usr/bin/env python3\n"
                "print('STARTED')\n"
                "print('SESSION:stub-s1')\n"
                "print('AUTOLOOP_VERDICT: PASS')\n"
                "print('0 阻塞发现')\n",
                encoding="utf-8",
            )
            stub_cli.chmod(stub_cli.stat().st_mode | stat.S_IEXEC)
            ev4 = tmp_p / "ev4"
            b4 = tmp_p / "b4.json"
            b4.write_text(
                json.dumps(
                    {
                        "batch_id": "b-stub-mode",
                        "mode": "stub",
                        "stub_mode": "pass",
                        "cli_cmd": [str(stub_cli)],
                        "allow_rerun": False,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "ledger_dir": str(tmp_p / "l4"),
                        "evidence_dir": str(ev4),
                        "stop_cmd": ["true"],
                    }
                ),
                encoding="utf-8",
            )
            env["AGENT_AUTOLOOP_RUN"] = "914"
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b4), "--folder", "914-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
            )
            rc4 = json.loads((ev4 / "run-914" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc4["verdict"], "PASS")

    def test_bounded_evidence_reading_prompts_and_raw_gates_without_summary_files(self) -> None:
        # LOG-04 / GOV-05: Check all 4 review prompts retain raw paths, role markers, schema, require_real_chain, and bounded reading rules
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            raw = tmp_p / "raw"
            raw.mkdir()
            req_p = tmp_p / "req.md"
            req_p.write_text("# Req\n- fix gateway\n", encoding="utf-8")

            blind_a = pre_mr.build_blind_reviewer_prompt(
                role="reviewer_a",
                axis_focus="spec axis",
                batch_id="b-log-check",
                raw=raw,
                work_cwd=tmp_p,
                req_path=str(req_p),
                accept_text="all tests pass",
                hunt_ref="/tmp/hunt.md",
                changed_files=["src/OrderGateway.java"],
                repo_context={"instruction_files": [], "fact_source_docs": []},
                snap_meta={"requested_base_ref": "main", "merge_base_sha": "aaa", "head_sha": "bbb"},
            )
            blind_b = pre_mr.build_blind_reviewer_prompt(
                role="reviewer_b",
                axis_focus="runtime axis",
                batch_id="b-log-check",
                raw=raw,
                work_cwd=tmp_p,
                req_path=str(req_p),
                accept_text="all tests pass",
                hunt_ref="/tmp/hunt.md",
                changed_files=["src/OrderGateway.java"],
                repo_context={"instruction_files": [], "fact_source_docs": []},
                snap_meta={"requested_base_ref": "main", "merge_base_sha": "aaa", "head_sha": "bbb"},
            )
            arb_rc = pre_mr.build_arbiter_prompt(
                batch_id="b-log-check",
                raw=raw,
                work_cwd=tmp_p,
                req_path=str(req_p),
                accept_text="all tests pass",
                hunt_ref="/tmp/hunt.md",
                changed_files=["src/OrderGateway.java"],
                repo_context={"instruction_files": [], "fact_source_docs": []},
                snap_meta={"requested_base_ref": "main", "merge_base_sha": "aaa", "head_sha": "bbb"},
                reviewer_a=_sample_blind_payload(["src/OrderGateway.java"], []),
                reviewer_b=_sample_blind_payload(["src/OrderGateway.java"], []),
                require_real_chain=True,
            )

            for label, prompt_txt, expected_role in (
                ("reviewer_a", blind_a, "role=reviewer_a"),
                ("reviewer_b", blind_b, "role=reviewer_b"),
                ("arbiter", arb_rc, "role=arbiter"),
            ):
                with self.subTest(prompt=label):
                    self.assertIn(expected_role, prompt_txt)
                    self.assertIn("{READ_TOOL}", prompt_txt)
                    for raw_name in (
                        "verify.exit", "verify.stdout", "verify.stderr",
                        "git.meta.json", "git.branch_diff.patch", "git.working_diff.patch", "git.diff.patch",
                        "consumer_refs_manifest.json",
                    ):
                        self.assertIn(raw_name, prompt_txt)
                    self.assertIn("分段", prompt_txt)
                    self.assertIn("不得凭摘要", prompt_txt)
                    self.assertNotIn("verify.summary", prompt_txt)
                    self.assertNotIn("verify.compact.json", prompt_txt)
            self.assertIn("按候选", arb_rc)
            self.assertIn("require_real_chain=true", arb_rc)
            self.assertIn("real_chain_evidence", arb_rc)

            # Single pre-mr & fast prompt contracts in scripts/autoloop_ctl.py (scoped to cmd_run prompt block)
            ctl_src = (SCRIPTS_DIR / "autoloop_ctl.py").read_text(encoding="utf-8")
            prompt_block = ctl_src[ctl_src.index('if review_profile == "pre-mr":') : ctl_src.index("commit_msg_resolved =")]
            self.assertIn("profile=pre-mr", prompt_block)
            self.assertIn("profile=fast", prompt_block)
            self.assertIn("AUTOLOOP_VERDICT: PASS", prompt_block)
            self.assertEqual(prompt_block.count("分段核查"), 2)
            self.assertEqual(prompt_block.count("不得凭摘要"), 2)
            self.assertNotIn("verify.summary", prompt_block)

            # LOG-01 / LOG-02 / LOG-03 (+ positive PASS control): end-to-end gov_runner preserves full raw verify.stdout (no verify.summary) and enforces exact gates
            repo = tmp_p / "repo"
            base_branch = _init_git_repo(repo)
            fake_agy_pass = tmp_p / "fake-agy-pass.py"
            fake_agy_pass.write_text(
                "#!/usr/bin/env python3\n"
                "import json\n"
                "print(json.dumps({'event':'init','conversation_id':'conv-log'}))\n"
                "print(json.dumps({'event':'result','result':{'status':'SUCCESS','conversation_id':'conv-log','response':'AUTOLOOP_VERDICT: PASS\\n0 阻塞发现\\n验证摘要：ok'}}))\n",
                encoding="utf-8",
            )
            fake_agy_pass.chmod(fake_agy_pass.stat().st_mode | stat.S_IEXEC)

            fake_agy_verified = tmp_p / "fake-agy-verified.py"
            fake_agy_verified.write_text(
                "#!/usr/bin/env python3\n"
                "import json\n"
                "print(json.dumps({'event':'init','conversation_id':'conv-log-ok'}))\n"
                "print(json.dumps({'event':'result','result':{'status':'SUCCESS','conversation_id':'conv-log-ok','response':'AUTOLOOP_VERDICT: PASS\\n0 阻塞发现\\n验证摘要：ok\\nREAL_CHAIN_EVIDENCE: VERIFIED (real e2e ran 1 test)'}}))\n",
                encoding="utf-8",
            )
            fake_agy_verified.chmod(fake_agy_verified.stat().st_mode | stat.S_IEXEC)

            # Positive PASS control: valid base_ref + verify.exit=0 + REAL_CHAIN_EVIDENCE: VERIFIED -> PASS
            ev_pass = tmp_p / "ev_pass"
            b_pass = tmp_p / "b_pass.json"
            b_pass.write_text(
                json.dumps(
                    {
                        "batch_id": "b-log-control-pass",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "fast",
                        "base_ref": base_branch,
                        "require_real_chain": True,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "l_pass"),
                        "evidence_dir": str(ev_pass),
                        "stop_cmd": ["true"],
                        "pi_cmd": [str(fake_agy_verified), "--model", "gemini-4-neon-high", "--output-format", "stream-json"],
                        "pi_prompt": "check {RAW} {CWD} {READ_TOOL}",
                    }
                ),
                encoding="utf-8",
            )
            env = {**os.environ, "AGENT_AUTOLOOP_RUN": "920"}
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b_pass), "--folder", "920-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env, check=True, capture_output=True, text=True,
            )
            rc_pass = json.loads((ev_pass / "run-920" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc_pass["verdict"], "PASS", f"Positive control must PASS, got {rc_pass}")

            # LOG-01: Buried failure inside verbose INFO log with exit 1 -> FAIL, full raw log intact, zero verify.summary
            ev_log1 = tmp_p / "ev_log1"
            b_log1 = tmp_p / "b_log1.json"
            b_log1.write_text(
                json.dumps(
                    {
                        "batch_id": "b-log-01",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "fast",
                        "base_ref": base_branch,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "python3 -c 'for i in range(200): print(f\"INFO line {i}\");\nprint(\"FAILED tests/test_core.py::test_secret_edge\");\nimport sys; sys.exit(1)'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "l_log1"),
                        "evidence_dir": str(ev_log1),
                        "stop_cmd": ["true"],
                        "pi_cmd": [str(fake_agy_pass), "--model", "gemini-4-carbon-medium", "--output-format", "stream-json"],
                        "pi_prompt": "check {RAW} {CWD} {READ_TOOL}",
                    }
                ),
                encoding="utf-8",
            )
            env["AGENT_AUTOLOOP_RUN"] = "921"
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b_log1), "--folder", "921-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env, check=True, capture_output=True, text=True,
            )
            rc_log1 = json.loads((ev_log1 / "run-921" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc_log1["verdict"], "FAIL")
            raw_dir1 = ev_log1 / "run-921" / "attempt-1"
            self.assertFalse((raw_dir1 / "verify.summary").exists())
            self.assertFalse((raw_dir1 / "verify.compact.json").exists())
            raw_out1 = (raw_dir1 / "verify.stdout").read_text(encoding="utf-8")
            self.assertIn("FAILED tests/test_core.py::test_secret_edge", raw_out1)
            self.assertIn("INFO line 199", raw_out1)

            # LOG-02: verify.exit=0 + valid base_ref, but require_real_chain=True and reviewer omits REAL_CHAIN_EVIDENCE: VERIFIED -> FAIL specifically via mock_only_verification
            ev_log2 = tmp_p / "ev_log2"
            b_log2 = tmp_p / "b_log2.json"
            b_log2.write_text(
                json.dumps(
                    {
                        "batch_id": "b-log-02",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "fast",
                        "base_ref": base_branch,
                        "require_real_chain": True,
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "l_log2"),
                        "evidence_dir": str(ev_log2),
                        "stop_cmd": ["true"],
                        "pi_cmd": [str(fake_agy_pass), "--model", "gemini-4-neon-high", "--output-format", "stream-json"],
                        "pi_prompt": "check {RAW} {CWD} {READ_TOOL}",
                    }
                ),
                encoding="utf-8",
            )
            env["AGENT_AUTOLOOP_RUN"] = "922"
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b_log2), "--folder", "922-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env, check=True, capture_output=True, text=True,
            )
            rc_log2 = json.loads((ev_log2 / "run-922" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc_log2["verdict"], "FAIL")
            self.assertFalse(rc_log2["real_chain_evidence_verified"])
            self.assertTrue(
                any("mock_only_verification" in str(e) for e in (rc_log2.get("veto_errors") or [])),
                f"Expected mock_only_verification veto, got {rc_log2}",
            )

            # LOG-03: Unresolved base_ref on clean worktree -> FAIL specifically via unresolved base ref (never PASS)
            ev_log3 = tmp_p / "ev_log3"
            b_log3 = tmp_p / "b_log3.json"
            b_log3.write_text(
                json.dumps(
                    {
                        "batch_id": "b-log-03",
                        "mode": "pi-accept",
                        "reviewer_driver": "agy",
                        "review_profile": "fast",
                        "base_ref": "nonexistent-branch-xyz",
                        "expected_resume": None,
                        "verify_cwd": str(repo),
                        "verify_command": "python3 -c 'print(\"Ran 1 test\\nOK\")'",
                        "capture_git_diff": True,
                        "ledger_dir": str(tmp_p / "l_log3"),
                        "evidence_dir": str(ev_log3),
                        "stop_cmd": ["true"],
                        "pi_cmd": [str(fake_agy_pass), "--model", "gemini-4-carbon-medium", "--output-format", "stream-json"],
                        "pi_prompt": "check {RAW} {CWD} {READ_TOOL}",
                    }
                ),
                encoding="utf-8",
            )
            env["AGENT_AUTOLOOP_RUN"] = "923"
            subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "gov_runner.py"), "--batch", str(b_log3), "--folder", "923-1", "--session", "s1", "--resume", "", "--cwd", str(repo)],
                env=env, check=True, capture_output=True, text=True,
            )
            rc_log3 = json.loads((ev_log3 / "run-923" / "receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(rc_log3["verdict"], "FAIL")
            self.assertTrue(
                any("nonexistent-branch-xyz" in str(e) or "基线" in str(e) for e in (rc_log3.get("veto_errors") or [])),
                f"Expected unresolved base_ref veto, got {rc_log3}",
            )

    def test_arbiter_anti_over_refutation_prompt_and_confirm_product_rejection_guard(self) -> None:
        files = ["src/SnapshotPageService.java"]
        cand_b = {
            **_sample_candidate("src/SnapshotPageService.java", 105, "P2", 70),
            "likelihood": "high",
            "recommended_action": "confirm_product",
            "triage_reason": "fast-path omits sibling live-path metric calculation and eligibility checks",
        }
        prompt = pre_mr.build_arbiter_prompt(
            batch_id="b-anti-over-refute",
            raw=Path("/tmp/raw"),
            work_cwd=Path("/tmp/repo"),
            req_path="",
            accept_text="snapshot fast-path read",
            hunt_ref="references/autoloop-review-hunt.md",
            changed_files=files,
            repo_context={"instruction_files": [], "fact_source_docs": []},
            snap_meta={},
            reviewer_a={"candidates": []},
            reviewer_b={"candidates": [cand_b]},
            require_real_chain=False,
        )
        self.assertIn("反过度驳回红线", prompt)
        self.assertIn("default=false", prompt)
        self.assertIn("源码事实置信度与产品待确认解耦", prompt)

        # Bare prose rejection of high-likelihood P2 confirm_product must fail mechanical arbitration validation
        arb_bare_reject = {
            "role": "arbiter",
            "reviewed_files": files,
            "hunt_summary": "consumer_symmetry=PASS",
            "verification_summary": "ok",
            "findings": [],
            "reviewer_a_dispositions": [],
            "reviewer_b_dispositions": [
                {
                    "candidate_index": 0,
                    "disposition": "rejected",
                    "final_index": -1,
                    "reason": "feature flag is currently off and UI does not render it",
                }
            ],
        }
        val_fail = pre_mr.validate_arbitration(
            arb_bare_reject, files, 0, 1, a_candidates=[], b_candidates=[cand_b]
        )
        self.assertFalse(val_fail["complete"])
        self.assertTrue(
            any("unsubstantiated_confirm_product_rejection" in e for e in val_fail["errors"]),
            f"Expected unsubstantiated_confirm_product_rejection, got {val_fail['errors']}",
        )

        # Incorporating as high-confidence confirm_product routes to blocking (never silently dropped)
        incorporated_finding = {
            **cand_b,
            "confidence": 88,
            "source": "reviewer_b",
            "introduced_by_mr": "new",
        }
        arb_inc = {
            "role": "arbiter",
            "reviewed_files": files,
            "hunt_summary": "consumer_symmetry=FAIL",
            "verification_summary": "ok",
            "findings": [incorporated_finding],
            "reviewer_a_dispositions": [],
            "reviewer_b_dispositions": [
                {
                    "candidate_index": 0,
                    "disposition": "incorporated",
                    "final_index": 0,
                    "reason": "verified dual-path divergence in SnapshotPageService.java:105 without spec waiver",
                }
            ],
        }
        val_ok = pre_mr.validate_arbitration(
            arb_inc, files, 0, 1, a_candidates=[], b_candidates=[cand_b]
        )
        self.assertTrue(val_ok["complete"], f"Unexpected errors: {val_ok['errors']}")
        blocking, advisory, filtered = pre_mr.partition_pre_mr_findings(arb_inc["findings"], files)
        self.assertEqual(len(blocking), 1)
        self.assertEqual(len(advisory), 0)
        self.assertEqual(len(filtered), 0)
        self.assertEqual(blocking[0]["recommended_action"], "confirm_product")

        # Omitted optional `likelihood` defaults fail-closed to `high` via _normalize_triage_fields
        cand_omitted_lk = {
            **_sample_candidate("src/SnapshotPageService.java", 105, "P2", 70),
            "recommended_action": "confirm_product",
        }
        cand_omitted_lk.pop("likelihood", None)
        val_omit = pre_mr.validate_arbitration(
            arb_bare_reject, files, 0, 1, a_candidates=[], b_candidates=[cand_omitted_lk]
        )
        self.assertFalse(val_omit["complete"])
        self.assertTrue(any("unsubstantiated_confirm_product_rejection" in e for e in val_omit["errors"]))

        # Explicit low likelihood P2 confirm_product is NOT falsely blocked by mechanical rejection guard
        cand_low_lk = {**cand_b, "likelihood": "low"}
        val_low = pre_mr.validate_arbitration(
            arb_bare_reject, files, 0, 1, a_candidates=[], b_candidates=[cand_low_lk]
        )
        self.assertTrue(val_low["complete"], f"Unexpected errors for low likelihood: {val_low['errors']}")

    def test_run_dual_pre_mr_review_protected_confirm_product_end_to_end_closure(self) -> None:
        files = ["src/SnapshotPageService.java"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / "src").mkdir(parents=True)
            (root / "src" / "SnapshotPageService.java").write_text(
                "public class SnapshotPageService {\n"
                "  // spec-waived parity line\n"
                "  public String buildFromSnapshot() { return \"ok\"; }\n"
                "}\n",
                encoding="utf-8",
            )
            cand_omitted_lk = {
                **_sample_candidate("src/SnapshotPageService.java", 3, "P2", 70),
                "recommended_action": "confirm_product",
            }
            cand_omitted_lk.pop("likelihood", None)

            def _run_case(arb_responses: list[dict], case_name: str) -> dict:
                raw = Path(tmp) / f"raw_{case_name}"
                raw.mkdir(parents=True, exist_ok=True)
                (raw / "git.changed_files.txt").write_text("M\tsrc/SnapshotPageService.java\n", encoding="utf-8")
                arb_iter = iter(arb_responses)

                def fake_invoke(role: str, prompt: str, resume: str | None, is_arbiter: bool, fallback_prompt: str | None = None):
                    if role == "reviewer_a":
                        return 0, "sa", f"```json\n{json.dumps(_sample_blind_payload(files, []), ensure_ascii=False)}\n```", ""
                    if role == "reviewer_b":
                        return 0, "sb", f"```json\n{json.dumps(_sample_blind_payload(files, [cand_omitted_lk]), ensure_ascii=False)}\n```", ""
                    resp = next(arb_iter)
                    return 0, "sarb", f"```json\n{json.dumps(resp, ensure_ascii=False)}\n```", ""

                return pre_mr.run_dual_pre_mr_review(
                    batch_id=f"b-{case_name}",
                    raw=raw,
                    work_cwd=root,
                    req_path="",
                    accept_text="snapshot fast-path read",
                    hunt_ref=str(REPO_ROOT / "references" / "autoloop-review-hunt.md"),
                    snap_meta={},
                    require_real_chain=False,
                    invoke_role=fake_invoke,
                )

            # 1. needs_verification(final_index=-1) triggers supplement and closes into needs_human_verify (FAIL + auto_repair_allowed=False)
            arb_nv = {
                "role": "arbiter",
                "reviewed_files": files,
                "hunt_summary": "consumer_symmetry=FAIL",
                "verification_summary": "ok",
                "findings": [],
                "reviewer_a_dispositions": [],
                "reviewer_b_dispositions": [
                    {"candidate_index": 0, "disposition": "needs_verification", "final_index": -1, "reason": "need product check"}
                ],
            }
            res_nv = _run_case([arb_nv, arb_nv], "nv")
            self.assertTrue(res_nv["text"].startswith("AUTOLOOP_VERDICT: FAIL"), res_nv["text"][:200])
            self.assertEqual(res_nv["unresolved_high_severity_count"], 1)
            self.assertFalse(res_nv["auto_repair_allowed"])
            self.assertEqual(res_nv["coverage_summary"]["arbiter"]["supplement_turns"], 1)

            # 2. Unrefuted low-confidence incorporated P2 is rejected by validation and closes into needs_human_verify (never silent PASS)
            arb_low_inc = {
                "role": "arbiter",
                "reviewed_files": files,
                "hunt_summary": "consumer_symmetry=PASS",
                "verification_summary": "ok",
                "findings": [{**cand_omitted_lk, "confidence": 70, "source": "reviewer_b"}],
                "reviewer_a_dispositions": [],
                "reviewer_b_dispositions": [
                    {"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "kept at low confidence"}
                ],
            }
            res_low_inc = _run_case([arb_low_inc, arb_low_inc], "low_inc")
            self.assertTrue(res_low_inc["text"].startswith("AUTOLOOP_VERDICT: FAIL"), res_low_inc["text"][:200])
            self.assertEqual(res_low_inc["unresolved_high_severity_count"], 1)
            self.assertFalse(res_low_inc["auto_repair_allowed"])
            self.assertTrue(
                any("unsubstantiated_confirm_product_downgrade" in e for e in res_low_inc["coverage_summary"]["arbiter"]["validation"]["errors"])
            )

            # 3. Rejected WITH verifiable real file:line/symbol refutation cleanly passes with 0 unresolved
            arb_refuted = {
                "role": "arbiter",
                "reviewed_files": files,
                "hunt_summary": "consumer_symmetry=PASS",
                "verification_summary": "ok",
                "findings": [],
                "reviewer_a_dispositions": [],
                "reviewer_b_dispositions": [
                    {
                        "candidate_index": 0,
                        "disposition": "rejected",
                        "final_index": -1,
                        "reason": "explicitly waived in SnapshotPageService.java:3",
                        "refutation": {
                            "evidence_path": "src/SnapshotPageService.java",
                            "evidence_line": 3,
                            "evidence_symbol": "buildFromSnapshot",
                            "counter_fact": "buildFromSnapshot implements the documented snapshot contract without parity obligation",
                            "why_candidate_is_invalid": "spec explicitly waives live-path parity for snapshot fast-path",
                        },
                    }
                ],
            }
            res_refuted = _run_case([arb_refuted], "refuted")
            self.assertTrue(res_refuted["text"].startswith("AUTOLOOP_VERDICT: PASS"), res_refuted["text"][:200])
            self.assertEqual(res_refuted["unresolved_high_severity_count"], 0)
            self.assertTrue(res_refuted["auto_repair_allowed"])

            # 4. Incorporated as blocking high-confidence confirm_product -> FAIL with blocking=1, unresolved=0
            arb_blk = {
                "role": "arbiter",
                "reviewed_files": files,
                "hunt_summary": "consumer_symmetry=FAIL",
                "verification_summary": "ok",
                "findings": [{**cand_omitted_lk, "confidence": 90, "likelihood": "high", "source": "reviewer_b"}],
                "reviewer_a_dispositions": [],
                "reviewer_b_dispositions": [
                    {"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "confirmed dual-path divergence"}
                ],
            }
            res_blk = _run_case([arb_blk], "blocking")
            self.assertTrue(res_blk["text"].startswith("AUTOLOOP_VERDICT: FAIL"), res_blk["text"][:200])
            self.assertEqual(res_blk["coverage_summary"]["arbiter"]["blocking_count"], 1)
            self.assertEqual(res_blk["unresolved_high_severity_count"], 0)

    def test_malformed_confidence_and_line_do_not_crash_and_custom_threshold_propagates(self) -> None:
        files = ["src/SnapshotPageService.java"]
        cand_cp = {
            **_sample_candidate("src/SnapshotPageService.java", 3, "P2", 88),
            "likelihood": "high",
            "recommended_action": "confirm_product",
        }
        cand_p1 = _sample_candidate("src/SnapshotPageService.java", 4, "P1", 90)

        # 1. validate_arbitration must never raise on malformed confidence or line strings/bool/NaN/inf/huge int
        for bad_conf, bad_line in (
            ("90%", "105-110"),
            ("high", "bad"),
            (True, True),
            (float("nan"), float("inf")),
            (float("inf"), None),
            (10**400, 10**400),
            (-(10**400), "bad"),
        ):
            arb_bad = {
                "role": "arbiter",
                "reviewed_files": files,
                "hunt_summary": "consumer_symmetry=FAIL",
                "verification_summary": "ok",
                "findings": [
                    {**cand_cp, "confidence": bad_conf, "line": bad_line, "source": "reviewer_b"},
                    {**cand_p1, "confidence": bad_conf, "line": bad_line, "source": "reviewer_a"},
                ],
                "reviewer_a_dispositions": [
                    {"candidate_index": 0, "disposition": "incorporated", "final_index": 1, "reason": "kept"}
                ],
                "reviewer_b_dispositions": [
                    {"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "kept"}
                ],
            }
            val = pre_mr.validate_arbitration(
                arb_bad, files, 1, 1, a_candidates=[cand_p1], b_candidates=[cand_cp]
            )
            self.assertFalse(val["complete"])
            self.assertTrue(
                any("confidence must be 0..100" in e for e in val["errors"]),
                f"Expected confidence schema error for {bad_conf!r}, got {val['errors']}",
            )
            blk, adv, flt = pre_mr.partition_pre_mr_findings(arb_bad["findings"], files)
            self.assertEqual(len(adv), 0)
            self.assertEqual(len(blk), 1)
            self.assertEqual(blk[0]["triage_bucket"], "needs_verification")
            self.assertTrue(blk[0]["needs_verification_reason"].startswith("malformed_confidence:"))
            self.assertEqual(len(flt), 1)
            self.assertTrue(any(r.startswith("malformed_confidence:") for r in flt[0]["filter_reasons"]))

        # 2. Custom confidence_threshold propagates through validate_arbitration -> _validate_dispositions
        arb_mid = {
            "role": "arbiter",
            "reviewed_files": files,
            "hunt_summary": "consumer_symmetry=FAIL",
            "verification_summary": "ok",
            "findings": [{**cand_cp, "confidence": 82, "source": "reviewer_b"}],
            "reviewer_a_dispositions": [],
            "reviewer_b_dispositions": [
                {"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "kept at 82"}
            ],
        }
        val_80 = pre_mr.validate_arbitration(
            arb_mid, files, 0, 1, a_candidates=[], b_candidates=[cand_cp], confidence_threshold=80
        )
        self.assertTrue(val_80["complete"], val_80["errors"])
        val_85 = pre_mr.validate_arbitration(
            arb_mid, files, 0, 1, a_candidates=[], b_candidates=[cand_cp], confidence_threshold=85
        )
        self.assertFalse(val_85["complete"])
        self.assertTrue(
            any("unsubstantiated_confirm_product_downgrade" in e for e in val_85["errors"]),
            val_85["errors"],
        )

        # 3. End-to-end run_dual_pre_mr_review: malformed -> supplement recovery, persistent malformed -> fail-closed, custom threshold aligned
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / "src").mkdir(parents=True)
            (root / "src" / "SnapshotPageService.java").write_text(
                "public class SnapshotPageService {\n  public String build() { return \"ok\"; }\n}\n",
                encoding="utf-8",
            )

            def _run_e2e(arb_responses: list[dict], name: str, threshold: int = 80) -> dict:
                raw = Path(tmp) / f"raw_{name}"
                raw.mkdir(parents=True, exist_ok=True)
                (raw / "git.changed_files.txt").write_text("M\tsrc/SnapshotPageService.java\n", encoding="utf-8")
                arb_iter = iter(arb_responses)

                def fake_invoke(role: str, prompt: str, resume: str | None, is_arbiter: bool, fallback_prompt: str | None = None):
                    if role == "reviewer_a":
                        return 0, "sa", f"```json\n{json.dumps(_sample_blind_payload(files, []), ensure_ascii=False)}\n```", ""
                    if role == "reviewer_b":
                        return 0, "sb", f"```json\n{json.dumps(_sample_blind_payload(files, [cand_cp]), ensure_ascii=False)}\n```", ""
                    return 0, "sarb", f"```json\n{json.dumps(next(arb_iter), ensure_ascii=False)}\n```", ""

                return pre_mr.run_dual_pre_mr_review(
                    batch_id=f"b-{name}",
                    raw=raw,
                    work_cwd=root,
                    req_path="",
                    accept_text="snapshot read",
                    hunt_ref=str(REPO_ROOT / "references" / "autoloop-review-hunt.md"),
                    snap_meta={},
                    require_real_chain=False,
                    confidence_threshold=threshold,
                    invoke_role=fake_invoke,
                )

            arb_malformed = {
                "role": "arbiter",
                "reviewed_files": files,
                "hunt_summary": "consumer_symmetry=FAIL",
                "verification_summary": "ok",
                "findings": [{**cand_cp, "confidence": "90%", "line": "105-110", "source": "reviewer_b"}],
                "reviewer_a_dispositions": [],
                "reviewer_b_dispositions": [
                    {"candidate_index": 0, "disposition": "incorporated", "final_index": 0, "reason": "confirmed"}
                ],
            }
            arb_fixed = {
                **arb_malformed,
                "findings": [{**cand_cp, "confidence": 90, "line": 2, "source": "reviewer_b"}],
            }
            res_rec = _run_e2e([arb_malformed, arb_fixed], "recover")
            self.assertTrue(res_rec["text"].startswith("AUTOLOOP_VERDICT: FAIL"), res_rec["text"][:200])
            self.assertEqual(res_rec["coverage_summary"]["arbiter"]["supplement_turns"], 1)
            self.assertEqual(res_rec["coverage_summary"]["arbiter"]["blocking_count"], 1)
            self.assertEqual(res_rec["unresolved_high_severity_count"], 0)
            self.assertTrue(res_rec["auto_repair_allowed"])

            res_still_bad = _run_e2e([arb_malformed, arb_malformed], "still_bad")
            self.assertTrue(res_still_bad["text"].startswith("AUTOLOOP_VERDICT: FAIL"), res_still_bad["text"][:200])
            self.assertEqual(res_still_bad["coverage_summary"]["arbiter"]["supplement_turns"], 1)
            self.assertEqual(res_still_bad["unresolved_high_severity_count"], 1)
            self.assertFalse(res_still_bad["auto_repair_allowed"])

            res_thresh = _run_e2e([arb_mid, arb_mid], "thresh85", threshold=85)
            self.assertTrue(res_thresh["text"].startswith("AUTOLOOP_VERDICT: FAIL"), res_thresh["text"][:200])
            self.assertEqual(res_thresh["coverage_summary"]["arbiter"]["supplement_turns"], 1)
            self.assertEqual(res_thresh["unresolved_high_severity_count"], 1)
            self.assertFalse(res_thresh["auto_repair_allowed"])


if __name__ == "__main__":
    unittest.main()
