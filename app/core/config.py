
import os

from dotenv import load_dotenv


# Load environment variables from .env
load_dotenv()


# Read the JWT secret key
secret_key = os.getenv("SECRET_KEY")

# Stop the application if SECRET_KEY is missing
if not secret_key:
    raise RuntimeError(
        "SECRET_KEY is not set. Please define it in your .env file."
    )


class Settings:
    SECRET_KEY: str = secret_key
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Redis connection URL
    REDIS_URL: str = os.getenv(
        "REDIS_URL",
        "redis://localhost:6379/0"
    )

    # Groq AI API key
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")

    # Groq AI model
    GROQ_MODEL: str = "openai/gpt-oss-20b"


settings = Settings()
