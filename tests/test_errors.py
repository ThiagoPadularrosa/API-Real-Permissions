import pytest

from httpx import AsyncClient

@pytest.mark.parametrize(
  ("method", "url", "expected_status"),
  [
    ("GET", "/tasks/99999", 404),
    ("PATCH", "/tasks/99999", 404),
    ("DELETE", "/tasks/99999", 404),
    ("POST", "/auth/login", 422)
  ]
)
async def test_documented_error_status_and_keys(
  authenticated_client: AsyncClient, method: str, url: str, expected_status: int,
):
  response = await authenticated_client.request(method, url)

  assert response.status_code == expected_status
  assert response.headers["content-type"] == "application/json"
  body = response.json()
  if expected_status == 422:
    assert "details" in body["error"]
  else:
    assert "details" not in body["error"]
  assert "error" in body
  assert "code" in body["error"]
  assert "message" in body["error"]
  assert "path" in body["error"]  