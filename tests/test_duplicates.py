"""Tests for the duplicates module (three-state duplicate / claim detection)."""

import sys
import unittest

sys.path.insert(0, "tests")

from _fake import FakeGitHubClient
from pr_preflight.duplicates import run_duplicates_check


def _pr(state, title="", body="", html_url="https://github.com/o/r/pull/1", number=1):
    return {
        "number": number,
        "state": state,
        "title": title,
        "body": body,
        "html_url": html_url,
        "pull_request": {},
    }


class TestDuplicatesCheck(unittest.TestCase):
    def test_open_pr_referencing_issue_is_stop(self):
        client = FakeGitHubClient()
        client.search_items = [
            _pr("open", title="fix it", body="resolves #7", html_url="https://github.com/o/r/pull/9")
        ]
        res = run_duplicates_check(client, "o/r", 7, [])
        self.assertEqual(res["status"], "STOP")
        self.assertIn("https://github.com/o/r/pull/9", res["stop_links"])
        self.assertTrue(any("Open PR" in r for r in res["reasons"]))

    def test_closed_pr_is_warning_not_blocking(self):
        client = FakeGitHubClient()
        client.search_items = [
            _pr("closed", title="old fix", body="fixed #7", html_url="https://github.com/o/r/pull/3")
        ]
        res = run_duplicates_check(client, "o/r", 7, [])
        self.assertEqual(res["status"], "GO")
        self.assertTrue(any("Closed/merged" in w for w in res["warnings"]))

    def test_claim_comment_is_stop(self):
        client = FakeGitHubClient()
        client.issue_comments = [
            {"body": "I'll take this", "html_url": "https://github.com/o/r/issues/7#issuecomment-11"}
        ]
        res = run_duplicates_check(client, "o/r", 7, [])
        self.assertEqual(res["status"], "STOP")
        self.assertIn("https://github.com/o/r/issues/7#issuecomment-11", res["stop_links"])

    def test_issue_unfetchable_is_unverifiable(self):
        client = FakeGitHubClient()
        client.get_issue_error = Exception("not found")
        res = run_duplicates_check(client, "o/r", 7, [])
        self.assertEqual(res["status"], "UNCLEAR")
        self.assertTrue(res["unverifiable"])
        self.assertTrue(any("unverifiable" in r.lower() for r in res["reasons"]))

    def test_no_hits_is_go(self):
        client = FakeGitHubClient()
        client.search_items = []
        client.issue_comments = []
        res = run_duplicates_check(client, "o/r", 7, [])
        self.assertEqual(res["status"], "GO")
        self.assertEqual(res["stop_links"], [])
        self.assertEqual(res["warnings"], [])

    def test_same_topic_open_issue_is_warning(self):
        client = FakeGitHubClient()
        client.search_items = [
            {
                "number": 8,
                "state": "open",
                "title": "same topic thing",
                "body": "related to keywords foo bar",
                "html_url": "https://github.com/o/r/issues/8",
            }
        ]
        res = run_duplicates_check(client, "o/r", 7, ["foo", "bar"])
        self.assertEqual(res["status"], "GO")
        self.assertTrue(any("same topic" in w for w in res["warnings"]))


if __name__ == "__main__":
    unittest.main()
