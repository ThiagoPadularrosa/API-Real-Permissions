import re
from datetime import datetime
from enum import Enum
from typing import Optional, TYPE_CHECKING
from sqlalchemy import DateTime, Enum as SQLEnum, String, func, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from src.db.session import Base
from src.models.user_session import UserSession

# Matches standard PHC string format for Argon2 (argon2id, argon2i, argon2d)
ARGON2_REGEX = re.compile(
    r"^\$argon2(id|i|d)\$v=\d+\$m=\d+,t=\d+,p=\d+\$[A-Za-z0-9+/]+={0,2}\$[A-Za-z0-9+/]+={0,2}$"
)

if TYPE_CHECKING:
    from src.models.task import Task

class UserRole(str, Enum):
    user = "user"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole, name="user_role"),
        default=UserRole.user,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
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

    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_login_attempts: Mapped[int] = mapped_column(default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    tasks: Mapped[list["Task"]] = relationship(back_populates="owner")
    sessions: Mapped[list["UserSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")

    # Combine all CheckConstraints into a single __table_args__ tuple
    __table_args__ = (
        CheckConstraint(
            r"email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'",
            name="ck_user_email_regex",
        ),
        CheckConstraint(
            "hashed_password LIKE '$argon2id$%' OR hashed_password LIKE '$argon2i$%' OR hashed_password LIKE '$argon2d$%'",
            name="ck_user_hashed_password_argon2",            
        )
    )

    @validates("email")
    def validate_email(self, key: str, email: str) -> str:
        if not re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", email):
            raise ValueError(f"Invalid email address: {email}")
        return email.lower()

    @validates("hashed_password")
    def validate_hashed_password(self, key: str, value: str) -> str:
        if not value or not ARGON2_REGEX.match(value):
            raise ValueError("Password must be a valid Argon2 hash string.")
        return value
