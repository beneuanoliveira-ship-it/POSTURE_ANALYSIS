# POSTURE_ANALYSIS — Foundation API

This is the first technical foundation slice. It is intentionally separate from the existing HTML prototypes.

## Included

- FastAPI application with liveness and database-readiness endpoints.
- PostgreSQL 16 local development service.
- SQLAlchemy entities for professionals, students, and shared assessments.
- Assessment modality and result-origin fields to preserve the distinction between postural/cardiorespiratory and measured/calculated/estimated results.
- Environment-based configuration and a local Docker Compose setup.

## Not included yet

- Authentication, authorization, organizations, or team membership.
- Student or assessment CRUD endpoints.
- Scientific VO2 equations or CPET processing.
- Postural anatomical landmark inference or validated measurements.
- Equipment import adapters.
- Production deployment, backups, retention policies, or privacy workflows.

The current entities are an initial schema proposal and must be reviewed before production use.

## Run locally

1. Copy `.env.example` to `.env`.
2. Set a unique local development password in `.env`.
3. Start the services:

   ```bash
   docker compose up --build
   ```

3. The API container applies the initial Alembic migration before starting.

4. Check the API:
   - `http://127.0.0.1:8000/`
   - `http://127.0.0.1:8000/api/v1/health/live`
   - `http://127.0.0.1:8000/api/v1/health/ready`
   - `http://127.0.0.1:8000/docs`

## Important

- Do not use real personal, health, or assessment data in this development environment.
- The Compose credentials are local-only defaults, not production secrets.
- Initial database migrations are included and applied automatically when the API container starts. Authentication, authorization, audit logging, backups, retention policies, and production security hardening are still required before operational use.
- This foundation does not alter the current GitHub Pages workflow or published dashboard.
