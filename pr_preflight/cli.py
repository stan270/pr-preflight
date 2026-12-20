"""Command-line entry point for pr-preflight.

Usage::

    python -m pr_preflight check --repo owner/name --issue N [--keywords "a,b"] [--evidence PATH] [--json] [--lang {en,zh}]
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from typing import Optional, Sequence

from . import __version__
from .duplicates import run_duplicates_check
from .evidence import check_evidence, create_evidence_template
from .github_client import GitHubClient
from .i18n import DEFAULT_LANG, LANGUAGES, resolve_lang, t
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


def build_parser(lang: str = DEFAULT_LANG) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pr-preflight",
        description=t(lang, "cli.description"),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help=t(lang, "cli.check_help"))
    check.add_argument("--repo", required=True, type=_validate_repo,
                       help=t(lang, "cli.repo_help"))
    check.add_argument("--issue", required=True, type=_validate_issue,
                       help=t(lang, "cli.issue_help"))
    check.add_argument(
        "--keywords",
        type=str,
        default=None,
        help=t(lang, "cli.keywords_help"),
    )
    check.add_argument(
        "--evidence",
        type=str,
        default="evidence.md",
        help=t(lang, "cli.evidence_help"),
    )
    check.add_argument(
        "--json",
        action="store_true",
        default=False,
        help=t(lang, "cli.json_help"),
    )
    check.add_argument(
        "--lang",
        type=str,
        choices=LANGUAGES,
        default=None,
        help=t(lang, "cli.lang_help"),
    )
    check.add_argument(
        "--client",
        type=str,
        default=None,
        help=argparse.SUPPRESS,  # injectable client class path for tests
    )
    return parser


def run_check(args, client=None, lang: str = DEFAULT_LANG) -> int:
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

    # 4. Aggregate + render.  The result dict holds English master strings;
    #    print_report localizes the plain-text output per ``lang``.
    from .report import aggregate

    result = aggregate(policy_result, duplicates_result, evidence_result)
    return print_report(result, repo, issue_number, json_mode=args.json, lang=lang)


def main(argv: Optional[list[str]] = None) -> int:
    # Resolve the UI language before building the parser so --help text and
    # option help strings are localized.  Explicit --lang wins over the
    # PR_PREFLIGHT_LANG env var; an invalid env value falls back to en.
    lang = resolve_lang(argv)

    parser = build_parser(lang=lang)
    args = parser.parse_args(argv)

    if args.command == "check":
        effective_lang = args.lang if args.lang is not None else lang
        return run_check(args, lang=effective_lang)

    parser.error("unknown command")
    return 2  # pragma: no cover - argparse.error exits
