
from groq import Groq

from app.core.config import settings


def summarize_text(text: str) -> str:
    """
    Generate a summary of a document using Groq AI.
    """

    if not text or not text.strip():
        raise ValueError("Document text cannot be empty.")

    if not settings.GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is not configured in the .env file."
        )

    client = Groq(
        api_key=settings.GROQ_API_KEY
    )

    response = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an assistant specialized in summarizing "
                    "business and organizational documents. "
                    "Create clear, accurate, and structured summaries. "
                    "Do not invent information that is not in the document."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Please summarize the following document. "
                    "Include its main topics, important points, "
                    "and key conclusions:\n\n"
                    f"{text}"
                ),
            },
        ],
        temperature=0.3,
        max_tokens=1500,
    )

    summary = response.choices[0].message.content

    if not summary:
        raise RuntimeError("Groq returned an empty summary.")

    return summary.strip()

