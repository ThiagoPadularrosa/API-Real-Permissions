# Design Decisions

This document records the key architectural and security decisions made during the development of **API Real Permissions**, along with the rationale and alternatives considered.

## 1. Language & Framework: Python / FastAPI

**Decision:** Use Python 3.14+ with FastAPI 0.165+.

**Rationale:**

- FastAPI provides automatic OpenAPI/Swagger documentation, Pydantic v2 validation, and native async/await support.
- The team has existing Python expertise, reducing ramp-up time.
- FastAPI's dependency injection system is well-suited for auth/authz dependencies (session extraction, permission checks).

**Alternatives considered:**

- **Go**: Strong performance and static typing, but the team lacks Go experience and FastAPI's developer ergonomics (auto-docs, dependency injection) were preferred.
- **Django**: Too heavyweight for this scope; includes ORM, admin, and templating that are not needed.

---

## 2. Authentication: Session Cookies (Not JWT)

**Decision:** Use server-side session cookies (HttpOnly, Secure, SameSite=Lax) instead of JWT or API keys.

**Rationale:**

- Sessions can be invalidated immediately on logout or suspicious activity (JWTs are stateless and hard to revoke).
- Cookies are automatically sent by browsers; no need to manage token storage in localStorage/sessionStorage (XSS risk).
- HttpOnly + Secure + SameSite=Lax provides defense against XSS and CSRF.
- Server-side validation means session data never leaves the server.

**Alternatives considered:**

- **JWT**: Stateless and scalable, but revocation requires a blocklist (defeating the purpose). Token theft is permanent until expiration.
- **API Keys**: Suitable for machine-to-machine, but poor UX for browser-based clients and no built-in expiration/rotation.

---

## 3. Password Hashing: Argon2id

**Decision:** Use Argon2id via `argon2-cffi` for password hashing.

**Rationale:**

- Argon2id won the Password Hashing Competition and is resistant to GPU/ASIC cracking attacks.
- Configurable memory, time, and parallelism parameters allow tuning for hardware.
- Recommended by OWASP and NIST for password storage.

**Alternatives considered:**

- **bcrypt**: Well-established but limited to 72-byte password input and less memory-hard than Argon2.
- **PBKDF2**: NIST-approved but less resistant to GPU attacks than Argon2.
- **scrypt**: Memory-hard but older and less widely vetted than Argon2.

---

## 4. Session Token Storage: HMAC-SHA256 Hashed

**Decision:** Session tokens are hashed with HMAC-SHA256 before being stored in the database.

**Rationale:**

- If the database is compromised, attackers cannot use stolen session tokens directly—they would need to break the HMAC key first.
- The raw token is only ever sent to the client (in the cookie) and compared as a hash in the database.
- The HMAC key comes from `SESSION_SECRET_KEY` via environment variables (never hardcoded).

---

## 5. Authorization: Explicit Permission Matrix (No Wildcard Admin Bypass)

**Decision:** Every admin action is a named, explicit function. No wildcard `is_admin` bypass.

**Rationale:**

- The central security property is: "An authenticated user must not be able to read or modify resources belonging to another user unless an explicitly defined permission allows it."
- Wildcard admin bypasses make it impossible to audit what an admin can actually do.
- Explicit permissions (`can_view_all_tasks`, `can_manage_users`, etc.) are easy to test, audit, and extend.

**Alternatives considered:**

- **RBAC with wildcard admin**: Simpler to implement but violates the explicit-permission principle and is harder to audit.
- **ABAC (Attribute-Based Access Control)**: More flexible but over-engineered for this scope; explicit functions are sufficient.

---

## 6. Ownership Enforcement: Repository-Level Filtering

**Decision:** All data access queries filter by `owner_id = current_user.id` at the repository/dependency layer.

**Rationale:**

- Ownership checks happen before business logic, ensuring no code path can accidentally expose another user's data.
- The `require_task_owner` dependency centralizes this logic for all task endpoints.
- Admin endpoints bypass ownership checks intentionally (documented in the permission matrix).

---

## 7. Database: Async SQLAlchemy 2.0 with PostgreSQL

**Decision:** Use SQLAlchemy 2.0 async ORM with PostgreSQL via the `psycopg` driver.

**Rationale:**

- Async/await throughout the stack (FastAPI endpoints → service layer → database) avoids blocking the event loop.
- SQLAlchemy 2.0 has a modern, unified query API and strong typing.
- PostgreSQL provides robust ACID transactions, JSON support, and excellent tooling.
- `psycopg` is a mature, well-maintained PostgreSQL driver for Python.

**Alternatives considered:**

- **Databases/asyncpg**: Good performance but PostgreSQL-only and less ORM integration than SQLAlchemy.
- **Tortoise ORM**: Simpler but less mature and less feature-complete than SQLAlchemy.
- **Raw SQL + psycopg**: More control but loses ORM benefits (migrations, relationships, type safety).

---

## 8. Migrations: Alembic

**Decision:** Use Alembic for database migrations with async environment configuration.

**Rationale:**

- Alembic is the standard migration tool for SQLAlchemy.
- Supports autogeneration from SQLAlchemy models.
- Async environment configuration works with the async engine/session pattern.

---

## 9. Configuration: pydantic-settings with .env

**Decision:** Use `pydantic-settings` (`Settings` class) with environment variables loaded from `.env`.

**Rationale:**

