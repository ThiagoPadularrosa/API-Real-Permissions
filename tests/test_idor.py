from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User
from src.models.task import Task, TaskStatus


async def test_cannot_read_other_users_task(
    another_async_client: AsyncClient, test_task: list[Task]
):
  victim_task = test_task[0]
  response = await another_async_client.get(f"/tasks/{victim_task.id}")

  assert response.status_code == 404


async def test_list_tasks_only_returns_own_tasks(                                            
    another_async_client: AsyncClient, test_task: list[Task]
):
  response = await another_async_client.get("/tasks/")
  assert response.status_code == 200
  assert response.json() == []


# 2. Update isolation (PATH / PUT)
async def test_cannot_update_other_users_tasks(
    another_async_client: AsyncClient, test_task: list[Task]
):
  victim_task = test_task[0]
  response = await another_async_client.patch(
    f"/tasks/{victim_task.id}",
    json={"title": "Hacked Title", "status": TaskStatus.done},
  )

  assert response.status_code == 404


# 3. Delete Isolation (DELETE)
async def test_cannot_delete_other_user_task(
    another_async_client: AsyncClient,
    authenticated_client: AsyncClient,
    test_task: list[Task],
):
  victim_task = test_task[0]

  # Verifying that the attacker tries to delete victim's task
  delete_response = await another_async_client.delete(f"/tasks/{victim_task.id}")
  assert delete_response.status_code == 404

  # Verify the victim's task still exists
  verify_response = await authenticated_client.get(f"/tasks/{victim_task.id}")
  assert verify_response.status_code == 200
  assert verify_response.json()["title"] == victim_task.title

# 4. Privilege Escalation Check (Regular user vs. Admin endpoint)
async def test_regular_user_cannot_access_admin_routes(authenticated_client: AsyncClient):
    response = await authenticated_client.get("/admin/users")  # Adjust to your admin route
    assert response.status_code == 403