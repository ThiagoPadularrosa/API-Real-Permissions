# Architecture Overview

## High-Level Architecture

```bash
┌─────────────────────────────────────────────────────────────────┐
│                        Client (HTTP)                            │
└─────────────────────────────┬───────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Application                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │   Auth      │  │   API       │  │   Core      │             │
│  │   Middleware│  │   Routes    │  │   Config    │             │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘             │
│         │                │                │                    │
│         ▼                ▼                ▼                    │
│  ┌─────────────────────────────────────────────────────┐       │
│  │                 Service Layer                        │       │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  │       │
│  │  │   User      │  │   Task      │  │   Auth      │  │       │
│  │  │   Service   │  │   Service   │  │   Service   │  │       │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  │       │
│  └─────────┼────────────────┼────────────────┼──────────┘       │
│            │                │                │                  │
│            ▼                ▼                ▼                  │
│  ┌─────────────────────────────────────────────────────┐       │
│  │              Data Access Layer                       │       │
│  │  ┌─────────────┐  ┌─────────────┐                  │       │
│  │  │   User      │  │   Task      │                  │       │
│  │  │   Repository│  │   Repository│                  │       │
│  │  └──────┬──────┘  └──────┬──────┘                  │       │
│  └─────────┼────────────────┼─────────────────────────┘       │
│            │                │                                  │
│            ▼                ▼                                  │
│  ┌─────────────────────────────────────────────────────┐       │
│  │              SQLAlchemy Async ORM                    │       │
│  └─────────────────────────────┬──────────────────────┘       │
└─────────────────────────────────┼──────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                    PostgreSQL Database                           │
└─────────────────────────────────────────────────────────────────┘
```

## Component Diagram

### Layers

| Layer            | Responsibility                                 | Location                                        |
| ---------------- | ---------------------------------------------- | ----------------------------------------------- |
| **API Routes**   | HTTP handling, request/response serialization  | `src/api/`                                      |
| **Dependencies** | Auth extraction, permission checks, DB session | `src/auth/dependencies.py`, `src/db/session.py` |
| **Services**     | Business logic, authorization enforcement      | `src/services/`                                 |
| **Repositories** | Data access patterns, queries                  | `src/repositories/`                             |
| **Models**       | SQLAlchemy ORM definitions                     | `src/models/`                                   |
| **Schemas**      | Pydantic validation/serialization              | `src/schemas/`                                  |
| **Core**         | Config, logging, exceptions                    | `src/core/`                                     |

## Data Models

### User

```python
class User(Base):
    __tablename__ = "users"
    id: int                    # PK, autoincrement
    email: str                 # Unique, indexed
    hashed_password: str       # Argon2 hash
    role: UserRole             # Enum: user | admin
    created_at: datetime       # Server default
```

### Task

```python
class Task(Base):
    __tablename__ = "tasks"
    id: int                    # PK, autoincrement
    title: str                 # Required, max 255
    description: str | None    # Optional
    status: TaskStatus         # Enum: pending   | in_progress | done
    owner_id: int              # FK → users.id, CASCADE delete, indexed
    created_at: datetime       # Server default
    updated_at: datetime       # Server default, onupdate
```

### Relationships

- `User.tasks` → Collection of owned tasks (one-to-many)
- `Task.owner` → Parent user (many-to-one)

## Authentication & Authorization Flow

```bash
Request
  │
  ▼
┌─────────────────────────────────────┐
│  Session Cookie Middleware          │
│  - Extract session_id from cookie   │
│  - Validate session in DB/cache     │
│  - Attach user to request.state     │
└────────────────┬────────────────────┘
                 │
        ┌────────┴────────┐
        ▼               ▼
   Authenticated    Unauthenticated
        │               │
        ▼               ▼
┌───────────────┐  401 Unauthorized
│ Authorization │
│ Dependency    │
│ - Check role  │
│ - Check ownership
│ - Log decision│
└───────┬───────┘
        │
   ┌────┴────┐
   ▼         ▼
Allowed   Denied
   │         │
   ▼         ▼
 Handler  403 Forbidden
```

### Permission Matrix

| Action       | User (Owner) | User (Other) | Admin   |
| ------------ | ------------ | ------------ | ------- |
| Create Task  | ✅           | N/A          | ✅      |
| List Tasks   | ✅ (own only)| ❌           | ✅ (all)|
| Read Task    | ✅           | ❌           | ✅      |
| Update Task  | ✅           | ❌           | ✅      |
| Delete Task  | ✅           | ❌           | ✅      |
| Manage Users | ❌           | ❌           | ✅      |

## Security Boundaries

