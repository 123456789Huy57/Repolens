import base64
from unittest.mock import MagicMock

import pytest
import requests

from repolens import github


def reply(status=200, json=None, content=b""):
    response = MagicMock(status_code=status, content=content)
    response.json.return_value = json
    return response


@pytest.mark.parametrize("url", [
    "https://github.com/owner/repo",
    "https://github.com/owner/repo/",
    "https://github.com/owner/repo.git",
    "https://github.com/owner/repo/tree/main/src",
    "github.com/owner/repo?tab=readme",
])
def test_parse_repo_url(url):
    assert github.parse_repo_url(url) == ("owner", "repo")


@pytest.mark.parametrize("url", ["", "https://example.com/owner/repo", "https://github.com/owner"])
def test_parse_repo_url_rejects_other_links(url):
    with pytest.raises(ValueError):
        github.parse_repo_url(url)


def test_readme_falls_back_to_raw_file_when_rate_limited(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, timeout: reply(403) if "api." in url else reply(content="# Tên".encode()))
    assert github.fetch_readme("owner", "repo") == "# Tên"


def test_readme_reports_rate_limit_when_raw_file_is_missing(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, timeout: reply(403) if "api." in url else reply(404))
    with pytest.raises(github.RateLimited):
        github.fetch_readme("owner", "repo")


def test_readme_from_api(monkeypatch):
    body = {"content": base64.b64encode(b"# Demo").decode()}
    monkeypatch.setattr(requests, "get", lambda url, timeout: reply(json=body))
    assert github.fetch_readme("owner", "repo") == "# Demo"


@pytest.mark.parametrize("status, words", [(404, "no README"), (500, "status 500")])
def test_readme_errors_are_readable(monkeypatch, status, words):
    monkeypatch.setattr(requests, "get", lambda url, timeout: reply(status))
    with pytest.raises(github.GitHubError, match=words):
        github.fetch_readme("owner", "repo")


def test_network_failure_is_readable(monkeypatch):
    def broken(url, timeout):
        raise requests.ConnectionError("secret host details")
    monkeypatch.setattr(requests, "get", broken)
    with pytest.raises(github.GitHubError, match="^Could not reach GitHub.$"):
        github.fetch_repo_meta("owner", "repo")
