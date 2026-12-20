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
    def _run(self, repo, issue, client, evidence_path, json_mode=False):
        args = _args(repo, issue, evidence_path, json_mode=json_mode)
        with _Capture() as cap:
            code = run_check(args, client=client)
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


if __name__ == "__main__":
    unittest.main()
