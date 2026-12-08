# PlacementPilot AI

**An AI-powered campus placement preparation platform that helps students identify skill gaps, build personalized learning plans, track preparation progress, and practice job-specific interviews.**

## Overview

Preparing for campus placements can be challenging when students don't know exactly what skills employers expect or where they should focus their learning efforts.

**PlacementPilot AI** addresses this problem by allowing students to analyze job descriptions, compare required skills with their existing knowledge, calculate a job-readiness score, and create a structured preparation plan.

The platform uses Google Gemini to generate personalized learning roadmaps and interview questions. If Gemini is unavailable or not configured, the application automatically uses clearly labeled rule-based alternatives.

## Key Features

- **User Authentication:** Student registration, login, logout, password hashing, and CSRF protection.
- **Personalized Dashboard:** View job analyses, average readiness score, saved skills, recent roles, and learning progress.
- **Job Description Analyzer:** Extract supported technical skills, qualifications, and experience-related phrases from job descriptions.
- **Skill Gap Analysis:** Compare existing skills against detected job requirements to identify matched and missing skills.
- **Job Readiness Score:** Calculate a transparent percentage based on detected skills and skill overlap.
- **AI Learning Roadmap:** Generate personalized learning recommendations using Google Gemini.
- **Interview Preparation:** Generate role-specific interview questions and preparation content.
- **Progress Tracking:** Track individual skills using three states: To Learn, Learning, and Completed.
- **Fallback Support:** Use deterministic rule-based content when Gemini is unavailable.
- **Responsive Interface:** Bootstrap-based interface designed for desktop and mobile devices.

## How It Works

1. **Create an account:** Register and access your personal dashboard.
2. **Enter a job description:** Paste the job description for the role you want to prepare for.
3. **Add your existing skills:** Provide the skills you currently know.
4. **Analyze skill gaps:** PlacementPilot identifies supported job requirements and compares them with your skills.
5. **Review your readiness:** View matched skills, missing skills, and the calculated readiness score.
6. **Generate a preparation plan:** Get a learning roadmap and role-specific interview preparation.
7. **Track your progress:** Update skill statuses as you continue learning.

## Readiness Score Calculation

PlacementPilot uses a transparent skills-overlap formula:

**Readiness Score = (Matched Detected Skills / Total Detected Skills) × 100**

The result is rounded to the nearest whole number.

For example, if a job description contains 10 detected skills and a student matches 6 of them, the readiness score is 60%.

This score measures skill overlap only. It does not predict hiring probability, interview performance, or actual proficiency.

## Technology Stack

| Category          | Technologies                     |
| ----------------- | -------------------------------- |
| Language          | Python 3.12                      |
| Backend           | Flask                            |
| ORM               | Flask-SQLAlchemy                 |
| Authentication    | Flask-Login                      |
| Forms and CSRF    | Flask-WTF                        |
| Rate Limiting     | Flask-Limiter                    |
| Frontend          | HTML, CSS, JavaScript, Bootstrap |
| Database          | SQLite, PostgreSQL               |
| PostgreSQL Driver | Psycopg 3                        |
| AI Integration    | Google Gemini API                |
| Production Server | Gunicorn                         |
| Hosting           | Render                           |
| Hosted Database   | Neon PostgreSQL                  |

## Project Architecture

The application follows Flask's application factory pattern and separates routes, services, templates, and static assets.

```text
PlacementPilot-AI/
│
├── app/
│   ├── routes/
│   ├── services/
│   ├── templates/
│   ├── static/
│   └── __init__.py
│
├── instance/
├── tests/
├── .env.example
├── .gitignore
├── config.py
├── run.py
├── requirements.txt
├── MANUAL_SETUP.md
├── DEPLOYMENT.md
└── README.md
```

The database contains six main tables:

- `user`
- `job_analysis`
- `student_skill`
- `learning_roadmap`
- `interview_prep`
- `skill_progress`

User-specific records are associated with their respective accounts.

## Installation and Local Setup

### Prerequisites

- Python 3.12
- Git
- A Google Gemini API key (optional)
- A Neon account if you want to use hosted PostgreSQL locally

### 1. Clone the repository

```bash
git clone https://github.com/daredevil0005/PlacementPilot-AI.git
cd PlacementPilot-AI
```

### 2. Create a virtual environment

```powershell
py -3.12 -m venv .venv
```

