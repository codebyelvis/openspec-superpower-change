#!/usr/bin/env python3
"""Table-driven tests for scripts/risk_classifier.py and its integration in gov_runner & pre_mr_review.

Author: elvis.
"""
from __future__ import annotations

import importlib.util
import shutil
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


rc = _load_mod("test_rc_mod", REPO_ROOT / "scripts" / "risk_classifier.py")
gov = _load_mod("test_gov_mod", REPO_ROOT / "scripts" / "gov_runner.py")
pre_mr = _load_mod("test_pre_mr_mod", REPO_ROOT / "scripts" / "pre_mr_review.py")


class RiskClassifierMatrixTests(unittest.TestCase):
    def test_table_driven_semantic_matrix_for_fast_and_pre_mr(self):
        cases = [
            # (path, expected_category, fast_escalates, pre_mr_forced_dual)
            ("SKILL.md", "governance_contract", True, True),
            ("AGENTS.md", "governance_contract", True, True),
            ("docs/req/order.md", "governance_contract", True, True),
            ("openspec/changes/foo/proposal.md", "governance_contract", True, True),
            ("IDENTITY.md", "runtime_prompt_skill", True, True),
            ("docs/agent/FOO_IDENTITY.md", "runtime_prompt_skill", True, True),
            ("domains/stock-selection/docs/agent/选股票问答智能体_IDENTITY.md", "runtime_prompt_skill", True, True),
            ("skills/foo/SKILL.md", "governance_contract", True, True),
            ("skills/foo/rules.md", "runtime_prompt_skill", True, True),
            ("prompts/reviewer.md", "runtime_prompt_skill", True, True),
            ("contracts/api.yaml", "runtime_prompt_skill", True, True),
            ("pkg/contracts/order.json", "runtime_prompt_skill", True, True),
            ("src/auth/README.md", "business_code", True, True),
            ("docs/contracts/meeting-notes.md", "trivial_prose", False, False),
            ("docs/tutorial/sql.md", "trivial_prose", False, False),
            ("docs/notes.md", "trivial_prose", False, False),
            ("README.md", "trivial_prose", False, False),
            ("tests/fixtures/agent/example.md", "test_or_fixture", False, True),
            ("tests/fixtures/schema.sql", "test_or_fixture", False, True),
            ("tests/test_auth.py", "test_or_fixture", False, True),
            ("src/util/StringHelper.java", "business_code", False, False),
            ("src/order/OrderMapper.java", "business_code", True, True),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel, exp_cat, exp_fast, exp_pre_mr in cases:
                with self.subTest(path=rel):
                    cls = rc.classify_path(rel)
                    self.assertEqual(cls.category, exp_cat)

                    manifest = root / "git.changed_files.txt"
                    manifest.write_text(f"M\t{rel}\n", encoding="utf-8")
                    fast_hits = gov._detect_escalated_paths_from_changed_file(manifest)
                    self.assertEqual(bool(fast_hits), exp_fast, f"fast mismatch for {rel}: {fast_hits}")

                    forced_dual, reasons = pre_mr.is_mandatory_high_risk_change([rel])
                    self.assertEqual(forced_dual, exp_pre_mr, f"pre-mr mismatch for {rel}: {reasons}")

    def test_pure_rename_and_c_quoted_paths_preserved_in_changed_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "git.changed_files.txt"
            quoted_utf8 = '"domains/stock-selection/docs/agent/\\351\\200\\211\\350\\202\\241_IDENTITY.md"'
            manifest.write_text(
                f"R100\tSKILL.md\tdocs/notes.md\n"
                f"M\t{quoted_utf8}\n",
                encoding="utf-8",
            )
            parsed_pre_mr = pre_mr.parse_changed_files_manifest(manifest)
            self.assertIn("SKILL.md", parsed_pre_mr)
            self.assertIn("docs/notes.md", parsed_pre_mr)
            self.assertIn("domains/stock-selection/docs/agent/选股_IDENTITY.md", parsed_pre_mr)

            # Pure 100% rename out of SKILL.md forces dual even with zero diff hunks
            use_dual, reason = pre_mr.should_use_dual_pre_mr("auto", ["SKILL.md", "docs/notes.md"])
            self.assertTrue(use_dual, reason)

            fast_hits = gov._detect_escalated_paths_from_changed_file(manifest)
            self.assertIn("SKILL.md", fast_hits)
            self.assertIn("domains/stock-selection/docs/agent/选股_IDENTITY.md", fast_hits)

    def test_diff_parser_handles_spaces_quotes_deletions_and_file_scoped_assertion_weakening(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            # 1. Spaced path + rename + deleted @Transactional / FOR UPDATE -> escalates
            patch_spaced = (
                "diff --git a/src/my service/Order Handler.java b/src/my service/Order Handler.java\n"
                "--- a/src/my service/Order Handler.java\n"
                "+++ b/src/my service/Order Handler.java\n"
                "@@ -10,3 +10,2 @@\n"
                "-@Transactional\n"
                "-String sql = \"SELECT id FROM orders FOR UPDATE\";\n"
                "+String sql = \"SELECT id FROM orders\";\n"
                "diff --git \"a/src/\\345\\215\\225\\346\\215\\256.sql\" \"b/src/\\345\\215\\225\\346\\215\\256.sql\"\n"
                "--- \"a/src/\\345\\215\\225\\346\\215\\256.sql\"\n"
                "+++ \"b/src/\\345\\215\\225\\346\\215\\256.sql\"\n"
                "@@ -1,1 +1,1 @@\n"
                "-SELECT * FROM t FOR UPDATE;\n"
                "+SELECT * FROM t;\n"
                "diff --git a/docs/tutorial/sql.md b/docs/tutorial/sql.md\n"
                "--- a/docs/tutorial/sql.md\n"
                "+++ b/docs/tutorial/sql.md\n"
                "@@ -1,2 +1,4 @@\n"
                "+watermark example\n"
                "+SELECT * FROM demo FOR UPDATE\n"
                "-verify(example)\n"
                "-expect(x).toBe(1)\n"
                "diff --git a/docs/contracts/meeting-notes.md b/docs/contracts/meeting-notes.md\n"
                "--- a/docs/contracts/meeting-notes.md\n"
                "+++ b/docs/contracts/meeting-notes.md\n"
                "@@ -1,1 +1,2 @@\n"
                "+discussed watermark and idempotency\n"
            )
            (raw / "git.diff.patch").write_text(patch_spaced, encoding="utf-8")
            hits = gov._detect_escalated_paths_from_diff(raw)
            self.assertIn("src/my service/Order Handler.java", hits)
            self.assertIn("src/单据.sql", hits)
            self.assertNotIn("docs/tutorial/sql.md", hits)
            self.assertNotIn("docs/contracts/meeting-notes.md", hits)

            # Plain prose doc diff mentioning verify(...) / watermark must NOT force dual pre-mr
            use_dual_doc, _ = pre_mr.should_use_dual_pre_mr(
                "auto",
                ["docs/tutorial/sql.md", "docs/contracts/meeting-notes.md"],
                diff_text=(
                    "diff --git a/docs/tutorial/sql.md b/docs/tutorial/sql.md\n"
                    "--- a/docs/tutorial/sql.md\n"
                    "+++ b/docs/tutorial/sql.md\n"
                    "@@ -1,1 +1,2 @@\n"
                    "-verify(sample)\n"
                    "+watermark\n"
                ),
            )
            self.assertFalse(use_dual_doc)

            # Hunk-boundary guard: deleting `-- SKILL.md` in docs/notes.md (`--- SKILL.md`) must NOT forge a protected path,
            # while deleting `-- FOR UPDATE` or adding `++ SELECT * FROM orders` inside code hunks preserves file identity.
            hunk_boundary_diff = (
                "diff --git a/docs/notes.md b/docs/notes.md\n"
                "--- a/docs/notes.md\n"
                "+++ b/docs/notes.md\n"
                "@@ -1,2 +1,1 @@\n"
                "--- SKILL.md\n"
                "+++ AGENTS.md\n"
                "diff --git a/src/query/report.sql b/src/query/report.sql\n"
                "--- a/src/query/report.sql\n"
                "+++ b/src/query/report.sql\n"
                "@@ -1,2 +1,2 @@\n"
                "--- old comment SELECT id FROM t FOR UPDATE\n"
                "+++ new line\n"
            )
            (raw / "git.diff.patch").write_text(hunk_boundary_diff, encoding="utf-8")
            sig_hb = rc.parse_diff_signals([raw / "git.diff.patch"])
            self.assertEqual(sig_hb.renamed_protected_files, [])
            self.assertEqual(sig_hb.high_risk_signal_files, ["src/query/report.sql"])
            use_dual_hb, _ = pre_mr.should_use_dual_pre_mr(
                "auto",
                ["docs/notes.md"],
                diff_text=(
                    "diff --git a/docs/notes.md b/docs/notes.md\n"
                    "--- a/docs/notes.md\n"
                    "+++ b/docs/notes.md\n"
                    "@@ -1,2 +1,1 @@\n"
                    "--- SKILL.md\n"
                    "+++ AGENTS.md\n"
                ),
            )
            self.assertFalse(use_dual_hb)

            # Test file with assertion weakening escalates in BOTH fast and pre-mr
            test_weak_diff = (
                "diff --git a/tests/test_auth.py b/tests/test_auth.py\n"
                "--- a/tests/test_auth.py\n"
                "+++ b/tests/test_auth.py\n"
                "@@ -5,2 +5,1 @@\n"
                "-        self.assertEqual(token, 'valid')\n"
                "+        pass\n"
            )
            (raw / "git.diff.patch").write_text(test_weak_diff, encoding="utf-8")
            fast_weak = gov._detect_escalated_paths_from_diff(raw)
            self.assertIn("tests/test_auth.py", fast_weak)

    def test_plugged_pre_mr_review_loads_sibling_risk_classifier_without_sys_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            plug = Path(tmp) / "isolated_plug"
            plug.mkdir()
            shutil.copy2(REPO_ROOT / "scripts" / "pre_mr_review.py", plug / "pre_mr_review.py")
            shutil.copy2(REPO_ROOT / "scripts" / "risk_classifier.py", plug / "risk_classifier.py")
            isolated = _load_mod("isolated_pre_mr_sibling_check", plug / "pre_mr_review.py")
            self.assertIsNotNone(isolated._load_risk_classifier())
            forced, reasons = isolated.is_mandatory_high_risk_change(["docs/agent/DEMO_IDENTITY.md"])
            self.assertTrue(forced, reasons)


if __name__ == "__main__":
    unittest.main()
