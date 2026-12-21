# Permission Matrix

Defines what each role can do on each resource. All permissions are **explicit** — there is no wildcard admin bypass.

## Matrix

| Action       | User (Owner)  | User (Other)  | Admin    |
| ------------ | ------------  | ------------  | -------  |
| Create Task  | ✅            | N/A           | ✅       |
| List Tasks   | ✅ (own only) | ❌            | ✅ (all) |
| Read Task    | ✅            | ❌            | ✅       |
| Update Task  | ✅            | ❌            | ✅       |
| Delete Task  | ✅            | ❌            | ✅       |
| Manage Users | ❌            | ❌            | ✅       |

## Implementation Details

### Endpoints

| Method | Path           | Required Permission                | Implementation                             |
| ------ | -------------- | ---------------------------------- | ------------------------------------------ |
| POST   | `/tasks`       | `can_create_task`                  | `task_routes.py` with `get_current_user`   |
| GET    | `/tasks`       | `can_read_own_tasks`               | `task_routes.py` with `get_current_user`   |
| GET    | `/tasks/{id}`  | `can_read_task` (owner or admin)   | `task_routes.py` with `require_task_owner` |
| PATCH  | `/tasks/{id}`  | `can_modify_task` (owner or admin) | `task_routes.py` with `require_task_owner` |
| DELETE | `/tasks/{id}`  | `can_delete_task` (owner or admin) | `task_routes.py` with `require_task_owner` |
| GET    | `/admin/users` | `can_manage_users` (admin only)    | `admin_routes.py` with `require_admin`     |
| GET    | `/admin/tasks` | `can_view_all_tasks` (admin only)  | `admin_routes.py` with `require_admin`     |

### Authorization Functions

Defined in `src/auth/permissions.py`:

- `can_access(user, resource)` — checks ownership or admin role
- `can_create(user, resource_type)` — checks if user can create
- `can_read(user, resource)` — checks if user can read
- `can_modify(user, resource)` — checks if user can modify
- `can_delete(user, resource)` — checks if user can delete
- `is_admin(user)` — checks if user has admin role

### Dependencies

Defined in `src/auth/dependencies.py`:

- `get_current_user` — authentication (returns User or 401)
- `require_admin` — authorization (admin role or 403)
- `require_task_owner(task_id)` — ownership check (owner or admin, or 403/404)
- `require_user_owner(user_id)` — user ownership check (owner or admin, or 403)

### Key Security Properties

1. **No wildcard admin bypass**: Admin actions are explicit named functions, not a catch-all `is_admin` check.
2. **Ownership enforced on every operation**: Read, write, and delete all filter by `owner_id = current_user.id`.
3. **Authentication ≠ Authorization**: Session validation (authN) is separate from permission checks (authZ).
4. **Deny by default**: Only explicit allows are granted; everything else is denied.
