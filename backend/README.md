# PodForger Backend

FastAPI-based backend for PodForger with async SQLAlchemy 2.0 and PostgreSQL.

## Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 15+
- Docker (optional, for containerized PostgreSQL)

### Setup

1. **Create virtual environment**:
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Start PostgreSQL** (using Docker):
```bash
docker-compose up -d postgres
```

4. **Configure environment**:
```bash
cp .env.example .env.dev
# Edit .env.dev with your settings
```

5. **Run database migrations**:
```bash
alembic upgrade head
```

6. **Start development server**:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Visit http://localhost:8000/docs for API documentation.

## Database Management

### Create new migration
```bash
alembic revision --autogenerate -m "Description of changes"
```

### Upgrade to latest
```bash
alembic upgrade head
```

### Downgrade one version
```bash
alembic downgrade -1
```

### View migration history
```bash
alembic history
```

## Testing

### Run all tests
```bash
pytest
```

### Run with coverage
```bash
pytest --cov=app --cov-report=html --cov-report=term-missing
```

### Run specific test file
```bash
pytest tests/unit/models/test_podcast_model.py
```

## Code Quality

### Format code
```bash
black app/ tests/
```

### Lint code
```bash
ruff check app/ tests/
```

### Type check
```bash
mypy app/
```

### Run all quality checks
```bash
black app/ tests/ && ruff check app/ tests/ && mypy app/ && pytest
```

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI application entry
│   ├── core/
│   │   ├── config.py         # Settings management
│   │   └── database.py       # Database session management
│   ├── models/               # SQLAlchemy models (38 tables)
│   │   ├── podcast.py
│   │   ├── episode.py
│   │   ├── user.py
│   │   ├── rss.py
│   │   ├── llm.py
│   │   └── ...
│   ├── schemas/              # Pydantic schemas (future)
│   ├── api/                  # API endpoints (future)
│   └── services/             # Business logic (future)
├── alembic/
│   ├── versions/             # Migration files
│   └── env.py                # Alembic configuration
├── tests/
│   ├── unit/
│   │   └── models/           # Model tests
│   └── integration/          # Integration tests
├── alembic.ini               # Alembic configuration
├── pyproject.toml            # Project configuration
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## Environment Variables

See `.env.example` for all available configuration options.

Key variables:
- `DATABASE_URL`: PostgreSQL connection string
- `DEBUG`: Enable debug mode (true/false)
- `OLLAMA_URL`: Ollama API endpoint for local LLM
- `SECRET_KEY`: JWT secret for authentication

## Database Schema

The database consists of 38 tables across 6 categories:

- **Core Platform** (8 tables): podcasts, episodes, casters, etc.
- **Authentication** (4 tables): users, sessions, API keys
- **RSS & Content** (6 tables): sources, articles, fetch jobs
- **LLM & Classification** (5 tables): configurations, usage logs
- **Task Processing** (2 tables): task queue, scheduled tasks
- **Audit & Monitoring** (3 tables): logs, incidents, metrics
- **Topics & Audio** (10 tables): topics, segments, audio files

See `docs/db_datamodel.md` for complete schema documentation.

## Development Workflow

1. Create feature branch: `git checkout -b feature/your-feature`
2. Write tests first (TDD)
3. Implement feature
4. Run quality checks
5. Create PR

## Troubleshooting

### Database connection errors
- Ensure PostgreSQL is running: `docker-compose ps`
- Check DATABASE_URL in `.env.dev`
- Verify network connectivity

### Migration errors
- Check Alembic version: `alembic current`
- Review migration file in `alembic/versions/`
- Manually fix if autogenerate missed something

### Import errors
- Ensure virtual environment is activated
- Reinstall dependencies: `pip install -r requirements.txt`

## Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [Project Documentation](../docs/)
