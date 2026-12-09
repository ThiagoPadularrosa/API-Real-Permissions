# Security Rules

## Credentials

- **Never hardcode credentials. Always use environment variables.**
  - Database URLs, API keys, secrets, passwords, tokens → `.env` only
  - Use `pydantic-settings` / `Settings` class to access them
  - `.env` is gitignored; `.env.example` documents required variables

## Authentication & Authorization

- Authentication ≠ Authorization — separate checks in code
- Deny by default — explicit allow only
- Enforce ownership on every operation (read, write, delete)
- No admin bypass shortcuts — define explicit admin permissions
- Session cookies: Secure, HttpOnly, SameSite=Lax (or Strict)

## Data Protection

- Parameterized queries only — no string concatenation
- No secrets in logs, error responses, or screenshots
- Argon2 for password hashing
- Fictional seed data only — no real PII

## Validation & Errors

- Validate all client input (path, query, body)
- Predictable error responses: 400, 401, 403, 404, 409, 500
- No stack traces or internal details to clients

## Audit Logging

- Log auth failures, authz denials, cross-user attempts, admin actions
- No passwords, tokens, or sensitive data in logs