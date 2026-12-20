"""Fake GitHub client implementing the same interface as GitHubClient.

Used by tests so no real network is required.  Attributes can be set to
simulate different API responses.
"""


class FakeGitHubClient:
    def __init__(self) -> None:
        self.issue = {"number": 1, "title": "example issue", "body": "", "html_url": "https://github.com/owner/name/issues/1"}
        self.issue_comments: list[dict] = []
        self.search_items: list[dict] = []
        self.files: dict[str, str | None] = {}  # path -> text or None (None = absent)
        self.get_issue_error: Exception | None = None
        self.search_error: Exception | None = None

    def get_issue(self, repo: str, issue_number: int) -> dict:
        if self.get_issue_error:
            raise self.get_issue_error
        return dict(self.issue)

    def get_issue_comments(self, repo: str, issue_number: int) -> list[dict]:
        return list(self.issue_comments)

    def search_issues(self, query: str) -> list[dict]:
        if self.search_error:
            raise self.search_error
        return list(self.search_items)

    def get_file(self, repo: str, path: str):
        if path in self.files:
            return self.files[path]
        return None
