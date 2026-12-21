import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User


MAX_FAILED_ATTEMPTS = 5 # Here i match my account lockout login in the auth_routes

# 1. Registration Tests (in case I want to add registration endpoint in the future)
@pytest.mark.xfail(reason="Registration endpoint isn't implemented yet")
async def test_register_user_success(async_client: AsyncClient, test_user: User):
    payload = {
        "email": test_user.email,
        "password": "StrongPass123!",
    }
    response = await async_client.post("/auth/register", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == payload["email"]
    assert "password" not in data # This ensures that the password is not returned
    assert "hashed_password" not in data
    assert "id" in data
    assert data["id"] is not None

@pytest.mark.xfail(reason="Registration endpoint isn't implemented yet")
async def test_register_user_duplicate_email(async_client: AsyncClient, test_user: User):
    payload = {
        "email": test_user.email,
        "password": "StrongPass123!",
    }
    response = await async_client.post("/auth/register", json=payload)

    assert response.status_code == 400
    data = response.json()
    assert data["detail"] == "Email is already registered"


# 2. Login Tests (session creation)
async def test_login_success(async_client: AsyncClient, test_user: User):
    payload = {
        "email": test_user.email,
        "password": "StrongPass123!",
    }
    response = await async_client.post("/auth/login", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_user.email
    assert data["id"] is not None
    assert "password" not in data # This ensures that the password is not returned
    assert "hashed_password" not in data
    assert "session" in response.cookies



async def test_login_invalid_password(async_client: AsyncClient, test_user: User):
    payload = {
        "email": test_user.email,
        "password": "WrongPassword!",
    }
    response = await async_client.post("/auth/login", json=payload)

    assert response.status_code == 401
    data = response.json()
    assert data["error"]["message"] == "Invalid credentials"

async def test_login_account_lockout_after_max_attempts(async_client: AsyncClient, db_session: AsyncSession, test_user: User):
    login_url = "/auth/login"
    wrong_payload = {"email": test_user.email, "password": "WrongPassword!",}
    correct_payload = {"email": test_user.email, "password": "StrongPass123!",}

    # 1. Fail login up to the threshold
    for _ in range(MAX_FAILED_ATTEMPTS):
        response = await async_client.post(login_url, json=wrong_payload)
        assert response.status_code == 401
        data = response.json()
        assert data["error"]["message"] == "Invalid credentials"

    # 2. Verifying database state updated
    await db_session.refresh(test_user)
    assert test_user.failed_login_attempts == MAX_FAILED_ATTEMPTS
    assert test_user.locked_until is not None

    # 3. Attempting login with the CORRECT password while locked
    locked_response = await async_client.post(login_url, json=correct_payload)
    assert locked_response.status_code == 403
    assert "locked" in locked_response.json()["error"]["message"].lower()
    


# 3. Protected Endpoint Tests
async def test_get_current_user_authenticated(authenticated_client: AsyncClient, test_user: User):
    response = await authenticated_client.get("/auth/me")

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_user.email
    assert "hashed_password" not in data

# 4. Me endpoint Test (unauthenticated)
async def test_get_current_user_unauthenticated(async_client: AsyncClient):
    response = await async_client.get("/auth/me")

    assert response.status_code == 401
    data = response.json()
    assert data["error"]["message"] == "NO active session found. Please log in."

# 5. Logout Tests
async def test_logout(authenticated_client: AsyncClient):
    logout_response = await authenticated_client.post("/auth/logout")
    assert logout_response.status_code == 204

    # A subsequent request to a protected endpoint should fail
    protected_response = await authenticated_client.get("/auth/me")
    assert protected_response.status_code == 401
