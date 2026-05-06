# PodForger CLI Scripts

Auxiliary scripts and command-line tools for managing PodForger operations.

## Directory Structure

```
scripts/
├── common/
│   ├── __init__.py
│   ├── config.py          # Configuration management (env vars, .env file)
│   └── utils.py           # Shared utilities (DB, Ollama checks, formatting)
├── commands/
│   ├── __init__.py
│   ├── validate.py        # System validation checks
│   ├── deploy.py          # Container deployment and seed data
│   ├── status.py          # Status dashboard
│   ├── ingest_rss.py      # RSS article ingestion
│   ├── classify.py        # Article classification
│   └── generate_episode.py # Episode generation with polling
├── requirements.txt       # Python dependencies for CLI
└── README.md              # This file
```

## Installation

```bash
# Install dependencies
pip install -r scripts/requirements.txt
```

## Usage

All commands are accessed through the unified CLI at the project root:

```bash
# From project root
./podforger_cli.py <command>
```

### Available Commands

- **`setup`** - Interactive setup wizard
- **`validate`** - Validate system readiness
- **`deploy`** - Deploy containers and load seed data
- **`status`** - Show system status dashboard
- **`ingest-rss`** - Fetch articles from RSS sources
- **`classify`** - Classify article relevance
- **`generate-episode`** - Generate podcast episode

### Running Individual Commands

For development/debugging, commands can be run directly:

```bash
# Example: Run validation directly
python -m scripts.commands.validate

# Or with full path
python scripts/commands/validate.py
```

## Configuration

Commands read configuration from:

1. **Environment variables** (highest priority)
2. **`.env` file** in project root (created by `setup` command)
3. **Default values** in `common/config.py`

### Key Configuration Variables

```bash
# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=podforger
POSTGRES_USER=podforger
POSTGRES_PASSWORD=podforger123

# API
PODFORGER_API_URL=http://localhost:8000

# Ollama
OLLAMA_BASE_URL=http://iw-dev-01:11434
OLLAMA_MODEL_SCRIPT=gemma3:12b
OLLAMA_MODEL_CLASSIFICATION=gemma3:4b
OLLAMA_MODEL_DEFAULT=gemma3:12b

# Tavily (optional)
TAVILY_API_KEY=your_key_here
```

## Development

### Adding New Commands

1. Create command file in `commands/` directory:
   ```python
   # scripts/commands/my_command.py
   import asyncio

   async def my_command() -> bool:
       """Command implementation."""
       # Your logic here
       return True

   def main():
       """CLI entry point."""
       result = asyncio.run(my_command())
       return 0 if result else 1

   if __name__ == "__main__":
       import sys
       sys.exit(main())
   ```

2. Register in main CLI (`podforger_cli.py`):
   ```python
   from scripts.commands import my_command

   @cli.command()
   def my_command_cmd():
       """Description of command."""
       sys.exit(my_command.main())

   cli.add_command(my_command_cmd, name="my-command")
   ```

### Using Shared Utilities

```python
from scripts.common.config import config
from scripts.common.utils import (
    console,
    print_success,
    print_error,
    check_database_connectivity,
    check_ollama_connectivity,
)

# Use configuration
db_url = config.database_url
ollama_url = config.ollama_url

# Check connectivity
db_ok, db_error = await check_database_connectivity(db_url)

# Print formatted output
print_success("Operation completed")
print_error("Something went wrong")
```

## Testing

```bash
# Test individual command
python scripts/commands/validate.py

# Test via main CLI
./podforger_cli.py validate

# Dry-run with verbose output
python -c "import asyncio; from scripts.commands.validate import validate_podforger; asyncio.run(validate_podforger())"
```

## Dependencies

- **click** (≥8.1.7) - CLI framework
- **rich** (≥13.7.0) - Terminal formatting and progress bars
- **httpx** (≥0.26.0) - Async HTTP client for API calls
- **sqlalchemy** (≥2.0.25) - Database connectivity
- **asyncpg** (≥0.29.0) - Async PostgreSQL driver

## Troubleshooting

### Import Errors

```bash
# Ensure scripts directory is in Python path
export PYTHONPATH="${PYTHONPATH}:/path/to/podforger"

# Or run from project root
cd /path/to/podforger
./podforger_cli.py <command>
```

### Database Connection Issues

```bash
# Test database connectivity
python -c "
import asyncio
from scripts.common.config import config
from scripts.common.utils import check_database_connectivity

async def test():
    ok, err = await check_database_connectivity(config.database_url)
    print(f'Connected: {ok}')
    if not ok:
        print(f'Error: {err}')

asyncio.run(test())
"
```

### Ollama Connection Issues

```bash
# Test Ollama connectivity
python -c "
import asyncio
from scripts.common.config import config
from scripts.common.utils import check_ollama_connectivity

async def test():
    ok, err = await check_ollama_connectivity(
        config.ollama_url,
        config.ollama_model_default
    )
    print(f'Connected: {ok}')
    if not ok:
        print(f'Error: {err}')

asyncio.run(test())
"
```

## Documentation

- **CLI Guide**: `docs/cli-guide.md` - Comprehensive usage guide
- **Architecture**: `docs/architecture.md` - System design
- **API Design**: `docs/api-design.md` - API reference

## License

Same as parent project (see root LICENSE file).
