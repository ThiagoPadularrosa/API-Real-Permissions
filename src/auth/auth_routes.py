from fastapi import Response, Request, HTTPException, status, Depends, APIRouter
from sqlalchemy import select
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_async_db
from src.models.user import User
from src.schemas.pydantic_auth import LoginRequest
from src.schemas.pydantic_auth import UserResponse
from src.auth.session import create_session, destroy_session
from src.auth.dependencies import get_current_user
from src.auth.password import verify_password
from src.core.logging import security_logger


router = APIRouter(prefix="/auth", tags=["auth"])

# Create session
@router.post("/login")
async def login(credentials: LoginRequest, request: Request, response: Response, db: AsyncSession = Depends(get_async_db)):
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")

    log_context = {
      "event": "auth_attempt",
      "username": credentials.email,
      "client_ip": client_ip,
      "user_agent": user_agent
    }
    
    user = await db.scalar(select(User).where(User.email == credentials.email))

    if not user: 
        security_logger.warning(
          "Failed login attempt: User not found",
            extra={**log_context, "reason": "user_not_found"}
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password",)

    
    # Checking if the account is currently locked
    now = datetime.now(timezone.utc)
    if user.locked_until and user.locked_until > now:
      security_logger.warning(
          "Blocked login attempt: Account is locked",
          extra={**log_context, "user_id": user.id, "reason": "account_locked"}
      )
      raise HTTPException(
          status_code=status.HTTP_403_FORBIDDEN,
          detail="Account is temporarily locked due to too many failed attempts",
      )
    

    if not verify_password(credentials.password, user.hashed_password):
      user.failed_login_attempts += 1

      if user.failed_login_attempts >= 5:
              user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
              await db.commit()

              security_logger.error(
                  "Account locked due to excessive failed login attempts",
                  extra={
                    **log_context,
                    "user_id": user.id,
                    "failed_attempts": user.failed_login_attempts,
                    "reason": "max_attempts_exceeded"
                  }
              )

      security_logger.warning(
          "Failed login attempt: Invalid password",
          extra={
            **log_context,
            "user_id": user.id,
            "failed_attempts": user.failed_login_attempts,
            "reason": "invalid_password"
          }
      )
      # All failed attempts return 401 (no info leakage); the account is
      # locked as a side effect once the threshold is reached.
      raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if user.failed_login_attempts > 0 or user.locked_until is not None:
      user.failed_login_attempts = 0
      user.locked_until = None
      user.last_login_at = datetime.now(timezone.utc)
      await db.commit()
      await db.refresh(user)

    

    # Proceed to create session cookie (this case) or JWT token
    await create_session(db, response, user.id)

    security_logger.info(
        "User logged in successfully",
        extra={**log_context, "user_id": user.id, "reason": "success"}
      )
    
    return {"message": "Login Successful", "id": user.id, "email": user.email}

@router.get("/me", response_model=UserResponse)
async def read_me(current_user: User = Depends(get_current_user)) -> User:
  return current_user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    # 1. Capture audit metadata BEFORE destroying the session
    user_id= str(current_user.id)
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")

    # 2. Invalidate the session in the database & clear the cookie
    await destroy_session(request=request, response=response, db=db)

    # 3. Log the event without any sensitive tokens
    security_logger.info(
        "User logged out",
        extra={
            "event": "auth.logout",
            "outcome": "success",
            "user_id": user_id,
            "ip_address": client_ip,
            "user_agent": user_agent,
        },
    )

    response.status_code = status.HTTP_204_NO_CONTENT
    return response