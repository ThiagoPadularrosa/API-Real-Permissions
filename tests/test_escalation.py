import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User, UserRole


async def test_user_cannot_escalate_via_login(
    async_client: AsyncClient,
    test_admin_user: User,
):
    """User cannot log in as admin by providing the wrong password"""
    response = await async_client.post(
        "/auth/login",
        json={"email": test_admin_user.email, "password": "WrongPassword!"},  # wrong password
    )
    assert response.status_code == 401


async def test_auth_me_returns_no_writable_role(
    authenticated_client: AsyncClient,
    test_user: User,
):
    """GET /auth/me should not expose role as an editable field."""
    response = await authenticated_client.get("/auth/me")
    assert response.status_code == 200
    data = response.json()
    assert "role" not in data or data["role"] == "user"
