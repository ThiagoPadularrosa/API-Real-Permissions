import enum
from datetime import datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from src.db.session import Base


if TYPE_CHECKING:
    from src.models.user import User

class TaskStatus(str, enum.Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus), default=TaskStatus.todo, nullable=False, index=True
    )
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # This is optional: Relationship back to a User model
    owner: Mapped["User"] = relationship(back_populates="tasks")


    @validates("title")
    def validate_title(
        self, key: str, value: Optional[str]
    ) -> Optional[str]:
        if value is not None and len(value) > 40:
            raise ValueError(
                f"title cannot exceed {40} characters"
            )
        return value

    @validates("description")
    def validate_description(
        self, key: str, value: Optional[str]
    ) -> Optional[str]:
        if value is not None and len(value) > 1000:
            raise ValueError(
                f"description cannot exceed {1000} characters"
            )
        return value
