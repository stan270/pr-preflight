"""End-to-end verdict tests for the CLI using a fake GitHub client."""

import argparse
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, "tests")

from _fake import FakeGitHubClient
from pr_preflight.cli import run_check, build_parser


def _args(repo, issue, evidence_path, keywords=None, json_mode=False):
    argv = ["check", "--repo", repo, "--issue", str(issue), "--evidence", evidence_path]
    if keywords:
        argv += ["--keywords", keywords]
    if json_mode:
        argv += ["--json"]
    return build_parser().parse_args(argv)
class _Capture:
    def __init__(self):
        self.buf = io.StringIO()

    def __enter__(self):
        self._ctx = redirect_stdout(self.buf)
        self._ctx.__enter__()
        return self

    def __exit__(self, *a):
        self._ctx.__exit__(*a)

    @property
    def text(self):
        return self.buf.getvalue()


def _write_evidence(path, sections):
    lines = []
    for heading in ("Reproduction (before)", "Fix summary", "Baseline tests", "Patched tests"):
        lines.append(f"## {heading}")
        body = sections.get(heading)
        if body is not None:
            lines.append(body)
        lines.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


class TestCLIEndToEnd(unittest.TestCase):
    def _run(self, repo, issue, client, evidence_path, json_mode=False, lang=None):
        args = _args(repo, issue, evidence_path, json_mode=json_mode)
        with _Capture() as cap:
            code = run_check(args, client=client, lang=lang)
        return code, cap.text

    def test_banned_registry_stop_exit3(self):
        client = FakeGitHubClient()
        # duplicates green: issue fetchable, no search hits, no comments
        client.search_items = []
        client.issue_comments = []
        code, text = self._run("alacritty/alacritty", 5, client, "/tmp/ev_banned.md")
        self.assertEqual(code, 3)
        self.assertIn("STOP", text)
        self.assertIn("banned", text.lower())

    def test_open_pr_stop_with_link(self):
        client = FakeGitHubClient()
        client.search_items = [
            {
                "number": 9,
                "state": "open",
                "title": "fix it",
                "body": "resolves #7",
                "html_url": "https://github.com/o/r/pull/9",
                "pull_request": {},
            }
        ]
        client.issue_comments = []
        code, text = self._run("getsotto/sotto", 7, client, "/tmp/ev_pr.md")
        self.assertEqual(code, 3)
        self.assertIn("STOP", text)
        self.assertIn("https://github.com/o/r/pull/9", text)

    def test_claim_comment_stop(self):
        client = FakeGitHubClient()
        client.search_items = []
        client.issue_comments = [
            {"body": "I'm working on this", "html_url": "https://github.com/o/r/issues/7#issuecomment-11"}
        ]
        code, text = self._run("getsotto/sotto", 7, client, "/tmp/ev_claim.md")
        self.assertEqual(code, 3)
        self.assertIn("STOP", text)

    def test_evidence_missing_slots_fix_first(self):
        client = FakeGitHubClient()
        client.search_items = []
        client.issue_comments = []
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            ev_path = fh.name
        try:
            _write_evidence(ev_path, {
                "Reproduction (before)": "TODO",
                "Fix summary": None,
                "Baseline tests": None,
                "Patched tests": None,
            })
            code, text = self._run("getsotto/sotto", 7, client, ev_path)
            self.assertEqual(code, 2)
            self.assertIn("FIX-FIRST", text)
            self.assertIn("Fix summary", text)
            self.assertIn("Baseline tests", text)
            self.assertIn("Patched tests", text)
        finally:
            os.unlink(ev_path)

    def test_all_green_go_exit0(self):
        client = FakeGitHubClient()
        client.search_items = []
        client.issue_comments = []
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            ev_path = fh.name
        try:
            _write_evidence(ev_path, {
                "Reproduction (before)": "run make test and see crash.",
                "Fix summary": "rewrite parser for empty input.",
                "Baseline tests": "pytest failed: 3 failed.",
                "Patched tests": "pytest passed: 0 failed.",
            })
            code, text = self._run("getsotto/sotto", 7, client, ev_path)
            self.assertEqual(code, 0)
            self.assertIn("GO", text)
        finally:
            os.unlink(ev_path)

    def test_unknown_repo_unclear_exit4(self):
        client = FakeGitHubClient()
        client.files = {}
        client.search_items = []
        client.issue_comments = []
        code, text = self._run("unknown-org/unknown-repo", 1, client, "/tmp/ev_unk.md")
        self.assertEqual(code, 4)
        self.assertIn("UNCLEAR", text)

    def test_human_review_registry_fix_first(self):
        client = FakeGitHubClient()
        client.search_items = []
        client.issue_comments = []
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            ev_path = fh.name
        try:
            _write_evidence(ev_path, {
                "Reproduction (before)": "steps.",
                "Fix summary": "summary.",
                "Baseline tests": "baseline.",
                "Patched tests": "patched.",
            })
            code, text = self._run("sharkdp/fd", 3, client, ev_path)
            self.assertEqual(code, 2)
            self.assertIn("FIX-FIRST", text)
        finally:
            os.unlink(ev_path)

    def test_json_output(self):
        client = FakeGitHubClient()
        client.search_items = []
        client.issue_comments = []
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            ev_path = fh.name
        try:
            _write_evidence(ev_path, {
                "Reproduction (before)": "steps.",
                "Fix summary": "summary.",
                "Baseline tests": "baseline.",
                "Patched tests": "patched.",
            })
            code, text = self._run("getsotto/sotto", 7, client, ev_path, json_mode=True)
            self.assertEqual(code, 0)
            import json
            payload = json.loads(text)
            self.assertEqual(payload["repo"], "getsotto/sotto")
            self.assertEqual(payload["issue"], 7)
            self.assertEqual(payload["verdict"], "GO")
            self.assertEqual(payload["exit_code"], 0)
            self.assertIn("checks", payload)
            self.assertIn("policy", payload["checks"])
        finally:
            os.unlink(ev_path)

    # ------------------------------------------------------------------ #
    # Chinese (zh) localization tests
    # ------------------------------------------------------------------ #
    def test_zh_banned_chinese_reason_exit_matches_en(self):
        client_en = FakeGitHubClient()
        client_en.search_items = []
        client_en.issue_comments = []
        code_en, _ = self._run("alacritty/alacritty", 5, client_en,
                               "/tmp/ev_zh_banned_en.md")

        client_zh = FakeGitHubClient()
        client_zh.search_items = []
        client_zh.issue_comments = []
        code_zh, text_zh = self._run("alacritty/alacritty", 5, client_zh,
                                     "/tmp/ev_zh_banned_zh.md", lang="zh")

        self.assertEqual(code_zh, code_en)
        self.assertEqual(code_zh, 3)
        self.assertIn("STOP", text_zh)
        # Plain-text report must contain Chinese reason text.
        self.assertIn("不允许 AI/代理投稿", text_zh)

    def test_zh_human_review_chinese_reason_exit_matches_en(self):
        client_en = FakeGitHubClient()
        client_en.search_items = []
        client_en.issue_comments = []
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            ev_en = fh.name
        try:
            _write_evidence(ev_en, {
                "Reproduction (before)": "steps.",
                "Fix summary": "summary.",
                "Baseline tests": "baseline.",
                "Patched tests": "patched.",
            })
            code_en, _ = self._run("sharkdp/fd", 3, client_en, ev_en)
        finally:
            os.unlink(ev_en)

        client_zh = FakeGitHubClient()
        client_zh.search_items = []
        client_zh.issue_comments = []
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            ev_zh = fh.name
        try:
            _write_evidence(ev_zh, {
                "Reproduction (before)": "steps.",
                "Fix summary": "summary.",
                "Baseline tests": "baseline.",
                "Patched tests": "patched.",
            })
            code_zh, text_zh = self._run("sharkdp/fd", 3, client_zh, ev_zh,
                                         lang="zh")
            self.assertEqual(code_zh, code_en)
            self.assertEqual(code_zh, 2)
            self.assertIn("FIX-FIRST", text_zh)
            self.assertIn("人工审核", text_zh)
        finally:
            os.unlink(ev_zh)

    def test_zh_unknown_chinese_reason_exit_matches_en(self):
        client_en = FakeGitHubClient()
        client_en.files = {}
        client_en.search_items = []
        client_en.issue_comments = []
        code_en, _ = self._run("unknown-org/unknown-repo", 1, client_en,
                               "/tmp/ev_zh_unk_en.md")

        client_zh = FakeGitHubClient()
        client_zh.files = {}
        client_zh.search_items = []
        client_zh.issue_comments = []
        code_zh, text_zh = self._run("unknown-org/unknown-repo", 1, client_zh,
                                     "/tmp/ev_zh_unk_zh.md", lang="zh")

        self.assertEqual(code_zh, code_en)
        self.assertEqual(code_zh, 4)
        self.assertIn("UNCLEAR", text_zh)
        self.assertIn("未找到 AI 政策文件", text_zh)

    def test_zh_evidence_missing_chinese_exit_matches_en(self):
        client_en = FakeGitHubClient()
        client_en.search_items = []
        client_en.issue_comments = []
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            ev_en = fh.name
        try:
            _write_evidence(ev_en, {
                "Reproduction (before)": "steps.",
                "Fix summary": None,
                "Baseline tests": None,
                "Patched tests": None,
            })
            code_en, _ = self._run("getsotto/sotto", 7, client_en, ev_en)
        finally:
            os.unlink(ev_en)

        client_zh = FakeGitHubClient()
        client_zh.search_items = []
        client_zh.issue_comments = []
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            ev_zh = fh.name
        try:
            _write_evidence(ev_zh, {
                "Reproduction (before)": "steps.",
                "Fix summary": None,
                "Baseline tests": None,
                "Patched tests": None,
            })
            code_zh, text_zh = self._run("getsotto/sotto", 7, client_zh, ev_zh,
                                         lang="zh")
            self.assertEqual(code_zh, code_en)
            self.assertEqual(code_zh, 2)
            self.assertIn("FIX-FIRST", text_zh)
            self.assertIn("缺失插槽", text_zh)
            # Slot names are machine data and stay English even in zh text.
            self.assertIn("Fix summary", text_zh)
        finally:
            os.unlink(ev_zh)

    def test_lang_option_parsed(self):
        parser = build_parser(lang="en")
        args = parser.parse_args(["check", "--repo", "o/r", "--issue", "1",
                                  "--lang", "zh"])
        self.assertEqual(args.lang, "zh")

    def test_lang_defaults_to_en(self):
        parser = build_parser(lang="en")
        args = parser.parse_args(["check", "--repo", "o/r", "--issue", "1"])
        self.assertIsNone(args.lang)


if __name__ == "__main__":
    unittest.main()
