import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import build_prompt, extract_score, parse_repo_url


@pytest.mark.parametrize("url", [
    "https://github.com/owner/repo",
    "https://github.com/owner/repo/",
    "https://github.com/owner/repo.git",
    "https://github.com/owner/repo/tree/main/src",
    "github.com/owner/repo?tab=readme",
])
def test_parse_repo_url(url):
    assert parse_repo_url(url) == ("owner", "repo")


@pytest.mark.parametrize("url", ["", "https://example.com/owner/repo", "https://github.com/owner"])
def test_parse_repo_url_rejects_other_links(url):
    with pytest.raises(ValueError):
        parse_repo_url(url)


@pytest.mark.parametrize("text, score", [
    ("Score: 7/10", 7),
    ("Score: 8.5/10", 8.5),
    ("Score: 6,5 / 10", 6.5),
    ("Score: 10/10", 10),
    ("7/100 tests pass. Score: 6/10", 6),
    ("No rating given", None),
])
def test_extract_score(text, score):
    assert extract_score(text) == score


def test_prompt_tells_model_it_only_sees_readme():
    prompt = build_prompt("repo", "x" * 3000)
    assert "not the source code" in prompt
    assert "[README truncated for brevity]" in prompt


def test_full_flow_renders_report(monkeypatch):
    """Run the page with stubbed GitHub and AI calls; no network, no API key."""
    import base64
    from unittest.mock import MagicMock

    import openai
    import requests
    from streamlit.testing.v1 import AppTest

    meta = {"name": "repo", "owner": {"login": "owner"}, "stargazers_count": 1, "forks_count": 0,
            "language": "Python", "license": None, "description": "<script>x</script>"}
    readme = {"content": base64.b64encode(b"# Demo").decode()}

    def fake_get(url, timeout):
        response = MagicMock(status_code=200)
        response.json.return_value = readme if url.endswith("/readme") else meta
        return response

    client = MagicMock()
    client.chat.completions.create.return_value.choices = [MagicMock(message=MagicMock(content="Score: 8.5/10"))]
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr(openai, "OpenAI", lambda **kwargs: client)

    page = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
    page.text_input[0].set_value("https://github.com/owner/repo.git").run()
    page.button[0].click().run()

    assert not page.exception and not page.error
    text = "\n".join(item.value for item in page.markdown)
    assert "8.5/10" in text
    assert "&lt;script&gt;" in text and "<script>x" not in text
