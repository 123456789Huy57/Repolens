"""Run the whole page with stubbed GitHub and AI calls: no network, no key."""

import base64
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests
import streamlit as st
from streamlit.testing.v1 import AppTest

from repolens import review

APP = str(Path(__file__).resolve().parents[1] / "app.py")
META = {"name": "repo", "owner": {"login": "owner"}, "stargazers_count": 1, "forks_count": 0,
        "language": "Python", "license": None, "description": "<script>x</script>"}
README = {"content": base64.b64encode(b"# Demo <b>x</b>\n\n## License\nMIT").decode()}


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    st.cache_data.clear()
    monkeypatch.setenv("OPENROUTER_API_KEY", "")  # also stops load_dotenv from filling it in


@pytest.fixture
def online(monkeypatch):
    def fake_get(url, timeout):
        response = MagicMock(status_code=200)
        response.json.return_value = README if url.endswith("/readme") else META
        return response
    monkeypatch.setattr(requests, "get", fake_get)


@pytest.fixture
def offline(monkeypatch):
    def broken(url, timeout):
        raise requests.ConnectionError
    monkeypatch.setattr(requests, "get", broken)


def open_page():
    return AppTest.from_file(APP, default_timeout=30).run()


def press(page, label):
    next(button for button in page.button if button.label == label).click()
    return page.run()


def check_link(page, url="https://github.com/owner/repo.git"):
    page.text_input[0].set_value(url)
    return press(page, "Check the README")


def text_of(page):
    assert not page.exception
    return "\n".join(item.value for item in page.markdown)


def test_without_key_the_rules_still_run(online):
    page = check_link(open_page())
    text = text_of(page)
    assert "of 10</b> found" in text
    assert "no AI key" in text
    assert "&lt;script&gt;" in text and "<script>x" not in text


def test_example_works_offline(offline):
    page = press(open_page(), "Try it on RepoLens's own README")
    assert "of 10</b> found" in text_of(page)
    assert not page.error


def test_network_error_offers_another_way_and_clears_old_result(offline):
    page = check_link(press(open_page(), "Try it on RepoLens's own README"))
    assert "Paste a README" in page.error[0].value
    assert "of 10</b> found" not in text_of(page)


def test_pasted_text(offline):
    page = open_page()
    page.radio[0].set_value("Paste a README").run()
    page.text_area[0].set_value("# Mine\n\n<img src=x onerror=alert(1)>")
    text = text_of(press(page, "Check the README"))
    assert "of 10</b> found" in text and "onerror" not in text


def test_empty_input():
    assert "Enter a GitHub link" in press(open_page(), "Check the README").warning[0].value


def test_ai_review_appears_next_to_the_rules(online, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    monkeypatch.setattr(review, "write_review", lambda name, readme: "Clear.\n\nScore: 8.5/10")
    text = text_of(check_link(open_page()))
    assert "<b>8.5/10</b>" in text and "of 10</b> found" in text


def test_ai_failure_keeps_the_rules_and_hides_the_message(online, monkeypatch):
    def fail(name, readme):
        raise RuntimeError("Incorrect API key provided: sk-abc")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    monkeypatch.setattr(review, "write_review", fail)
    page = check_link(open_page())
    assert "of 10</b> found" in text_of(page)
    assert "sk-abc" not in page.warning[0].value
