from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

from src.models.task import TaskStatus

class TaskBase(BaseModel):
  title: str = Field(..., min_length=1, max_length=255, description="Task title")
  description: Optional[str] = Field(None, max_length=1000, description="Optional task details")
  status: TaskStatus = Field(default=TaskStatus.todo)

# Incoming Post Requests
class TaskCreate(TaskBase):
  pass 

class TaskUpdate(BaseModel):
  title: Optional[str] = Field(None, min_length=1, max_length=255)
  description: Optional[str] = Field(None, max_length=1000)
  status: Optional[TaskStatus] = None

class TaskResponse(TaskBase):
  id: int
  owner_id: int
  created_at: datetime
  updated_at: datetime
  deleted_at: Optional[datetime] = None

  model_config = ConfigDict(from_attributes=True)


