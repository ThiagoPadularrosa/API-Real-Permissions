# CLAUDE.md

Project-specific instructions for Claude Code.

## Project Instructions

### Requirements & Specs

See [docs/requirements.md](docs/requirements.md) for the complete requirements and acceptance criteria.

## Project Overview

**api-real-permissions** - A FastAPI-based API for managing permissions. Currently in early setup phase with minimal structure.

- **Language**: Python 3.14+
- **Framework**: FastAPI 0.165+
- **Database**: PostgreSQL via psycopg + SQLAlchemy 2.1
- **Auth**: Argon2 for password hashing, session cookies
- **Migrations**: Alembic
- **Config**: pydantic-settings

## Commands

```bash
# Install dependencies (uses uv)
uv sync

# Run development server
uv run uvicorn src.main:app --reload

# Run tests (when added)
uv run pytest

# Run linting/type checking (when configured)
uv run ruff check .
uv run mypy .

# Database migrations
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "description"
```

## Project Structure

```bash
src/
  main.py          # FastAPI app entry point (currently minimal)
  core/
    config.py      # pydantic-settings configuration
  db/
    session.py     # SQLAlchemy async engine/session
  models/          # SQLAlchemy models (User, Task)
  schemas/         # Pydantic request/response schemas
  auth/            # Authentication & authorization
  api/             # API routes
```

## Dependencies (from pyproject.toml)

- **fastapi[standard]**: Web framework with all standard extras
- **uvicorn**: ASGI server
- **sqlalchemy**: ORM
- **psycopg[binary]**: PostgreSQL driver
- **alembic**: Database migrations
- **pydantic**: Data validation
- **pydantic-settings**: Settings management via .env
- **argon2-cffi**: Password hashing
