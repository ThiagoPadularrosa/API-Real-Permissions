# Requirements --- API con permisos reales

## 1. Project overview

**Project:** API con permisos reales\
**Brief:** BRIEF_02 --- Backend seguro\
**Level:** Intermediate\
**Estimated duration:** 1--2 weeks\
**Domain:** Cybersecurity / Secure backend development

### Objective

Build a small REST API for managing tasks, tickets, or notes using
fictional data. The project must demonstrate that authentication,
authorization, input validation, and error handling are deliberate parts
of the design---not features added as an afterthought.

The central security property is:

> An authenticated user must not be able to read or modify resources
> belonging to another user unless an explicitly defined permission
> allows it.

The implementation must make this property demonstrable through
automated tests.

### Project explanation (30 seconds)

> Construí una API donde autorización, validación y errores están
> diseñados y testeados: los tests demuestran que un usuario no puede
> tocar recursos de otro.

## 2. Core principles

Claude should preserve these principles throughout implementation:

1. **Authentication is not authorization.** Being logged in does not
    mean a user can access every resource.
2. **Enforce resource ownership.** A regular user can only access
    resources they are allowed to access.
3. **Deny by default.** Access must be explicitly allowed; missing or
    ambiguous permission checks must not grant access.
4. **Validate untrusted input.** Request data must be checked at the
    API boundary and handled safely.
5. **Make failures predictable.** Invalid input, unauthenticated
    requests, forbidden actions, and missing resources must produce
    intentional responses.
6. **Test security properties.** Tests must prove that unauthorized
    access is rejected, especially across users.
7. **Keep an audit trail.** Relevant security decisions and failures
    should be observable without logging secrets or sensitive data.
8. **Keep the project small and reviewable.** Prefer a minimal
    implementation with strong, understandable security controls over
    unnecessary features.

## 3. Technology stack

The technology direction discussed for this project is:

- **Backend:** Python or Go.
- **Database:** PostgreSQL.
- **API style:** REST.
- **Data:** Fictional seed data for local development and tests.

**Open decision:** The backend language has not yet been definitively
selected. Do not silently choose or introduce a different stack. Ask the
project owner to confirm Python or Go before scaffolding the application
if the choice is still unresolved.

Use PostgreSQL for persistent application data. Keep local setup
reproducible and document the required versions and commands.

## 4. Functional requirements

### FR-01 --- Resource management

Implement a small API for one resource type, chosen from:

- Tasks
- Tickets
- Notes

The API must support the minimum operations needed to demonstrate access
control, such as creating, listing, viewing, updating, and deleting a
resource. Do not add unrelated product features.

### FR-02 --- Users and roles

The system must represent users and support at least these roles:

- `user`
- `admin`

The role model and the permissions associated with each role must be
documented. Do not assume that the `admin` role is a shortcut that
bypasses every security check. Define exactly what administrators may
do.

### FR-03 --- Authentication

Implement a real authentication mechanism suitable for a local
demonstration.

- Requests to protected operations must identify the authenticated
  user.
- Unauthenticated requests must not gain access to protected
  resources.
- The API must distinguish authentication failures from authorization
  failures.
- Never hardcode real credentials, tokens, or secrets in source code,
  documentation, screenshots, or logs.

The exact authentication mechanism is an implementation decision and
must be documented.

### FR-04 --- Authorization

Authorization must be enforced on the server for every protected
operation.

- A regular user may access only resources they own, subject to the
  documented permission model.
- A user must not be able to access another user's resource by
  changing an identifier in the URL, query, or request body.
- Ownership must be checked for reads and mutations, not only when
  listing resources.
- Role-based permissions must be explicit and consistent across
  endpoints.
- The API must deny access when the required permission or ownership
  condition is not satisfied.

Do not rely on the frontend, hidden UI elements, or client-provided
ownership values to enforce permissions.

### FR-05 --- Input validation

Validate all relevant client-controlled input, including path
parameters, query parameters, and request bodies.

At minimum, cover:

- Required fields and missing values.
- Incorrect data types and malformed values.
- Invalid identifiers.
- Fields outside the accepted schema.
- Values outside defined length or range constraints.

Invalid input must be rejected safely and consistently. Validation must
not be treated as a replacement for authorization.

### FR-06 --- Error handling

Define predictable behavior for expected failure cases.

The API must distinguish, as appropriate:

- Missing or invalid authentication.
- Authenticated but unauthorized access.
- Resource not found.
- Invalid request data.
- Conflicting or invalid state.
- Unexpected internal errors.

