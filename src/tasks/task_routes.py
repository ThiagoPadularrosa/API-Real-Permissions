from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_task_owner, require_user_owner
from src.db.session import get_async_db
from src.models.task import Task
from src.models.user import User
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
  return TaskResponse.model_validate(new_task)


# Read all tasks
@router.get("/")
async def list_tasks(
  db: DbSession,
  current_user: CurrentUser
) -> list[TaskResponse]:
  stmt = select(Task).where(Task.owner_id == current_user.id)

  result = await db.execute(stmt)
  return [TaskResponse.model_validate(t) for t in result.scalars().all()]


@router.get("/{task_id}")
async def read_task(
  task_id: int,
  db: DbSession,
  current_user: User = Depends(require_task_owner), # Function with path param inline for Ownership checks, resource-specific authZ
) -> TaskResponse:
  task = await db.get(Task, task_id)
  return TaskResponse.model_validate(task)


@router.patch("/{task_id}")
async def update_task(
  task_id: int,
  task_in: TaskUpdate,
  db: DbSession,
  current_user: User = Depends(require_task_owner),
) -> TaskResponse:
  result = await db.execute(select(Task).where(Task.id == task_id))
  task = result.scalar_one_or_none()

  for field, value in task_in.model_dump(exclude_unset=True).items():
    setattr(task, field, value)

  await db.commit()
  await db.refresh(task)
  return TaskResponse.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
  task_id: int,
  db: DbSession,
  current_user: User = Depends(require_task_owner),
) -> None:
  result = await db.execute(select(Task).where(Task.id == task_id))
  task = result.scalar_one_or_none()

  await db.delete(task)
  await db.commit()