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
            self.assertEqual(files, ["docs/notes.md", "src/New.java", "src/OrderGateway.java"])

        use_dual, _ = pre_mr.should_use_dual_pre_mr("auto", ["docs/a.md", "tests/test_a.py"])
        self.assertFalse(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("auto", ["src/OrderGateway.java"])
        self.assertTrue(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("dual", ["docs/a.md"])
        self.assertTrue(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("single", ["src/OrderGateway.java"])
        self.assertFalse(use_dual)
        use_dual, _ = pre_mr.should_use_dual_pre_mr("", ["src/OrderGateway.java"])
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
        self.assertIn("review_wait_buffer = 2400", src_text)
        self.assertIn("960 if review_profile == \"pre-mr\" else 360", src_text)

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


if __name__ == "__main__":
    unittest.main()