Do not hide every failure behind a generic catch-all response. Do not
expose stack traces, database details, internal paths, credentials,
tokens, or other sensitive implementation details to clients.

Document the expected failure behavior in `docs/failure-modes.md`.

### FR-07 --- Security audit events

Record relevant security events and authorization decisions in
application logs.

Examples include:

- Authentication failures.
- Authorization denials.
- Attempts to access resources owned by another user.
- Administrative actions, where applicable.
- Relevant validation or request failures, where useful.

Logs must be useful for understanding what happened, while avoiding
passwords, session tokens, authorization headers, secrets, and
unnecessary sensitive personal data.

## 5. Security requirements

### SEC-01 --- Prevent IDOR / broken object-level authorization

The API must prevent an authenticated user from accessing or modifying
another user's resource by manipulating its identifier.

Tests must cover at least:

- User A attempts to read User B's resource.
- User A attempts to update User B's resource.
- User A attempts to delete User B's resource, if deletion is implemented.
- User A attempts to access a resource using a guessed or substituted identifier.

The server must enforce ownership or another explicitly documented
permission rule on every relevant operation.

### SEC-02 --- Prevent privilege escalation

A regular user must not be able to obtain administrator permissions by
modifying request data or resource identifiers.

- Role assignment must be controlled by trusted server-side logic.
- A user must not be able to change their own role through ordinary user operations.
- Administrative operations must require the documented administrative permission.
- Tests must demonstrate that a regular user cannot perform administrative actions.

### SEC-03 --- Separate authentication and authorization

The implementation must make the distinction clear in code and
documentation:

- Authentication answers: **Who is making this request?**
- Authorization answers: **Is this identity allowed to perform this action on this resource?**

A successful authentication check must never be treated as sufficient
authorization by itself.

### SEC-04 --- Safe handling of secrets

- Do not commit real secrets or credentials.
- Use environment-based configuration for secrets.
- Provide a safe example configuration file if needed, containing placeholders only.
- Ensure logs and error responses do not reveal secrets.
- Do not include real tokens in screenshots or documentation.

### SEC-05 --- Database safety

- Use parameterized queries or the database library's safe query mechanisms.
- Do not build SQL queries by concatenating untrusted input.
- Enforce appropriate database constraints for data integrity.
- Keep database credentials outside the source code.
- Use fictional seed data for local development and tests.

### SEC-06 --- Consistent enforcement

Security checks must be applied consistently across all endpoints and
HTTP methods. Avoid duplicated, incomplete, or endpoint-specific
authorization logic that can drift over time. Prefer a clear, reusable
authorization approach where appropriate.

## 6. Required automated tests

Tests are a core deliverable, not optional examples. They must be
executable locally and must pass.

At minimum, include tests for:

| Test area            | Required proof                                                     |
| -------------------- | ------------------------------------------------------------------ |
| Authentication       | Unauthenticated requests cannot use protected operations.          |
| Ownership / IDOR     | User A cannot read User B's resource.                              |
| Cross-user update    | User A cannot modify User B's resource.                            |
| Cross-user deletion  | User A cannot delete User B's resource, if deletion exists.        |
| Role permissions     | A regular user cannot perform administrator-only actions.          |
| Privilege escalation | A regular user cannot assign themselves an administrator role.     |
| Invalid input        | Malformed or invalid data is rejected.                             |
| Expected errors      | Expected failures return the documented status and response shape. |
| Positive access      | A user can perform permitted operations on their own resource.     |
| Admin behavior       | Administrator access matches the documented policy.                |

Tests should use separate users and resources so that cross-user
authorization is genuinely exercised. Use an isolated test database or
another documented test-data strategy. Tests must not depend on
production data or real credentials.

## 7. Required documentation

The repository must include the following documentation.

### `README.md`

Explain:

- What the project does and what security property it demonstrates.
- The selected technology stack and prerequisites.
- How to configure and run the project locally.
- How to initialize the database and load fictional seed data.
- How to run the automated tests.
- The available API endpoints at a useful level of detail.
- Where to find the security and design documentation.

### `docs/permissions-matrix.md`

Document the permission model in a matrix.

The matrix must make clear which roles can perform which actions on
which resources. Include ownership conditions---for example, whether a
regular user can read or update only their own resource. Explain any
administrator exception explicitly.

### `docs/failure-modes.md`

Document expected failure cases, including:

- The condition that causes the failure.
- The expected HTTP status.
- The response behavior or error format.
- Whether the event is logged.
- Any information that must not be exposed.

### Design decisions

