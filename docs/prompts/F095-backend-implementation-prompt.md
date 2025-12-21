# F095 Backend Implementation Prompt

**Feature**: F095 - Podcast Generation Instructions (LLM Description)
**Component**: Backend (Python/FastAPI)
**Design Document**: `docs/design/DD-F095-LLM-Description.md`

---

## Context

You are implementing the backend portion of F095, which adds a new `description_llm` field to podcasts. This field allows users to provide detailed, private instructions for the AI about how their podcast content should be generated.

**Key Points**:
- New TEXT column in podcasts table (nullable, max 5000 chars)
- Included in all LLM prompts for classification, topics, and scripts
- NOT returned in public API endpoints
- Must be validated for prompt injection

---

## Pre-Implementation Checklist

Before starting, verify:
- [ ] Read the design document: `docs/design/DD-F095-LLM-Description.md`
- [ ] Read `CLAUDE.md` for project conventions
- [ ] Understand the existing podcast model: `backend/app/models/podcast.py`
- [ ] Understand the existing schemas: `backend/app/schemas/podcast.py`
- [ ] Understand prompt template service: `backend/app/services/prompt_template_service.py`
- [ ] Understand prompt injection validator: `backend/app/services/prompt_injection_validator.py`

---

## TDD Implementation Order

Follow strict TDD (Red-Green-Refactor):

### Phase 1: Schema Tests & Implementation

**1.1 RED - Write failing schema tests**

Create `backend/tests/unit/schemas/test_podcast_f095_schema.py`:

```python
"""Unit tests for F095 podcast schema changes."""

import pytest
from pydantic import ValidationError
from app.schemas.podcast import PodcastCreate, PodcastUpdate, PodcastResponse


class TestPodcastSchemaF095:
    """Tests for description_llm field validation."""

    def test_podcast_create_with_description_llm(self):
        """PodcastCreate should accept descriptionLlm field."""
        data = PodcastCreate(
            title="Test Podcast",
            description="Short description",
            descriptionLlm="Detailed AI instructions for content generation",
        )
        assert data.description_llm == "Detailed AI instructions for content generation"

    def test_podcast_create_description_llm_optional(self):
        """descriptionLlm should be optional."""
        data = PodcastCreate(title="Test Podcast")
        assert data.description_llm is None

    def test_podcast_create_description_llm_max_length(self):
        """descriptionLlm should enforce 5000 char limit."""
        long_text = "a" * 5001
        with pytest.raises(ValidationError):
            PodcastCreate(title="Test", descriptionLlm=long_text)

    def test_podcast_create_description_max_length_reduced(self):
        """description should enforce 500 char limit."""
        long_text = "a" * 501
        with pytest.raises(ValidationError):
            PodcastCreate(title="Test", description=long_text)

    def test_podcast_update_with_description_llm(self):
        """PodcastUpdate should accept descriptionLlm field."""
        data = PodcastUpdate(descriptionLlm="Updated AI instructions")
        assert data.description_llm == "Updated AI instructions"

    def test_podcast_response_includes_description_llm(self):
        """PodcastResponse should include descriptionLlm field."""
        from datetime import datetime
        data = PodcastResponse(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
            description_llm="AI instructions",
        )
        assert data.description_llm == "AI instructions"

    def test_podcast_response_serializes_to_camel_case(self):
        """descriptionLlm should serialize to camelCase."""
        from datetime import datetime
        data = PodcastResponse(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
            description_llm="AI instructions",
        )
        json_data = data.model_dump(by_alias=True)
        assert "descriptionLlm" in json_data
```

Run tests - they should FAIL:
```bash
pytest backend/tests/unit/schemas/test_podcast_f095_schema.py -v
```

**1.2 GREEN - Implement schema changes**

Modify `backend/app/schemas/podcast.py`:

1. In `PodcastCreate`:
   - Change `description` max_length from 1000 to 500
   - Add `description_llm` field after `description`

2. In `PodcastUpdate`:
   - Change `description` max_length from 1000 to 500
   - Add `description_llm` field after `description`

3. In `PodcastResponse`:
   - Add `description_llm` field after `description`

Run tests - they should PASS:
```bash
pytest backend/tests/unit/schemas/test_podcast_f095_schema.py -v
```

---

### Phase 2: Database Migration

**2.1 Create Alembic migration**

