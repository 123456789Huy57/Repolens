# RepoLens — AI GitHub Repository Analyzer

> Paste a GitHub URL. Get a senior engineer's code review in seconds.

RepoLens is an AI-powered web app that analyzes any public GitHub repository and generates a structured engineering report including tech stack, strengths, weaknesses, and recruiter-style feedback using LLMs via OpenRouter.

# Live Demo: https://repolens-mrnjjv4uzmcvaltef6vtmn.streamlit.app/

## Features

- Instant GitHub repository analysis (URL → full report in seconds)
- AI-generated structured insights (overview, stack, strengths, weaknesses)
- Recruiter-style evaluation with scoring system
- Clean SaaS-style dashboard UI (Streamlit)
- Secure API key handling via environment variables / Streamlit Secrets

## Tech Stack

- Streamlit (Frontend + Backend UI)
- OpenRouter API (DeepSeek Chat v3)
- GitHub REST API
- Python (requests, openai SDK)
- dotenv (local environment config)

# Example Output
Project Overview
Tech Stack Detection
Strengths & Weaknesses
Recruiter Impression
Improvement Suggestions
Final Score (0–10)

# HOW IT WORKS
GitHub URL → GitHub API → README Parser → OpenRouter LLM → Structured Report → Streamlit UI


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


## Deploying to Streamlit Community Cloud

# Step 1 — Push to GitHub
# Step 2 — Connect to Streamlit Cloud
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

## Project Structure

```
repolens/
├── app.py              # Single-file Streamlit application
├── requirements.txt    # Python dependencies
├── .env                # Local secrets (not committed)
├── .gitignore
└── README.md
```

## Why This Project Demonstrates Matters

RepoLens demonstrates real-world AI engineering skills:

- Prompt engineering for structured outputs
- API integration (GitHub + LLMs)
- Production-ready error handling
- Clean UI/UX design using Streamlit
- Deployment experience on cloud platforms

It shows ability to build practical AI applications, not just prototypes.

## License

MIT — use freely, attribution appreciated.
