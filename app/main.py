
from fastapi import FastAPI

from app.api.documents import router as documents_router
from app.api.auth import router as auth_router


app = FastAPI(
    title="AI Document Platform",
    description="Smart Document Management System for Organizations",
    version="1.0.0"
)


app.include_router(documents_router)
app.include_router(auth_router)


@app.get("/")
def home():

    return {
        "message": "Welcome to AI Document Platform",
        "status": "Project is running successfully"
    }
