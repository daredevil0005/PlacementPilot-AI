# Manual setup

PlacementPilot keeps SQLite for local work and supports Neon PostgreSQL for hosted deployments. These are separate databases. The app does not copy local SQLite records into Neon; keep the local database file and migrate data separately if needed.

## Requirements and dependencies

- Python 3.12.x
- Git
- Google AI Studio account only if Gemini-generated content is wanted
- Neon and Render accounts for hosted deployment

Install from the project root in PowerShell:

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt

SQLite uses Python's built-in sqlite3 module. PostgreSQL uses Psycopg 3 with its binary extra.

## Local SQLite setup

Create .env from the example:

    Copy-Item .env.example .env
    notepad .env

Set SECRET_KEY to a unique random value (at least 32 characters):

    python -c "import secrets; print(secrets.token_urlsafe(48))"

For local SQLite, set DATABASE_URL=sqlite:///placementpilot.db in .env; Flask-SQLAlchemy resolves this relative to instance/. If you have no .env.local Neon file, leaving DATABASE_URL blank also uses the default instance/placementpilot.db. The app creates the instance directory automatically.

## Environment variables

| Name | Required | Purpose |
|---|---|---|
| SECRET_KEY | Yes | Private Flask session and CSRF signing key. Use a different random value for local and production. |
| DATABASE_URL | No locally; yes on Render | SQLite URL locally or PostgreSQL Neon URL in production. |
| GEMINI_API_KEY | No | Google AI Studio key. Without it, rule-based learning/interview fallbacks are used and labeled. |
| GEMINI_MODEL | No | Defaults to gemini-2.5-flash. |
| SESSION_COOKIE_SECURE | No | false for local HTTP; true on Render HTTPS. |

Config precedence for DATABASE_URL is: process environment, project .env, project .env.local, then the local SQLite default. This lets an explicit local SQLite setting take priority while retaining the Neon CLI file as a fallback. The app only reads DATABASE_URL from .env.local; it does not rewrite .env. The Neon CLI output file .env.local is ignored by Git. Never commit .env, .env.local, credentials, or SQLite files.

## Neon CLI and connection string

The app needs Neon Postgres only; Flask-Login and the existing Gemini integration remain the app's authentication and AI providers. Neon Auth, Object Storage, Functions, Realtime, and AI Gateway are not currently called by Flask, even if you choose to provision those Neon services.

1. Sign in to [Neon](https://console.neon.tech/). In the project, choose the production branch and use **Connect** to obtain a PostgreSQL connection URL. Prefer the pooled connection for web traffic. Keep Neon-provided TLS parameters such as sslmode=require and channel_binding=require.
2. Or use the Neon CLI. It requires Node.js and a signed-in Neon profile. To protect the existing project .env, run the initialization and deploy from a separate empty working directory, then copy only the generated .env.local into the project root. Example:

        New-Item -ItemType Directory -Force "$env:TEMP\PlacementPilot-Neon"
        Set-Location "$env:TEMP\PlacementPilot-Neon"
        npm i -g neon@latest
        neon init -y --org-id org-fragrant-lake-12999636 --project-id billowing-haze-19869716 --branch production --services postgres,auth,ai-gateway,object-storage,functions,realtime
        Remove-Item .env.local -ErrorAction SilentlyContinue
        neon deploy --no-env-pull
        neon env pull --file .env.local --env DATABASE_URL

   If the CLI opens Neon sign-in, complete the browser sign-in yourself and then rerun the command. The CLI may create its own Neon config files in that temporary directory. Do not display or paste .env.local contents.
3. Copy the generated env file into the project without viewing its values:

        Copy-Item "$env:TEMP\PlacementPilot-Neon\.env.local" "D:\Projects\PlacementPilot-AI\.env.local"

The app reads the generated DATABASE_URL from .env.local when the process environment and .env do not supply a non-empty DATABASE_URL. Pull only DATABASE_URL because the other selected Neon services may provide credentials that this Flask app does not use. The deployed Render service will use its dashboard environment variable instead.

The supported PostgreSQL URL schemes include postgres:// and postgresql://; both are normalized to postgresql+psycopg://. Existing sslmode and other query parameters are preserved. Neon URLs should retain the TLS settings supplied by Neon. Do not hardcode the URL in Python, templates, or JavaScript.

## Initialize and run locally

    flask --app run.py check-db
    flask --app run.py init-db
    python run.py

With DATABASE_URL blank, check-db uses local SQLite. With a PostgreSQL URL available through environment/.env.local, the same command checks that database. init-db creates all six tables on either backend and is safe to rerun for the same schema. It uses SQLAlchemy create_all, which is not a migration tool and does not alter existing columns. No existing SQLite data is deleted by the backend configuration change.

Run the checks:

    python -m unittest discover -s tests -v
    python -m compileall -q app tests run.py config.py

The tests exercise SQLite initialization and application workflows, URL normalization and PostgreSQL DDL compilation. These checks do not prove a real Neon connection.

## Render configuration

Connect the public GitHub repository in Render and create a Python 3 Web Service. Set:

- Build command: pip install -r requirements.txt
- Start command: flask --app run.py init-db && gunicorn --workers 1 --bind 0.0.0.0:$PORT run:app
- Health check path: /healthz

Add these values in Render **Environment**:

| Name | Value |
|---|---|
| SECRET_KEY | New random production-only value generated with python -c "import secrets; print(secrets.token_urlsafe(48))". Do not reuse the local key. |
| DATABASE_URL | Neon pooled PostgreSQL connection URL from the Neon Connect dialog. Keep its SSL parameters. |
| SESSION_COOKIE_SECURE | true |
| GEMINI_API_KEY | Optional Google AI Studio key if Gemini should be enabled. |
| GEMINI_MODEL | Optional model identifier; defaults to gemini-2.5-flash. |

Render's environment variable is separate from local .env/.env.local. Do not configure a Render persistent disk for the database; Neon holds production records independently from Render's filesystem. See [Render's Flask guide](https://render.com/docs/deploy-flask), [environment variable guide](https://render.com/docs/configure-environment-variables), and [Neon's connection instructions](https://neon.com/docs/connect/connect-from-any-app).

After deployment, open /healthz, register a test account, analyze a job, generate fallback or Gemini preparation, update a skill status, and verify persistence after reload. A real Neon connection must succeed before claiming PostgreSQL/Neon connectivity verified.
