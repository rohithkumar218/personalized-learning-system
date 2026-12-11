# AI-Powered Personalized Learning System

A full-stack adaptive learning platform built with React, TypeScript, FastAPI, SQLAlchemy, SQLite/PostgreSQL, and a provider-agnostic AI service.

## Project structure

- `frontend/`: React and Vite web application.
- `backend/`: FastAPI application, database models, schemas, services, and seed tooling.
- `design-system/`: persisted UI design tokens and implementation guidance.
- `IMPLEMENTATION_PLAN.md`: architecture and phase plan.

## Prerequisites

- Node.js 20+
- Python 3.12+

## Setup

```powershell
Copy-Item .env.example .env
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. API documentation is available at `http://localhost:8000/docs`.

The seed command creates an initial data directory and idempotently seeds the Python diagnostic question bank and the seven-topic, 21-lesson adaptive curriculum, including lesson prerequisites and the default adaptive policy. Without an LLM API key, AI endpoints remain available but return a clearly documented configuration error rather than pretending to generate a response.

## Authentication

Student accounts are created at `/register`. A registration creates a student user and profile, signs the learner in, and takes them to the initial assessment entry page. Login and profile management are available at `/login` and `/profile`.

Authentication uses JWTs in HttpOnly cookies and an in-memory frontend CSRF token paired with a SameSite CSRF cookie. No access token is stored in browser local storage. For HTTPS deployments, set `COOKIE_SECURE=true` and provide a random `JWT_SECRET_KEY` of at least 32 characters. CORS origins should list only trusted frontend origins.

Authenticated password changes are available in profile settings. A forgot-password email/reset flow is not enabled yet because no transactional email provider is configured.

To provision the first administrator, set `SEED_ADMIN_EMAIL` and `SEED_ADMIN_PASSWORD` in the root `.env`, then run once from the backend directory:

```powershell
.\.venv\Scripts\python.exe -m app.create_admin
```

The command refuses to promote existing student accounts and refuses to create another admin once one exists. New public registrations are always students.

Authentication endpoints: `GET /auth/csrf`, `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`, `GET /auth/profile`, `PATCH /auth/profile`, `POST /auth/password`, and role-protected `GET /auth/admin/summary`.

Initial assessment endpoints are authenticated student-only routes: `GET /assessments/initial/status`, `POST /assessments/initial/start`, `GET /assessments/sessions/{session_id}`, `PUT /assessments/sessions/{session_id}/answers/{question_id}`, `POST /assessments/sessions/{session_id}/submit`, `GET /assessments/results/latest`, `GET /assessments/results/{result_id}`, `GET /assessments/history`, and `GET /assessments/topics/performance`.

## Adaptive learning

The adaptive engine is transparent and rule-based; it does not claim to use a trained machine-learning model. It reads a learner's latest scored assessment, recent topic scores, prerequisites, and completed lessons to create a versioned, personalized roadmap. Repeated scores at or below the needs-improvement threshold increase that topic's priority. Completing a lesson recalculates the path while retaining older path versions and progress events.

Default topic bands are needs improvement (0–40%), developing (>40–70%), proficient (>70–85%), and strong (>85%). Students are authenticated and scoped to their own data. An administrator can configure the band boundaries and repeat-performance window using `PATCH /adaptive/policy`; the endpoint also requires CSRF validation.

Adaptive endpoints: `GET /adaptive/paths/current`, `POST /adaptive/paths/generate`, `POST /adaptive/paths/refresh`, `GET /adaptive/topics/recommendations`, `GET /adaptive/proficiency`, `PATCH /adaptive/lessons/{lesson_slug}/progress`, and `GET /adaptive/history`. The administrator-only policy endpoint is `PATCH /adaptive/policy`.

## Courses and topic assessments

The public course catalog is available at `/courses` and `GET /learning/catalog`. Signed-in students can follow their personalized course roadmap at `/learning`, open lessons at `/learning/lessons/{lesson_slug}`, save reading progress and bookmarks, submit lesson exercises, and track overall course progress. Lesson completion also refreshes the adaptive roadmap; prerequisites are enforced on the backend.

