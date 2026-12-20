"""Command-line entry point for pr-preflight.

Usage::

    python -m pr_preflight check --repo owner/name --issue N [--keywords "a,b"] [--evidence PATH] [--json]
"""

from __future__ import annotations

import argparse
import re
import sys
from typing import Optional

from . import __version__
from .duplicates import run_duplicates_check
from .evidence import check_evidence, create_evidence_template
from .github_client import GitHubClient
from .policy import classify
from .report import print_report

_REPO_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")


def _validate_repo(value: str) -> str:
    if not _REPO_RE.match(value):
        raise argparse.ArgumentTypeError(
            f"malformed repo '{value}': expected owner/name"
        )
    return value


def _validate_issue(value: str) -> int:
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"issue must be an integer, got {value!r}")
    if n <= 0:
        raise argparse.ArgumentTypeError("issue must be a positive integer")
    return n


def _parse_keywords(value: Optional[str]) -> list[str]:
    if not value:
        return []
    return [kw.strip() for kw in value.split(",") if kw.strip()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pr-preflight",
        description="Contributor-side pre-submission checks for GitHub PRs.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="run policy / duplicates / evidence checks")
    check.add_argument("--repo", required=True, type=_validate_repo, help="owner/name")
    check.add_argument("--issue", required=True, type=_validate_issue, help="issue number")
    check.add_argument(
        "--keywords",
        type=str,
        default=None,
        help="comma-separated extra search keywords",
    )
    check.add_argument(
        "--evidence",
        type=str,
        default="evidence.md",
        help="path to the evidence pack file (default: evidence.md)",
    )
    check.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="emit JSON output instead of text",
    )
    check.add_argument(
        "--client",
        type=str,
        default=None,
        help=argparse.SUPPRESS,  # injectable client class path for tests
    )
    return parser


def run_check(args, client=None) -> int:
    """Run a single check and print the report. Returns the exit code."""
    repo = args.repo
    issue_number = args.issue
    keywords = _parse_keywords(args.keywords)
    evidence_path = args.evidence

    if client is None:
        client = GitHubClient()

    # 1. Policy check
    policy_result = classify(repo, client)

    # 2. Duplicates check
    duplicates_result = run_duplicates_check(client, repo, issue_number, keywords)

    # 3. Evidence check: create template if missing, then verify.
    create_evidence_template(evidence_path)
    evidence_result = check_evidence(evidence_path)

    # 4. Aggregate + render
    from .report import aggregate

    result = aggregate(policy_result, duplicates_result, evidence_result)
    return print_report(result, repo, issue_number, json_mode=args.json)


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "check":
        return run_check(args)

    parser.error("unknown command")
    return 2  # pragma: no cover - argparse.error exits
