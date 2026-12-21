# API Real Permissions

A FastAPI-based API for managing tasks with proper authentication, authorization, input validation, and error handling as core design principles.

## Core Security Property

**An authenticated user must not be able to read or modify resources belonging to another user unless an explicitly defined permission allows it.**

This is demonstrable through automated tests (see Phase 7).

## Tech Stack

| Component  | Technology                                 |
| ---------- | ------------------------------------------ |
| Language   | Python 3.14+                               |
| Framework  | FastAPI 0.165+                             |
| Database   | PostgreSQL via psycopg + SQLAlchemy 2.1    |
| Auth       | Argon2id password hashing, session cookies |
| Migrations | Alembic                                    |
| Config     | pydantic-settings                          |
| Validation | Pydantic v2                                |
| Testing    | pytest, pytest-asyncio, httpx              |
| Linting    | ruff, mypy                                 |

## Project Structure

```bash
src/
  main.py              # FastAPI app entry point
  core/
    config.py          # pydantic-settings configuration
    logging.py         # Structured JSON logging with sensitive data redaction
    exceptions.py      # Global exception handlers (400, 401, 403, 404, 409, 500)
  db/
    session.py         # SQLAlchemy async engine/session, get_async_db dependency
  models/
    user.py            # User model (id, email, hashed_password, role, created_at)
    task.py            # Task model (id, title, description, status, owner_id, created_at, updated_at)
  schemas/
    pydantic_task.py   # TaskCreate, TaskUpdate, TaskResponse
    pydantic_auth.py   # LoginRequest, UserResponse
  auth/
    password.py        # Argon2 PasswordHasher wrapper
    session.py         # Session create/validate/destroy with HMAC-SHA256 token hashing
    dependencies.py    # get_current_user, require_admin, require_task_owner, require_user_owner
    permissions.py     # can_access, can_create, can_read, can_modify, can_delete
    auth_routes.py     # POST /auth/login, POST /auth/logout, GET /auth/me
  admin/
    admin_routes.py    # GET /admin/users, GET /admin/tasks
  tasks/
    task_routes.py     # CRUD endpoints with ownership enforcement

tests/
  conftest.py          # Test fixtures (DB, clients, users, tasks)
  test_auth.py         # Auth tests (login, logout, /auth/me, lockout)
  test_idor.py         # IDOR tests (cross-user access prevention)
  test_roles.py        # Role tests (user cannot access admin endpoints)
  test_escalation.py   # Privilege escalation tests
  test_validation.py   # Validation tests (malformed input rejected)
  test_errors.py       # Error shape tests (documented status + format)
  test_positive.py     # Positive CRUD tests
  test_admin.py        # Admin permission matrix tests

scripts/
  seed.py              # Seed script for fictional test data

docs/
  architecture.md      # Complete architecture with diagrams
  failure-modes.md     # Documented failure scenarios
  requirements.md      # Complete requirements and acceptance criteria
  NEXT_STEPS.md        # Implementation tracker

.env.example           # Documents required environment variables
.env.test              # Local environment variables for the tests
.env                   # Local environment variables (gitignored)
docker-compose.yaml    # PostgreSQL for dev (5433) and test (5434)
pyproject.toml         # Project dependencies and configuration
alembic/               # Database migrations
```

## Prerequisites