- Environment variables follow the 12-factor app methodology.
- `pydantic-settings` provides validation (e.g., `SecretStr`, `PostgresDsn`, `min_length=32` on secret keys).
- `.env` is gitignored; `.env.example` documents required variables without exposing real values.
- Never hardcode credentials in source code.

**Security rule:** Database URLs, API keys, secrets, passwords, and tokens must always be in `.env`, never in source code.

---

## 10. Validation: Pydantic v2 Schemas

**Decision:** Use Pydantic v2 for all request/response validation.

**Rationale:**

- Pydantic v2 is fast (Rust core), has excellent error messages, and integrates natively with FastAPI.
- Request schemas (`TaskCreate`, `LoginRequest`) validate incoming data before it reaches business logic.
- Response schemas (`TaskResponse`, `UserResponse`) control what data is exposed to clients (e.g., never return `hashed_password`).
- Field-level constraints (`min_length`, `max_length`, `EmailStr`, enums) prevent invalid data at the boundary.

---

## 11. Error Handling: Consistent JSON Shape

**Decision:** All errors return a consistent JSON structure:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "path": "/endpoint/path"
  }
}
```

**Rationale:**

- Clients can parse errors predictably regardless of endpoint.
- Error codes are stable strings (not just HTTP status codes), enabling i18n and programmatic handling.
- Stack traces and internal details are never leaked to clients (500 handler returns a generic message).
- Validation errors (422) include a `details` array with field-level errors.

---

## 12. Audit Logging: Structured JSON with Sensitive Data Redaction

**Decision:** Use structured JSON logging with automatic redaction of sensitive keys.

**Rationale:**

- JSON logs are machine-parseable for log aggregation (ELK, Splunk, CloudWatch).
- `SENSITIVE_KEYS` set (`password`, `token`, `secret`, `cookie`, `authorization`, etc.) ensures secrets never appear in logs.
- Auth failures, authz denials, cross-user attempts, and admin actions are logged with context (user ID, resource ID, IP address).
- Log level: `DEBUG` for high-volume reads, `INFO` for writes, `WARNING` for failures, `ERROR` for exceptions.

**Log events tracked:**

- `auth.login.success`, `auth.login.failed`
- `auth.logout`
- `authz.denied` (cross-user access attempts)
- `admin.users_listed`, `admin.tasks_listed`
- `task.created`, `task.read`, `task.updated`, `task.deleted`

---

## 13. Soft Deletes: `deleted_at` Column

**Decision:** Models use soft deletes (`deleted_at` timestamp) instead of hard deletion.

**Rationale:**

- Deleted records can be audited or recovered.
- Foreign key integrity is maintained (no orphaned references).
- Analytics and reporting can include historical data.

**Note:** The `tasks` table has `deleted_at` but the current implementation uses hard delete via SQLAlchemy `session.delete()`. This is a known gap for future work.

---

## 14. No Registration Endpoint

**Decision:** There is no `/auth/register` endpoint. Test users are created via the seed script (`scripts/seed.py`).

**Rationale:**

- The API is designed for a controlled set of users (not public registration).
- Registration would require email verification, password reset, and account activation flows—out of scope for this phase.
- Test data is fictional and created for automated testing (Alice, Bob, Admin with known credentials).

**Alternatives considered:**

- **Public registration**: Would require email verification, rate limiting, and abuse prevention. Deferred to a future phase.

---

## 15. Testing Strategy

**Decision:** Separate test database on port 5434, transaction rollback per test, fixtures for users/tasks/clients.

**Rationale:**

- Tests run against a real PostgreSQL instance (not SQLite) to catch database-specific issues early.
- Transaction rollback after each test ensures test isolation without dropping/recreating tables.
- `asyncio_mode = "auto"` and `asyncio_default_fixture_loop_scope = "function"` simplify async test writing.

**Test suites (9 total):**

1. Fixtures (DB, clients, users, tasks)
2. Auth tests (login, logout, /auth/me, lockout)
3. IDOR tests (cross-user access prevention)
4. Role tests (user cannot access admin endpoints)
5. Privilege escalation tests
6. Validation tests (malformed input rejected)
7. Error shape tests (documented status + format)
8. Positive CRUD tests
9. Admin permission matrix tests

---

## 16. API Versioning

**Decision:** No API versioning in the URL path (e.g., no `/api/v1/`).

**Rationale:**

- The API is in early development with breaking changes expected.
- Versioning adds complexity (multiple versions to maintain, deprecation policies).
- Can be added later when the API stabilizes and external clients depend on it.

---

## 17. Admin Endpoints: Separate Router

**Decision:** Admin endpoints (`/admin/users`, `/admin/tasks`) are in a separate `src/admin/admin_routes.py` router with a global `require_admin` dependency.

**Rationale:**

- Clear separation of concerns: admin operations vs. user operations.
- Global dependency on the router ensures all admin endpoints require admin role without repeating `Depends(require_admin)`.
- Easier to apply admin-specific middleware or rate limiting in the future.

---

## Known Gaps / Future Work

| Area               | Gap                                                | Planned Phase |
| ------------------ | -------------------------------------------------- | ------------- |
| Soft deletes       | `deleted_at` column exists but hard delete is used | Future        |
| Rate limiting      | No rate limiting on login endpoints                | Future        |
| API versioning     | No `/api/v1/` prefix                               | Future        |
| Registration       | No `/auth/register` endpoint                       | Future        |
| Password reset     | No forgot/reset password flow                      | Future        |
| Email verification | No email verification on registration              | Future        |
| Refresh tokens     | Session-only, no refresh token rotation            | Future        |
