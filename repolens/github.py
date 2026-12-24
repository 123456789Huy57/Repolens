"""Read a public repository from GitHub: link, metadata and README."""

import base64
import re

import requests

API = "https://api.github.com/repos"
RAW = "https://raw.githubusercontent.com"
TIMEOUT = 10

REPO_URL = re.compile(
    r"^(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9._-]+?)(?:\.git)?(?:[/?#].*)?$"
)


class GitHubError(RuntimeError):
    """A failure with a message that is safe to show to the reader."""


class RateLimited(GitHubError):
    """GitHub refused the call because this server used up its hourly quota."""


def parse_repo_url(url: str) -> tuple[str, str]:
    """Accept repo links with .git, /tree/main, query strings or no https://."""
    match = REPO_URL.match(url.strip())
    if not match:
        raise ValueError("Expected a link like https://github.com/owner/repo.")
    return match.group(1), match.group(2)


def _get(url: str) -> requests.Response:
    try:
        return requests.get(url, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise GitHubError("Could not reach GitHub.") from exc


def _get_api(path: str, not_found: str) -> dict:
    response = _get(f"{API}/{path}")
    if response.status_code == 404:
        raise GitHubError(not_found)
    if response.status_code in (403, 429):
        raise RateLimited("GitHub's hourly limit for this server is used up.")
    if response.status_code != 200:
        raise GitHubError(f"GitHub answered with status {response.status_code}.")
    return response.json()


def fetch_repo_meta(owner: str, repo: str) -> dict:
    return _get_api(f"{owner}/{repo}", f"Repository '{owner}/{repo}' was not found, or it is private.")


def fetch_readme(owner: str, repo: str) -> str:
    try:
        data = _get_api(f"{owner}/{repo}/readme", "This repository has no README.")
    except RateLimited:
        # The raw file host does not count against the API quota.
        response = _get(f"{RAW}/{owner}/{repo}/HEAD/README.md")
        if response.status_code != 200:
            raise
        return response.content.decode("utf-8", errors="ignore")
    return base64.b64decode(data.get("content", "")).decode("utf-8", errors="ignore")
