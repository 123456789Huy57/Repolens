import pytest

from repolens.review import build_prompt, extract_score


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
