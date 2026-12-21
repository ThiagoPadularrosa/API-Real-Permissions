import pytest
from httpx import AsyncClient

from src.models.user import User
from src.models.task import Task, TaskStatus

# Admin permission matrix: (method, url, payload, expected_status)
ADMIN_PERMISSION_MATRIX = [
    # Admin can list all tasks
    pytest.param("GET", "/admin/tasks", None, 200, id="admin-list-all-tasks"),
    # Admin can list all users
    pytest.param("GET", "/admin/users", None, 200, id="admin-list-users"),
    # Regular user cannot access admin endpoints
    pytest.param("GET", "/admin/users", None, 403, id="regular-user-denied-admin-users"),
    pytest.param("GET", "/admin/tasks", None, 403, id="regular-user-denied-admin-tasks"),
]


@pytest.mark.parametrize("method, url, payload, expected_status", ADMIN_PERMISSION_MATRIX)
async def test_admin_permission_matrix(
    method: str,
    url: str,
    payload,
    expected_status: int,
    authenticated_admin_client: AsyncClient,
    authenticated_client: AsyncClient,
):
    # Select client based on expected status
    client = authenticated_client if expected_status == 403 else authenticated_admin_client

    response = await client.request(method, url, json=payload)

    assert response.status_code == expected_status, (
        f"Expected {expected_status} for {method} {url}, got {response.status_code}: {response.text}"
    )