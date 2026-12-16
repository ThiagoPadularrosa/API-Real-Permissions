from fastapi import FastAPI

from src.core.exceptions import register_exception_handlers

app = FastAPI(title="Task API Real Permissions")

register_exception_handlers(app)

@app.get("/")
def read_root():
    return {"Hello": "World"}
