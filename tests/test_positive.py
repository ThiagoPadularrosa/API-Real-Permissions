import pytest

from httpx import AsyncClient
from src.models.task import Task, TaskStatus

class TestTaskCRUD:
  """_summary_
  Positive tests verifying an authenticated user can CRUD their own tasks.
  """

  async def test_create_task(self, authenticated_client: AsyncClient):
    payload = {
      "title": "Write pytest CRUD tests",
      "description": "Cover create, read, update, and delete",
      "status": TaskStatus.todo
    }
    response = await authenticated_client.post("/tasks/", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == payload["title"]
    assert data["description"] == payload["description"]
    assert data["status"] == TaskStatus.todo.value
    assert "id" in data

  async def test_read_own_tasks_list(self, authenticated_client: AsyncClient, test_task: list[Task]):
    response = await authenticated_client.get("/tasks/")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert any(t["id"] == test_task[0].id for t in data)

  async def test_read_single_own_task(self, authenticated_client: AsyncClient, test_task: list[Task]):
    response = await authenticated_client.get(f"/tasks/{test_task[0].id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_task[0].id
    assert data["title"] == test_task[0].title

  async def test_update_own_task(self, authenticated_client: AsyncClient, test_task: list[Task]):
    update_payload = {
      "title": "Updated task title",
      "description": test_task[0].description,
      "status": TaskStatus.done
    }

    response = await authenticated_client.patch(f"/tasks/{test_task[0].id}", json=update_payload)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_task[0].id
    assert data["title"] == "Updated task title"
    assert data["status"] == TaskStatus.done.value

  async def test_delete_own_task(self, authenticated_client: AsyncClient, test_task: list[Task]):
    delete_response = await authenticated_client.delete(f"/tasks/{test_task[0].id}")
    assert delete_response.status_code == 204

    get_response = await authenticated_client.get(f"/tasks/{test_task[0].id}")
    assert get_response.status_code == 404