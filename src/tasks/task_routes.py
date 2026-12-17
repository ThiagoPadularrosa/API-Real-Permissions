from typing import Annotated
from fastapi import APIRouter, Depends, status, Request, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_task_owner, require_user_owner
from src.db.session import get_async_db
from src.models.task import Task
from src.models.user import User
from src.core.logging import security_logger
from src.schemas.pydantic_task import TaskCreate, TaskResponse, TaskUpdate


router = APIRouter(prefix="/tasks", tags=["tasks"])


# Reusable type aliases for cleaner signatures (fixed_dep)
DbSession = Annotated[AsyncSession, Depends(get_async_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_task(
  task_in: TaskCreate,
  db: DbSession,
  current_user: CurrentUser,
) -> TaskResponse:
  new_task = Task(
    **task_in.model_dump(),
    owner_id=current_user.id,
  )
  db.add(new_task)
  await db.commit()
  await db.refresh(new_task)

  security_logger.info(
    "task.created",
    extra={
      "event": "task.created",
      "user_id": current_user.id, 
      "task_id": new_task.id, 
      "title": new_task.title,
    },
  )
  return TaskResponse.model_validate(new_task)


# Read all tasks
@router.get("/")
async def list_tasks(
  db: DbSession,
  current_user: CurrentUser
) -> list[TaskResponse]:
  stmt = select(Task).where(Task.owner_id == current_user.id)
  result = await db.execute(stmt)
  tasks = result.scalars().all()

  security_logger.debug(
        "Tasks listed",
        extra={
            "event": "task.listed",
            "user_id": current_user.id,
            "count": len(tasks),
        }
    )
  return [TaskResponse.model_validate(t) for t in tasks]


@router.get("/{task_id}")
async def read_task(
  task_id: int,
  db: DbSession,
  current_user: User = Depends(require_task_owner), # Function with path param inline for Ownership checks, resource-specific authZ
) -> TaskResponse:
  task = await db.get(Task, task_id)

  if not task:
    security_logger.warning(
      "Task read failed: not found", 
      extra={
        "event": "task.read_failed",
        "user_id": current_user.id,
        "task_id": task_id,
      },
    )
    raise HTTPException(status_code=404, detail="Task not found")

  security_logger.debug(
    "task.read", extra={
      "event":  "task.read",
      "user_id": current_user.id,
      "task_id": task.id
    },
  )
    
  return TaskResponse.model_validate(task)


@router.patch("/{task_id}")
async def update_task(
  task_id: int,
  task_in: TaskUpdate,
  request: Request,
  db: DbSession,
  current_user: User = Depends(require_task_owner),
) -> TaskResponse:
  task = await db.get(Task, task_id)
  changed_fields = task_in.model_dump(exclude_unset=True)

  if task is None:
    raise HTTPException(status_code=404, detail="Task not found")

  for field, value in changed_fields.items():
    setattr(task, field, value)

  await db.commit()
  await db.refresh(task)

  security_logger.info(
      "task.updated",
      extra={
        "event": "task.updated",
        "user_id": current_user.id,
        "task_id": task.id,
        "changed_fields": list(changed_fields.keys()),
        "ip_address": request.client.host if request.client else None
      },
    )
  return TaskResponse.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
  task_id: int,
  request: Request,
  db: DbSession,
  current_user: User = Depends(require_task_owner),
) -> None:
  task = await db.get(Task, task_id)

  if task is None:
    raise HTTPException(status_code=404, detail="Task not found")

  await db.delete(task)
  await db.commit()

  security_logger.info(
    "task.deleted",
    extra={
      "event": "task.deleted",
      "user_id": current_user.id,
      "task_id": task.id,
      "ip_address": request.client.host if request.client else None
    },
  )