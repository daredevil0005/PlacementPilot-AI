# Manual setup and deployment

This guide lists the account, database, environment, and dashboard work that must be done outside the source code. Secrets and service URLs are placeholders: use values issued by your own accounts. Local XAMPP MySQL and hosted production MySQL are independent databases.

## 1. Requirements

- Windows 10/11 (commands below use PowerShell), Python **3.12.x**, and Git.
- XAMPP with its MySQL service for a local database. Install from the official Apache Friends site and use the MySQL service included with your installation.
- A Google account only if you want Gemini generated content. Gemini is optional; fallback content works without an API key.
- A GitHub account and a Render account for public deployment.
- A separately hosted MySQL-compatible database reachable from Render. Do not put localhost, 127.0.0.1, or an XAMPP address in Render's database URL.

## 2. Python and dependency installation

From the repository root:

    py -3.12 --version
    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt

If PowerShell blocks virtual environment activation, allow scripts for the current terminal only with Set-ExecutionPolicy -Scope Process Bypass, then activate again. Alternatively run .venv\Scripts\python.exe explicitly for each command.

## 3. Local XAMPP MySQL database

1. Install XAMPP. Open the XAMPP Control Panel and start **MySQL**. Confirm it shows as running.
2. Open http://localhost/phpmyadmin (or use the MySQL command-line client bundled with XAMPP).
3. Create a database named placementpilot using utf8mb4 collation (for example utf8mb4_unicode_ci).
4. For safer local use, create a dedicated MySQL user with a password you choose and grant it privileges on only placementpilot.*. Do not use a made-up password from this document. In phpMyAdmin use User accounts → Add user account, then grant database-specific privileges; or use SQL, replacing both placeholders with your chosen username/password:

        CREATE USER 'YOUR_LOCAL_DB_USER'@'127.0.0.1' IDENTIFIED BY 'YOUR_LOCAL_DB_PASSWORD';
        GRANT ALL PRIVILEGES ON placementpilot.* TO 'YOUR_LOCAL_DB_USER'@'127.0.0.1';
        FLUSH PRIVILEGES;

If your MySQL configuration resolves the application connection as localhost, create/grant the same dedicated user for localhost too, or use 127.0.0.1 consistently. XAMPP may ship MariaDB rather than Oracle MySQL; confirm compatibility with your installation and use a compatible MySQL service.

5. Initialize and verify the schema after creating .env:

        flask --app run.py check-db
        flask --app run.py init-db

The init-db command creates the six application tables if they do not exist. It is safe to run again for initialization, but it is not a schema migration tool.

## 4. Gemini API key

Gemini is optional. Without it the app labels its learning roadmap and interview practice as rule-based. To enable Gemini:

