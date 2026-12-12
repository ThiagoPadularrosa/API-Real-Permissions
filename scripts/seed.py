from src.db.session import async_session_factory
from src.models.user import User, UserRole
from src.models.task import Task, TaskStatus
# from src.auth.password import hash_password

async def seed():
    async with async_session_factory() as session:
        # Known users for permission testing
        alice = User(
            email="alice@example.com",
            hashed_password=hash_password("password123"),
            role=UserRole.user,
        )
        bob = User(
            email="bob@example.com",
            hashed_password=hash_password("password123"),
            role=UserRole.user,
        )
        admin = User(
            email="admin@example.com",
            hashed_password=hash_password("admin123"),
            role=UserRole.admin,
        )
        session.add_all([alice, bob, admin])
        await session.flush()  # Get IDs

        # Known tasks for ownership tests
        tasks = [
            Task(title="Alice's task", description="Owned by alice", owner_id=alice.id, status=TaskStatus.todo),
            Task(title="Bob's task", description="Owned by bob", owner_id=bob.id, status=TaskStatus.in_progress),
            Task(title="Admin's task", description="Owned by admin", owner_id=admin.id, status=TaskStatus.done),
        ]
        session.add_all(tasks)
        await session.commit()

if __name__ == "__main__":
    import asyncio
    asyncio.run(seed())