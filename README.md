# CareerPilot — upgraded hackathon build

CareerPilot is a Streamlit career-readiness assistant for students and job-seekers in Pakistan. This version preserves the original six-stage Groq workflow and resource/job links, and adds a local SQLite account store, measurable competency scorecard, adaptive roadmap inputs, validated MCQs, and a structured mock-interview rubric.

## Project files

- `App.py` — Streamlit UI, account entry, dashboard, profile, workflow and assessments.
- `ai_core.py` — Groq client, model configuration, profile helpers and prompt safety rules.
- `workflow.py` — six-stage AI workflow, competency scoring, adaptive roadmap, quiz validation and interview evaluation.
- `database.py` — SQLite schema, account/password handling, profile/run/assessment persistence.
- `links.py` — original learning, project, Pakistan job-search and official application links.
- `requirements.txt` — Python dependencies.

## Run locally

Use Python 3.10 or newer.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "your_groq_api_key"
```

Then run:

```bash
streamlit run App.py
```

The SQLite database is created automatically as `careerpilot.db` in the working directory. Set `CAREERPILOT_DB` to choose another writable path. Set `GROQ_MODEL` to override the default `openai/gpt-oss-120b` model.

## Skill rating format

Enter self-ratings as comma-separated `Skill=Level` pairs, with levels from 1 to 5:

```text
Python=3, Communication=4, Data Analysis=2
```

A listed current skill without a rating is conservatively assigned level 2. A stated weak area is assigned level 1 unless explicitly rated. A skill not listed is assigned level 1. The AI proposes required proficiency levels and priority; the app computes weighted readiness and each gap.

## Important deployment notes

- SQLite is suitable for a local demo and a single-instance hackathon deployment. Many hosted Streamlit environments have ephemeral filesystems; database contents may be lost on redeploy/restart. For production or multiple app instances, move persistence to managed PostgreSQL/Supabase and add proper account recovery, rate limiting, CSRF/session hardening, backups and privacy controls.
- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes. This is a basic local account layer, not a replacement for a mature identity provider.
- Groq is required to generate plans and AI feedback. The database, account screens and scoring helpers do not require a Groq request.
- AI-generated competency requirements are estimates, not validated hiring predictions. Recruitment eligibility, vacancies, deadlines and age limits must be checked against the latest official advertisement.
- Job links include official portals and search pages; search results are not verified vacancies.
- The mock-interview rubric evaluates written answers only; it cannot assess vocal delivery or body language.

## Quick checks

```bash
python -m py_compile App.py ai_core.py workflow.py database.py links.py
python -m unittest test_careerpilot.py
```
