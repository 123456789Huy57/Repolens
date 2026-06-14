import base64
import os
import re

import requests
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

# Configuration

load_dotenv()

MAX_README_CHARS = 2500

st.set_page_config(
    page_title="RepoLens · GitHub Analyzer",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Global CSS — SaaS dashboard skin

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

[data-testid="stAppViewContainer"] { background: #0f1117; color: #e2e8f0; }
[data-testid="stHeader"] { background: #0f1117; }

.brand-header { padding: 2rem 0 1.5rem; border-bottom: 1px solid #1e2535; margin-bottom: 2rem; }
.brand-title  { font-size: 1.6rem; font-weight: 700; color: #f8fafc; letter-spacing: -0.02em; }
.brand-title span { color: #6366f1; }
.brand-sub    { font-size: 0.85rem; color: #64748b; margin-top: 0.2rem; }

.input-card {
    background: #161b27; border: 1px solid #1e2a3a;
    border-radius: 12px; padding: 1.5rem 1.75rem; margin-bottom: 2rem;
}

label { color: #94a3b8 !important; font-size: 0.8rem !important; font-weight: 500 !important;
        letter-spacing: 0.06em !important; text-transform: uppercase !important; }
input[type="text"] {
    background: #0f1117 !important; border: 1px solid #2d3748 !important;
    border-radius: 8px !important; color: #f1f5f9 !important;
    font-family: 'JetBrains Mono', monospace !important; font-size: 0.9rem !important;
}
input[type="text"]:focus { border-color: #6366f1 !important; box-shadow: 0 0 0 3px rgba(99,102,241,0.15) !important; }

.stButton > button {
    background: #6366f1 !important; color: #fff !important; border: none !important;
    border-radius: 8px !important; padding: 0.55rem 1.5rem !important;
    font-weight: 600 !important; font-size: 0.9rem !important; letter-spacing: 0.01em !important;
    transition: background 0.15s !important;
}
.stButton > button:hover { background: #4f46e5 !important; }

.metric-row { display: flex; gap: 1rem; margin-bottom: 2rem; flex-wrap: wrap; }
.metric-card {
    background: #161b27; border: 1px solid #1e2a3a; border-radius: 10px;
    padding: 1rem 1.25rem; flex: 1; min-width: 130px;
}
.metric-label { font-size: 0.72rem; color: #64748b; font-weight: 500; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.3rem; }
.metric-value { font-size: 1.35rem; font-weight: 700; color: #f1f5f9; }

.section-header {
    display: flex; align-items: center; gap: 0.5rem;
    font-size: 0.75rem; font-weight: 600; color: #64748b;
    text-transform: uppercase; letter-spacing: 0.08em;
    margin: 1.75rem 0 0.85rem; padding-bottom: 0.5rem; border-bottom: 1px solid #1e2535;
}

.score-badge {
    display: inline-flex; align-items: center; gap: 0.4rem;
    padding: 0.3rem 0.85rem; border-radius: 999px;
    font-size: 0.85rem; font-weight: 700; letter-spacing: 0.02em;
}
.score-green  { background: rgba(16,185,129,0.15); color: #10b981; border: 1px solid rgba(16,185,129,0.3); }
.score-yellow { background: rgba(245,158,11,0.15);  color: #f59e0b; border: 1px solid rgba(245,158,11,0.3); }
.score-red    { background: rgba(239,68,68,0.15);   color: #ef4444; border: 1px solid rgba(239,68,68,0.3); }

.report-panel {
    background: #161b27; border: 1px solid #1e2a3a; border-radius: 12px;
    padding: 1.75rem; line-height: 1.75;
}
.report-panel h1,.report-panel h2,.report-panel h3 { color: #f1f5f9; font-weight: 600; margin-top: 1.25rem; margin-bottom: 0.4rem; }
.report-panel strong { color: #a5b4fc; }
.report-panel li { margin-bottom: 0.25rem; }
.report-panel p  { color: #cbd5e1; }
.report-panel code {
    background: #0f1117; border-radius: 4px; padding: 0.1em 0.35em;
    font-family: 'JetBrains Mono', monospace; font-size: 0.85em; color: #a5b4fc;
}

[data-testid="stExpander"] { background: #161b27 !important; border: 1px solid #1e2a3a !important; border-radius: 10px !important; }
[data-testid="stExpander"] summary { color: #94a3b8 !important; font-size: 0.85rem !important; }
[data-testid="stExpander"] pre { background: #0f1117 !important; color: #94a3b8 !important; font-family: 'JetBrains Mono', monospace !important; font-size: 0.8rem !important; border-radius: 8px !important; }

[data-testid="stAlert"] { border-radius: 8px !important; font-size: 0.875rem !important; }
[data-testid="stSpinner"] p { color: #64748b !important; font-size: 0.85rem !important; }
</style>
""", unsafe_allow_html=True)

# API client


@st.cache_resource
def get_openai_client() -> OpenAI:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENROUTER_API_KEY is not set.")
    return OpenAI(api_key=api_key, base_url="https://openrouter.ai/api/v1")


# GitHub helpers

def parse_repo_url(url: str) -> tuple[str, str]:
    parts = url.strip().rstrip("/").split("/")
    if len(parts) < 2:
        raise ValueError("Could not parse owner/repo from URL.")
    return parts[-2], parts[-1]


def fetch_repo_meta(owner: str, repo: str) -> dict:
    resp = requests.get(f"https://api.github.com/repos/{owner}/{repo}", timeout=10)
    if resp.status_code == 404:
        raise RuntimeError(f"Repository '{owner}/{repo}' not found (404).")
    if resp.status_code == 403:
        raise RuntimeError("GitHub API rate-limit hit. Try again in a minute.")
    resp.raise_for_status()
    return resp.json()


def fetch_readme(owner: str, repo: str) -> str:
    resp = requests.get(f"https://api.github.com/repos/{owner}/{repo}/readme", timeout=10)
    if resp.status_code == 404:
        raise RuntimeError("No README found in this repository.")
    resp.raise_for_status()
    return base64.b64decode(resp.json().get("content", "")).decode("utf-8", errors="ignore")


# AI analysis

def build_prompt(repo_name: str, readme: str) -> str:
    snippet = readme[:MAX_README_CHARS]
    if len(readme) > MAX_README_CHARS:
        snippet += "\n\n[README truncated for brevity]"
    return f"""You are a senior software engineer reviewing a GitHub repository.

Repository: {repo_name}

README (excerpt):
{snippet}

Provide a concise analysis covering:
1. **Overview** – what the project does
2. **Tech stack** – languages, frameworks, notable dependencies
3. **Strengths** – what is done well
4. **Weaknesses** – risks, gaps, or code smells evident from the README
5. **Recruiter impression** – one sentence summary for a hiring manager
6. **Top 3 improvements** – actionable suggestions
7. **Score** – overall quality rating out of 10 with one-line rationale

Be direct and specific. Avoid filler phrases."""


@st.cache_data(show_spinner=False, ttl=300)
def analyze_repo(repo_name: str, readme: str) -> str:
    client = get_openai_client()
    prompt = build_prompt(repo_name, readme)
    response = client.chat.completions.create(
        model="deepseek/deepseek-chat-v3-0324",
        messages=[{"role": "user", "content": prompt}],
        timeout=60,
    )
    return response.choices[0].message.content


# UI helpers

def section(icon: str, label: str) -> None:
    st.markdown(f'<div class="section-header"><span>{icon}</span> {label}</div>', unsafe_allow_html=True)


def render_repo_metrics(data: dict) -> None:
    lang = data.get("language") or "—"
    lic  = (data.get("license") or {}).get("spdx_id") or "—"
    cards = [
        ("Repository", data["name"]),
        ("Owner", data["owner"]["login"]),
        ("Stars", f"{data['stargazers_count']:,}"),
        ("Forks", f"{data['forks_count']:,}"),
        ("Language", lang),
        ("License", lic),
    ]
    html = '<div class="metric-row">'
    for label, value in cards:
        html += f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>'
    html += '</div>'
    if data.get("description"):
        html += f'<p style="color:#64748b;font-size:0.875rem;margin-bottom:1.5rem;">{data["description"]}</p>'
    st.markdown(html, unsafe_allow_html=True)


def extract_score(text: str) -> int | None:
    m = re.search(r'\b([0-9]|10)\s*/\s*10', text)
    return int(m.group(1)) if m else None


def score_badge(score: int) -> str:
    if score >= 8:
        cls, icon = "score-green", "✦"
    elif score >= 5:
        cls, icon = "score-yellow", "◆"
    else:
        cls, icon = "score-red", "▲"
    return f'<span class="score-badge {cls}">{icon} {score}/10</span>'


def render_analysis(result: str) -> None:
    score = extract_score(result)
    header = '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:1rem;">'
    header += '<span style="font-size:0.75rem;font-weight:600;color:#64748b;text-transform:uppercase;letter-spacing:0.08em;">AI Report</span>'
    if score is not None:
        header += score_badge(score)
    header += '</div>'
    st.markdown(header, unsafe_allow_html=True)
    st.markdown(f'<div class="report-panel">{result}</div>', unsafe_allow_html=True)


# Main

def main() -> None:
    st.markdown("""
    <div class="brand-header">
        <div class="brand-title">Repo<span>Lens</span></div>
        <div class="brand-sub">AI-powered GitHub repository analysis</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="input-card">', unsafe_allow_html=True)
    repo_url = st.text_input("GitHub Repository URL", placeholder="https://github.com/owner/repo")
    analyze_clicked = st.button("Analyze Repository", type="primary")
    st.markdown('</div>', unsafe_allow_html=True)

    if not analyze_clicked:
        return

    if not repo_url.strip():
        st.warning("Please enter a GitHub URL.")
        return

    try:
        owner, repo = parse_repo_url(repo_url)
    except ValueError as exc:
        st.error(f"Invalid URL: {exc}")
        return

    with st.spinner("Fetching repository info…"):
        try:
            data = fetch_repo_meta(owner, repo)
        except RuntimeError as exc:
            st.error(str(exc)); return
        except requests.RequestException as exc:
            st.error(f"Network error: {exc}"); return

    section("📦", "Repository")
    render_repo_metrics(data)

    with st.spinner("Fetching README…"):
        try:
            readme = fetch_readme(owner, repo)
        except RuntimeError as exc:
            st.warning(str(exc)); return
        except requests.RequestException as exc:
            st.error(f"Network error: {exc}"); return

    with st.expander("README preview", expanded=False):
        st.text(readme[:2000])

    section("🤖", "AI Analysis")
    with st.spinner("Running AI analysis… (10–20 s)"):
        try:
            result = analyze_repo(repo, readme)
        except EnvironmentError as exc:
            st.error(str(exc)); return
        except Exception as exc:
            st.error(f"AI analysis failed: {exc}"); return

    render_analysis(result)


if __name__ == "__main__":
    main()