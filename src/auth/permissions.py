from src.models.user import User, UserRole
from src.models.task import Task

# Task Permissions
def can_access(user: User, task: Task) -> bool:
  """Check if user can access task (ownership or admin)."""
  if user.role == UserRole.admin:
    return True
  return task.owner_id == user.id

def can_modify(user: User, task: Task) -> bool:
  """Check if user can modify task (same as access for now)."""
  return can_access(user, task)

def can_delete(user: User, task: Task) -> bool:
  """Check if user can delete task."""
  return can_access(user, task)

# Admin permissions
def is_admin(user: User) -> bool:
  return user.role == UserRole.admin

def can_manage_users(user: User) -> bool:
  return is_admin(user)

def can_view_all_tasks(user: User) -> bool:
  return is_admin(user)

def can_reset_user_password(user: User) -> bool:
  return is_admin(user)

def can_view_audit_logs(user: User) -> bool:
  return is_admin(user)