import os
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/mydb")

# 1. Create the Engine with Connection Pooling
engine = create_engine(
    DATABASE_URL,
    pool_size=10,          # Baseline open connections
    max_overflow=20,       # Extra connections allowed during traffic spikes
    pool_timeout=30,       # Seconds to wait for a connection before failing
    pool_pre_ping=True,    # Checks if connection is alive before using it
)

# 2. Configure the Session Factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 3. Scope Sessions per Request/Task
@contextmanager
def get_db_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()  # Returns the connection back to the pool
