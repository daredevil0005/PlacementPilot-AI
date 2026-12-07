# PlacementPilot AI

**Selected vertical: Campus.** PlacementPilot AI helps students compare their current skills with job descriptions, understand skill gaps, plan what to learn, track progress, and practice role-specific interviews.

## Problem and solution

Students often apply for campus roles without a clear view of the skills employers request. PlacementPilot extracts supported skills and common qualification/experience phrases from a job description, compares them with skills the student lists, and saves a private preparation plan. Gemini can generate learning and interview content server-side; when it is not configured or is unavailable, clearly labeled rule-based content is used.

## Features

- Student registration, sign-in, sign-out, password hashing, CSRF protection, and user-specific records.
- Dashboard with analyses, average readiness, saved skills, recent roles, and tracked progress.
- Job description analysis with input limits, catalog-based skill extraction, qualifications and experience phrase extraction.
- Transparent readiness calculation: matched detected skills divided by all detected catalog skills, multiplied by 100 and rounded. This indicates skill overlap, not hiring odds.
- Gemini learning roadmap and interview practice, with validated JSON responses and labeled rule-based fallbacks.
- Per-skill progress states: to learn, learning, completed.
- Responsive Bootstrap layout, validation feedback, and request loading indicators.
- MySQL-only SQLAlchemy storage; SQLite is explicitly rejected.

## Technology and architecture

- Python 3.12, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Limiter.
- MySQL via PyMySQL; schema uses six tables: user, job_analysis, student_skill, learning_roadmap, interview_prep, and skill_progress.
- Google GenAI Python SDK calls are made only by the Flask backend.
- Flask app factory and modules: app/routes, app/services, templates and static assets.

## Install and run

See [MANUAL_SETUP.md](MANUAL_SETUP.md) for local XAMPP/MySQL setup and environment variables, and [DEPLOYMENT.md](DEPLOYMENT.md) for the Render production checklist, health check, and live verification steps.

Quick start after creating MySQL and .env:

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    flask --app run.py check-db
    flask --app run.py init-db
    python run.py

Open http://127.0.0.1:5000. Do not use the Flask development server for public production traffic.

## Database

The application requires MySQL 8 compatible hosting and a DATABASE_URL using mysql+pymysql://. Local XAMPP and production hosted MySQL are separate systems and must be configured separately. The init-db command creates missing tables; it does not migrate existing schemas. Back up data before changing a live schema.

## Deployment

Push the source to a public GitHub repository yourself, connect that repository to Render, configure a separate hosted MySQL service and set the environment variables listed in MANUAL_SETUP.md. Render commands:

- Build: pip install -r requirements.txt
- Start: flask --app run.py init-db && gunicorn --workers 2 --bind 0.0.0.0:$PORT run:app

Live deployment URL: **[Add your Render URL here after deployment]**

## Assumptions and limitations

- Skill extraction uses a finite built-in skill catalog; it does not understand every synonym or skill.
- Qualification and experience extraction uses simple text patterns, not a resume parser.
- Readiness is a transparent skills-overlap metric and cannot predict hiring outcomes or account for skill depth.
- Gemini is optional. Without a valid GEMINI_API_KEY, roadmap and interview content comes from deterministic rules.
- AI rate limits use in-memory storage by default, so counts reset on restart and are not shared across multiple service instances.
- Initial schema creation is provided; production schema changes need a migration plan before evolving existing deployments.
- Bootstrap and Google Fonts are loaded from public CDNs.

## Screenshots

Add screenshots here after running the application.
