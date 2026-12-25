import time
from pathlib import Path

import pytest

from repolens.checks import RULES, run_checks

FULL = """# Weather box

![screen](docs/screen.png)

A small web page that shows the weather for the next three days in your city.

Live demo: https://weather.example.com

## Tech stack
Python and Flask.

## Getting started
```bash
pip install -r requirements.txt
```

## Tests
Run `pytest`.

## Limitations
Only cities in Vietnam.

## License
MIT
"""


def passed(text: str) -> set[str]:
    return {check.label for check in run_checks(text) if check.passed}


def test_complete_readme_passes_every_rule():
    assert passed(FULL) == {label for label, _, _ in RULES}


@pytest.mark.parametrize("text", ["", "   \n\n", "<!-- # Title -->", "<", "```", "# "])
def test_empty_or_broken_text_passes_nothing(text):
    assert passed(text) == set()


def test_evidence_points_to_the_right_line():
    lines = FULL.splitlines()
    for check in run_checks(FULL):
        assert check.detail and check.offset is not None
        assert check.detail[:5] in lines[check.line - 1].replace("![", "").replace("`", "")


def test_missing_rule_returns_a_suggestion():
    missing = [check for check in run_checks("# Name") if not check.passed]
    assert len(missing) == len(RULES) - 1
    assert all(check.detail and check.line is None for check in missing)


@pytest.mark.parametrize("label, text", [
    ("Project title", "```bash\n# install it\n```"),
    ("Project title", "## Sponsors"),
    ("Screenshot or image", "![build](https://img.shields.io/badge/build-passing-green)"),
    ("Short description", "- one list item that is long enough to look like a sentence"),
    ("Demo link", "Read the docs at https://project.github.io/guide"),
    ("Demo link", "[`Path`](https://someone.github.io/other-lib/classes/Path)"),
    ("Demo link", "It complies with the [spec](https://tc39.github.io/ecma262/#sec-values)."),
    ("Demo link", "[Join the chat](https://project-slack.herokuapp.com/)"),
    ("Demo link", "<img src=\"https://project.github.io/logo.svg\">"),
    ("Demo link", "[examples](https://github.com/owner/repo/tree/main/examples)"),
    ("Demo link", "Requests from http://example.com are allowed."),
    ("Demo link", "We deliver commercial support. See [the driver](https://db.github.io/driver/7.5/classes/A.html)."),
    ("Screenshot or image", "![Project logo](docs/logo.png)"),
    ("Screenshot or image", "![Build Status](https://ci.appveyor.com/api/projects/status/1)"),
    ("Screenshot or image", "[![NPM Version][npm-image]][npm-url]\n\n[npm-image]: https://img.shields.io/npm/v/x.svg"),
    ("Screenshot or image", "## Sponsors\n\n![ACME](https://acme.example/acme.png)"),
    ("Screenshot or image", "<img src=\"https://avatars.githubusercontent.com/u/1?v=4\">"),
    ("Commands to copy", "```json\n{\"make\": 1}\n```"),
    ("License", "The app shows stars, forks and the license of a repo."),
    ("License", "Ứng dụng lấy sao, fork, ngôn ngữ, giấy phép."),
    ("Limits", "Có thể dùng danh sách mã để giới hạn phạm vi."),
])
def test_rules_ignore_lookalikes(label, text):
    assert label not in passed(text)


@pytest.mark.parametrize("label, text", [
    ("Setup section", "## Chạy trên máy"),
    ("Limits", "## Giới hạn"),
    ("License", "## Giấy phép"),
    ("Tests", "## Kiểm tra"),
    ("Tech stack", "## Công nghệ"),
    ("Demo link", "Bản chạy thử: https://example.com"),
    ("Project title", "<h1 align='center'>Name</h1>"),
    ("Project title", "Name\n===="),
    ("License", "[MIT license](LICENSE)"),
])
def test_rules_accept_vietnamese_and_html(label, text):
    assert label in passed(text)


@pytest.mark.parametrize("label, text", [
    ("Demo link", "[Online demo](https://owner.github.io/app/)"),
    ("Demo link", "Website: https://owner.github.io/app/"),
    ("Demo link", "# App\n\nhttps://owner.github.io/app/"),
    ("Demo link", "See [app.example](https://app.example) for complete docs and demos."),
    ("Demo link", "#### Demo\n\n[http://owner.github.io/app](http://owner.github.io/app)"),
    ("Demo link", "https://owner-app.vercel.app"),
    ("Demo link", "[Examples](https://project.example/examples/)"),
    ("Screenshot or image", "![Trang tổng quan](docs/images/tong-quan.jpg)"),
    ("Screenshot or image", "![Main screen][shot]\n\n[shot]: docs/main.png"),
    ("Screenshot or image", "![Logo](logo.png)\n\n![Weather for three days](docs/weather.png)"),
])
def test_rules_still_accept_the_real_thing(label, text):
    assert label in passed(text)


def test_windows_line_endings():
    assert passed(FULL.replace("\n", "\r\n")) == passed(FULL)


@pytest.mark.parametrize("piece", ["<h1>", "![", "<!--", "```\n", "<img ", "a\n", "[", "|", "# a\n", "https://a ", "# a\nhttps://a.github.io/b ", "![a][b]\n[b]: c\n"])
def test_hostile_text_stays_fast(piece):
    start = time.process_time()
    run_checks(piece * 20_000)
    assert time.process_time() - start < 2


def test_own_readme_is_a_usable_example():
    own = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    assert {"Project title", "Short description", "Setup section", "Limits"} <= passed(own)
