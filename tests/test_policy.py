"""Tests for the policy module (registry lookup + remote classification)."""

import sys
import unittest

sys.path.insert(0, "tests")

from _fake import FakeGitHubClient
from pr_preflight.policy import classify, lookup_tier, _classify_text


class TestRegistryLookup(unittest.TestCase):
    def test_banned_registry_hit(self):
        result = classify("alacritty/alacritty", FakeGitHubClient())
        self.assertEqual(result["tier"], "banned")
        self.assertEqual(result["verdict"], "STOP")

    def test_none_registry_hit(self):
        result = classify("getsotto/sotto", FakeGitHubClient())
        self.assertEqual(result["tier"], "none")
        self.assertEqual(result["verdict"], "GO")

    def test_human_review_registry_hit(self):
        result = classify("sharkdp/fd", FakeGitHubClient())
        self.assertEqual(result["tier"], "human-review")
        self.assertEqual(result["verdict"], "FIX-FIRST")

    def test_case_insensitive_lookup(self):
        result = classify("ALACRITTY/ALACRITTY", FakeGitHubClient())
        self.assertEqual(result["tier"], "banned")
        result2 = classify("alacritty/alacritty", FakeGitHubClient())
        self.assertEqual(result2["tier"], "banned")

    def test_lookup_tier_direct(self):
        self.assertIsNotNone(lookup_tier("mitsuhiko/insta"))
        self.assertIsNone(lookup_tier("does-not-exist/repo"))

    def test_disclosure_registry_hit(self):
        result = classify("mumble-voip/mumble", FakeGitHubClient())
        self.assertEqual(result["tier"], "disclosure")
        self.assertEqual(result["verdict"], "GO")


class TestRemoteClassification(unittest.TestCase):
    def _client_with_files(self, files):
        client = FakeGitHubClient()
        client.files = files
        return client

    def test_registry_miss_no_files_unknown(self):
        client = FakeGitHubClient()
        client.files = {}
        result = classify("unknown-org/unknown-repo", client)
        self.assertEqual(result["tier"], "unknown")
        self.assertEqual(result["verdict"], "UNCLEAR")

    def test_registry_miss_files_no_signals_none(self):
        client = self._client_with_files({
            "CONTRIBUTING.md": "# Contributing\nWelcome to the project.\n",
        })
        result = classify("some-org/some-repo", client)
        self.assertEqual(result["tier"], "none")
        self.assertEqual(result["verdict"], "GO")

    def test_remote_banned_signal(self):
        client = self._client_with_files({
            "CONTRIBUTING.md": "No AI-generated content is allowed in this repo.",
        })
        result = classify("some-org/some-repo", client)
        self.assertEqual(result["tier"], "banned")
        self.assertEqual(result["verdict"], "STOP")

    def test_remote_human_review_signal(self):
        client = self._client_with_files({
            "CONTRIBUTING.md": "Every AI contribution must receive human review before merging.",
        })
        result = classify("some-org/some-repo", client)
        self.assertEqual(result["tier"], "human-review")
        self.assertEqual(result["verdict"], "FIX-FIRST")

    def test_remote_disclosure_signal(self):
        client = self._client_with_files({
            "AGENTS.md": "Please disclose AI-assisted contributions in the PR body.",
        })
        result = classify("some-org/some-repo", client)
        self.assertEqual(result["tier"], "disclosure")
        self.assertEqual(result["verdict"], "GO")

    def test_classify_text_priority_banned_over_disclosure(self):
        tier = _classify_text(
            "No AI-generated content is allowed. Please disclose AI use."
        )
        self.assertEqual(tier, "banned")


if __name__ == "__main__":
    unittest.main()
