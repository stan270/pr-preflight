"""Tests for the evidence module (slot verification + template creation)."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, "tests")

from pr_preflight.evidence import check_evidence, create_evidence_template, SLOTS


def _write_evidence(path, sections):
    """sections: dict[heading] -> body text (may be None for absent heading)."""
    lines = []
    for heading in SLOTS:
        lines.append(f"## {heading}")
        body = sections.get(heading)
        if body is not None:
            lines.append(body)
        lines.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


class TestCheckEvidence(unittest.TestCase):
    def test_missing_file_reports_all_missing(self):
        result = check_evidence("/nonexistent/path/evidence.md")
        self.assertFalse(result["exists"])
        self.assertEqual(result["missing"], list(SLOTS))
        self.assertFalse(result["all_filled"])
        self.assertFalse(all(result["filled"].values()))

    def test_all_filled(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            path = fh.name
        try:
            _write_evidence(path, {
                "Reproduction (before)": "run `make test` and see the crash.",
                "Fix summary": "rewrite the parser to handle empty input.",
                "Baseline tests": "pytest failed: 3 failed.",
                "Patched tests": "pytest passed: 0 failed.",
            })
            result = check_evidence(path)
            self.assertTrue(result["all_filled"])
            self.assertEqual(result["missing"], [])
            self.assertTrue(all(result["filled"].values()))
        finally:
            os.unlink(path)

    def test_placeholder_not_filled(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            path = fh.name
        try:
            _write_evidence(path, {
                "Reproduction (before)": "TODO",
                "Fix summary": "...",
                "Baseline tests": "N/A",
                "Patched tests": "TBD",
            })
            result = check_evidence(path)
            self.assertEqual(result["missing"], list(SLOTS))
            self.assertFalse(result["all_filled"])
        finally:
            os.unlink(path)

    def test_html_comment_not_filled(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            path = fh.name
        try:
            _write_evidence(path, {
                "Reproduction (before)": "<!-- describe steps -->",
                "Fix summary": "<!-- summary here -->",
                "Baseline tests": "<!-- baseline -->",
                "Patched tests": "<!-- patched -->",
            })
            result = check_evidence(path)
            self.assertEqual(result["missing"], list(SLOTS))
            self.assertFalse(result["all_filled"])
        finally:
            os.unlink(path)

    def test_partial_filled_lists_missing(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            path = fh.name
        try:
            _write_evidence(path, {
                "Reproduction (before)": "steps to reproduce.",
                "Fix summary": None,
                "Baseline tests": None,
                "Patched tests": None,
            })
            result = check_evidence(path)
            self.assertTrue(result["filled"]["Reproduction (before)"])
            self.assertFalse(result["filled"]["Fix summary"])
            self.assertEqual(result["missing"], ["Fix summary", "Baseline tests", "Patched tests"])
            self.assertFalse(result["all_filled"])
        finally:
            os.unlink(path)


class TestCreateTemplate(unittest.TestCase):
    def test_creates_template_with_four_headings(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "evidence.md")
            create_evidence_template(path)
            self.assertTrue(os.path.exists(path))
            with open(path, encoding="utf-8") as fh:
                content = fh.read()
            for slot in SLOTS:
                self.assertIn(f"## {slot}", content)
            # second call should not overwrite
            create_evidence_template(path)
            with open(path, encoding="utf-8") as fh:
                again = fh.read()
            self.assertEqual(content, again)


if __name__ == "__main__":
    unittest.main()
