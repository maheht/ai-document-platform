# AI Document Platform

A document management platform built with **Python and FastAPI**, featuring secure authentication, document processing, Redis caching, background tasks, and AI-powered document summarization.

**Status:** Version 1.0 – Completed

**GitHub:** [maheht/ai-document-platform](https://github.com/maheht/ai-document-platform)

## Features

### Authentication & Security
- User registration and login
- JWT-based authentication
- Password hashing using Argon2
- Protected API endpoints
- User-specific document access

### Document Management
- Upload PDF and image files
- Download and delete documents
- Update document information
- Search and filter documents
- Sorting and pagination
- File type and size validation
- Secure file ownership validation

### AI Document Processing
- PDF text extraction using PyPDF
- AI-powered document summarization using Groq API
- Background document processing with Celery
- AI summary storage in PostgreSQL
- Processing status and error tracking

### Performance & Background Processing
- Redis caching
- Celery background tasks
- Asynchronous task processing
- Cache invalidation after document updates

### Testing
- Automated tests using Pytest
- API endpoint testing
- Authentication and authorization tests
- Document management and file handling tests

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API framework |
| PostgreSQL | Relational database |
| SQLAlchemy | ORM |
| Alembic | Database migrations |
| Redis | Caching and message broker |
| Celery | Background task processing |
| JWT | Authentication |
| Argon2 | Password hashing |
| Groq API | AI summarization |
| Pytest | Automated testing |
| Docker | Containerization |

## Architecture

The application uses a modular backend architecture:

- **FastAPI:** Handles HTTP requests and API endpoints.
- **PostgreSQL:** Stores users and document information.
- **Redis:** Provides caching and task broker functionality.
- **Celery Worker:** Processes uploaded documents in the background.
- **Groq API:** Generates AI summaries from extracted document text.

## Running with Docker

### 1. Clone the repository

```bash
git clone https://github.com/maheht/ai-document-platform.git
cd ai-document-platform
```

### 2. Configure environment variables

Create a `.env` file and configure the required environment variables:

```env
SECRET_KEY=your_secure_secret_key
DATABASE_URL=your_database_url
REDIS_URL=redis://redis:6379/0
GROQ_API_KEY=your_groq_api_key
```

Use secure values for production and never commit your `.env` file.

### 3. Build and start the application

```bash
docker compose up --build
```

### 4. Run database migrations

```bash
docker compose exec api alembic upgrade head
```

### 5. Access the API

- API: http://localhost:8000
- Swagger Documentation: http://localhost:8000/docs

## Testing

Run the automated test suite:

```bash
docker compose exec api pytest
```

## Project Goals

This project was developed to demonstrate practical backend development skills, including:

- REST API development
- Database design and migrations
- Authentication and authorization
- File handling and validation
- Caching strategies
- Background task processing
- Third-party AI API integration
- Automated testing
- Docker-based development

## Future Improvements

- Production deployment
- Enhanced monitoring and logging
- Additional document formats
- Advanced AI document analysis

## Author

**Mah**

GitHub: [https://github.com/maheht](https://github.com/maheht)

---

*This project is part of my Python Backend Development portfolio.*
