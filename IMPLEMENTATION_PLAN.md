# AI-Powered Personalized Learning System - Implementation Plan

## Architecture

- `frontend/`: React 18, TypeScript, Vite, Tailwind CSS, Lucide, Recharts, and reusable shadcn-style components.
- `backend/`: FastAPI REST API organized by domain routers and service layers.
- `backend/app/models/`: SQLAlchemy models shared by SQLite and PostgreSQL.
- `backend/app/services/`: authentication, assessment, adaptive learning, AI, gamification, analytics, and eligibility logic.
- `backend/app/schemas/`: Pydantic request and response contracts.
- `backend/app/core/`: configuration, database, security, and application settings.
- `backend/tests/`: API and service tests.
- `design-system/`: persisted product-wide visual direction.

## Phase Sequence

1. **Foundation - Complete**
   - Create both applications, environment templates, health endpoints, database bootstrap, and seed command.
   - Add a minimal responsive application shell with public and dashboard navigation.
2. **Authentication - Complete**
   - Implement registration, login, logout, JWT access tokens, profile/password management, and role authorization.
   - Implemented student registration/login, secure cookie sessions, CSRF checks, profile/password management, and first-admin provisioning.
3. **Diagnostic Assessment - Complete**
   - Add a seeded programming fundamentals question bank, authenticated timed assessment sessions, persistent answers, server-side scoring and classification, and topic performance analysis.
   - Add responsive assessment, result, and dashboard experiences with resume support and backend-enforced expiration and ownership.
4. **Adaptive Learning - Complete**
   - Seed a content-backed Python curriculum with explicit lesson prerequisites and practice objectives.
   - Generate versioned, explainable learning paths from real assessment results, topic proficiency, repeated performance, prerequisites, and lesson completion.
   - Add authenticated student APIs, administrator-configurable thresholds, progress/history persistence, and a data-backed roadmap dashboard.
5. **Learning and Topic Assessments**
   - Add topic quizzes with immediate feedback and repeated-attempt protection, plus lesson bookmarks.
6. **AI Chat Buddy**
   - Add conversation persistence and a provider-agnostic AI service with database-backed learner context.
7. **Gamification**
   - Add deduplicated XP, streaks, badges, challenges, and live leaderboard rankings.
8. **Analytics**
   - Add actual database-backed progress charts, heatmaps, strongest/weakest topics, and historical trends.
9. **Feedback and Internships**
   - Add ratings/suggestions and configurable eligibility plus recorded applications.
10. **Administration**
    - Add protected course, lesson, question, feedback, student, and internship management.
11. **Quality and Delivery**
    - Complete integration/security tests, accessibility checks, deployment configuration, and final documentation.

## Cross-Cutting Rules

- Student private records are always filtered by authenticated user ID.
- API keys remain in environment variables.
- AI calls fail gracefully and never fabricate learner data.
- Assessment submissions are evaluated server-side and are idempotent.
- SQLite is used locally; SQLAlchemy and Pydantic models remain PostgreSQL-compatible.
- Frontend state uses real API calls, loading/empty/error states, and protected routes.
