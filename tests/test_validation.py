import pytest

from httpx import AsyncClient

# 1. Login endpoint validation (unauthenticated client)
@pytest.mark.parametrize(
  "invalid_payload, expected_field",
  [
    # Missing password
    ({"email": "user@example.com"}, "password"),
    # Missing email/username
    ({"password": "SomePassword123!"}, "email"),
    # Invalid email format (if using EmailStr)
    ({"email": "not-an-email", "password": "SomePassword123!"}, "email"),
    # Empty payload
    ({}, "email"),
  ],
)
async def test_login_rejects_malformed_input(
  async_client: AsyncClient, invalid_payload: dict, expected_field: str,
):
  response = await async_client.post("/auth/login", json=invalid_payload)

  assert response.status_code == 422
  errors = response.json()["error"]["details"]
  assert any(err["loc"][-1] == expected_field for err in errors)


# 2.Task creation & update validation (authenticated client)
@pytest.mark.parametrize(
    "invalid_payload, expected_field",
    [
        # Missing required title
        ({"description": "Missing title"}, "title"),
        # Empty string (assuming min_length=1)
        ({"title": ""}, "title"),
        # Wrong data type for title (e.g., list or dict instead of str)
        ({"title": ["invalid", "type"]}, "title"),
        # INvalid status enum value
        ({"title": "Valid Title", "status": "invalid_status"}, "status"),
    ],
)
async def test_create_task_rejects_malformed_input(
  authenticated_client: AsyncClient, invalid_payload: dict, expected_field: str
):
  response = await authenticated_client.post("/tasks/", json=invalid_payload)

  assert response.status_code == 422
  errors = response.json()["error"]["details"]
  assert any(err["loc"][-1] == expected_field for err in errors)

# 3. Malformed JSON syntax & invalid path IDs
async def test_rejects_broken_json(authenticated_client: AsyncClient):
  response = await authenticated_client.post(
    "/tasks/",
    content=b'{"title": unclosed json',
    headers={"Content-Type": "application/json"},
  )
  assert response.status_code in (400, 422)


async def test_rejects_non_integer_task_id(authenticated_client: AsyncClient):
  response = await authenticated_client.get("/tasks/abc")

  assert response.status_code == 422
  assert response.json()["error"]["details"][0]["loc"] == ["path", "task_id"]