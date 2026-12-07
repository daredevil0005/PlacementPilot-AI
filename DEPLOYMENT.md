# Render production deployment

This guide covers a public Render deployment of PlacementPilot AI. The source tree is deployment-configured, but it is **not deployed yet**: a GitHub repository, hosted MySQL database, Render account, and production secrets must be supplied manually. Do not put local XAMPP credentials or .env in GitHub.

## Before creating the service

1. Create or choose a GitHub account and a **public** repository. This workspace already has one local commit on branch main and no remote; there is exactly one local branch. Review the files, ensure the repository is under 10 MB, and keep exactly one branch (main). From the project root, review:

        git status --short
        git branch --list

2. Confirm .env, .venv, caches, credentials, and database dumps are absent. The provided .gitignore excludes these. Create an **empty** public GitHub repository (do not initialize it with a README, license, or .gitignore), then connect and push the existing local main branch:

        git status --short --branch
        git remote add origin YOUR_GITHUB_REPOSITORY_URL
        git push -u origin main

   Replace the repository URL with the one GitHub shows for your empty repository. Confirm GitHub shows only main and the repository is public. No push is performed by this project.

3. Provision a **separate hosted MySQL database** reachable from Render. XAMPP MySQL on your laptop is local-only and must never be configured as the production database.

## Provision hosted MySQL

