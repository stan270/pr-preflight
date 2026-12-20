"""Duplicate / claim detection for a GitHub issue.

Three-state detection:
  * open PR referencing the issue        -> STOP
  * closed/merged PRs or same-topic open issues -> warning (non-blocking)
  * a claim comment on the target issue  -> STOP

All network access goes through an injectable client object so tests can
substitute a fake.
"""

from __future__ import annotations

import re
from typing import Any, Optional

# Claim patterns scanned on the target issue's comments (case-insensitive).
CLAIM_PATTERNS = [
    r"i'm working on this",
    r"i am working on this",
    r"working on it",
    r"i'll take this",
    r"i will take this",
    r"picking this up",
    r"assign me",
    r"/claim",
    r"i'd like to work on this",
    r"let me work on this",
]

# English stopwords dropped when building keyword variants from the issue title.
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else", "when",
    "at", "by", "for", "from", "of", "on", "in", "to", "with", "without",
    "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "will", "would", "could", "should", "may", "might",
    "can", "this", "that", "these", "those", "it", "its", "i", "you", "we",
    "they", "he", "she", "as", "not", "fix", "issue", "bug", "pr",
}


def _significant_words(text: str, limit: int = 6) -> list[str]:
    """Return up to ``limit`` significant (non-stopword) words from ``text``."""
    words = re.findall(r"[A-Za-z0-9]+", text.lower())
    seen: list[str] = []
    for w in words:
        if w in STOPWORDS:
            continue
        if w not in seen:
            seen.append(w)
        if len(seen) >= limit:
            break
    return seen


def _dedupe(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate search items by html_url."""
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for item in items:
        url = item.get("html_url")
        if url and url not in seen:
            seen.add(url)
            out.append(item)
    return out


def _has_claim_comment(text: str) -> bool:
    lowered = text.lower()
    return any(re.search(pat, lowered) for pat in CLAIM_PATTERNS)


def run_duplicates_check(client, repo: str, issue_number: int, keywords: list[str]) -> dict[str, Any]:
    """Run the duplicate / claim check.

    Returns a dict with keys:
        status, stop_links, warnings, reasons, unverifiable
    """
    reasons: list[str] = []
    stop_links: list[str] = []
    warnings: list[str] = []

    # 1. Fetch the issue (title needed for keyword search).
    issue: Optional[dict[str, Any]] = None
    try:
        issue = client.get_issue(repo, issue_number)
    except Exception:
        # Issue cannot be fetched -> unverifiable, do not crash.
        return {
            "status": "UNCLEAR",
            "stop_links": [],
            "warnings": [],
            "reasons": ["Could not fetch the issue; duplicates check is unverifiable."],
            "unverifiable": True,
        }

    title = issue.get("title") or ""
    body = issue.get("body") or ""

    # 2. Build search queries.
    queries: list[str] = []
    queries.append(f'repo:{repo} type:pr "#{issue_number}"')
    queries.append(f'repo:{repo} type:pr {issue_number} in:body')

    title_words = _significant_words(title)
    if title_words:
        queries.append(f'repo:{repo} type:pr {" ".join(title_words)}')

    for kw in keywords:
        kw = kw.strip()
        if kw:
            queries.append(f'repo:{repo} type:pr {kw}')
            queries.append(f'repo:{repo} type:issue {kw}')

    # 3. Search and classify hits.
    pr_hits: list[dict[str, Any]] = []
    issue_hits: list[dict[str, Any]] = []

    for q in queries:
        try:
            items = client.search_issues(q)
        except Exception:
            continue
        for item in items:
            html_url = item.get("html_url", "")
            state = (item.get("state") or "").lower()
            item_body = (item.get("body") or "") + " " + (item.get("title") or "")
            references_issue = f"#{issue_number}" in item_body or str(issue_number) in item_body
            is_pr = "pull" in html_url or item.get("pull_request") is not None

            if is_pr:
                if state == "open" and references_issue:
                    pr_hits.append(item)
                elif state in ("closed", "merged") and (references_issue or _keyword_match(item_body, keywords)):
                    pr_hits.append(item)
            else:
                if state == "open" and item.get("number") != issue_number and _keyword_match(item_body, keywords):
                    issue_hits.append(item)

    pr_hits = _dedupe(pr_hits)
    issue_hits = _dedupe(issue_hits)

    # Open PR referencing the issue -> STOP.
    for pr in pr_hits:
        state = (pr.get("state") or "").lower()
        item_body = (pr.get("body") or "") + " " + (pr.get("title") or "")
        references_issue = f"#{issue_number}" in item_body or str(issue_number) in item_body
        if state == "open" and references_issue:
            stop_links.append(pr.get("html_url", ""))
            reasons.append(f"Open PR references this issue: {pr.get('html_url')}")

    # Closed/merged PRs referencing the issue or strongly matching keywords -> warning.
    for pr in pr_hits:
        state = (pr.get("state") or "").lower()
        if state in ("closed", "merged"):
            warnings.append(f"Closed/merged PR may duplicate this issue: {pr.get('html_url')}")

    # Same-topic open issues (other than target) -> warning.
    for iss in issue_hits:
        warnings.append(f"Open issue on same topic: {iss.get('html_url')}")

    # 4. Claim detection on the target issue's comments.
    try:
        comments = client.get_issue_comments(repo, issue_number)
    except Exception:
        comments = []

    claim_url: Optional[str] = None
    for comment in comments:
        cbody = comment.get("body") or ""
        if _has_claim_comment(cbody):
            claim_url = comment.get("html_url")
            stop_links.append(claim_url)
            reasons.append(f"Claim comment found: {claim_url}")
            break

    if stop_links:
        status = "STOP"
    elif warnings:
        status = "GO"  # warnings are non-blocking; reported but don't block
    else:
        status = "GO"

    return {
        "status": status,
        "stop_links": stop_links,
        "warnings": warnings,
        "reasons": reasons,
        "unverifiable": False,
    }


def _keyword_match(text: str, keywords: list[str]) -> bool:
    lowered = text.lower()
    return any(kw.strip().lower() in lowered for kw in keywords if kw.strip())
