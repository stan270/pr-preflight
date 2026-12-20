"""Read-only GitHub client built on :mod:`urllib.request`.

All methods perform GET requests only.  The real implementation talks to
https://api.github.com.  Methods are instance methods on ``GitHubClient`` so
that tests can subclass or inject a fake client with the same interface.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Optional

BASE_URL = "https://api.github.com"
USER_AGENT = "pr-preflight/0.1.0"


class GitHubError(RuntimeError):
    """Raised when a GitHub API request fails."""


class GitHubClient:
    """Thin read-only wrapper around the GitHub REST API.

    Parameters
    ----------
    base_url:
        API root (injectable for tests / offline use).
    token:
        Optional GitHub token.  When set, sent as
        ``Authorization: Bearer <token>``.  Falls back to the
        ``GITHUB_TOKEN`` environment variable when not given.
    """

    def __init__(self, base_url: str = BASE_URL, token: Optional[str] = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token or os.environ.get("GITHUB_TOKEN")

    # ------------------------------------------------------------------ #
    # low-level request
    # ------------------------------------------------------------------ #
    def _get(self, url: str) -> Any:
        """Perform a GET request and return the parsed JSON body.

        Raises :class:`GitHubError` on HTTP errors so callers can decide
        whether to treat the result as "unverifiable" rather than crash.
        """
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
        }
        if self.token:
            headers["Authorization"] = "Bearer " + self.token

        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:  # pragma: no cover - network
            body = exc.read().decode("utf-8", "replace")
            raise GitHubError(
                f"GET {url} failed with HTTP {exc.code}: {body}"
            ) from exc
        except urllib.error.URLError as exc:  # pragma: no cover - network
            raise GitHubError(f"GET {url} failed: {exc}") from exc

        if not raw:
            return None
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise GitHubError(f"GET {url} returned invalid JSON: {exc}") from exc

    # ------------------------------------------------------------------ #
    # issue / comments
    # ------------------------------------------------------------------ #
    def get_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        """Return the issue object for ``repo#issue_number``."""
        url = f"{self.base_url}/repos/{repo}/issues/{issue_number}"
        data = self._get(url)
        if not isinstance(data, dict):
            raise GitHubError(f"issue {repo}#{issue_number} not a mapping")
        return data

    def get_issue_comments(self, repo: str, issue_number: int) -> list[dict[str, Any]]:
        """Return the list of comments on ``repo#issue_number``."""
        url = f"{self.base_url}/repos/{repo}/issues/{issue_number}/comments"
        data = self._get(url)
        if not isinstance(data, list):
            raise GitHubError(f"comments for {repo}#{issue_number} not a list")
        return data

    # ------------------------------------------------------------------ #
    # search
    # ------------------------------------------------------------------ #
    def search_issues(self, query: str) -> list[dict[str, Any]]:
        """Run a GitHub search-issues query and return the item list."""
        from urllib.parse import quote

        url = f"{self.base_url}/search/issues?q={quote(query)}&per_page=20"
        data = self._get(url)
        if not isinstance(data, dict):
            raise GitHubError(f"search for {query!r} returned no object")
        items = data.get("items")
        if not isinstance(items, list):
            return []
        return items

    # ------------------------------------------------------------------ #
    # file contents (used for remote policy classification)
    # ------------------------------------------------------------------ #
    def get_file(self, repo: str, path: str) -> Optional[str]:
        """Return the decoded text of ``path`` in ``repo`` default branch.

        Uses the Contents API.  Returns ``None`` when the file does not exist
        (404) so callers can treat it as "absent" rather than an error.
        """
        url = f"{self.base_url}/repos/{repo}/contents/{path}"
        try:
            data = self._get(url)
        except GitHubError as exc:
            # A 404 means the file is absent: treat as not present.
            if "HTTP 404" in str(exc):
                return None
            raise
        if not isinstance(data, dict):
            return None
        import base64

        content = data.get("content")
        encoding = data.get("encoding")
        if content is None:
            return None
        try:
            if encoding == "base64":
                return base64.b64decode(content).decode("utf-8", "replace")
            return str(content)
        except Exception:  # pragma: no cover - defensive
            return None
