# Implementation Steps

| Phase                         | Step | Description                                                                          | Requirements            | Deliverable                             | Status |
| ----------------------------- | ---- | ------------------------------------------------------------------------------------ | ----------------------- | --------------------------------------- | ------ |
| **0. Foundation**             | 0.1  | Create `.env.example` with all required env vars                                     | SEC-04, FR-03           | `.env.example`                          | ✅     |
|                               | 0.2  | Configure `pydantic-settings` config module                                          | FR-03, SEC-04           | `src/core/config.py`                    | ✅     |
|                               | 0.3  | Set up database connection & session management                                      | SEC-05                  | `src/db/session.py`                     | ✅     |
|                               | 0.4  | Create Alembic migration environment                                                 | FR-01, SEC-05           | `alembic.ini`, `alembic/`               | ✅     |
| **1. Data Models**            | 1.1  | Define User model (id, email, hashed_password, role, created_at)                     | FR-02, SEC-05           | `src/models/user.py`                    | ✅     |
|                               | 1.2  | Define Task model (id, title, description, status, owner_id, created_at, updated_at) | FR-01, SEC-05           | `src/models/task.py`                    | ✅     |
|                               | 1.3  | Create initial migration & apply                                                     | FR-01, FR-02            | Migration file                          | ✅     |
|                               | 1.4  | Create seed script for fictional dev/test data                                       | FR-01, FR-02, SEC-05    | `scripts/seed.py`                       | ✅     |
| **2. Auth (Session Cookies)** | 2.1  | Password hashing with Argon2                                                         | FR-03, SEC-04           | `src/auth/password.py`                  | ✅     |
|                               | 2.2  | Session creation, validation, destruction                                            | FR-03                   | `src/auth/session.py`                   | ✅     |
|                               | 2.3  | Auth dependencies: `get_current_user`, `require_auth`                                | FR-03, SEC-03           | `src/auth/dependencies.py`              | ✅     |
|                               | 2.4  | Login / logout endpoints                                                             | FR-03                   | `POST /auth/login`, `POST /auth/logout` | ✅     |
| **3. Authorization**          | 3.1  | Define permission matrix (role × action × resource)                                  | FR-02, FR-04            | `docs/permissions-matrix.md`            | ✅     |
|                               | 3.2  | Implement ownership check: `user.can_access(task)`                                   | FR-04, SEC-01           | `src/auth/permissions.py`               | ✅     |
|                               | 3.3  | Admin permissions (explicit, not wildcard)                                           | FR-02, SEC-02           | Permission functions                    | ✅     |
|                               | 3.4  | Authorization dependency: `require_permission(action, resource)`                     | FR-04, SEC-06           | `src/auth/dependencies.py`              | ✅     |
| **4. Task API**               | 4.1  | Pydantic schemas: TaskCreate, TaskUpdate, TaskResponse                               | FR-05                   | `src/schemas/task.py`                   | ✅     |
|                               | 4.2  | POST /tasks — create (owner = current user)                                          | FR-01, FR-04            | Endpoint + test                         | ✅     |
|                               | 4.3  | GET /tasks — list (only own)                                                         | FR-01, FR-04, SEC-01    | Endpoint + test                         | ✅     |
|                               | 4.4  | GET /tasks/{id} — read (ownership check)                                             | FR-01, FR-04, SEC-01    | Endpoint + test                         | ✅     |
|                               | 4.5  | PATCH /tasks/{id} — update (ownership check)                                         | FR-01, FR-04, SEC-01    | Endpoint + test                         | ✅     |
|                               | 4.6  | DELETE /tasks/{id} — delete (ownership check)                                        | FR-01, FR-04, SEC-01    | Endpoint + test                         | ✅     |
| **5. Validation & Errors**    | 5.1  | Input validation on all schemas (length, required, types)                            | FR-05                   | Schemas with validators                 | ✅     |
|                               | 5.2  | Global exception handlers (400, 401, 403, 404, 409, 500)                             | FR-06                   | `src/core/exceptions.py`                | 🔄     |
|                               | 5.3  | Document failure modes                                                               | FR-06                   | `docs/failure-modes.md`                 | ⏳     |
| **6. Audit Logging**          | 6.1  | Structured logging config (no secrets)                                               | SEC-04, FR-07           | `src/core/logging.py`                   | ⏳     |
|                               | 6.2  | Log auth failures, authz denials, cross-user attempts, admin actions                 | FR-07                   | Logging calls in auth/permissions       | ✅     |
| **7. Tests**                  | 7.1  | Test fixtures: test DB, clients, users, tasks                                        | All test reqs           | `tests/conftest.py`                     | ⏳     |
|                               | 7.2  | Auth tests: unauthenticated rejected                                                 | SEC-01, Table row 1     | `tests/test_auth.py`                    | ⏳     |
|                               | 7.3  | IDOR tests: User A cannot read/update/delete User B's task                           | SEC-01, Table rows 2-4  | `tests/test_idor.py`                    | ⏳     |
|                               | 7.4  | Role tests: user cannot do admin actions                                             | SEC-02, Table row 5     | `tests/test_roles.py`                   | ⏳     |
|                               | 7.5  | Privilege escalation: user cannot self-assign admin                                  | SEC-02, Table row 6     | `tests/test_escalation.py`              | ⏳     |
|                               | 7.6  | Validation tests: malformed input rejected                                           | FR-05, Table row 7      | `tests/test_validation.py`              | ⏳     |
|                               | 7.7  | Error shape tests: documented status + format                                        | FR-06, Table row 8      | `tests/test_errors.py`                  | ⏳     |
|                               | 7.8  | Positive tests: user can CRUD own tasks                                              | Table row 9             | `tests/test_positive.py`                | ⏳     |
|                               | 7.9  | Admin tests: admin perms match matrix                                                | Table row 10            | `tests/test_admin.py`                   | ⏳     |
| **8. Documentation**          | 8.1  | README: setup, run, test, endpoints, security property                               | All docs reqs           | `README.md`                             | ⏳     |
|                               | 8.2  | Design decisions doc                                                                 | Req 310-313             | `docs/design-decisions.md`              | ⏳     |
|                               | 8.3  | Verify permissions-matrix.md matches implementation                                  | Req 289-296             | Updated doc                             | ⏳     |
|                               | 8.4  | Verify failure-modes.md matches implementation                                       | Req 298-307             | Updated doc                             | ⏳     |
| **9. Polish**                 | 9.1  | Run full test suite, fix failures                                                    | Def of Done 412         | Passing tests                           | ⏳     |
|                               | 9.2  | Verify no real secrets in repo                                                       | SEC-04, Def of Done 417 | Clean repo                              | ⏳     |
|                               | 9.3  | Manual smoke test via README steps                                                   | Def of Done 418         | Verified runbook                        | ⏳     |

---

## Suggested Order

Start with **Phase 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9**

>Each phase builds on the previous. Tests (Phase 7) can be written alongside the features they test (Phases 2-4).
