from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_async_db
from src.auth.session import get_current_user as _get_current_user
from src.models.user import User, UserRole
from src.models.task import Task
from src.core.logging import security_logger


async def get_current_user(request: Request, db: AsyncSession = Depends(get_async_db)) -> User:
  """Authentication dependency — returns current user or raises 401."""
  return await _get_current_user(request, db)


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.admin:
        security_logger.warning(
            "Authorization denied: Cross-user user access attempt",
            extra={
                "user_id": current_user.id,
                "reason": "admin_required"
            }
        )
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin required")
    
    security_logger.info(
        "Authorization successful",
        extra={"user_id": current_user.id, "reason": "success",}
    )
    
    return current_user


async def require_task_owner(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
) -> User:
    """Require ownership of specific task (or admin)."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    if current_user.role != UserRole.admin and task.owner_id != current_user.id:
        security_logger.warning(
            "Authorization denied: Cross-user task access attempt",
            extra={
                "user_id": current_user.id,
                "target_task_id": task_id,
                "target_owner_id": task.owner_id,
                "reason": "ownership_violation"
            }
        )
        # 404 instead of 403: never leak that another user's task exists
        raise HTTPException(404, "Task not found")
    return current_user


async def require_user_owner(
    user_id: int,
    current_user: User = Depends(get_current_user)
) -> User:
    """Require ownership of user resource (or admin)."""
    if current_user.role != UserRole.admin and current_user.id != user_id:
        security_logger.warning(
            "Authorization denied: Cross-user user access attempt",
            extra={
                "user_id": current_user.id,
                "reason": "Authorization denied: Cross-user user access attempt"
            }
        )
        raise HTTPException(403, "Not authorized")
    return current_user