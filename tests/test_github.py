import json
from pathlib import Path

import httpx

from helmsman.github import (
    FallbackPullRequests,
    GitHubPullRequests,
    LocalPullRequestDraft,
    fetch_issue,
    issue_from_file,
)

URL = "https://github.com/job-ready-projects/fairway-sandbox.git"


def test_creates_a_draft_pr() -> None:
    sent: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        if request.method == "GET":
            return httpx.Response(200, json=[])
        return httpx.Response(201, json={"html_url": "https://github.com/x/pull/1"})

    prs = GitHubPullRequests(URL, "tok", httpx.MockTransport(handler))
    assert prs.open_draft("helmsman/r1", "main", "T", "B") == "https://github.com/x/pull/1"
    payload = json.loads(sent[1].content)
    assert payload["draft"] is True
    assert (payload["head"], payload["base"]) == ("helmsman/r1", "main")
    assert sent[1].headers["Authorization"] == "Bearer tok"


def test_rerun_updates_the_existing_pr_instead_of_opening_another() -> None:
    methods: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        methods.append(request.method)
        if request.method == "GET":
            return httpx.Response(200, json=[{"number": 7, "html_url": "u7"}])
        return httpx.Response(200, json={})

    assert (
        GitHubPullRequests(URL, "t", httpx.MockTransport(handler)).open_draft("b", "main", "T", "B")
        == "u7"
    )
    assert methods == ["GET", "PATCH"]


def test_falls_back_to_a_local_draft_when_github_refuses(tmp_path: Path) -> None:
    blocked = GitHubPullRequests(
        URL, "t", httpx.MockTransport(lambda r: httpx.Response(403, text="no"))
    )
    sink = FallbackPullRequests(blocked, LocalPullRequestDraft(URL, tmp_path))
    url = sink.open_draft("helmsman/r1", "main", "Title", "Body")
    assert (
        url
        == "https://github.com/job-ready-projects/fairway-sandbox/compare/main...helmsman/r1?expand=1"
    )
    assert "403" in sink.used_fallback
    assert (tmp_path / "pr.md").read_text().startswith("# Title")


def test_fetch_issue() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/repos/job-ready-projects/fairway-sandbox/issues/3"
        return httpx.Response(
            200, json={"title": "T", "body": None, "labels": [{"name": "helmsman"}]}
        )

    issue = fetch_issue(URL, 3, "t", httpx.MockTransport(handler))
    assert (issue.ref, issue.body, issue.labels) == (
        "job-ready-projects/fairway-sandbox#3",
        "",
        ["helmsman"],
    )


def test_issue_from_file(tmp_path: Path) -> None:
    f = tmp_path / "issue.md"
    f.write_text("# The title\n\nBody line\n")
    issue = issue_from_file(f, ["helmsman"])
    assert (issue.title, issue.body) == ("The title", "Body line")