Topic checks can be started for a recommended topic at `POST /learning/topics/{topic_slug}/assessment/start`. Attempts support answer saving, refresh/resume, timed auto-submission, result review, and repeat attempts. Students can retrieve their attempt history at `GET /learning/topics/{topic_slug}/assessment/history`. All learning and assessment routes are authenticated and scoped to the current student; mutating routes also require CSRF validation.

Topic checks deliberately reuse the existing diagnostic assessment question bank, selecting a difficulty-appropriate subset for each attempt. They use separate repeatable attempt and answer records, so the one-time initial diagnostic session model remains unchanged. Topic proficiency updates only from scored assessment results; lesson completion updates learning progress but does not invent an assessment score.

## AI Chat Buddy

Students can open **Chat Buddy** from the dashboard or use **Ask AI** inside an accessible lesson. Chats are stored per authenticated student and are isolated from all other users. Conversations support follow-up messages, lesson-aware context, suggested questions, markdown answers, code blocks, copy controls, conversation clearing, and assistant feedback.

Chat Buddy uses an OpenAI-compatible chat-completions provider. Set `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_TIMEOUT_SECONDS`, and `CHAT_RATE_LIMIT_PER_MINUTE` in the root `.env`. Provider credentials are never exposed to the frontend. If no key is configured, the application remains usable and clearly reports that Chat Buddy is not configured.

Before provider generation, the backend retrieves only the authenticated student's current proficiency, topic scores, strong and weak topics, learning path, recent lesson progress, and the requested accessible lesson sections. The response style adapts to beginner, moderate, or advanced proficiency. The provider is instructed not to invent assessment or completion data and cannot execute code or modify proficiency.

Chat endpoints: `GET /chat/status`, `POST /chat/conversations`, `GET /chat/conversations`, `GET /chat/conversations/{conversation_id}`, `DELETE /chat/conversations/{conversation_id}`, `POST /chat/conversations/{conversation_id}/messages`, and `POST /chat/messages/{message_id}/feedback`. Student authentication and CSRF validation are required for mutations.

## Gamification

Phase 7 stores centrally seeded achievement and challenge definitions plus per-student XP transactions, streak state, activity dates, unlocks, challenge progress, and challenge-period assignments. XP comes only from backend-confirmed lesson completion, passed topic assessments, high/perfect scores, streaks, and completed challenges. Duplicate activity awards are prevented by unique `(user_id, source_type, source_key)` XP records.

Daily streaks use UTC dates. A consecutive UTC day increases the active streak once; a missed date resets it on the next qualifying activity. The longest streak is preserved. XP transaction and profile totals are updated in the same database transaction as supported activities.

Gamification endpoints: `GET /gamification/summary` and `GET /gamification/leaderboard?period=weekly|all_time`. Leaderboards expose only display name, XP, and rank—never email or profile secrets. Equal XP uses the same competition rank with the next rank reflecting position gaps.

## Student analytics

The analytics dashboard derives real progress views from assessment results, topic assessments, lesson progress, adaptive proficiency, XP, streak, achievement, and challenge records. It does not estimate learning time without reliable duration data or claim to use a predictive model.

Analytics endpoints: `GET /analytics/summary`, `GET /analytics/topics`, `GET /analytics/assessments`, `GET /analytics/weekly`, `GET /analytics/xp`, `GET /analytics/timeline`, and `GET /analytics/insights`. Every endpoint requires student authentication and queries only the authenticated student's records. Topic trends are shown only when at least two chronological scored observations exist.

## Student feedback

Students can submit optional feedback for studied lessons, participated courses, completed topic assessments, and the overall platform. Lesson and platform feedback support editing and deletion; course and assessment feedback is associated with actual database participation or an owned assessment attempt. Duplicate submissions are prevented by ownership and resource unique constraints.

