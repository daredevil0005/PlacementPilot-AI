# Render deployment with Neon PostgreSQL

PlacementPilot uses local SQLite by default and can use Neon PostgreSQL in production. The local database and Neon production database are independent. No Render disk is needed for the PostgreSQL data because Neon stores it separately.

## 1. Provision Neon PostgreSQL

1. Sign in to the Neon Console and select project billowing-haze-19869716, organization org-fragrant-lake-12999636, branch production.
2. In the branch's **Connect** dialog, select the pooled connection for web-app traffic. Copy the connection string privately. Keep Neon's SSL query parameters, including sslmode=require when provided.
3. You can instead use the Neon CLI if your Neon account is authenticated:

        npm i -g neon@latest
        neon init -y --org-id org-fragrant-lake-12999636 --project-id billowing-haze-19869716 --branch production --services postgres,auth,ai-gateway,object-storage,functions,realtime
        Remove-Item .env.local -ErrorAction SilentlyContinue
        neon deploy --no-env-pull
        neon env pull --file .env.local --env DATABASE_URL

   Do not run this from the app directory while an existing .env is present. Use a fresh, empty temporary directory, run the commands there, then copy only its generated .env.local to the app root. The explicit pull writes only DATABASE_URL, and the Flask config reads it without changing .env. Never display or paste the generated secret.
4. Existing Flask-Login and Google Gemini integrations remain in use. Neon Auth, Object Storage, Functions, Realtime, and AI Gateway may be provisioned by the requested service list, but this Flask app currently consumes only Neon DATABASE_URL.

## 2. Connect the GitHub repository

In Render, connect the GitHub account and choose the public PlacementPilot repository. Select its main branch and the Python 3 runtime. Review repository visibility, branch count, size, and ignored secret files before enabling automatic deploys. Never commit .env, .env.local, .neon, or credentials.

## 3. Create the Render Web Service

Configure:

- **Build Command:** pip install -r requirements.txt
- **Start Command:** flask --app run.py init-db && gunicorn --workers 1 --bind 0.0.0.0:$PORT run:app
- **Health Check Path:** /healthz

The app runs with DEBUG disabled; Gunicorn serves production traffic and binds to Render's PORT. One worker is appropriate for this app's free/small service setting.

## 4. Set Render environment variables

Open the Render service's **Environment** page and add:

| Name | Value |
|---|---|
| SECRET_KEY | Generate a unique production secret with python -c "import secrets; print(secrets.token_urlsafe(48))". Paste the output directly into Render; do not reuse the local secret. |
| DATABASE_URL | Paste the Neon pooled PostgreSQL URL from the Connect dialog. Keep sslmode=require and any other Neon TLS parameters. |
| SESSION_COOKIE_SECURE | true |
| GEMINI_API_KEY | Optional Google AI Studio key for Gemini-generated roadmap/interview content. |
| GEMINI_MODEL | Optional model enabled for your account; defaults to gemini-2.5-flash. |

Render passes DATABASE_URL into the process. The application converts postgres:// and postgresql:// to postgresql+psycopg:// while preserving URL query options and credentials. It also accepts an explicit postgresql+psycopg:// URL. Never put real values in the repository or chat.

The Render free service filesystem can be ephemeral, but the production database lives on Neon. Do not set DATABASE_URL to a local SQLite file or XAMPP/local database. Render's deployment reference is [here](https://render.com/docs/deploy-flask); environment settings are covered [here](https://render.com/docs/configure-environment-variables).

## 5. Initialize the Neon schema

The Start Command first runs:

        flask --app run.py init-db

It connects using DATABASE_URL and creates the six tables user, job_analysis, student_skill, learning_roadmap, interview_prep, and skill_progress. It is safe to rerun for initial schema creation. SQLAlchemy create_all is not a migration system: it does not add/change columns on an existing schema. Back up data and use reviewed migrations for later model changes. It does not migrate rows from the local SQLite file.

If init-db fails, Gunicorn does not start. Check the Render log, URL, Neon branch state, SSL parameters, and database permissions.

## 6. Verify the live app

1. Deploy from Render after saving the environment values.
2. Open https://YOUR-SERVICE.onrender.com/healthz. Expected response: {"status":"ok","database":"ok"}. This endpoint makes a real SELECT 1 request to the configured backend.
3. Register a test user, sign in, analyze a job description, and confirm skills, missing skills, and readiness score display.
4. Generate a roadmap and interview practice. Confirm source labels distinguish Gemini from rule-based fallback.
5. Update a skill's progress, reload, and verify it persists.
6. Use a second account to check that the first user's analysis returns 404.
7. Check the Render logs and Neon branch's Tables view; all six tables should exist. This end-to-end database check is required before calling Neon connectivity verified.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Startup says SECRET_KEY is missing/short | Set a production-only secret of at least 32 characters in Render and redeploy. |
| DATABASE_URL is rejected | Use a PostgreSQL URL. postgres:// and postgresql:// are normalized to Psycopg 3; SQLite remains supported locally. |
| SSL or certificate connection error | Copy the Neon connection string exactly and keep its sslmode=require and other TLS options. |
| Connection times out or refuses connections | Check the project/branch is active, host and database are correct, and Render can reach Neon. Prefer Neon’s pooled URL for web requests. |
| init-db fails or tables are absent | Inspect logs and verify Neon connection and permissions; rerun the start command after fixing the configuration. |
| Health check is 503 | Check DATABASE_URL, Neon compute/branch status, SSL, and logs. |
| Existing local analyses are absent in production | Local SQLite and Neon are separate. Export/import records using a planned migration; this app does not copy them automatically. |
| Gemini output is labeled rule-based | Check GEMINI_API_KEY, model access, quota, and server logs. This is independent of Neon database connectivity. |

Neon references: [connect from an application](https://neon.com/docs/connect/connect-from-any-app), [connection pooling](https://neon.com/docs/connect/connection-pooling), and the [Neon CLI](https://neon.com/docs/cli/install).

## Deployment status

This guide configures the app for Neon-backed Render deployment but does not deploy or push anything. Do not claim Neon compatibility verified until a real connection and deployed workflow check succeed.
