# PodForger Installation Guide

Quick guide to get PodForger CLI up and running.

---

## Prerequisites

Before installing PodForger, ensure you have:

- **Python 3.11+**
  ```bash
  python3 --version  # Should show 3.11 or higher
  ```

- **pip** (Python package manager)
  ```bash
  pip --version
  ```

- **Docker & Docker Compose**
  ```bash
  docker --version
  docker-compose --version
  ```

- **Ollama** (for LLM support)
  ```bash
  curl http://localhost:11434/api/tags  # Or your Ollama host
  ```

---

## Installation Steps

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/podforger.git
cd podforger
```

### 2. Create Virtual Environment (Recommended)

Modern Linux systems require virtual environments for Python packages.

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Your prompt will show (venv)
```

**📖 Detailed venv guide**: See [`SETUP_VENV.md`](SETUP_VENV.md) for troubleshooting and best practices.

### 3. Install CLI Dependencies

```bash
pip install -r scripts/requirements.txt
```

This installs:
- `click` - CLI framework
- `rich` - Terminal formatting
- `httpx` - HTTP client for API calls
- `sqlalchemy` - Database connectivity
- `asyncpg` - Async PostgreSQL driver

**Verify installation**:
```bash
./podforger_cli.py --version
# Output: PodForger CLI, version 0.1.0
```

### 4. Run Setup Wizard

```bash
./podforger_cli.py setup
```

This will prompt you for:
- Database configuration (host, port, user, password)
- Ollama URL and model names
- (Optional) Tavily API key

**Tip**: Press Enter to accept defaults, which match the docker-compose.yml settings.

### 5. Deploy Containers

```bash
./podforger_cli.py deploy
```

This will:
1. Start PostgreSQL container
2. Wait for database to be ready
3. Run Alembic migrations (if needed)
4. Load seed data (if requested)

**Seed data includes**:
- 1 Podcast: "PodForger Tech Cast"
- 3 Casters: Alex, Jordan, Sam
- 3 RSS Sources: TechCrunch, Ars Technica, The Verge
- 5 LLM Configurations

### 6. Validate Installation

```bash
./podforger_cli.py validate
```

Expected output:
```
✅ SYSTEM READY
All checks passed! PodForger is ready for episode generation.
```

---

## Quick Start After Installation

### Generate Your First Episode

```bash
# 1. Fetch articles from RSS sources
./podforger_cli.py ingest-rss

# 2. Classify article relevance
./podforger_cli.py classify

# 3. Generate podcast episode
./podforger_cli.py generate-episode

# 4. Check status
./podforger_cli.py status
```

---

## Troubleshooting

### Issue: "Missing required dependencies"

**Symptom**:
```
❌ Missing required dependencies:
   • asyncpg
```

**Solution**:
```bash
pip install -r scripts/requirements.txt
```

Or install individually:
```bash
pip install asyncpg
```

---

### Issue: "Permission denied: ./podforger_cli.py"

**Symptom**:
```
bash: ./podforger_cli.py: Permission denied
```

**Solution**:
```bash
chmod +x podforger_cli.py
```

Or run with python directly:
```bash
python3 podforger_cli.py <command>
```

---

### Issue: "docker-compose not found"

**Symptom**:
```
❌ Failed to check containers: docker-compose not found
```

**Solution**: Install Docker Compose
- **Linux**: `sudo apt-get install docker-compose`
- **macOS**: Included with Docker Desktop
- **Windows**: Included with Docker Desktop

---

### Issue: "PostgreSQL failed to become ready"

**Symptom**:
```
❌ PostgreSQL failed to become ready after 60s
```

**Possible Causes**:
1. Wrong database password (check `.env` file)
2. Port 5432 already in use
3. Docker container failed to start

**Solutions**:

**Check container status**:
```bash
docker ps -a | grep postgres
```

**View container logs**:
```bash
docker logs podforger_postgres
```

**Check if port is in use**:
```bash
sudo lsof -i :5432  # Linux/Mac
netstat -ano | findstr :5432  # Windows
```

**Restart containers**:
```bash
./podforger_cli.py deploy
# Select: 2. Restart all containers
```

---

### Issue: "Ollama model not found"

**Symptom**:
```
❌ Script Generation (gemma3:12b): Model 'gemma3:12b' not found
```

**Solution**: Pull required models
```bash
ollama pull gemma3:12b
ollama pull gemma3:4b
```

**Verify models**:
```bash
ollama list
```

---

## Configuration Files

After installation, you'll have:

### `.env` (Created by setup)
```bash
# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=podforger
POSTGRES_USER=podforger
POSTGRES_PASSWORD=podforger_dev

# Ollama
OLLAMA_BASE_URL=http://iw-dev-01:11434
OLLAMA_MODEL_SCRIPT=gemma3:12b
OLLAMA_MODEL_CLASSIFICATION=gemma3:4b
OLLAMA_MODEL_DEFAULT=gemma3:12b
```

### Editing Configuration

**Option 1**: Re-run setup
```bash
./podforger_cli.py setup
```

**Option 2**: Edit `.env` manually
```bash
nano .env  # or vim, code, etc.
```

Then restart containers:
```bash
docker-compose restart
```

---

## Uninstallation

### Remove Containers and Data

```bash
cd backend
docker-compose down -v  # -v removes volumes (data)
```

### Remove CLI Dependencies

```bash
pip uninstall click rich httpx sqlalchemy asyncpg
```

### Remove Repository

```bash
cd ..
rm -rf podforger
```

---

## Next Steps

- **Full CLI Guide**: See [`docs/cli-guide.md`](docs/cli-guide.md)
- **Architecture**: See [`docs/architecture.md`](docs/architecture.md)
- **Database Schema**: See [`docs/db_datamodel.md`](docs/db_datamodel.md)
- **API Reference**: See [`docs/api-design.md`](docs/api-design.md)

---

## Support

For issues or questions:
- **GitHub Issues**: https://github.com/yourusername/podforger/issues
- **Documentation**: `docs/` directory
- **CLI Help**: `./podforger_cli.py --help`

---

**Document Version**: 1.0
**Last Updated**: 2025-10-26
**Tested On**: Python 3.11, Docker 24.x, Ubuntu 22.04
