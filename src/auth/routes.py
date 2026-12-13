import logging
from fastapi import Response, Request, HTTPException, status, Depends, APIRouter
from sqlalchemy import select
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_db
from src.models.user import User
from src.schemas.auth import LoginRequest
from src.auth.session import create_session, get_current_user, destroy_session
from src.auth.password import verify_password


router = APIRouter(prefix="/auth", tags=["auth"])

security_logger = logging.getLogger("app.security")
security_logger.setLevel(logging.INFO)

@router.post("/login")
async def login(credentials: LoginRequest, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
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
        status_code=status.HTTP_423_LOCKED,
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
             raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid credentials",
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
  
  return {"message": "Login Successful"}

@router.get("/me")
async def read_me(current_user: User = Depends(get_current_user)):
  return {"id": current_user.id, "email": current_user.email}

@router.post("/logout")
async def logout(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
  await destroy_session(request, response, db)
  return {"message": "Logged out"}