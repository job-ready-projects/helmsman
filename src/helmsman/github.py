"""Issues in, draft pull requests out. GitHub REST, plus local stand-ins for
environments where the GitHub API is not reachable."""

import re
from pathlib import Path
from typing import Protocol

import httpx

from helmsman.pipeline.models import Issue

API = "https://api.github.com"


class GitHubUnavailable(RuntimeError):
    pass


def _repo_slug(url: str) -> str:
    match = re.search(r"github\.com[/:]([^/]+/[^/.]+)", url)
    if not match:
        raise ValueError(f"not a GitHub repository URL: {url}")
    return match.group(1)


def _client(token: str, transport: httpx.BaseTransport | None) -> httpx.Client:
    return httpx.Client(
        base_url=API,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        timeout=30,
        transport=transport,
    )


def _check(response: httpx.Response) -> None:
    if response.status_code in (401, 403, 404):
        raise GitHubUnavailable(f"GitHub API {response.status_code}: {response.text[:200]}")
    response.raise_for_status()


def issue_from_file(path: Path, labels: list[str]) -> Issue:
    """A Markdown file whose first '# ' line is the title (Fairway-Bench issue.md format)."""
    text = path.read_text()
    lines = text.splitlines()
    title_line = next((ln for ln in lines if ln.startswith("# ")), "")
    body = "\n".join(ln for ln in lines if ln is not title_line).strip()
    return Issue(
        ref=str(path), title=title_line.removeprefix("# ").strip(), body=body, labels=labels
    )


def fetch_issue(
    repo_url: str, number: int, token: str, transport: httpx.BaseTransport | None = None
) -> Issue:
    slug = _repo_slug(repo_url)
    with _client(token, transport) as client:
        response = client.get(f"/repos/{slug}/issues/{number}")
        _check(response)
        data = response.json()
    return Issue(
        ref=f"{slug}#{number}",
        title=data["title"],
        body=data.get("body") or "",
        labels=[label["name"] for label in data.get("labels", [])],
    )


class PullRequestSink(Protocol):
    def open_draft(self, branch: str, base: str, title: str, body: str) -> str: ...


class GitHubPullRequests:
    def __init__(
        self, repo_url: str, token: str, transport: httpx.BaseTransport | None = None
    ) -> None:
        self.slug = _repo_slug(repo_url)
        self.token = token
        self.transport = transport

    def open_draft(self, branch: str, base: str, title: str, body: str) -> str:
        owner = self.slug.split("/")[0]
        with _client(self.token, self.transport) as client:
            existing = client.get(
                f"/repos/{self.slug}/pulls", params={"head": f"{owner}:{branch}", "state": "open"}
            )
            _check(existing)
            if existing.json():
                pr = existing.json()[0]
                client.patch(
                    f"/repos/{self.slug}/pulls/{pr['number']}", json={"body": body}
                ).raise_for_status()
                return str(pr["html_url"])
            created = client.post(
                f"/repos/{self.slug}/pulls",
                json={"title": title, "head": branch, "base": base, "body": body, "draft": True},
            )
            _check(created)
            return str(created.json()["html_url"])


class LocalPullRequestDraft:
    """Writes the PR body next to the run and returns GitHub's compare URL, for a
    human to open the draft PR by hand when the API is not reachable."""

    def __init__(self, repo_url: str, out_dir: Path) -> None:
        self.slug = _repo_slug(repo_url)
        self.out_dir = out_dir

    def open_draft(self, branch: str, base: str, title: str, body: str) -> str:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        (self.out_dir / "pr.md").write_text(f"# {title}\n\n{body}")
        return f"https://github.com/{self.slug}/compare/{base}...{branch}?expand=1"


class FallbackPullRequests:
    """Try the GitHub API; if it refuses access, fall back to a local draft."""

    def __init__(self, primary: PullRequestSink, fallback: PullRequestSink) -> None:
        self.primary = primary
        self.fallback = fallback
        self.used_fallback = ""

    def open_draft(self, branch: str, base: str, title: str, body: str) -> str:
        try:
            return self.primary.open_draft(branch, base, title, body)
        except (GitHubUnavailable, httpx.HTTPError) as exc:
            self.used_fallback = str(exc)[:200]
            return self.fallback.open_draft(branch, base, title, body)