```bash
cd backend
alembic revision -m "F095: Add description_llm column to podcasts"
```

Edit the generated file:

```python
"""F095: Add description_llm column to podcasts table.

Revision ID: f095_add_description_llm
Revises: <auto-detected>
Create Date: 2025-12-21
"""

from alembic import op
import sqlalchemy as sa

revision = 'f095_add_description_llm'
down_revision = '<auto-detected>'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add description_llm column to podcasts table."""
    op.add_column(
        'podcasts',
        sa.Column(
            'description_llm',
            sa.Text(),
            nullable=True,
            comment='F095: Private AI generation instructions for the podcast'
        )
    )


def downgrade() -> None:
    """Remove description_llm column from podcasts table."""
    op.drop_column('podcasts', 'description_llm')
```

**2.2 Update model**

Modify `backend/app/models/podcast.py`:

Add after line 46 (after `topic_focus`):
```python
# F095: LLM Generation Instructions
description_llm = Column(
    Text,
    nullable=True,
    comment="F095: Private AI generation instructions for content generation"
)
```

**2.3 Run migration**

```bash
alembic upgrade head
```

**2.4 Verify migration**

```bash
alembic downgrade -1
alembic upgrade head
```

---

### Phase 3: Service Tests & Implementation

**3.1 RED - Write failing service tests**

Create `backend/tests/unit/services/test_article_classification_f095.py`:

```python
"""Unit tests for F095 article classification with LLM instructions."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.services.article_classification_service import ArticleClassificationService


class TestArticleClassificationF095:
    """Tests for LLM instructions in classification prompts."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create classification service with mocks."""
        svc = ArticleClassificationService(session=mock_session)
        svc.prompt_service = MagicMock()
        svc.prompt_service.get_prompt = AsyncMock(return_value="Mocked prompt")
        svc.validator = MagicMock()
        svc.validator.sanitize_content = MagicMock(return_value="sanitized content")
        return svc

    @pytest.mark.asyncio
    async def test_build_prompt_includes_llm_instructions(self, service):
        """Classification prompt should include podcast LLM instructions."""
        mock_article = MagicMock()
        mock_article.title = "Test Article"
        mock_article.content = "Article content"
        mock_article.summary = None
        mock_article.published_date = "2025-01-01"

        mock_podcast = MagicMock()
        mock_podcast.title = "Test Podcast"
        mock_podcast.description = "Podcast description"
        mock_podcast.topic_focus = "Technology"
        mock_podcast.description_llm = "Focus on practical applications only"

        await service._build_classification_prompt(mock_article, mock_podcast)

        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert "podcast_llm_instructions" in call_kwargs["variables"]
        assert call_kwargs["variables"]["podcast_llm_instructions"] == "Focus on practical applications only"

    @pytest.mark.asyncio
    async def test_build_prompt_handles_null_llm_instructions(self, service):
        """Classification prompt should handle null LLM instructions."""
        mock_article = MagicMock()
        mock_article.title = "Test Article"
        mock_article.content = "Article content"
        mock_article.summary = None
        mock_article.published_date = "2025-01-01"

        mock_podcast = MagicMock()
        mock_podcast.title = "Test Podcast"
        mock_podcast.description = None
        mock_podcast.topic_focus = None
        mock_podcast.description_llm = None

        await service._build_classification_prompt(mock_article, mock_podcast)

        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert call_kwargs["variables"]["podcast_llm_instructions"] == "N/A"
```

Run tests - they should FAIL:
```bash
pytest backend/tests/unit/services/test_article_classification_f095.py -v
```

**3.2 GREEN - Update services**

Modify `backend/app/services/article_classification_service.py`:

In `_build_classification_prompt()` method, update the variables dict:
```python
prompt = await self.prompt_service.get_prompt(
    template_name="article_classification",
    variables={
        "podcast_title": podcast.title,
        "podcast_description": podcast.description or "N/A",
        "podcast_topics": podcast.topic_focus or "N/A",
        "podcast_llm_instructions": podcast.description_llm or "N/A",  # F095
        "article_title": article.title,
        "article_published": str(article.published_date),
        "article_content": content,
    },
)
```

Similarly update:
- `backend/app/services/topic_research_service.py`
- `backend/app/services/script_generation_service.py`

Run tests - they should PASS.

---

### Phase 4: Prompt Template Seed Data

**4.1 Create seed file**