```bash
┌────────────────────────────────────────────────────────────┐
│                      Trust Boundary                         │
├────────────────────────────────────────────────────────────┤
│  Client Input → Validation (Pydantic) → Sanitized Data    │
│                      │                                      │
│                      ▼                                      │
│  Authentication → Identity (User object)                   │
│                      │                                      │
│                      ▼                                      │
│  Authorization → Permission Decision (Allow/Deny)         │
│                      │                                      │
│                      ▼                                      │
│  Business Logic → Repository → Database                    │
│                      │                                      │
│                      ▼                                      │
│  Response ← Serialization (Pydantic) ← Domain Objects     │
└────────────────────────────────────────────────────────────┘
```

### Key Security Controls

| Control                      | Implementation                                            |
| ---------------------------- | --------------------------------------------------------- |
| **Input Validation**         | Pydantic schemas on all endpoints                         |
| **Authentication**           | Session cookies (HttpOnly, Secure, SameSite=Lax)          |
| **Authorization**            | Dependency injection per endpoint                         |
| **Ownership Enforcement**    | Repository queries filter by `owner_id = current_user.id` |
| **SQL Injection Prevention** | SQLAlchemy ORM (parameterized queries)                    |
| **Password Storage**         | Argon2id via `argon2-cffi`                                |
| **Secrets Management**       | `pydantic-settings` + `.env` (gitignored)                 |
| **Audit Logging**            | Structured JSON logs for authz decisions                  |

## API Endpoints

### Auth

| Method | Path           | Description     |
| ------ | -------------- | --------------- |
| POST   | `/auth/login`  | Create session  |
| POST   | `/auth/logout` | Destroy session |

### Tasks

| Method | Path          | Auth     | Description                   |
| ------ | ------------- | -------- | ----------------------------- |
| POST   | `/tasks`      | Required | Create task                   |
| GET    | `/tasks`      | Required | List own tasks                |
| GET    | `/tasks/{id}` | Required | Get task (ownership check)    |
| PATCH  | `/tasks/{id}` | Required | Update task (ownership check) |
| DELETE | `/tasks/{id}` | Required | Delete task (ownership check) |

### Admin

| Method | Path           | Auth  | Description    |
| ------ | -------------- | ----- | -------------- |
| GET    | `/admin/users` | Admin | List all users |
| GET    | `/admin/tasks` | Admin | List all tasks |

## Database Schema

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE tasks (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'in_progress', 'done')),
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_tasks_owner_id ON tasks(owner_id);
CREATE INDEX idx_users_email ON users(email);
```

## Configuration

All configuration via environment variables (`.env`):

| Variable                  | Description                     | Default       |
| ------------------------- | ------------------------------- | ------------- |
| `DATABASE_URL`            | PostgreSQL connection string    | Required      |
| `SESSION_SECRET_KEY`      | Session signing key (≥32 chars) | Required      |
| `SESSION_COOKIE_NAME`     | Cookie name                     | `session`     |
| `SESSION_COOKIE_SECURE`   | HTTPS only                      | `false` (dev) |
| `SESSION_COOKIE_HTTPONLY` | No JS access                    | `true`        |
| `SESSION_COOKIE_SAMESITE` | CSRF protection                 | `lax`         |
| `SESSION_MAX_AGE`         | Session TTL (seconds)           | `3600`        |
| `APP_HOST`                | Bind address                    | `127.0.0.1`   |
| `APP_PORT`                | Port                            | `8000`        |
| `APP_DEBUG`               | Debug mode                      | `false`       |
| `LOG_LEVEL`               | Log level                       | `INFO`        |
| `LOG_FORMAT`              | `json` or `console`             | `json`        |

## Deployment Considerations

### Development

- `docker-compose.yaml` for PostgreSQL
- `uv run uvicorn src.main:app --reload`
- `.env` from `.env.example`

### Production Checklist

- [ ] `SESSION_COOKIE_SECURE=true`
- [ ] `APP_DEBUG=false`
- [ ] `LOG_FORMAT=json`
- [ ] Strong `SESSION_SECRET_KEY` (rotate periodically)
- [ ] PostgreSQL with SSL/TLS
- [ ] Reverse proxy (nginx) with rate limiting
- [ ] Health check endpoint
- [ ] Database connection pooling tuned

## Testing Strategy

| Layer       | Tool               | Focus                                     |
| ----------- | ------------------ | ----------------------------------------- |
| Unit        | `pytest`           | Services, repositories, permissions logic |
| Integration | `pytest` + `httpx` | API endpoints, auth flow, ownership       |
| Security    | Custom tests       | IDOR, privilege escalation, validation    |
| Contract    | Schema validation  | Request/response shapes                   |

Test database: Separate PostgreSQL instance or transaction rollback per test.