1. In your chosen managed database provider, create a MySQL-compatible database and a dedicated application account. Obtain the provider-issued hostname, port, database name, username, and password.
2. Grant that account access only to the application database and the privileges needed to create tables and operate the app. Enable the provider's TLS options if available. Apply provider network access controls for Render where supported.
3. Build the connection URL using the issued values. The application requires the PyMySQL scheme:

        mysql+pymysql://DB_USER:URL_ENCODED_PASSWORD@DB_HOST:DB_PORT/DB_NAME?charset=utf8mb4

   Replace every DB_* placeholder. URL-encode special characters in the password (for example @, /, ?, #, or :). Preserve provider-required TLS query parameters. Do not use localhost, 127.0.0.1, an XAMPP address, or a local port-forward.
4. Keep the connection URL private. Do not put it in source, GitHub, a screenshot, or a public issue.

## Create the Render Web Service

1. Sign in to Render and connect your GitHub account when prompted. In the Render dashboard select **New → Web Service**, authorize access to the public repository, and select the PlacementPilot repository.
2. Select the single branch you reviewed (normally main), and choose the **Python 3** runtime. The repository includes .python-version set to 3.12.10.
3. Configure these service settings:

   - **Build Command:** pip install -r requirements.txt
   - **Start Command:** flask --app run.py init-db && gunicorn --workers 2 --bind 0.0.0.0:$PORT run:app
   - **Health Check Path:** /healthz

   Render supplies PORT at runtime. Gunicorn binds to that port; run.py's Flask development server is for local use only. Do not enable Flask debug mode in production.

## Production environment variables

In the Render service, open **Environment → Add Environment Variable** and configure:

| Name | Value |
|---|---|
| SECRET_KEY | Generate a unique production-only value with python -c "import secrets; print(secrets.token_urlsafe(48))". Never reuse the sample or local secret. |
| DATABASE_URL | The hosted database URL from the previous section, using mysql+pymysql:// and provider-required options. |
| SESSION_COOKIE_SECURE | true (Render serves HTTPS). |
| GEMINI_API_KEY | Optional. Your private key from [Google AI Studio](https://aistudio.google.com/). Leave unset if you prefer labeled rule-based output. |
| GEMINI_MODEL | Optional; defaults to gemini-2.5-flash. Configure a model enabled for your account. |

Save the values in Render's dashboard and select **Save, rebuild, and deploy**. Render manages these values outside the Git repository. Do not upload .env or commit secrets. Render supplies PORT; do not set it manually.

## Database initialization and schema changes

The configured start command runs:

        flask --app run.py init-db

This calls SQLAlchemy create_all against the configured MySQL database before Gunicorn starts. It creates missing tables and can be rerun for the existing schema. If connection or table creation fails, the start command fails and Render logs show the error; Gunicorn will not serve an app with an uninitialized database.

The initial six tables are user, job_analysis, student_skill, learning_roadmap, interview_prep, and skill_progress. create_all is **not a schema migration system**: it does not add/alter columns in existing tables. Before model changes after launch, back up production data and introduce reviewed Alembic/Flask-Migrate migrations. Avoid scaling multiple instances during first-time schema initialization; initialize the database once and verify it before scaling.

## Deploy and verify

1. Select **Create Web Service** or manually trigger a deploy after environment variables are saved.
2. Watch the Render deploy logs. Confirm dependency installation completes, init-db prints “Database tables created successfully,” Gunicorn starts, and Render marks the health check healthy.
3. Open the Render URL, for example https://YOUR-SERVICE.onrender.com/healthz. Expected JSON:

        {"status":"ok","database":"ok"}

   A database outage returns HTTP 503 and a generic unavailable status.
4. On the live root page, register a test account, sign out/in, analyze a role with at least 100 characters and skills such as Python and SQL, and verify matched skills, missing skills, and readiness calculation.
5. Generate a roadmap and interview practice. Verify the page says Gemini when Gemini returns valid output, or rule-based when the key is absent/invalid/unavailable.
6. Mark a missing skill Learning, reload, then mark it Completed. Verify the status remains saved.
7. Register a second test account and confirm it cannot access the first account's analysis URL (it should receive 404).
8. Delete test accounts/data if needed through your database administration tools. Record the live service URL in README.md only after verifying the deployed app.

Render setup references: [Flask deployment](https://render.com/docs/deploy-flask), [Python version](https://render.com/docs/python-version), and [environment variables](https://render.com/docs/configure-environment-variables). Gemini key instructions are in Google's [Gemini API getting started guide](https://ai.google.dev/gemini-api/docs/get-started).

## Common deployment errors

| Symptom | Likely cause and fix |
|---|---|
| App fails while importing config; SECRET_KEY error | Set a random production SECRET_KEY with at least 32 characters in the Render Environment dashboard, then redeploy. |
| App fails while importing config; DATABASE_URL error | Set DATABASE_URL to the hosted MySQL URL beginning mysql+pymysql://; SQLite URLs and missing URLs are rejected. |
| Can't connect, DNS, timeout, or access denied | Confirm the hosted DB is running and reachable from Render; recheck host/port/database/user/password, grants, network allow-list, TLS options, and URL-encoding of reserved password characters. Never point Render at local XAMPP. |
| init-db fails with missing database | Create the database itself in the provider dashboard first; init-db creates application tables, not the database service/database. |
| init-db fails with permissions | Grant the dedicated database user required table creation and application privileges on the selected database. |
| Health check reports 503 | Check Render runtime logs and hosted MySQL availability and credentials. The endpoint executes SELECT 1, so it reports unhealthy while MySQL is unreachable. |
| Render reports no open port | Keep $PORT in the start command and bind Gunicorn to 0.0.0.0:$PORT. Do not use only python run.py for production. |
| Gemini content falls back to rules | Check GEMINI_API_KEY, account/model access, quota and provider logs. Fallback output is intentionally labeled and does not imply an AI response. |
| A schema change is missing after deploy | create_all does not migrate existing tables. Back up the database and apply a reviewed migration; do not expect a restart to alter columns. |
| Import/module error on startup | Confirm the Python 3 runtime is selected and pip install -r requirements.txt completed. Review build logs and repository root selection. |

## Deployment status

This repository includes the production WSGI dependency, Render commands, environment configuration, MySQL initialization command, and a database-aware health check. **A public deployment and live application URL are not yet available.** Complete the GitHub, hosted database, Render dashboard, and live verification steps above before treating deployment as complete.
