# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**api-real-permissions** - A FastAPI-based API for managing permissions. Currently in early setup phase with minimal structure.

- **Language**: Python 3.14+
- **Framework**: FastAPI 0.165+
- **Database**: PostgreSQL via psycopg + SQLAlchemy 2.1
- **Auth**: Argon2 for password hashing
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

```
src/
  main.py          # FastAPI app entry point (currently minimal)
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

## Environment

Copy `.env.example` to `.env` and configure:
- Database connection
- Secret keys
- Any other configuration

## Notes

- The project uses `uv` for package management (see `uv.lock`)
- Virtual environment is at `.venv/`
- Python 3.14+ required