### 3. Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Configure the required application settings and optionally provide your Gemini API key.

**Never commit your `.env` file or expose API keys, database credentials, or production secrets.**

### 6. Initialize the database

```bash
flask --app run.py check-db
flask --app run.py init-db
```

### 7. Start the application

```bash
python run.py
```

Open the application at:

```text
http://127.0.0.1:5000
```

For additional setup instructions, see [MANUAL_SETUP.md](MANUAL_SETUP.md).

## Database Configuration

PlacementPilot AI supports both SQLite and PostgreSQL through Flask-SQLAlchemy.

**Local development:** The application defaults to SQLite at:

```text
instance/placementpilot.db
```

**Production deployment:** PostgreSQL is supported through a Neon connection string supplied using the `DATABASE_URL` environment variable.

The application normalizes PostgreSQL connection URLs for Psycopg 3 while preserving SSL query parameters.

Local SQLite data and the hosted Neon database are separate. Existing local records are not automatically copied to Neon.

The `init-db` command creates missing tables; it does not migrate existing database schemas. Schema changes should be handled through an appropriate migration process.

## AI Integration

Google Gemini is used for generating:

- Personalized learning roadmaps.
- Job-specific interview questions.
- Interview preparation content.

AI requests are handled by the Flask backend. API credentials are not exposed in frontend code.

When Gemini is not configured or cannot provide a usable response, the application falls back to deterministic rule-based content. These responses are identified as fallback content rather than being presented as AI-generated results.

## Deployment

PlacementPilot AI is designed for deployment using **Render + Neon PostgreSQL**.

The production deployment requires:

- A GitHub repository.
- A Render Web Service.
- A Neon PostgreSQL database.
- Production environment variables and secrets.

### Render configuration

**Build Command**

```bash
pip install -r requirements.txt
```

**Start Command**

```bash
flask --app run.py init-db && gunicorn --workers 1 --bind 0.0.0.0:$PORT run:app
```

Configure the following environment variables in Render:

| Variable                | Purpose                                |
| ----------------------- | -------------------------------------- |
| `SECRET_KEY`            | Production session and security secret |
| `DATABASE_URL`          | Neon PostgreSQL connection string      |
| `SESSION_COOKIE_SECURE` | Set to `true` for HTTPS                |
| `GEMINI_API_KEY`        | Optional Gemini API key                |
| `GEMINI_MODEL`          | Optional Gemini model configuration    |

Use a separate, strong production `SECRET_KEY`. Never reuse or publish your local secrets.

For detailed instructions, database configuration, and deployment verification, see [DEPLOYMENT.md](DEPLOYMENT.md).

**Live Application:** Add your Render deployment URL here after deployment.

## Security Considerations

The application includes several security measures:

- Password hashing for stored user credentials.
- CSRF protection for supported forms.
- User-specific data access and ownership checks.
- Server-side API key handling.
- Input validation and length restrictions.
- Rate limiting for supported endpoints.
- Secure session cookie configuration for production.

## Assumptions and Limitations

- Skill extraction relies on a finite built-in catalog and may not recognize every skill or synonym.
- Qualification and experience extraction uses text patterns rather than advanced natural language understanding.
- Readiness scores measure detected skill overlap, not actual skill proficiency or hiring probability.
- Gemini-generated content depends on API availability and configuration.
- Rule-based fallback content is less personalized than Gemini-generated content.
- Default in-memory rate-limit storage resets when the application restarts and is not shared between multiple service instances.
- Database initialization does not automatically migrate existing schemas.
- Bootstrap and Google Fonts are loaded from public CDNs.

## Screenshots

Screenshots of the application will be added here after deployment.

Suggested screenshots:

1. Login and Registration
2. Student Dashboard
3. Job Description Analysis
4. Skill Gap Analysis and Readiness Score
5. Personalized Learning Roadmap
6. Interview Preparation
7. Skill Progress Tracking

## Future Improvements

- Resume parsing and skill extraction.
- Support for more job roles and skill catalogs.
- Improved job description understanding.
- More detailed learning recommendations.
- Historical readiness tracking and analytics.
- Additional interview practice capabilities.

## Author

**Pratik Dabhane**

MCA Student | Python | AI | Cybersecurity Enthusiast

GitHub: [@daredevil0005](https://github.com/daredevil0005)

---

_PlacementPilot AI — Prepare smarter. Identify gaps. Build your future._
