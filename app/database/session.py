
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


# Load environment variables from .env
load_dotenv()


# Read database connection URL
DATABASE_URL = os.getenv("DATABASE_URL")

# Stop if DATABASE_URL is missing
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Please define it in your .env file."
    )


# Create database engine
engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True
)


# Create database sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# Database dependency for FastAPI endpoints
def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