Feedback endpoints: `GET /feedback/lesson/{lesson_slug}`, `POST /feedback/lesson/{lesson_slug}`, `PUT /feedback/lesson/{feedback_id}`, `GET /feedback/course/{course_slug}`, `POST /feedback/course/{course_slug}`, `PUT /feedback/course/{feedback_id}`, `POST /feedback/assessment/{attempt_id}`, `PUT /feedback/assessment/{feedback_id}`, `GET /feedback/platform`, `POST /feedback/platform`, `PUT /feedback/platform/{feedback_id}`, `GET /feedback/history`, `DELETE /feedback/{category}/{feedback_id}`, and `GET /feedback/aggregates`.

## Internship and career opportunities

Career discovery uses database-backed opportunities and student-derived career profiles. Matching combines required skills (60%), preferred skills (20%), and location/work-mode preferences (20%). The result is a transparent heuristic match score, not a hiring probability. Missing required skills are mapped to existing active lessons where a matching course topic exists.

Development environments seed clearly labelled sample opportunities. Real opportunities must be created by an administrator through the validated opportunity API. No external vacancy provider or application-status integration is claimed.

Career endpoints: `GET/PUT /career/profile`, `GET /career/opportunities`, `GET /career/opportunities/{opportunity_id}`, `PUT/DELETE /career/opportunities/{opportunity_id}/save`, `GET /career/saved`, `POST/PATCH /career/applications`, `GET /career/applications`, and admin-only `POST /career/admin/opportunities`. Opportunity and application mutations require authentication and CSRF validation.

## Administration

The administrator dashboard is available at `/admin` and is protected by both the frontend student role guard and backend `require_admin` authorization. It provides real platform metrics, student account management, course and lesson activity controls, assessment question controls, feedback moderation, internship controls, gamification/AI summaries, and paginated audit logs.

Administrator mutations require CSRF validation. Audit entries record the administrator identity, action, resource, result, optional sanitized details, and UTC timestamp. The audit endpoint never exposes passwords, tokens, API keys, or private chat messages.

Admin endpoints: `GET /admin/overview`, `GET/PATCH /admin/students`, `GET/PATCH /admin/courses`, `GET/PATCH /admin/lessons`, `GET/PATCH /admin/questions`, `GET/PATCH /admin/feedback`, `GET/PATCH /admin/internships`, `GET /admin/gamification`, `GET /admin/ai-monitoring`, and `GET /admin/audit`.

## Complete setup

```powershell
Copy-Item .env.example .env
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.seed
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Run backend tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Run frontend verification:

```powershell
cd frontend
npm run build
```

### Environment variables

- `DATABASE_URL`: SQLAlchemy database URL. SQLite is the default; PostgreSQL is supported.
- `JWT_SECRET_KEY`: random secret of at least 32 characters.
- `JWT_ALGORITHM`: JWT signing algorithm.
- `ACCESS_TOKEN_EXPIRE_MINUTES`: normal access-cookie lifetime.
- `COOKIE_SECURE`: set `true` behind HTTPS.
- `CORS_ORIGINS`: comma-separated trusted frontend origins.
- `LLM_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_TIMEOUT_SECONDS`: AI provider configuration.
- `CHAT_RATE_LIMIT_PER_MINUTE`: per-user chat send rate.
- `XP_*`: configurable XP reward amounts.
- `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD`: first-administrator provisioning credentials.
- `ENVIRONMENT`: use `development` or `test` for clearly labelled sample career opportunities.

### Production considerations

This project is implementation-complete and tested locally, but is not by itself production-ready. Before deployment:

- configure a PostgreSQL database and persistent backup strategy;
- replace the development JWT secret and rotate secrets through a managed secret store;
- enable HTTPS, secure cookies, trusted CORS origins, reverse-proxy headers, and rate limiting;
- configure and verify a real LLM provider API key, billing, timeout, and provider monitoring;
- configure transactional email or password recovery before advertising a forgot-password workflow;
- add centralized application logs, metrics, alerting, error tracing, and audit-log retention;
- replace SQLite-only local assumptions with migration tooling and a deployable database migration workflow;
- review active JWT revocation and session retention for the deployed infrastructure;
- verify external hosting, domain, privacy, accessibility, and data-retention requirements.