- Python 3.14+
- [uv](https://github.com/astral-sh/uv) package manager
- Docker & Docker Compose (for local PostgreSQL)

## Installation

```bash
# Clone the repository
cd "API Real Permissions"

# Install dependencies
uv sync

# Copy environment variables
cp .env.example .env
# Edit .env with your local values (DATABASE_URL, SESSION_SECRET_KEY, etc.)
```

## Environment Variables

| Variable                  | Description                     | Default       | Required |
| ------------------------- | ------------------------------- | ------------- | -------- |
| `DATABASE_URL`            | PostgreSQL connection string    | —             | Yes      |
| `SESSION_SECRET_KEY`      | Session signing key (≥32 chars) | —             | Yes      |
| `SESSION_COOKIE_NAME`     | Cookie name                     | `session`     | No       |
| `SESSION_COOKIE_SECURE`   | HTTPS only                      | `false` (dev) | No       |
| `SESSION_COOKIE_HTTPONLY` | No JS access                    | `true`        | No       |
| `SESSION_COOKIE_SAMESITE` | CSRF protection                 | `lax`         | No       |
| `SESSION_MAX_AGE`         | Session TTL (seconds)           | `3600`        | No       |
| `APP_HOST`                | Bind address                    | `127.0.0.1`   | No       |
| `APP_PORT`                | Port                            | `8000`        | No       |
| `APP_DEBUG`               | Debug mode                      | `false`       | No       |
| `LOG_LEVEL`               | Log level                       | `INFO`        | No       |
| `LOG_FORMAT`              | `json` or `console`             | `json`        | No       |

**Never hardcode credentials. Always use `.env`.** `.env` is gitignored; `.env.example` documents required variables.

## Database Setup

### Development

```bash
# Start PostgreSQL (port 5433)
docker-compose up -d postgres

# Run migrations
uv run alembic upgrade head

# (Optional) Seed fictional test data
uv run python scripts/seed.py
```

### Testing

```bash
# Start test PostgreSQL (port 5434)
docker-compose --env-file .env.test up -d postgres-test

# Export test environment variables
export $(cat .env.test | xargs)

# Run migrations against test DB
uv run alembic upgrade head
```

## Running the Server

```bash
# Development server with auto-reload
uv run uvicorn src.main:app --reload

# Production
uv run uvicorn src.main:app --host 0.0.0.0 --port 8000
```

## Running Tests

```bash
# All tests
uv run pytest

# With coverage
uv run pytest --cov=src

# Specific test file
uv run pytest tests/test_auth.py

# Specific test
uv run pytest tests/test_idor.py::test_cannot_read_other_users_task
```

## Linting & Type Checking

```bash
uv run ruff check .
uv run mypy .
```

## Database Migrations

```bash
# Create a new migration
uv run alembic revision --autogenerate -m "description"

# Apply migrations
uv run alembic upgrade head

# Rollback one migration
uv run alembic downgrade -1
```

## API Endpoints

### Authentication

| Method | Path           | Auth | Description                          |
| ------ | -------------- | ---- | ------------------------------------ |
| POST   | `/auth/login`  | No   | Create session (sets session cookie) |
| POST   | `/auth/logout` | Yes  | Destroy session                      |
| GET    | `/auth/me`     | Yes  | Get current user profile             |

### Tasks

| Method | Path          | Auth | Description                        |
| ------ | ------------- | ---- | ---------------------------------- |
| POST   | `/tasks`      | Yes  | Create task (owner = current user) |
| GET    | `/tasks`      | Yes  | List own tasks only                |
| GET    | `/tasks/{id}` | Yes  | Get task (ownership check)         |
| PATCH  | `/tasks/{id}` | Yes  | Update task (ownership check)      |
| DELETE | `/tasks/{id}` | Yes  | Delete task (ownership check)      |

### Admin

| Method | Path           | Auth  | Description    |
| ------ | -------------- | ----- | -------------- |
| GET    | `/admin/users` | Admin | List all users |
| GET    | `/admin/tasks` | Admin | List all tasks |

## Permission Matrix

| Action       | User (Owner)  | User (Other)  | Admin    |
| ------------ | ------------  | ------------  | -------  |
| Create Task  | ✅            | N/A           | ✅       |
| List Tasks   | ✅ (own only) | ❌            | ✅ (all) |
| Read Task    | ✅            | ❌            | ✅       |
| Update Task  | ✅            | ❌            | ✅       |
| Delete Task  | ✅            | ❌            | ✅       |
| Manage Users | ❌            | ❌            | ✅       |

All permissions are explicit — there is no wildcard admin bypass.

## Error Responses

All errors return a consistent JSON shape:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "path": "/endpoint/path"
  }
}
```

| Status | Error Code              | Description                               |
| ------ | ----------------------- | ----------------------------------------- |
| 400    | `BAD_REQUEST`           | Invalid request body or parameters        |
| 401    | `UNAUTHORIZED`          | Missing or invalid session                |
| 403    | `FORBIDDEN`             | Permission denied                         |
| 404    | `NOT_FOUND`             | Resource not found                        |
| 409    | `CONFLICT`              | Resource conflict (e.g., duplicate email) |
| 422    | `VALIDATION_ERROR`      | Pydantic validation failure               |
| 500    | `INTERNAL_SERVER_ERROR` | Unexpected server error                   |

Validation errors (422) include a `details` array with field-level error information.

## Security Controls

| Control                  | Implementation                                            |
| ------------------------ | --------------------------------------------------------- |
| Input Validation         | Pydantic schemas on all endpoints                         |
| Authentication           | Session cookies (HttpOnly, Secure, SameSite=Lax)          |
| Authorization            | Dependency injection per endpoint                         |
| Ownership Enforcement    | Repository queries filter by `owner_id = current_user.id` |
| SQL Injection Prevention | SQLAlchemy ORM (parameterized queries)                    |
| Password Storage         | Argon2id via `argon2-cffi`                                |
| Secrets Management       | `pydantic-settings` + `.env` (gitignored)                 |
| Audit Logging            | Structured JSON logs for auth decisions                   |
| Sensitive Data Redaction | Passwords, tokens, secrets masked in logs                 |
| Soft Deletes             | `deleted_at` on models                                    |

## Test Coverage

| Test Suite           | Focus                                    |
| -------------------- | ---------------------------------------- |
| `test_auth.py`       | Login, logout, /auth/me, account lockout |
| `test_idor.py`       | Cross-user access prevention (IDOR)      |
| `test_roles.py`      | User cannot access admin endpoints       |
| `test_escalation.py` | Privilege escalation prevention          |
| `test_validation.py` | Malformed input rejected (422)           |
| `test_errors.py`     | Documented error status codes and shapes |
| `test_positive.py`   | User can CRUD own tasks                  |
| `test_admin.py`      | Admin permissions match matrix           |

## Production Checklist

- [ ] `SESSION_COOKIE_SECURE=true`
- [ ] `APP_DEBUG=false`
- [ ] `LOG_FORMAT=json`
- [ ] Strong `SESSION_SECRET_KEY` (rotate periodically)
- [ ] PostgreSQL with SSL/TLS
- [ ] Reverse proxy (nginx) with rate limiting
- [ ] Health check endpoint
- [ ] Database connection pooling tuned

## License

Private project — all rights reserved.
