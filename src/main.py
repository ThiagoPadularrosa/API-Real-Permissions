from fastapi import FastAPI

from src.core.exceptions import register_exception_handlers
from src.core.config import get_settings
from src.core.logging import setup_logging
from src.admin.admin_routes import router as admin_router
from src.auth.auth_routes import router as auth_router
from src.tasks.task_routes import router as task_router

settings = get_settings()

setup_logging(settings.log_level, settings.log_format)

app = FastAPI(title="Task API Real Permissions")

app.include_router(auth_router)
app.include_router(task_router)
app.include_router(admin_router)
register_exception_handlers(app)

@app.get("/")
def read_root():
    return {"Hello": "World"}
