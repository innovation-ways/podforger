# Contributing to PodForger

Thank you for considering contributing to PodForger! This document provides guidelines and instructions for setting up your development environment and contributing to the project.

---

## Table of Contents

1. [Development Environment Setup](#development-environment-setup)
2. [Development Workflow](#development-workflow)
3. [Code Standards](#code-standards)
4. [Testing Requirements](#testing-requirements)
5. [Commit Guidelines](#commit-guidelines)
6. [Pull Request Process](#pull-request-process)
7. [Documentation](#documentation)
8. [Getting Help](#getting-help)

---

## Development Environment Setup

### Prerequisites

- **Git**: Version control
- **Docker & Docker Compose**: Container orchestration
- **Python 3.11+**: Backend development
- **Node.js 20+**: Frontend development
- **PostgreSQL Client**: Database access (optional, for direct queries)

### Initial Setup

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/podforger.git
cd podforger

# 2. Copy environment template
cp .env.example .env.dev

# 3. Edit .env.dev with your settings
nano .env.dev

# Minimum required values:
# POSTGRES_PASSWORD=your_dev_password
# SECRET_KEY=your_secret_key_min_32_chars
# LANGFUSE_SECRET_KEY=sk-lf-dev-...
# LANGFUSE_PUBLIC_KEY=pk-lf-dev-...

# 4. Start development services
docker-compose -f docker-compose.dev.yml up -d

# 5. Wait for services to be healthy
docker-compose -f docker-compose.dev.yml ps

# 6. Run database migrations
docker-compose -f docker-compose.dev.yml exec backend alembic upgrade head

# 7. Create test admin user
docker-compose -f docker-compose.dev.yml exec backend python -m app.scripts.create_admin
```

### Verify Setup

```bash
# Check backend health
curl http://localhost:8000/health

# Check frontend
curl http://localhost:3000

# Check Langfuse
curl http://localhost:3001

# Check Mailhog (email testing)
open http://localhost:8025
```

### IDE Setup (VS Code Recommended)

**Install Extensions**:
- Python (Microsoft)
- Pylance (Microsoft)
- Black Formatter
- Ruff
- ESLint
- Prettier

**Settings** (`.vscode/settings.json`):
```json
{
  "python.linting.enabled": true,
  "python.linting.ruffEnabled": true,
  "python.formatting.provider": "black",
  "python.formatting.blackArgs": ["--line-length=120"],
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.organizeImports": true
  },
  "python.testing.pytestEnabled": true,
  "python.testing.pytestArgs": ["tests"]
}
```

---

## Development Workflow

### Branch Strategy

We use **Git Flow** with feature branches:

```
main (production-ready code)
  └─ develop (integration branch)
      ├─ feature/add-rss-classification
      ├─ feature/episode-generation-pipeline
      ├─ bugfix/fix-audio-concatenation
      └─ hotfix/security-patch
```

### Starting New Work

```bash
# 1. Ensure you're on develop and up-to-date
git checkout develop
git pull origin develop

# 2. Create feature branch
git checkout -b feature/your-feature-name

# 3. Make changes following TDD workflow (see below)

# 4. Commit changes
git add .
git commit -m "Add feature: description"

# 5. Push branch
git push -u origin feature/your-feature-name

# 6. Open pull request on GitHub
```

### TDD Workflow (MANDATORY)

**ALWAYS** follow the Red-Green-Refactor cycle:

```bash
# 1. 🔴 RED: Write failing test
# Create test file: tests/unit/services/test_new_feature.py
cat > tests/unit/services/test_new_feature.py <<EOF
import pytest
from app.services.new_feature import do_something

def test_do_something_returns_expected_result():
    result = do_something(input_data)
    assert result == expected_output
EOF

# Run test - should FAIL
docker-compose -f docker-compose.dev.yml exec backend pytest tests/unit/services/test_new_feature.py
# ❌ FAILED - ImportError or AssertionError (expected)

# 2. 🟢 GREEN: Write minimal implementation
cat > backend/app/services/new_feature.py <<EOF
def do_something(input_data):
    return expected_output  # Minimal implementation
EOF

# Run test - should PASS
docker-compose -f docker-compose.dev.yml exec backend pytest tests/unit/services/test_new_feature.py
# ✅ PASSED

# 3. 🔵 REFACTOR: Improve code quality
# Refactor implementation while keeping tests green
# Add more edge case tests
# Ensure 80%+ coverage

# Verify coverage
docker-compose -f docker-compose.dev.yml exec backend pytest --cov=backend.app.services.new_feature --cov-report=term-missing
# Coverage: 85% (meets requirement)
```

### Running Tests

```bash
# Run all tests
docker-compose -f docker-compose.dev.yml exec backend pytest

# Run specific test file
docker-compose -f docker-compose.dev.yml exec backend pytest tests/unit/services/test_topic_generation.py

# Run tests matching pattern
docker-compose -f docker-compose.dev.yml exec backend pytest -k "test_generate"

# Run with coverage report
docker-compose -f docker-compose.dev.yml exec backend pytest --cov=backend --cov-report=html

# View coverage report
open htmlcov/index.html

# Run tests with verbose output
docker-compose -f docker-compose.dev.yml exec backend pytest -v

# Run tests and stop on first failure
docker-compose -f docker-compose.dev.yml exec backend pytest -x
```

### Code Quality Checks

```bash
# Run all quality checks before committing
./scripts/quality-check.sh

# Or run individually:

# 1. Linting (Ruff)
docker-compose -f docker-compose.dev.yml exec backend ruff check backend/

# 2. Formatting (Black)
docker-compose -f docker-compose.dev.yml exec backend black --check backend/

# 3. Type checking (MyPy)
docker-compose -f docker-compose.dev.yml exec backend mypy backend/

# 4. Tests with coverage
docker-compose -f docker-compose.dev.yml exec backend pytest --cov=backend --cov-fail-under=80

# Fix formatting automatically
docker-compose -f docker-compose.dev.yml exec backend black backend/

# Fix linting issues automatically
docker-compose -f docker-compose.dev.yml exec backend ruff check --fix backend/
```

### Database Migrations

```bash
# Create new migration
docker-compose -f docker-compose.dev.yml exec backend alembic revision --autogenerate -m "Add new table"

# Review generated migration
cat database/migrations/versions/XXXX_add_new_table.py

# Apply migrations
docker-compose -f docker-compose.dev.yml exec backend alembic upgrade head

# Rollback one migration
docker-compose -f docker-compose.dev.yml exec backend alembic downgrade -1

# Check current migration status
docker-compose -f docker-compose.dev.yml exec backend alembic current

# View migration history
docker-compose -f docker-compose.dev.yml exec backend alembic history
```

**IMPORTANT**: Always update `docs/db_datamodel.md` after schema changes!

### Debugging

**Backend Debugging**:

```bash
# View logs
docker-compose -f docker-compose.dev.yml logs -f backend

# Access backend shell
docker-compose -f docker-compose.dev.yml exec backend bash

# Access PostgreSQL
docker-compose -f docker-compose.dev.yml exec postgres psql -U podforger -d podforger_dev

# Run interactive Python shell with app context
docker-compose -f docker-compose.dev.yml exec backend python -m app.scripts.shell
```

**Frontend Debugging**:

```bash
# View frontend logs
docker-compose -f docker-compose.dev.yml logs -f frontend

# Access frontend shell
docker-compose -f docker-compose.dev.yml exec frontend sh

# View Next.js build output
docker-compose -f docker-compose.dev.yml exec frontend npm run build
```

---

## Code Standards

### Python Code Standards

**PEP 8 Compliance** with these modifications:
- Line length: 120 characters (not 79)
- Use `black` for formatting (opinionated, no debates)
- Use `ruff` for linting (replaces flake8, isort, etc.)

**Naming Conventions**:
```python
# Functions and variables: snake_case
def generate_episode_script(episode_id: int) -> dict:
    podcast_title = get_podcast_title(episode_id)

# Classes: PascalCase
class EpisodeGenerator:
    pass

# Constants: UPPER_SNAKE_CASE
MAX_ARTICLES_PER_EPISODE = 20
DEFAULT_TEMPERATURE = 0.7

# Private methods/attributes: _leading_underscore
def _internal_helper_function():
    pass

class MyClass:
    def __init__(self):
        self._internal_state = {}
```

**Type Hints Required**:
```python
# ✅ GOOD: Type hints on all function signatures
async def fetch_articles(
    db: AsyncSession,
    podcast_id: int,
    date_from: datetime,
    date_to: datetime,
) -> list[dict]:
    """Fetch articles for podcast within date range"""
    pass

# ❌ BAD: No type hints
async def fetch_articles(db, podcast_id, date_from, date_to):
    pass
```

**Import Organization**:
```python
# 1. Standard library
import json
import logging
from datetime import datetime
from typing import Optional

# 2. Third-party libraries
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
import structlog

# 3. Local imports
from app.core.database import get_db
from app.models.episode import Episode
from app.services.llm import generate_topics
```

### TypeScript/JavaScript Code Standards

**Naming Conventions**:
```typescript
// Variables and functions: camelCase
const episodeId = 123;
function generateEpisode(podcastId: number) {}

// Classes and types: PascalCase
class EpisodeGenerator {}
type EpisodeData = { id: number; title: string };

// Constants: UPPER_SNAKE_CASE
const MAX_EPISODE_LENGTH = 3600;

// React components: PascalCase
export default function EpisodeList() {}
```

**React/Next.js Patterns**:
```typescript
// Use functional components with TypeScript
interface EpisodeCardProps {
  episode: Episode;
  onPlay: (id: number) => void;
}

export function EpisodeCard({ episode, onPlay }: EpisodeCardProps) {
  return (
    <div onClick={() => onPlay(episode.id)}>
      {episode.title}
    </div>
  );
}

// Use Next.js 15 App Router patterns
// app/episodes/[id]/page.tsx
export default async function EpisodePage({ params }: { params: { id: string } }) {
  const episode = await fetchEpisode(parseInt(params.id));
  return <EpisodeDetail episode={episode} />;
}
```

### SQL Standards

```sql
-- Use uppercase for SQL keywords
SELECT episode_id, title, status
FROM episodes
WHERE status = 'completed'
ORDER BY created DESC
LIMIT 10;

-- Use snake_case for column names
CREATE TABLE episode_segments (
    segment_id SERIAL PRIMARY KEY,
    episode_id INTEGER NOT NULL REFERENCES episodes(episode_id),
    segment_type VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Add indexes for foreign keys and common queries
CREATE INDEX idx_episode_segments_episode_id ON episode_segments(episode_id);
```

---

## Testing Requirements

### Test Coverage Requirements

- **Unit Tests**: 90%+ coverage
- **Integration Tests**: All critical user journeys
- **Contract Tests**: All external service interfaces
- **Overall Coverage**: Minimum 80%

### Test Structure

```
tests/
├── unit/                       # Unit tests (fast, isolated)
│   ├── api/
│   │   └── test_episodes.py
│   ├── services/
│   │   ├── test_topic_generation.py
│   │   ├── test_classification.py
│   │   └── test_script_generation.py
│   └── models/
│       └── test_episode.py
├── integration/                # Integration tests (slower, database)
│   ├── test_episode_workflow.py
│   ├── test_rss_fetch.py
│   └── test_audio_generation.py
├── contracts/                  # Contract tests (external services)
│   ├── test_ollama_contract.py
│   ├── test_audio_api_contract.py
│   └── test_trafilatura_contract.py
└── conftest.py                # Shared fixtures
```

### Test Naming Convention

```python
# Pattern: test_<function>_<scenario>_<expected_result>

def test_generate_topics_with_valid_articles_returns_topics():
    """Should generate topics from valid articles"""
    pass

def test_generate_topics_with_empty_articles_returns_empty_list():
    """Should return empty list when no articles provided"""
    pass

def test_generate_topics_with_llm_error_raises_exception():
    """Should raise LLMError when LLM fails"""
    pass

def test_classify_article_with_high_relevance_returns_high_score():
    """Should return score > 80 for highly relevant article"""
    pass
```

### Test Organization (AAA Pattern)

```python
def test_episode_generation_creates_segments():
    """Should create intro, topic, and outro segments"""

    # Arrange
    episode_id = 123
    topics = [{"id": 1, "title": "AI News"}]
    casters = [{"id": 1, "name": "Alex"}]
    llm_config = {"provider": "ollama", "model": "llama3.1"}

    # Act
    result = await generate_episode_script(episode_id, topics, casters, llm_config)

    # Assert
    assert len(result["segments"]) == 3
    assert result["segments"][0]["type"] == "intro"
    assert result["segments"][1]["type"] == "topic"
    assert result["segments"][2]["type"] == "outro"
```

### Mocking External Dependencies

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_fetch_articles_from_trafilatura():
    """Should extract full article content via Trafilatura API"""

    # Mock Trafilatura API response
    mock_response = {
        "content": "Full article content here...",
        "title": "Article Title",
        "author": "Author Name",
    }

    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value.json.return_value = mock_response
        mock_post.return_value.status_code = 200

        result = await extract_article_content("https://example.com/article")

        assert result["content"] == "Full article content here..."
        mock_post.assert_called_once()
```

---

## Commit Guidelines

### Commit Message Format

Use **Conventional Commits** format:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, no logic change)
- `refactor`: Code refactoring (no feature change, no bug fix)
- `test`: Adding or updating tests
- `chore`: Build process, dependencies, tooling

**Examples**:

```bash
# Simple feature
git commit -m "feat(episodes): add episode generation endpoint"

# Bug fix with details
git commit -m "fix(classification): handle empty article content

Previously crashed when article had no content.
Now returns score of 0 for empty articles.

Fixes #123"

# Breaking change
git commit -m "feat(api): change episode status enum values

BREAKING CHANGE: Episode status 'in_progress' renamed to 'generating'
to better reflect the actual state.

Migration provided to update existing data."

# Documentation
git commit -m "docs(architecture): update deployment diagram"

# Tests
git commit -m "test(topic-generation): add edge case tests for empty input"
```

### Commit Best Practices

- ✅ **Atomic commits**: One logical change per commit
- ✅ **Descriptive messages**: Explain *what* and *why*, not *how*
- ✅ **Present tense**: "Add feature" not "Added feature"
- ✅ **Reference issues**: Include "Fixes #123" or "Relates to #456"
- ❌ **No generic messages**: "Fix stuff", "Update files", "WIP"

---

## Pull Request Process

### Before Creating PR

1. **Ensure tests pass**:
   ```bash
   docker-compose -f docker-compose.dev.yml exec backend pytest --cov=backend --cov-fail-under=80
   ```

2. **Run code quality checks**:
   ```bash
   docker-compose -f docker-compose.dev.yml exec backend black backend/
   docker-compose -f docker-compose.dev.yml exec backend ruff check backend/
   docker-compose -f docker-compose.dev.yml exec backend mypy backend/
   ```

3. **Update documentation**:
   - `docs/db_datamodel.md` if schema changed
   - `docs/api-design.md` if API changed
   - `docs/architecture.md` if components added
   - `docs/project_roadmap.md` to mark tasks complete

4. **Rebase on develop**:
   ```bash
   git fetch origin
   git rebase origin/develop
   ```

### Creating Pull Request

1. **Push branch**:
   ```bash
   git push -u origin feature/your-feature-name
   ```

2. **Open PR on GitHub** with this template:

   ```markdown
   ## Description
   Brief description of what this PR does.

   ## Type of Change
   - [ ] Bug fix
   - [ ] New feature
   - [ ] Breaking change
   - [ ] Documentation update

   ## Changes
   - Added episode generation endpoint
   - Updated database schema with new status
   - Added Langfuse tracking for LLM calls

   ## Testing
   - [ ] Unit tests added (90%+ coverage)
   - [ ] Integration tests added for critical paths
   - [ ] Manual testing performed
   - [ ] All tests passing

   ## Documentation
   - [ ] Updated relevant documentation
   - [ ] Added/updated docstrings
   - [ ] Updated API specs if applicable

   ## Checklist
   - [ ] Code follows project style guidelines
   - [ ] Tests cover new functionality
   - [ ] Documentation updated
   - [ ] No breaking changes (or documented with migration)
   - [ ] PR title follows conventional commit format

   ## Related Issues
   Fixes #123
   Relates to #456
   ```

3. **Request reviewers** (if team members available)

### PR Review Process

**Automated Checks**:
- ✅ All tests pass
- ✅ Coverage >= 80%
- ✅ Linting passes (black, ruff)
- ✅ Type checking passes (mypy)
- ✅ No security vulnerabilities (safety check)

**Manual Review** (if applicable):
- Code quality and readability
- Architecture alignment
- Security considerations
- Performance implications
- Documentation completeness

### Merging

**Merge Strategy**: Squash and merge to keep clean history

```bash
# After PR approval, squash commits and merge
git checkout develop
git merge --squash feature/your-feature-name
git commit -m "feat(scope): concise description of entire PR"
git push origin develop

# Delete feature branch
git branch -d feature/your-feature-name
git push origin --delete feature/your-feature-name
```

---

## Documentation

### What to Document

**Always Document**:
- New API endpoints (`docs/api-design.md`)
- Database schema changes (`docs/db_datamodel.md`)
- Architecture changes (`docs/architecture.md`)
- Configuration changes (`docs/infrastructure.md`)
- Complex business logic (inline comments + docstrings)

**Update When Changed**:
- `docs/project_roadmap.md` - Mark tasks complete
- `CLAUDE.md` - Add new patterns or conventions
- `README.md` - Update features, requirements, or setup

### Documentation Style

**API Documentation**:
```python
@router.post(
    "/episodes/generate",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Generate new episode",
    description="Triggers async episode generation for specified podcast and date",
    response_description="Episode created and queued for generation",
    responses={
        202: {"description": "Episode queued successfully"},
        404: {"description": "Podcast not found"},
        422: {"description": "Invalid date format"},
    },
)
async def generate_episode(request: EpisodeGenerateRequest):
    """Generate new podcast episode (async)"""
    pass
```

**Function Docstrings**:
```python
async def classify_article(
    article: dict,
    podcast_criteria: str,
    llm_config: dict,
) -> dict:
    """Classify article relevance using LLM.

    Uses configured LLM to score article relevance (0-100) based on
    podcast criteria. Tracks cost and performance via Langfuse.

    Args:
        article: Article dict with keys: id, title, content, url
        podcast_criteria: Podcast relevance criteria description
        llm_config: LLM configuration with provider, model, temperature

    Returns:
        Dict with keys:
            - score: Relevance score 0-100
            - reason: Brief explanation of score
            - cost_usd: Cost of LLM call
            - langfuse_trace_id: Trace ID for observability

    Raises:
        LLMError: If LLM API call fails
        ValidationError: If article data is invalid

    Example:
        >>> article = {"id": 1, "title": "AI News", "content": "..."}
        >>> criteria = "Technology news focusing on AI and ML"
        >>> config = {"provider": "ollama", "model": "llama3.1"}
        >>> result = await classify_article(article, criteria, config)
        >>> result["score"]
        85
    """
    pass
```

---

## Getting Help

### Resources

- **Documentation**: `docs/` directory
- **Architecture**: `docs/architecture.md`
- **Database Schema**: `docs/db_datamodel.md`
- **API Design**: `docs/api-design.md`
- **Roadmap**: `docs/project_roadmap.md`

### Common Issues

**Database Connection Errors**:
```bash
# Ensure PostgreSQL is running
docker-compose -f docker-compose.dev.yml ps postgres

# Check logs
docker-compose -f docker-compose.dev.yml logs postgres

# Recreate database
docker-compose -f docker-compose.dev.yml down -v
docker-compose -f docker-compose.dev.yml up -d
```

**Test Failures**:
```bash
# Run tests with verbose output
docker-compose -f docker-compose.dev.yml exec backend pytest -vv

# Run single test for debugging
docker-compose -f docker-compose.dev.yml exec backend pytest tests/unit/services/test_topic_generation.py::test_generate_topics_with_valid_articles -vv

# Clear pytest cache
docker-compose -f docker-compose.dev.yml exec backend pytest --cache-clear
```

**Import Errors**:
```bash
# Rebuild backend container
docker-compose -f docker-compose.dev.yml build backend
docker-compose -f docker-compose.dev.yml up -d backend

# Verify Python path
docker-compose -f docker-compose.dev.yml exec backend python -c "import sys; print(sys.path)"
```

### Questions?

- **GitHub Issues**: Open an issue for bugs or feature requests
- **GitHub Discussions**: Ask questions or discuss ideas
- **Email**: [admin@podforger.com](mailto:admin@podforger.com)

---

## Quick Reference

### Common Commands

```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# Stop development environment
docker-compose -f docker-compose.dev.yml down

# View logs
docker-compose -f docker-compose.dev.yml logs -f [service]

# Run tests
docker-compose -f docker-compose.dev.yml exec backend pytest

# Run with coverage
docker-compose -f docker-compose.dev.yml exec backend pytest --cov=backend --cov-report=html

# Format code
docker-compose -f docker-compose.dev.yml exec backend black backend/

# Lint code
docker-compose -f docker-compose.dev.yml exec backend ruff check backend/

# Type check
docker-compose -f docker-compose.dev.yml exec backend mypy backend/

# Database migrations
docker-compose -f docker-compose.dev.yml exec backend alembic upgrade head
docker-compose -f docker-compose.dev.yml exec backend alembic revision --autogenerate -m "description"

# Access backend shell
docker-compose -f docker-compose.dev.yml exec backend bash

# Access database
docker-compose -f docker-compose.dev.yml exec postgres psql -U podforger -d podforger_dev
```

### Development Checklist

Before committing:
- [ ] Tests written first (TDD)
- [ ] All tests passing
- [ ] Coverage >= 80%
- [ ] Code formatted (black)
- [ ] Linting passes (ruff)
- [ ] Type checking passes (mypy)
- [ ] Documentation updated
- [ ] Commit message follows conventions

Before creating PR:
- [ ] Rebased on develop
- [ ] All checks pass
- [ ] Documentation complete
- [ ] PR template filled out
- [ ] Related issues linked

---

Thank you for contributing to PodForger! 🎙️