Document why the roles and permission model were chosen, what is
intentionally out of scope, and how security decisions are audited. This
can be included in the README or a separate document such as
`docs/design-decisions.md`.

## 8. Required repository structure

Use a structure that keeps application code, tests, and documentation
easy to review. The exact internal module layout may follow the selected
language and framework, but the repository must contain equivalents of:

``` text
.
├── README.md
├── requirements.md
├── .env.example
├── src/
│   └── ... application code ...
├── tests/
│   └── ... automated tests ...
├── docs/
│   ├── permissions-matrix.md
│   ├── failure-modes.md
│   └── design-decisions.md
└── ... dependency and project configuration ...
```

Do not create empty files merely to match this tree. Each required file
must contain useful, accurate content. Adapt the source layout to Python
or Go once the language is confirmed.

## 9. Evidence and deliverables

The finished project must provide all of the following:

1. **Runnable local repository** with the API and fictional seed data.
2. **Minimal API implementation** with authentication, authorization,
    validation, and intentional error handling.
3. **Automated tests** demonstrating ownership enforcement, IDOR
    prevention, cross-user permissions, invalid input, and expected
    errors.
4. **Passing permission tests** that can be run using documented
    commands.
5. **README** with setup instructions and an endpoint/role overview.
6. **`docs/permissions-matrix.md`** documenting endpoint/resource
    permissions and roles.
7. **`docs/failure-modes.md`** documenting expected errors.
8. **Audit examples** showing useful security events without secrets or
    sensitive data.
9. **Documented design decisions**, including role rationale, scope
    limitations, and audit approach.

## 10. Out of scope

Keep the project focused. Unless the project owner explicitly expands
the scope, do not add:

- A production frontend or polished user interface.
- Real user accounts or real personal data.
- Real payment, email, or third-party integrations.
- A complex multi-tenant architecture.
- A large permission/role management platform.
- Kubernetes or a production cloud deployment.
- Features unrelated to demonstrating secure API permissions.

The goal is a small, locally executable security-focused backend
project---not a complete commercial application.

## 11. Explicit things to avoid

- **Do not store real tokens** in `.env` files committed to the
    repository or in screenshots.
- **Do not use admin permissions as a quick fix** for authorization
    problems.
- **Do not hide errors** behind generic catch-all handling that
    removes observability.
- Do not trust client-provided user IDs, ownership fields, or roles as
    proof of permission.
- Do not consider a successful login sufficient to authorize resource
    access.
- Do not claim IDOR protection based only on endpoint design; prove it
    with tests.
- Do not log secrets or sensitive data.

## 12. Definition of done

The project is complete only when every applicable item below is
satisfied.

- [ ] Backend language (Python or Go) is confirmed and documented.
- [ ] PostgreSQL is configured for local development.
- [ ] The API manages one chosen resource type using fictional data.
- [ ] `user` and `admin` roles are implemented and documented.
- [ ] Authentication is implemented for protected operations.
- [ ] Authentication and authorization are separate checks.
- [ ] Resource ownership is enforced server-side for every relevant operation.
- [ ] Regular users cannot access or modify another user's resources.
- [ ] Regular users cannot perform administrator-only actions or escalate their role.
- [ ] Request input is validated.
- [ ] Expected errors have intentional, documented behavior.
- [ ] Security-relevant events are logged without secrets or sensitive data.
- [ ] Automated tests cover IDOR, cross-user permissions, invalid input, expected errors, and permitted access.
- [ ] All tests pass using documented local commands.
- [ ] `README.md` explains setup, execution, tests, and the API.
- [ ] `docs/permissions-matrix.md` exists and matches the actual implementation.
- [ ] `docs/failure-modes.md` exists and matches the actual implementation.
- [ ] Design decisions, scope limitations, and audit approach are documented.
- [ ] The repository contains no real secrets, tokens, or credentials.
- [ ] A reviewer can clone the repository, follow the README, run the API, and run the tests.

## 13. Instructions for Claude

Treat this document as the project's requirements and acceptance
criteria.

- Preserve the project's security focus and deliberately limited
- Read this file before proposing or changing the implementation. scope.
- Do not silently change the technology stack, role model, resource type, or requirements.
- If an important decision is unresolved---especially Python versus Go---ask before making a choice that affects the architecture.
- Implement requirements incrementally and keep tests aligned with the documented behavior.
- Do not mark a requirement complete unless the implementation or a passing test provides evidence for it.
- When making a change, explain which requirement it addresses and identify any requirements that remain unmet.
- Keep documentation synchronized with the actual code and test results.
- Prefer simple, explicit, auditable security controls over unnecessary abstraction.
