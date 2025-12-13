# TTS Common

Common TTS infrastructure for PodForger TTS services.

This package provides shared components for TTS workers including database connection management, base job processor and worker classes, health check endpoints, and job models.

## Installation

```bash
pip install -e .

# With development dependencies
pip install -e ".[dev]"
```

## Components

### Database

Async PostgreSQL connection manager with connection pooling, transaction support, and query execution.

```python
from tts_common import Database

db = Database("postgresql://user:pass@localhost/dbname")
await db.connect()

# Execute queries
await db.execute("INSERT INTO table VALUES ($1)", value)
row = await db.fetchrow("SELECT * FROM table WHERE id = $1", id)

# Use transactions
async with db.transaction() as conn:
    await conn.execute("UPDATE ...")
    await conn.execute("INSERT ...")

await db.close()
```

### TTSJob

Data model representing a TTS processing job.

```python
from tts_common import TTSJob

# Create from database row
row = await db.fetchrow("SELECT * FROM tts_jobs WHERE job_id = $1", job_id)
job = TTSJob.from_row(row)

print(job.job_id)         # 1
print(job.script_text)    # "Hello world"
print(job.voice_files)    # ["voice1.wav", "voice2.wav"]
```

### BaseJobProcessor

Abstract base class for job processors. Implement `process_job` to handle TTS generation.

```python
from tts_common import BaseJobProcessor, TTSJob, Database
from pathlib import Path

class MyProcessor(BaseJobProcessor):
    PROVIDER_NAME = "my_provider"

    async def process_job(self, job: TTSJob) -> None:
        # Generate audio for the job
        start_time = datetime.now()

        # ... your TTS logic here ...

        # Mark completed
        await self.mark_completed(
            job_id=job.job_id,
            audio_file_path="/path/to/output.mp3",
            audio_duration_seconds=60.0,
            audio_file_size_bytes=1024000,
            processing_time_seconds=30.0,
        )

# Usage
processor = MyProcessor(db, Path("/output"))
job = await processor.poll_for_job()
if job:
    await processor.process_job(job)
```

### BaseJobWorker

Abstract base class for TTS workers with heartbeat and graceful shutdown.

```python
from tts_common import BaseJobWorker, BaseJobProcessor
from pathlib import Path

class MyWorker(BaseJobWorker):
    @property
    def provider_name(self) -> str:
        return "my_provider"

    async def _create_processor(self) -> BaseJobProcessor:
        return MyProcessor(self.db, Path(self.output_dir))

# Usage
worker = MyWorker(
    database_url="postgresql://user:pass@localhost/dbname",
    output_dir="/output",
    heartbeat_interval=30.0,
    poll_interval=5.0,
)
await worker.initialize()
await worker.start()  # Runs until shutdown signal
await worker.shutdown()
```

### Health Endpoints

Factory function to create health check endpoints for FastAPI.

```python
from fastapi import FastAPI
from tts_common import create_health_router

app = FastAPI()

def is_ready() -> bool:
    return model is not None

def get_status() -> dict:
    return {"model_loaded": model is not None}

router = create_health_router(
    service_name="my-tts-service",
    check_ready=is_ready,
    get_status=get_status,
)
app.include_router(router, prefix="/api")
```

Endpoints:
- `GET /api/health` - Returns service status (always 200)
- `GET /api/ready` - Returns 200 if ready, 503 if not

## Development

### Running Tests

```bash
pytest tests/unit/ -v --cov=src/tts_common --cov-report=term-missing
```

### Linting

```bash
ruff check src/ tests/
mypy src/
```

## Package Structure

```
tts_common/
├── pyproject.toml
├── README.md
├── src/tts_common/
│   ├── __init__.py
│   ├── db/
│   │   ├── __init__.py
│   │   └── database.py      # Database connection manager
│   ├── worker/
│   │   ├── __init__.py
│   │   ├── base_processor.py # Base job processor
│   │   └── base_worker.py    # Base job worker
│   ├── api/
│   │   ├── __init__.py
│   │   └── health.py         # Health endpoints factory
│   └── models/
│       ├── __init__.py
│       └── job.py            # TTSJob model
└── tests/
    ├── conftest.py
    ├── unit/
    │   ├── test_database.py
    │   ├── test_base_processor.py
    │   ├── test_base_worker.py
    │   ├── test_health.py
    │   └── test_job.py
    └── integration/
        └── test_database_integration.py
```

## Requirements

- Python >= 3.10
- asyncpg >= 0.29.0
- fastapi >= 0.109.0
- structlog >= 24.1.0
