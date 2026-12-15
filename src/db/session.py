from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from src.core.config import get_settings

settings = get_settings()

# 1. Create the Engine with Connection Pooling
engine = create_async_engine(
    str(settings.database_url),
    pool_size=10,          # Baseline open connections
    max_overflow=20,       # Extra connections allowed during traffic spikes
    pool_timeout=30,       # Seconds to wait for a connection before failing
    pool_pre_ping=True,    # Checks if connection is alive before using it
    echo=settings.app_debug, # SQL loggin in debug
)

async_session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

class Base(DeclarativeBase):
    pass

async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
