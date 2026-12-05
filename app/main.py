
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.documents import router as documents_router
from app.api.auth import router as auth_router
from app.core.redis import redis_client, close_redis


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Check Redis connection when application starts
    await redis_client.ping()
    print("Redis connection established successfully!")

    yield

    # Close Redis connection when application shuts down
    await close_redis()
    print("Redis connection closed.")


app = FastAPI(
    title="AI Document Platform",
    description="Smart Document Management System for Organizations",
    version="1.0.0",
    lifespan=lifespan
)


# Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(documents_router)
app.include_router(auth_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to AI Document Platform",
        "status": "Project is running successfully"
    }
