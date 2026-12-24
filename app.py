"""RepoLens user interface. Rules live in repolens/checks.py, the AI call in repolens/review.py."""

import html
from dataclasses import dataclass
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from repolens import github, review
from repolens.checks import Check, run_checks

ROOT = Path(__file__).resolve().parent
FROM_LINK, FROM_TEXT = "GitHub link", "Paste a README"

load_dotenv()
st.set_page_config(page_title="RepoLens", layout="wide", initial_sidebar_state="collapsed")


@dataclass
class Report:
    """What the page shows. Kept in the session so moving around does not call GitHub or the AI again."""

    name: str
    readme: str
    checks: list[Check]
    meta: dict | None = None
    source: str = ""
    want_ai: bool = False
    ai_text: str | None = None
    ai_error: str | None = None


@st.cache_data(show_spinner=False, ttl=600)
def load_meta(owner: str, repo: str) -> dict:
    return github.fetch_repo_meta(owner, repo)


@st.cache_data(show_spinner=False, ttl=600)
def load_readme(owner: str, repo: str) -> str:
    return github.fetch_readme(owner, repo)


@st.cache_data(show_spinner=False, ttl=600)
def load_review(name: str, readme: str) -> str:
    return review.write_review(name, readme)


# Build a report

def report_from_link(url: str, want_ai: bool) -> Report:
    owner, repo = github.parse_repo_url(url)
    try:
        meta = load_meta(owner, repo)
        source = ""
    except github.RateLimited:  # The README can still be read without the API.
        meta = None
        source = f"github.com/{owner}/{repo}. Stars and language are missing because GitHub's hourly limit is used up."
    readme = load_readme(owner, repo)
    return Report(repo, readme, run_checks(readme), meta, source, want_ai)


def report_from_text(name: str, readme: str, source: str, want_ai: bool) -> Report:
    return Report(name, readme, run_checks(readme), source=source, want_ai=want_ai)


def add_review(report: Report) -> None:
    try:
        report.ai_text = load_review(report.name, report.readme)
    except Exception as exc:  # Any model or network failure: the rule checks stay on screen.
        # Only the error type is shown: provider messages can quote part of the key.
        report.ai_error = f"The AI review did not finish ({type(exc).__name__}). The rule checks do not depend on it."


# Render

def render_meta(report: Report) -> None:
    if report.meta is None:
        st.markdown(f'<p class="source">{html.escape(report.source)}</p>', unsafe_allow_html=True)
        return
    meta = report.meta
    items = [
        ("Stars", f"{meta['stargazers_count']:,}"),
        ("Forks", f"{meta['forks_count']:,}"),
        ("Language", meta.get("language") or "Not detected"),
        ("License", (meta.get("license") or {}).get("spdx_id") or "None"),
    ]
    cells = "".join(f"<div><dt>{label}</dt><dd>{html.escape(str(value))}</dd></div>" for label, value in items)
    description = f"<p>{html.escape(meta['description'])}</p>" if meta.get("description") else ""
    st.markdown(f'<div class="meta"><h2>{html.escape(meta["owner"]["login"])}/{html.escape(meta["name"])}</h2>'
                f"{description}<dl>{cells}</dl></div>", unsafe_allow_html=True)


def check_row(check: Check, index: int) -> str:
    if check.passed:
        where = f"Line {check.line}"
        if check.offset >= review.MAX_README_CHARS:
            where += ", after the part the AI reads"
        detail = f"{where}: {html.escape(check.detail)}" if check.detail else where
    else:
        detail = html.escape(check.detail)
    state = "found" if check.passed else "missing"
    return (f'<li class="{state}" style="--i:{index}"><span class="state">{state.capitalize()}</span>'
            f"<div><b>{check.label}</b><span>{detail}</span></div></li>")


