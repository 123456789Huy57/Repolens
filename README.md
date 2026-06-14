# RepoLens — AI GitHub Repository Analyzer

> Paste a GitHub URL. Get a senior engineer's code review in seconds.

RepoLens fetches a public GitHub repository's metadata and README, then uses a large language model (via OpenRouter) to produce a structured technical analysis — covering architecture, tech stack, strengths, weaknesses, and an actionable improvement plan.


## Demo

![RepoLens Screenshot](https://placehold.co/900x500/0f1117/6366f1?text=RepoLens+Dashboard)

**Live demo:** [repolens.streamlit.app](https://repolens.streamlit.app) *(replace with your deployed URL)*



## Features

- **Instant repo analysis** — enter any public GitHub URL and receive a full AI report in under 20 seconds
- **Structured output** — overview, tech stack, strengths, weaknesses, recruiter impression, top improvements, and a scored rating
- **Score badge** — color-coded quality indicator (green / yellow / red) extracted from the AI response
- **Dark SaaS dashboard UI** — custom-styled Streamlit interface with metric cards, section headers, and a report panel
- **Safe API key handling** — secrets stored via Streamlit Cloud's secrets manager, never in source code
- **Response caching** — identical repo + README pairs are cached for 5 minutes to avoid redundant API calls



## Tech Stack

| Layer | Technology |
|---|---|
| Frontend / App | [Streamlit](https://streamlit.io) |
| AI Provider | [OpenRouter](https://openrouter.ai) (DeepSeek Chat v3) |
| LLM Client | [openai](https://pypi.org/project/openai/) SDK (OpenRouter-compatible) |
| GitHub Data | [GitHub REST API](https://docs.github.com/en/rest) (unauthenticated) |
| HTTP Client | [requests](https://pypi.org/project/requests/) |
| Deployment | [Streamlit Community Cloud](https://streamlit.io/cloud) |



## Architecture

```
User Input (GitHub URL)
        │
        ▼
 parse_repo_url()
        │
        ├──► fetch_repo_meta()  ──► GitHub REST API /repos/{owner}/{repo}
        │                               └── returns: name, stars, forks, language, license
        │
        └──► fetch_readme()     ──► GitHub REST API /repos/{owner}/{repo}/readme
                                        └── returns: base64-encoded README, decoded to text
                                                │
                                                ▼
                                        build_prompt()
                                                │
                                                ▼
                                        analyze_repo()  ──► OpenRouter API
                                                              (DeepSeek Chat v3)
                                                │
                                                ▼
                                        render_analysis()
                                        extract_score() ──► score_badge()
```

**Key design decisions:**

- `@st.cache_resource` on the OpenAI client — instantiated once per session, not per button click
- `@st.cache_data(ttl=300)` on `analyze_repo` — prevents duplicate LLM calls for the same input
- README content is capped at 2 500 characters before being sent to the model, keeping latency and cost predictable
- All logic is gated behind the Analyze button, avoiding Streamlit rerun side effects



## Local Setup

### Prerequisites

- Python 3.11+
- An [OpenRouter](https://openrouter.ai) account and API key

### 1. Clone the repository

```bash
git clone https://github.com/123456789Huy57/Repolens.git
cd Repolens
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set environment variables

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=sk-or-xxxxxxxxxxxxxxxxxxxx
```

> **Never commit `.env` to Git.** It is listed in `.gitignore`.

### 4. Run the app

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## Deploying to Streamlit Community Cloud

### Step 1 — Push to GitHub

```bash
git init
git add app.py requirements.txt .gitignore README.md
git commit -m "Initial commit"
git remote add origin https://github.com/123456789Huy57/Repolens.git
git push -u origin main
```

Make sure your `.gitignore` contains:

```
.env
__pycache__/
*.pyc
```

### Step 2 — Connect to Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub
2. Click **New app**
3. Select your repository, branch (`main`), and main file (`app.py`)
4. Click **Deploy**

### Step 3 — Add your API key as a Secret

In Streamlit Cloud, go to your app → **Settings → Secrets** and add:

```toml
OPENROUTER_API_KEY = "sk-or-xxxxxxxxxxxxxxxxxxxx"
```

Streamlit injects this as an environment variable at runtime. Your key is never exposed in the repository.

### Step 4 — Get your public URL

After deployment (usually 1–2 minutes), Streamlit Cloud provides a public URL in the format:

```
https://YOUR_USERNAME-repolens-app-XXXX.streamlit.app
```

Share this link — no server management required.

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `OPENROUTER_API_KEY` | Yes | API key from [openrouter.ai/keys](https://openrouter.ai/keys) |

---

## Project Structure

```
repolens/
├── app.py              # Single-file Streamlit application
├── requirements.txt    # Python dependencies
├── .env                # Local secrets (not committed)
├── .gitignore
└── README.md
```

---

## Requirements

```
streamlit
requests
openai
python-dotenv
```

---

## Common Errors & Fixes

| Error | Cause | Fix |
|---|---|---|
| `OPENROUTER_API_KEY is not set` | Missing secret | Add key in Streamlit Cloud → Settings → Secrets |
| `Repository not found (404)` | Private or misspelled repo | Use a public GitHub URL |
| `GitHub API rate-limit hit (403)` | Too many unauthenticated requests | Wait 60 seconds and retry |
| `No README found` | Repo has no README.md | Try a different repository |
| `AI analysis failed: timeout` | Model response too slow | Retry; DeepSeek occasionally has latency spikes |
| App reloads on every click | Logic outside button gate | Ensure all API calls are inside `if st.button(...)` |

---

## Why This Project Demonstrates Strong Engineering

This project was built with production practices in mind, not just to make something that works:

- **Clean architecture** — strict separation of data fetching, prompt construction, AI inference, and rendering; each layer is independently testable
- **Defensive error handling** — every network call has a timeout, and HTTP status codes (404, 403) are handled with user-facing messages rather than raw exceptions
- **Performance awareness** — caching prevents redundant LLM calls; prompt size is bounded to control latency and cost
- **Security hygiene** — API keys are injected via environment variables and Streamlit Secrets, never hardcoded
- **UI/UX craft** — custom CSS transforms Streamlit's default widgets into a cohesive dark dashboard with typography hierarchy, metric cards, and contextual color coding
- **Practical AI integration** — demonstrates real-world prompt engineering (structured output, truncation, role prompting) against a production-grade LLM provider

These are the same concerns that appear in production SaaS codebases, making this project a concrete conversation starter in technical interviews.

---

## License

MIT — use freely, attribution appreciated.

---

*Built with Streamlit · Powered by OpenRouter (DeepSeek Chat v3)*