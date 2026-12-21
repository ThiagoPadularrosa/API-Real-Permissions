import pytest
from httpx import AsyncClient

@pytest.mark.parametrize(
  "method, endpoint",
  [
    ("GET", "/admin/users"),
    ("GET", "/admin/tasks"),
  ],
)
async def test_regular_user_cannot_access_admin_endpoints(
  authenticated_client: AsyncClient, method: str, endpoint: str
):
  response = await authenticated_client.request(method, endpoint)
  assert response.status_code == 403
  assert response.json()["error"]["message"] == "Admin required"

@pytest.mark.parametrize(
  "endpoint",
  [
    "/admin/users",
    "/admin/tasks",
  ],
)
async def test_admin_can_access_admin_endpoints(authenticated_admin_client: AsyncClient, endpoint: str):
  response = await authenticated_admin_client.get(endpoint)
  assert response.status_code == 200