def render_checks(checks: list[Check], wide: bool) -> None:
    found = sum(check.passed for check in checks)
    st.header("Rule checks", anchor=False)
    st.markdown(f'<p class="lead"><b>{found} of {len(checks)}</b> found. '
                "No AI. Rules look at the whole README and only say whether something is there, not how good it is.</p>",
                unsafe_allow_html=True)
    ordered = sorted(checks, key=lambda check: check.passed)  # what to fix comes first
    rows = "".join(check_row(check, index) for index, check in enumerate(ordered))
    st.markdown(f'<ul class="checks{" wide" if wide else ""}">{rows}</ul>', unsafe_allow_html=True)


def render_review(report: Report) -> None:
    st.header("AI review", anchor=False)
    if report.ai_text is None and report.ai_error is None:
        with st.spinner("Writing the review…"):
            add_review(report)
    if report.ai_error:
        st.warning(report.ai_error)
        return
    score = review.extract_score(report.ai_text)
    read = min(len(report.readme), review.MAX_README_CHARS)
    lead = f"<b>{score:g}/10</b> for presentation. " if score is not None else ""
    st.markdown(f'<p class="lead">{lead}An opinion from {review.MODEL.split("/")[1]}, which read {read:,} of '
                f"{len(report.readme):,} characters and no code.</p>", unsafe_allow_html=True)
    # Render the model output as plain Markdown so any HTML in it stays inert.
    with st.container(border=True):
        st.markdown(report.ai_text)


def render_report(report: Report) -> None:
    render_meta(report)
    if report.want_ai:
        rules, ai = st.columns(2, gap="large")
        with rules:
            render_checks(report.checks, wide=False)
        with ai:
            render_review(report)
    else:
        render_checks(report.checks, wide=True)
        if not review.has_api_key():
            st.markdown('<p class="lead">This server has no AI key, so there is no AI review next to the rules.</p>',
                        unsafe_allow_html=True)
    with st.expander("README text"):
        st.text(report.readme)


# Page

def read_form() -> Report | None:
    """Draw the inputs. Return a new report when one was requested, or None."""
    source = st.radio("Source", [FROM_LINK, FROM_TEXT], horizontal=True, label_visibility="collapsed")
    has_key = review.has_api_key()
    with st.form("source", border=False):
        if source == FROM_LINK:
            value = st.text_input("GitHub repository link", placeholder="https://github.com/owner/repo")
        else:
            value = st.text_area("README text", height=200, placeholder="# Project name")
        want_ai = st.toggle("Add an AI review", value=has_key, disabled=not has_key,
                            help=None if has_key else "This server has no AI key.")
        submitted = st.form_submit_button("Check the README", type="primary")
    example = st.button("Try it on RepoLens's own README", type="tertiary")

    if example:
        own = (ROOT / "README.md").read_text(encoding="utf-8")
        return report_from_text("RepoLens", own, "RepoLens's own README, read from this app's folder. No network or AI was used.", False)
    if not submitted:
        return None
    st.session_state.pop("report", None)  # never leave the last repo's result under a new error
    if not value.strip():
        st.warning("Enter a GitHub link first." if source == FROM_LINK else "Paste the README text first.")
        return None
    if source == FROM_TEXT:
        return report_from_text("Pasted README", value, "Pasted text", want_ai)
    try:
        with st.spinner("Reading the repository…"):
            return report_from_link(value, want_ai)
    except ValueError as exc:
        st.error(str(exc))
    except github.GitHubError as exc:
        st.error(f"{exc} You can still choose “{FROM_TEXT}” above, or try the example.")
    return None


def main() -> None:
    st.html(ROOT / "assets" / "style.css")
    st.markdown('<div class="brand"><h1>Repo<b>Lens</b></h1>'
                "<p>Checks whether a README tells a visitor what they need, by fixed rules and, if you like, by AI.</p></div>",
                unsafe_allow_html=True)
    new_report = read_form()
    if new_report:
        st.session_state.report = new_report
    if "report" in st.session_state:
        render_report(st.session_state.report)


if __name__ == "__main__":
    main()
