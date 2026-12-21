import asyncio
import pytest
import os
from dotenv import load_dotenv
from typing import AsyncGenerator
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.main import app
from src.db.session import Base, get_async_db
from src.models.task import Task
from src.models.user import User, UserRole
from src.auth.password import hash_password

# Here I'm loading .env.test explicitly (overriding existing env vars)
load_dotenv(dotenv_path=".env.test", override=True)

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is required")


engine = create_async_engine(DATABASE_URL, echo=False)
TestingSessionLocal = async_sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False
)


# 1. Test database Setup & Teardown (Runs once per test session)
# Kept synchronous so it does not depend on pytest-asyncio's
# function-scoped event loop (which would raise ScopeMismatch).
@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    async def _create_all():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def _drop_all():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()

    asyncio.run(_create_all())
    yield
    asyncio.run(_drop_all())


# 2. Isolated Database Session (Rolls back after each test)
@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with engine.connect() as connection:
        transaction = await connection.begin()
        session = TestingSessionLocal(bind=connection)

        yield session

        await session.close()
        await transaction.rollback()


# 3. Unathenticated Async HTTP Client
@pytest.fixture
async def async_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_async_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session
  
    app.dependency_overrides[get_async_db] = override_get_async_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
async def another_async_client(db_session: AsyncSession, other_user: User) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_async_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_async_db] = override_get_async_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        await client.post("/auth/login", json={"email": other_user.email, "password": "StrongPass123!"})
        yield client


# 4. Test Users (Regular User & Admin)
@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    user = User(
        email="user@example.com",
        hashed_password=hash_password("StrongPass123!"),
        role=UserRole.user,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def other_user(db_session: AsyncSession) -> User:
    user = User(
        email="other@example.com",
        hashed_password=hash_password("StrongPass123!"),
        role=UserRole.user,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


# 4.5 Test Admin User
@pytest.fixture
async def test_admin_user(db_session: AsyncSession) -> User:
    admin_user = User(
        email="admin@example.com",
        hashed_password=hash_password("AdminPass123!"),
        role=UserRole.admin,
    )
    db_session.add(admin_user)
    await db_session.flush()
    await db_session.refresh(admin_user)
    return admin_user


# 5. Authenticated Client (Injects Session Cookie)
# Each fixture owns its AsyncClient so its session cookie is not shared
# with other authenticated clients in the same test.
@pytest.fixture
async def authenticated_client(db_session: AsyncSession, test_user: User) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_async_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_async_db] = override_get_async_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        login_response = await client.post(
            "/auth/login",
            json={"email": test_user.email, "password": "StrongPass123!"},
        )
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"
        yield client

    app.dependency_overrides.clear()


# 5.5 Authenticated Admin Client (Injects Session Cookie)
@pytest.fixture
async def authenticated_admin_client(db_session: AsyncSession, test_admin_user: User) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_async_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_async_db] = override_get_async_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        login_response = await client.post(
            "/auth/login",
            json={"email": test_admin_user.email, "password": "AdminPass123!"},
        )
        assert login_response.status_code == 200, f"Admin login failed: {login_response.text}"
        yield client

    app.dependency_overrides.clear()


# 6. Sample Task Fixture
@pytest.fixture
async def test_task(db_session: AsyncSession, test_user: User) -> list[Task]:
    tasks = [
        Task(title="Sample Task", description="This is a simple task for testing purposes.", owner_id=test_user.id,),
        Task(title="Second Sample Task", description="This is another sample task for testing purposes also owned by test_user", owner_id=test_user.id,),
    ]

    db_session.add_all(tasks)
    await db_session.flush()

    for task in tasks:
        await db_session.refresh(task)

    return tasks # Returning the first task for simplicity.