1. Sign in to [Google AI Studio](https://aistudio.google.com/).
2. Open its API keys page and select **Create API key**, then follow Google's current project and eligibility prompts. Google's [Gemini API getting started guide](https://ai.google.dev/gemini-api/docs/get-started) describes the current key flow.
3. Copy the key into your local .env as GEMINI_API_KEY. Keep it private; never commit it or place it in HTML/JavaScript.
4. Check current Gemini API availability, quotas, billing/eligibility, and model access in your Google account. This project defaults to model identifier gemini-2.5-flash; set GEMINI_MODEL if Google changes availability for your account. Review Google's [model list](https://ai.google.dev/gemini-api/docs/models) and [pricing and quotas](https://ai.google.dev/gemini-api/docs/pricing).

No Gemini key is needed for local core workflows or fallback behavior.

## 5. Environment variables and .env

Create a local environment file from the example:

    Copy-Item .env.example .env
    notepad .env

Replace placeholders. Do not include angle brackets. URL-encode reserved characters in a database password (for example @, :, /, #, ?) before inserting it into the URL. Exact variable names:

| Name | Required | Meaning |
|---|---|---|
| SECRET_KEY | Yes | Random private Flask session/CSRF signing secret, at least 32 characters. Generate with python -c "import secrets; print(secrets.token_urlsafe(48))". |
| DATABASE_URL | Yes | MySQL SQLAlchemy URL. Local form: mysql+pymysql://YOUR_LOCAL_DB_USER:YOUR_URL_ENCODED_PASSWORD@127.0.0.1:3306/placementpilot?charset=utf8mb4 |
| GEMINI_API_KEY | No | Your Google AI Studio key. Leave empty to use fallback content. |
| GEMINI_MODEL | No | Model identifier; default is gemini-2.5-flash. |
| SESSION_COOKIE_SECURE | No | false locally; set to true on HTTPS production. |

.env is ignored by Git. Never add it to GitHub, screenshots, issue reports, or logs. Production values are configured in Render's Environment dashboard, not by uploading .env.

## 6. Run locally and test configuration

With XAMPP MySQL running and the virtual environment active:

    flask --app run.py check-db
    flask --app run.py init-db
    python run.py

Open http://127.0.0.1:5000 and verify each part:

1. **Database**: check-db prints “MySQL connection OK.” If it fails, check XAMPP status, database name, user host/grants, port, and DATABASE_URL.
2. **Schema**: init-db prints “Database tables created successfully.” In phpMyAdmin, confirm the six tables exist.
3. **Authentication and sessions**: register a test account, sign out, sign back in, then visit /dashboard.
4. **Analysis and data isolation**: submit a job description of 100–12,000 characters and skills such as Python, SQL. Confirm match, gap and score are displayed and saved. Create a second test account and confirm it cannot see the first account's analysis URL.
5. **Progress**: change a missing skill to Learning and then Completed; refresh the page and dashboard to verify it persists.
6. **Fallback AI**: with GEMINI_API_KEY blank, generate a roadmap and interview practice. Confirm each is labeled as rule-based.
7. **Gemini, if configured**: set a valid key, restart the app, generate both items, and confirm the page labels output as Gemini. If the key is invalid, quota is exhausted, or service is unavailable, the request should log a safe diagnostic server-side and show labeled fallback output.
8. **Validation/CSRF**: submit an empty or short description and confirm validation; a POST without a CSRF token should be rejected.

## 7. GitHub repository requirements

The app does not publish or push anything automatically. Before deployment, manually:

1. Review the source and run git status --short; ensure .env, .venv, caches, credentials, and database files are absent.
2. Initialize a Git repository if needed with git init.
3. Commit the source and documentation. Create a public repository on GitHub and push your branch using the commands GitHub displays for that repository; do not paste credentials into source files.
4. Keep exactly one branch in the final repository (for example main) and remove other branches only if that is your intended repository policy.
5. Check repository size in GitHub or with git count-objects -vH; the requirement is under 10 MB. The application source should remain small; do not commit environments, generated databases, caches, or large media.
6. Confirm GitHub's repository visibility is **Public** before connecting Render.

Example first push once you have created the GitHub repository (replace the URL with your own):

    git init
    git add .
    git status --short
    git commit -m "Build PlacementPilot AI"
    git branch -M main
    git remote add origin YOUR_GITHUB_REPOSITORY_URL
    git push -u origin main

If the repository already has Git history, do not re-run git init; inspect its remotes and branches first.

## 8. Hosted MySQL for production

1. Select and create a hosted MySQL service with a network endpoint accessible to Render. Enable TLS/SSL if offered and follow that provider's connection instructions.
2. Create a production database and a dedicated application user. Grant only the privileges needed for the app and initial table creation. Do not reuse local XAMPP credentials.
3. Copy the provider-issued host, port, database name, username, and password into a SQLAlchemy URL using the mysql+pymysql:// driver prefix. Preserve any provider-required TLS query options and URL-encode reserved password characters.
4. Run one initial schema initialization using the Render start command below, then verify the tables from the database provider's dashboard. Restrict network access to Render's outbound addresses if the provider and your plan support it. Never expose a database publicly without provider-supported access controls.
5. Keep a backup and plan explicit migrations before changing an already deployed schema. This project currently provides create_all, not Alembic migrations.

Do not configure Render to use the local XAMPP database. A service running on your computer is not a production database endpoint.

## 9. Render deployment

1. Sign in to Render and connect your GitHub account when prompted. Select the public PlacementPilot repository and create a **Web Service**.
2. Choose the Python 3 runtime. The repository's .python-version file pins Python 3.12.10; Render also supports selecting an exact version with its PYTHON_VERSION environment variable. If Render asks for a branch, select the single branch (usually main). See [Render's Python version instructions](https://render.com/docs/python-version).
3. Configure:
   - **Build Command:** pip install -r requirements.txt
   - **Start Command:** flask --app run.py init-db && gunicorn --workers 2 --bind 0.0.0.0:$PORT run:app
   - **Health Check Path:** /healthz
4. In the service's Environment page, set:
   - SECRET_KEY = a new production-only random string generated with python -c "import secrets; print(secrets.token_urlsafe(48))"
   - DATABASE_URL = your hosted MySQL URL, using mysql+pymysql:// and the provider's production credentials/options
   - SESSION_COOKIE_SECURE = true
   - GEMINI_API_KEY = your key if enabling Gemini (otherwise leave unset/empty)
   - GEMINI_MODEL = gemini-2.5-flash or an available model for your account
5. Deploy. Inspect Render build and runtime logs. A successful start must complete init-db and Gunicorn must bind to Render's PORT. Render's [Flask deployment guide](https://render.com/docs/deploy-flask) covers the Python web service setup; [environment variable documentation](https://render.com/docs/configure-environment-variables) covers dashboard configuration.
6. Open the generated https://YOUR-SERVICE.onrender.com URL and /healthz. Confirm the health response reports both application and database available. Register a test account, analyze a test job, mark progress, and generate roadmap/interview output. Verify persistence after a page reload and confirm the source labels match whether a valid Gemini key is configured.
7. Set a custom domain only if desired, configure its DNS using Render's instructions, and keep HTTPS enabled. Do not include production secrets in GitHub.

For future deployments, the start command runs the idempotent table creation on service startup. It does not alter existing table columns. Introduce and run reviewed migrations before deploying model changes to a database with existing data.

## 10. Manual tasks still required for a public deployment

- Install/start local XAMPP MySQL and create a local database/user, if local testing is needed.
- Generate and store unique local and production SECRET_KEY values.
- Obtain a Gemini key only if AI-generated content is desired; check Google account access and quotas.
- Provision a separate hosted production MySQL database and set access controls.
- Create/review a public GitHub repository, ensure one branch and under 10 MB, then push manually.
- Create/configure the Render Web Service and its environment variables.
- Complete the local and deployed workflow checks above. No external accounts, credentials, database, GitHub repository, or Render service are created by this source tree.
