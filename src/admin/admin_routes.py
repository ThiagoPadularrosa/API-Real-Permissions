from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import require_admin
from src.db.session import get_async_db
from src.models.user import User
from src.models.task import Task
from src.schemas.pydantic_task import TaskResponse
from src.schemas.pydantic_auth import UserResponse
from src.core.logging import security_logger

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])

DbSession = Annotated[AsyncSession, Depends(get_async_db)]

@router.get("/users", response_model=list[UserResponse])
async def list_all_users(
    db: DbSession,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Max records to return"),
) -> list[UserResponse]:
    stmt = select(User).offset(skip).limit(limit)
    result = await db.execute(stmt)
    users = result.scalars().all()

    security_logger.info(
        "Admin listed users",
        extra={
          "event": "admin.users_listed",
          "count": len(users),
          "skip": skip,
          "limit": limit,  
        },
    )
    return [UserResponse.model_validate(u) for u in users]

@router.get("/tasks")
async def list_all_tasks(
    db: DbSession,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Max records to return"),
) -> list[TaskResponse]:
    stmt = select(Task).offset(skip).limit(limit)
    result = await db.execute(stmt)
    tasks = result.scalars().all()

    security_logger.info(
        "Admin listed tasks",
        extra={
            "event": "admin.tasks_listed",
            "count": len(tasks),
            "skip": skip,
            "limit": limit,
        }
    )
    return [TaskResponse.model_validate(t) for t in tasks]