Create `database/seed/019_f095_prompt_template_updates.sql` with the content from the design document section 4.3.

**4.2 Run seed file**

```bash
psql -U podforger -d podforger -f database/seed/019_f095_prompt_template_updates.sql
```

**4.3 Verify**

```sql
SELECT template_name, version, variables::text LIKE '%podcast_llm_instructions%' as has_f095
FROM prompt_templates;
```

---

### Phase 5: Integration Tests

**5.1 Create integration tests**

Create `backend/tests/integration/api/test_podcast_api_f095.py`:

```python
"""Integration tests for F095 podcast API with description_llm."""

import pytest
from httpx import AsyncClient


@pytest.mark.integration
class TestPodcastAPIWithLLMDescription:
    """Integration tests for description_llm in podcast API."""

    @pytest.mark.asyncio
    async def test_create_podcast_with_description_llm(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        """Should create podcast with descriptionLlm field."""
        response = await async_client.post(
            "/api/v1/podcasts",
            json={
                "title": "F095 Test Podcast",
                "description": "Short public description",
                "descriptionLlm": "Detailed AI generation instructions for testing",
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data.get("descriptionLlm") == "Detailed AI generation instructions for testing"

    @pytest.mark.asyncio
    async def test_update_podcast_description_llm(
        self, async_client: AsyncClient, auth_headers: dict, test_podcast: dict
    ):
        """Should update descriptionLlm field."""
        podcast_id = test_podcast["podcastId"]
        response = await async_client.patch(
            f"/api/v1/podcasts/{podcast_id}",
            json={"descriptionLlm": "Updated AI instructions"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data.get("descriptionLlm") == "Updated AI instructions"

    @pytest.mark.asyncio
    async def test_description_llm_validation_length(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        """Should reject descriptionLlm over 5000 chars."""
        response = await async_client.post(
            "/api/v1/podcasts",
            json={
                "title": "Test Podcast",
                "descriptionLlm": "a" * 5001,
            },
            headers=auth_headers,
        )
        assert response.status_code == 422
```

---

### Phase 6: Prompt Injection Validation

**6.1 Add validation to podcast service/API**

In the podcast creation/update endpoint or service, add validation:

```python
from app.services.prompt_injection_validator import PromptInjectionValidator

validator = PromptInjectionValidator()

# In create/update method:
if data.description_llm:
    is_safe = await validator.validate_content(data.description_llm)
    if not is_safe:
        raise HTTPException(
            status_code=400,
            detail="Content contains potentially harmful patterns. Please revise your instructions."
        )
```

---

## Files to Create/Modify

| File | Action | Description |
|------|--------|-------------|
| `backend/alembic/versions/2025_12_21_*_f095_*.py` | CREATE | Alembic migration |
| `backend/app/models/podcast.py` | MODIFY | Add description_llm column |
| `backend/app/schemas/podcast.py` | MODIFY | Add field to schemas |
| `backend/app/services/article_classification_service.py` | MODIFY | Add variable to prompt |
| `backend/app/services/topic_research_service.py` | MODIFY | Add variable to prompt |
| `backend/app/services/script_generation_service.py` | MODIFY | Add variable to prompt |
| `database/seed/019_f095_prompt_template_updates.sql` | CREATE | Update prompt templates |
| `backend/tests/unit/schemas/test_podcast_f095_schema.py` | CREATE | Schema tests |
| `backend/tests/unit/services/test_article_classification_f095.py` | CREATE | Service tests |
| `backend/tests/integration/api/test_podcast_api_f095.py` | CREATE | Integration tests |

---

## Verification Checklist

Before completing:

- [ ] All unit tests pass: `pytest backend/tests/unit/ -v`
- [ ] All integration tests pass: `pytest backend/tests/integration/ -v`
- [ ] Migration works: `alembic upgrade head`
- [ ] Migration rollback works: `alembic downgrade -1`
- [ ] Seed file runs without errors
- [ ] Prompt templates have new variable
- [ ] No linting errors: `ruff check backend/`
- [ ] No type errors: `mypy backend/`
- [ ] Test coverage ≥ 85%

---

## Post-Implementation

After implementation, update:
- [ ] `docs/db_datamodel.md` - Add description_llm to podcasts table
- [ ] Create implementation report: `docs/reports/F095-backend-implementation-report.md`

---

**Document End**
