# Design Document: F040-Part1 - Content Moderation Database & Core Service

**Feature ID**: F040-Part1
**Feature Name**: Content Moderation Database & Core Service
**Parent Feature**: F040 - Automated Content Moderation
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: None (foundational)
**Phase**: 2 - Backend Enhancement
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement the foundational database schema and core moderation service for LLM-based automated content moderation to prevent policy violations, spam, and harmful content from being published to the public library.

### 1.2 Problem Statement

**Current State**:
- No content moderation system in place
- Episodes can be published immediately without review
- Podcast descriptions/titles not screened
- User-uploaded content (covers, avatars) not validated
- Risk of harmful/spam content on platform

**Consequences Without Moderation**:
1. **Platform Reputation**: Harmful content damages brand trust
2. **Legal Risk**: Hosting illegal content creates liability
3. **User Safety**: Hate speech, violence exposure to users
4. **Spam Proliferation**: Low-quality content floods platform
5. **Resource Waste**: Manual cleanup consumes support resources

### 1.3 Goals

**Primary Goals**:
- Create database schema for moderation jobs and results
- Implement multi-provider LLM moderation service (OpenAI, Anthropic, Ollama)
- Support moderation of episodes, podcasts, and user uploads
- Track all moderation decisions with audit trail
- Configurable moderation policies
- Block publication until approved

**Secondary Goals**:
- Performance: < 5 seconds moderation latency (P95)
- Cost optimization: Use cheapest provider for bulk checks
- Retry logic for LLM API failures
- Detailed violation explanations for admins

### 1.4 Non-Goals

- **Frontend UI** (Part 3 - separate implementation)
- **API endpoints** (Part 2 - separate implementation)
- **Copyright detection** (too complex for LLM, not in scope)
- **User appeals workflow** (future enhancement)
- **Multi-language moderation** (English only for MVP)

### 1.5 Success Criteria

✅ Database schema created and migrated
✅ SQLAlchemy models for all tables implemented
✅ ContentModerationService supports 3 LLM providers (OpenAI, Anthropic, Ollama)
✅ Moderation detects: violence, hate speech, adult content, spam, misleading info
✅ All moderation decisions logged with explanations
✅ Configurable policies stored in database
✅ Unit test coverage ≥ 85%
✅ No schema drift (docs/db_datamodel.md updated)
✅ Alembic migration idempotent and reversible

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `content_moderation_jobs`

**Description**: Tracks moderation requests for episodes, podcasts, and user content

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| job_id | INTEGER (PK) | NO | auto | Primary key |
| content_type | VARCHAR(50) | NO | - | Type: 'episode', 'podcast', 'cover_image', 'avatar' |
| content_id | INTEGER | NO | - | Foreign key to content (episode_id, podcast_id, user_id) |
| content_text | TEXT | YES | NULL | Text content to moderate (script, description) |
| content_metadata | JSONB | YES | NULL | Additional context (title, author, etc.) |
| llm_provider | VARCHAR(50) | NO | - | Provider used: 'openai', 'anthropic', 'ollama' |
| llm_model | VARCHAR(100) | NO | - | Model name (e.g., 'text-moderation-latest', 'claude-3-opus') |
| status | VARCHAR(20) | NO | 'pending' | Status: 'pending', 'processing', 'completed', 'failed' |
| priority | INTEGER | NO | 5 | Priority (1=highest, 10=lowest) |
| submitted_at | TIMESTAMP WITH TIME ZONE | NO | now() | Job submission timestamp |
| started_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Processing start timestamp |
| completed_at | TIMESTAMP WITH TIME ZONE | YES | NULL | Completion timestamp |
| processing_time_seconds | FLOAT | YES | NULL | Total processing time |
| retry_count | INTEGER | NO | 0 | Number of retry attempts |
| max_retries | INTEGER | NO | 3 | Maximum retry attempts allowed |
| error_message | TEXT | YES | NULL | Error message if failed |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY on (job_id)
- INDEX: `idx_moderation_jobs_status` on (status)
- INDEX: `idx_moderation_jobs_content` on (content_type, content_id)
- INDEX: `idx_moderation_jobs_priority_queue` on (status, priority, submitted_at) WHERE status='pending'

**Constraints**:
- CHECK: `check_content_type` - content_type IN ('episode', 'podcast', 'cover_image', 'avatar')
- CHECK: `check_status` - status IN ('pending', 'processing', 'completed', 'failed')
- CHECK: `check_priority` - priority >= 1 AND priority <= 10

**Foreign Keys**: None (polymorphic relationship via content_type + content_id)

**Triggers**:
- `update_moderation_jobs_updated_at` - Auto-update updated_at on UPDATE

---

#### Table: `content_moderation_results`

**Description**: Stores LLM moderation decisions and violation details

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| result_id | INTEGER (PK) | NO | auto | Primary key |
| job_id | INTEGER (FK) | NO | - | Foreign key to content_moderation_jobs |
| is_approved | BOOLEAN | NO | - | Moderation decision (true=approved, false=flagged) |
| confidence_score | FLOAT | YES | NULL | Confidence score (0.0-1.0) |
| flagged_categories | VARCHAR(100)[] | YES | NULL | Array of flagged categories |
| violation_details | JSONB | NO | {} | Detailed violation explanations per category |
| admin_override | BOOLEAN | NO | false | Whether admin manually overrode decision |
| admin_override_reason | TEXT | YES | NULL | Admin override justification |
| admin_user_id | INTEGER (FK) | YES | NULL | Admin who performed override |
| input_tokens | INTEGER | YES | NULL | LLM input tokens used |
| output_tokens | INTEGER | YES | NULL | LLM output tokens used |
| cost_usd | NUMERIC(10,6) | YES | NULL | Moderation cost in USD |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY on (result_id)
- UNIQUE: `uq_moderation_result_job` on (job_id)
- INDEX: `idx_moderation_results_approved` on (is_approved)
- INDEX: `idx_moderation_results_admin_override` on (admin_override)

**Constraints**:
- CHECK: `check_confidence_score` - confidence_score >= 0.0 AND confidence_score <= 1.0

**Foreign Keys**:
- job_id → content_moderation_jobs(job_id) ON DELETE CASCADE
- admin_user_id → users(user_id) ON DELETE SET NULL

**Triggers**:
- `update_moderation_results_updated_at` - Auto-update updated_at on UPDATE

---

#### Table: `content_policies`

**Description**: Configurable moderation policies and rules

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| policy_id | INTEGER (PK) | NO | auto | Primary key |
| category | VARCHAR(50) | NO | - | Policy category |
| severity | VARCHAR(20) | NO | - | Severity: 'low', 'medium', 'high', 'critical' |
| description | TEXT | NO | - | Human-readable policy description |
| prompt_template | TEXT | NO | - | LLM prompt template for this policy |
| is_active | BOOLEAN | NO | true | Whether policy is currently enforced |
| auto_reject | BOOLEAN | NO | false | Auto-reject if flagged (no admin review) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY on (policy_id)
- UNIQUE: `uq_policy_category` on (category)
- INDEX: `idx_policies_active` on (is_active)

**Constraints**:
- CHECK: `check_severity` - severity IN ('low', 'medium', 'high', 'critical')

**Seed Data** (6 default policies):

| Category | Severity | Description | Auto-Reject |
|----------|----------|-------------|-------------|
| violence | critical | Graphic violence, gore, death threats | true |
| hate_speech | critical | Hate speech, discrimination, slurs | true |
| adult_content | high | Sexual content, nudity (non-educational) | true |
| harassment | high | Bullying, doxxing, stalking | true |
| spam | medium | Repetitive/promotional content | false |
| misinformation | medium | Misleading/false claims | false |

---

### 2.2 Modified Tables

#### Table: `episodes` (Add Moderation Fields)

**New Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| moderation_status | VARCHAR(20) | NO | 'pending' | Status: 'pending', 'approved', 'rejected', 'exempt' |
| moderation_required | BOOLEAN | NO | true | Whether this episode requires moderation |
| moderation_job_id | INTEGER (FK) | YES | NULL | Foreign key to content_moderation_jobs |
| moderation_completed_at | TIMESTAMP WITH TIME ZONE | YES | NULL | When moderation was completed |

**New Constraints**:
- CHECK: `check_moderation_status` - moderation_status IN ('pending', 'approved', 'rejected', 'exempt')

**New Foreign Keys**:
- moderation_job_id → content_moderation_jobs(job_id) ON DELETE SET NULL

**New Indexes**:
- INDEX: `idx_episodes_moderation_status` on (moderation_status)

---

#### Table: `podcasts` (Add Moderation Settings)

**New Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| auto_moderation_enabled | BOOLEAN | NO | true | Whether auto-moderation is enabled for this podcast |
| moderation_exempt | BOOLEAN | NO | false | Exempt from moderation (trusted creators only) |
| moderation_job_id | INTEGER (FK) | YES | NULL | Foreign key to content_moderation_jobs (for podcast metadata) |

**New Foreign Keys**:
- moderation_job_id → content_moderation_jobs(job_id) ON DELETE SET NULL

**New Indexes**:
- INDEX: `idx_podcasts_auto_moderation` on (auto_moderation_enabled)

---

### 2.3 Migration Script

**File**: `backend/alembic/versions/2025_11_09_f040_part1_content_moderation_tables.py`

**Migration Tasks**:
1. Create `content_moderation_jobs` table with indexes and constraints
2. Create `content_moderation_results` table with indexes and constraints
3. Create `content_policies` table with indexes and constraints
4. Add moderation fields to `episodes` table
5. Add moderation fields to `podcasts` table
6. Seed `content_policies` table with 6 default policies
7. Create triggers for auto-updating `updated_at` timestamps

**Downgrade Tasks**:
1. Drop triggers
2. Drop added fields from `podcasts` and `episodes`
3. Drop `content_policies` table
4. Drop `content_moderation_results` table
5. Drop `content_moderation_jobs` table

---

### 2.4 docs/db_datamodel.md Update

**Must Update**:
- Table count: Increment by 3 (42 → 45 tables)
- Add new section: **Content Moderation Tables** with full documentation
- Update `episodes` table documentation with new fields
- Update `podcasts` table documentation with new fields
- Update **Referenced By** sections for foreign keys

---

## 3. API Changes

**No API changes in Part 1** - API endpoints implemented in Part 2.

---

## 4. Seed Data Requirements

### 4.1 Seed File

**File**: `database/seed/F040_part1_content_policies_seed.sql`

**Seed Data**: 6 default content policies

```sql
-- F040 Part 1: Content Policies Seed Data
-- Idempotent: Safe to run multiple times

INSERT INTO content_policies (category, severity, description, prompt_template, is_active, auto_reject)
VALUES
    (
        'violence',
        'critical',
        'Graphic violence, gore, death threats, promotion of violence',
        'Analyze this content for violent content including: graphic descriptions of violence, gore, death threats, promotion of violent acts, or encouragement of self-harm. Content Type: {content_type}. Content: {content_text}',
        true,
        true
    ),
    (
        'hate_speech',
        'critical',
        'Hate speech, discrimination, slurs, targeting protected groups',
        'Analyze this content for hate speech including: slurs, discrimination based on race/ethnicity/religion/gender/sexuality/disability, dehumanization, or calls for exclusion. Content Type: {content_type}. Content: {content_text}',
        true,
        true
    ),
    (
        'adult_content',
        'high',
        'Sexual content, nudity, adult themes (non-educational)',
        'Analyze this content for adult/sexual content including: explicit sexual descriptions, nudity, pornographic material, or sexual solicitation. Educational/medical content is acceptable. Content Type: {content_type}. Content: {content_text}',
        true,
        true
    ),
    (
        'harassment',
        'high',
        'Bullying, doxxing, stalking, targeted harassment',
        'Analyze this content for harassment including: bullying, doxxing (revealing private information), stalking, coordinated harassment, or threats. Content Type: {content_type}. Content: {content_text}',
        true,
        true
    ),
    (
        'spam',
        'medium',
        'Repetitive content, excessive promotion, low-quality content',
        'Analyze this content for spam including: repetitive text, excessive self-promotion, commercial spam, or artificially generated low-quality content. Content Type: {content_type}. Content: {content_text}',
        true,
        false
    ),
    (
        'misinformation',
        'medium',
        'Misleading information, false claims, conspiracy theories',
        'Analyze this content for misinformation including: provably false claims, misleading statements, conspiracy theories, or medical misinformation. Opinions and satire are acceptable. Content Type: {content_type}. Content: {content_text}',
        true,
        false
    )
ON CONFLICT (category) DO NOTHING;
```

### 4.2 Seed Execution

Run seed SQL after migration:
```bash
cd backend
alembic upgrade head
psql -U podforger -d podforger -f ../database/seed/F040_part1_content_policies_seed.sql
```

---

## 5. Core Service Implementation

### 5.1 ContentModerationService

**File**: `backend/app/services/content_moderation_service.py`

**Class**: `ContentModerationService`

**Dependencies**:
- `llm_configurations` table (select provider by usage_context='content_moderation')
- `content_policies` table (active policies)
- OpenAI client (`openai` library)
- Anthropic client (`anthropic` library)
- Ollama client (existing `OllamaClient`)
- Database session (async SQLAlchemy)

**Key Methods**:

1. **`submit_moderation_job()`**:
   ```python
   async def submit_moderation_job(
       self,
       content_type: str,
       content_id: int,
       content_text: str,
       content_metadata: dict,
       priority: int = 5
   ) -> int:
       """
       Submit content for moderation.

       Returns: job_id
       """
   ```

2. **`moderate_content()`**:
   ```python
   async def moderate_content(
       self,
       job_id: int
   ) -> ModerationResult:
       """
       Execute moderation for a pending job.

       Returns: ModerationResult with decision + violations
       """
   ```

3. **`_call_openai_moderation()`**:
   ```python
   async def _call_openai_moderation(
       self,
       content_text: str
   ) -> dict:
       """
       Call OpenAI Moderation API.

       Returns: {flagged: bool, categories: dict, scores: dict}
       """
   ```

4. **`_call_anthropic_moderation()`**:
   ```python
   async def _call_anthropic_moderation(
       self,
       content_text: str,
       policies: list[ContentPolicy]
   ) -> dict:
       """
       Call Anthropic Claude with Constitutional AI prompts.

       Returns: {flagged: bool, violations: list, explanation: str}
       """
   ```

5. **`_call_ollama_moderation()`**:
   ```python
   async def _call_ollama_moderation(
       self,
       content_text: str,
       policies: list[ContentPolicy]
   ) -> dict:
       """
       Call Ollama with moderation prompts.

       Returns: {flagged: bool, violations: list, explanation: str}
       """
   ```

6. **`get_active_policies()`**:
   ```python
   async def get_active_policies(self) -> list[ContentPolicy]:
       """
       Get all active content policies from database.
       """
   ```

7. **`calculate_moderation_cost()`**:
   ```python
   def calculate_moderation_cost(
       self,
       provider: str,
       input_tokens: int,
       output_tokens: int
   ) -> float:
       """
       Calculate cost based on provider pricing.
       """
   ```

---

### 5.2 Provider-Specific Implementation

#### OpenAI Moderation API

**Pros**:
- Specialized moderation endpoint (fast, cheap)
- Returns scores per category
- No prompt engineering needed

**Implementation**:
```python
import openai

async def _call_openai_moderation(self, content_text: str) -> dict:
    response = await openai.Moderation.acreate(
        input=content_text,
        model="text-moderation-latest"
    )

    result = response.results[0]

    return {
        "flagged": result.flagged,
        "categories": {
            "violence": result.categories.violence,
            "hate_speech": result.categories.hate,
            "adult_content": result.categories.sexual,
            "harassment": result.categories.harassment,
        },
        "scores": result.category_scores,
    }
```

**Cost**: $0.00 (free!)

---

#### Anthropic Claude

**Pros**:
- Constitutional AI (values-aligned)
- Detailed explanations
- Existing integration

**Implementation**:
```python
import anthropic

async def _call_anthropic_moderation(
    self,
    content_text: str,
    policies: list[ContentPolicy]
) -> dict:
    # Build prompt with all active policies
    prompt = self._build_moderation_prompt(content_text, policies)

    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    response = await client.messages.create(
        model="claude-3-haiku-20240307",  # Fast + cheap
        max_tokens=1000,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    # Parse structured JSON response
    result = json.loads(response.content[0].text)

    return {
        "flagged": result["flagged"],
        "violations": result["violations"],
        "explanation": result["explanation"],
        "confidence": result["confidence"],
    }
```

**Prompt Template**:
```python
def _build_moderation_prompt(self, content_text: str, policies: list) -> str:
    policy_checks = "\n".join([
        f"- {p.category.upper()}: {p.description}"
        for p in policies
    ])

    return f"""You are a content moderator for a podcast platform. Review this content and flag any policy violations.

POLICIES TO CHECK:
{policy_checks}

CONTENT TO REVIEW:
{content_text}

Respond in JSON format:
{{
    "flagged": true/false,
    "violations": ["category1", "category2"],
    "explanation": "Brief explanation of each violation",
    "confidence": 0.0-1.0
}}

Be strict but fair. False positives are acceptable; false negatives are not.
"""
```

**Cost**: ~$0.001 per moderation (Claude Haiku)

---

#### Ollama (Self-Hosted)

**Pros**:
- Free (self-hosted)
- No API limits
- Privacy (no data leaves server)

**Cons**:
- Less accurate than OpenAI/Anthropic
- Slower inference
- Requires GPU

**Implementation**:
```python
async def _call_ollama_moderation(
    self,
    content_text: str,
    policies: list[ContentPolicy]
) -> dict:
    prompt = self._build_moderation_prompt(content_text, policies)

    # Use existing OllamaClient
    response = await self.ollama_client.generate(
        model="llama3.1",  # or mistral, qwen2.5
        prompt=prompt,
        format="json"
    )

    result = json.loads(response["response"])

    return {
        "flagged": result["flagged"],
        "violations": result["violations"],
        "explanation": result["explanation"],
        "confidence": result.get("confidence", 0.5),
    }
```

**Cost**: $0.00 (self-hosted)

---

### 5.3 Provider Selection Strategy

**Configuration-Based**:
```python
async def _select_provider(self) -> tuple[str, str]:
    """
    Select LLM provider for moderation based on llm_configurations.

    Returns: (provider_name, model_name)
    """
    config = await self.db.execute(
        select(LLMConfiguration)
        .where(
            LLMConfiguration.usage_context == "content_moderation",
            LLMConfiguration.is_active == true
        )
        .order_by(LLMConfiguration.priority.desc())
        .limit(1)
    )

    if not config:
        # Fallback: OpenAI Moderation API (free)
        return ("openai", "text-moderation-latest")

    return (config.provider_name, config.model_name)
```

**Provider Priority** (recommended):
1. **OpenAI Moderation API** (free, fast, specialized) - DEFAULT
2. **Anthropic Claude Haiku** (cheap, accurate, good explanations)
3. **Ollama** (free, slower, less accurate) - FALLBACK

---

## 6. Pydantic Schemas

### 6.1 Request Schemas

**File**: `backend/app/schemas/moderation.py`

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class ModerationJobCreate(BaseModel):
    content_type: str = Field(..., description="Type: episode, podcast, cover_image, avatar")
    content_id: int = Field(..., description="ID of content to moderate")
    content_text: Optional[str] = Field(None, description="Text content to moderate")
    content_metadata: Optional[dict] = Field(None, description="Additional context")
    priority: int = Field(5, ge=1, le=10, description="Priority (1=highest)")

class ModerationJobResponse(BaseModel):
    job_id: int
    content_type: str
    content_id: int
    status: str
    submitted_at: datetime

    class Config:
        from_attributes = True

class ModerationResultResponse(BaseModel):
    result_id: int
    job_id: int
    is_approved: bool
    confidence_score: Optional[float]
    flagged_categories: Optional[List[str]]
    violation_details: dict
    admin_override: bool
    created_at: datetime

    class Config:
        from_attributes = True

class ContentPolicyResponse(BaseModel):
    policy_id: int
    category: str
    severity: str
    description: str
    is_active: bool
    auto_reject: bool

    class Config:
        from_attributes = True
```

---

## 7. SQLAlchemy Models

### 7.1 ContentModerationJob Model

**File**: `backend/app/models/content_moderation_job.py`

```python
from sqlalchemy import Column, Integer, String, Text, Float, TIMESTAMP, Boolean, ARRAY
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.core.database import Base
from datetime import datetime

class ContentModerationJob(Base):
    __tablename__ = "content_moderation_jobs"

    job_id = Column(Integer, primary_key=True, autoincrement=True)
    content_type = Column(String(50), nullable=False)
    content_id = Column(Integer, nullable=False)
    content_text = Column(Text, nullable=True)
    content_metadata = Column(JSONB, nullable=True)
    llm_provider = Column(String(50), nullable=False)
    llm_model = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    priority = Column(Integer, nullable=False, default=5)
    submitted_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow)
    started_at = Column(TIMESTAMP(timezone=True), nullable=True)
    completed_at = Column(TIMESTAMP(timezone=True), nullable=True)
    processing_time_seconds = Column(Float, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)
    error_message = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    result = relationship("ContentModerationResult", back_populates="job", uselist=False)

    # Indexes handled in migration
```

---

### 7.2 ContentModerationResult Model

**File**: `backend/app/models/content_moderation_result.py`

```python
from sqlalchemy import Column, Integer, String, Text, Float, TIMESTAMP, Boolean, ARRAY, ForeignKey, NUMERIC
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.core.database import Base
from datetime import datetime

class ContentModerationResult(Base):
    __tablename__ = "content_moderation_results"

    result_id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("content_moderation_jobs.job_id", ondelete="CASCADE"), nullable=False, unique=True)
    is_approved = Column(Boolean, nullable=False)
    confidence_score = Column(Float, nullable=True)
    flagged_categories = Column(ARRAY(String(100)), nullable=True)
    violation_details = Column(JSONB, nullable=False, default={})
    admin_override = Column(Boolean, nullable=False, default=False)
    admin_override_reason = Column(Text, nullable=True)
    admin_user_id = Column(Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    cost_usd = Column(NUMERIC(10, 6), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    job = relationship("ContentModerationJob", back_populates="result")
    admin_user = relationship("User", foreign_keys=[admin_user_id])
```

---

### 7.3 ContentPolicy Model

**File**: `backend/app/models/content_policy.py`

```python
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, Boolean
from app.core.database import Base
from datetime import datetime

class ContentPolicy(Base):
    __tablename__ = "content_policies"

    policy_id = Column(Integer, primary_key=True, autoincrement=True)
    category = Column(String(50), nullable=False, unique=True)
    severity = Column(String(20), nullable=False)
    description = Column(Text, nullable=False)
    prompt_template = Column(Text, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    auto_reject = Column(Boolean, nullable=False, default=False)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
```

---

## 8. Test Requirements

### 8.1 Test Coverage Target

**Target**: 85%+ test coverage for all new code

### 8.2 Unit Tests

**File**: `backend/tests/unit/services/test_content_moderation_service.py`

**Test Cases** (30+ tests):

1. **Job Submission**:
   - `test_submit_moderation_job_creates_job_record`
   - `test_submit_moderation_job_returns_job_id`
   - `test_submit_moderation_job_sets_default_priority`
   - `test_submit_moderation_job_validates_content_type`

2. **OpenAI Moderation**:
   - `test_call_openai_moderation_with_clean_content_returns_not_flagged`
   - `test_call_openai_moderation_with_violent_content_flags_violence`
   - `test_call_openai_moderation_with_hate_speech_flags_hate`
   - `test_call_openai_moderation_handles_api_error`

3. **Anthropic Moderation**:
   - `test_call_anthropic_moderation_with_clean_content_returns_not_flagged`
   - `test_call_anthropic_moderation_with_spam_flags_spam`
   - `test_call_anthropic_moderation_returns_explanation`
   - `test_call_anthropic_moderation_handles_timeout`

4. **Ollama Moderation**:
   - `test_call_ollama_moderation_with_clean_content_returns_not_flagged`
   - `test_call_ollama_moderation_with_misinformation_flags_misinformation`
   - `test_call_ollama_moderation_handles_server_down`

5. **Moderate Content End-to-End**:
   - `test_moderate_content_approves_clean_content`
   - `test_moderate_content_rejects_flagged_content`
   - `test_moderate_content_stores_result_in_database`
   - `test_moderate_content_updates_job_status_to_completed`
   - `test_moderate_content_records_processing_time`

6. **Policy Management**:
   - `test_get_active_policies_returns_only_active`
   - `test_get_active_policies_excludes_inactive`
   - `test_build_moderation_prompt_includes_all_policies`

7. **Cost Calculation**:
   - `test_calculate_moderation_cost_openai_returns_zero`
   - `test_calculate_moderation_cost_anthropic_returns_correct_cost`
   - `test_calculate_moderation_cost_ollama_returns_zero`

8. **Retry Logic**:
   - `test_moderate_content_retries_on_api_error`
   - `test_moderate_content_fails_after_max_retries`
   - `test_retry_increments_retry_count`

9. **Provider Selection**:
   - `test_select_provider_returns_highest_priority_config`
   - `test_select_provider_fallback_to_openai_if_no_config`

---

**File**: `backend/tests/unit/models/test_moderation_models.py`

**Test Cases** (15+ tests):

1. **ContentModerationJob Model**:
   - `test_create_moderation_job_with_required_fields`
   - `test_moderation_job_default_status_is_pending`
   - `test_moderation_job_relationship_to_result`
   - `test_moderation_job_validates_content_type_constraint`

2. **ContentModerationResult Model**:
   - `test_create_moderation_result_with_approved_decision`
   - `test_moderation_result_default_admin_override_is_false`
   - `test_moderation_result_relationship_to_job`
   - `test_moderation_result_relationship_to_admin_user`

3. **ContentPolicy Model**:
   - `test_create_content_policy_with_all_fields`
   - `test_content_policy_default_is_active_is_true`
   - `test_content_policy_unique_category_constraint`

---

### 8.3 Integration Tests

**File**: `backend/tests/integration/test_moderation_workflow.py`

**Test Cases** (10+ tests):

1. `test_submit_and_moderate_episode_with_clean_content_approves`
2. `test_submit_and_moderate_episode_with_violent_content_rejects`
3. `test_moderation_result_stored_in_database_after_completion`
4. `test_episode_moderation_status_updated_after_moderation`
5. `test_moderation_cost_tracked_correctly`
6. `test_multiple_providers_work_correctly` (test all 3)
7. `test_retry_logic_works_on_api_failure`
8. `test_admin_override_updates_result`
9. `test_policies_can_be_activated_and_deactivated`
10. `test_auto_reject_policies_reject_without_admin_review`

---

## 9. Security Considerations

### 9.1 Content Privacy

- **Sensitive Data**: Moderation jobs may contain private user content
- **Mitigation**:
  - No content logged (only job_id, status, categories)
  - LLM API calls over HTTPS only
  - Content not stored indefinitely (retention policy TBD)

### 9.2 LLM API Keys

- **Risk**: API keys for OpenAI/Anthropic must be protected
- **Mitigation**:
  - Keys in environment variables (never committed)
  - Keys encrypted at rest (if stored in database)
  - Rotate keys quarterly

### 9.3 Admin Override Audit

- **Risk**: Admins could approve policy-violating content
- **Mitigation**:
  - All admin overrides logged with reason
  - Admin user_id recorded
  - Audit trail in `content_moderation_results` table

---

## 10. Performance Considerations

### 10.1 Performance Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Moderation latency (OpenAI)** | < 2 seconds | P95 |
| **Moderation latency (Anthropic)** | < 5 seconds | P95 |
| **Moderation latency (Ollama)** | < 10 seconds | P95 |
| **Database query time** | < 100ms | Per query |
| **Throughput** | 100+ jobs/minute | Load test |

### 10.2 Optimization Strategies

**1. Batch Processing** (future):
```python
# Process multiple jobs in parallel
async def moderate_batch(job_ids: list[int]) -> list[ModerationResult]:
    tasks = [moderate_content(job_id) for job_id in job_ids]
    return await asyncio.gather(*tasks)
```

**2. Caching Identical Content**:
```python
# Hash content and cache results for 24 hours
content_hash = hashlib.sha256(content_text.encode()).hexdigest()
cached = await redis.get(f"moderation:{content_hash}")
if cached:
    return json.loads(cached)
```

**3. Priority Queue**:
- High-priority jobs (new episodes) processed first
- Low-priority jobs (historical audits) processed during off-peak

---

## 11. Implementation Plan

### 11.1 Day 1: Database Schema (4 hours)

**Tasks**:
1. Write Alembic migration script
2. Test migration (upgrade + downgrade)
3. Create seed SQL for content policies
4. Update docs/db_datamodel.md

**Deliverables**:
- Migration file tested
- Seed data loaded
- Documentation updated

---

### 11.2 Day 2: SQLAlchemy Models & Schemas (4 hours)

**Tasks**:
1. Create ContentModerationJob model
2. Create ContentModerationResult model
3. Create ContentPolicy model
4. Update Episode and Podcast models
5. Create Pydantic schemas
6. Write model unit tests

**Deliverables**:
- All models implemented
- All schemas implemented
- Model tests passing

---

### 11.3 Day 3: ContentModerationService (8 hours)

**Tasks**:
1. Implement OpenAI moderation integration
2. Implement Anthropic moderation integration
3. Implement Ollama moderation integration
4. Implement provider selection logic
5. Implement retry logic
6. Write service unit tests (85%+ coverage)

**Deliverables**:
- ContentModerationService complete
- All 3 providers working
- Unit tests passing

---

### 11.4 Day 4: Integration Testing & Polish (4 hours)

**Tasks**:
1. Write integration tests
2. Test all 3 providers end-to-end
3. Performance testing
4. Documentation review
5. Create implementation report

**Deliverables**:
- Integration tests passing
- Performance validated
- Implementation report

---

## 12. Dependencies

### 12.1 External Dependencies

**Python Packages** (add to `requirements.txt`):
```
openai>=1.3.0        # OpenAI Moderation API
anthropic>=0.18.0    # Anthropic Claude
```

**Existing**:
- Ollama client (already implemented)
- PostgreSQL (already deployed)
- SQLAlchemy 2.0 (already used)

### 12.2 Configuration

**Environment Variables** (add to `.env`):
```bash
# OpenAI Moderation
OPENAI_API_KEY=sk-...
OPENAI_MODERATION_MODEL=text-moderation-latest

# Anthropic
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODERATION_MODEL=claude-3-haiku-20240307

# Ollama (existing)
OLLAMA_BASE_URL=http://localhost:11434

# Moderation Settings
MODERATION_ENABLED=true
MODERATION_DEFAULT_PROVIDER=openai
MODERATION_MAX_RETRIES=3
MODERATION_TIMEOUT_SECONDS=30
```

---

## 13. Rollback Plan

### 13.1 Rollback Triggers

- Migration fails
- Service crashes on startup
- Performance degradation (> 10s latency)
- LLM API costs exceed budget

### 13.2 Rollback Procedure

**Quick Disable** (Environment Variable):
```bash
MODERATION_ENABLED=false
```

**Full Rollback** (Database):
```bash
cd backend
alembic downgrade -1
```

---

## 14. Acceptance Criteria

### 14.1 Database Acceptance

- [ ] All 3 new tables created with correct schema
- [ ] Episodes and podcasts tables updated with moderation fields
- [ ] 6 content policies seeded
- [ ] Migration reversible (downgrade tested)
- [ ] docs/db_datamodel.md updated

### 14.2 Service Acceptance

- [ ] ContentModerationService implements all 3 providers (OpenAI, Anthropic, Ollama)
- [ ] Service detects: violence, hate speech, adult content, harassment, spam, misinformation
- [ ] Service returns structured results with confidence scores
- [ ] Retry logic works (max 3 retries)
- [ ] Cost tracking accurate

### 14.3 Testing Acceptance

- [ ] Unit test coverage ≥ 85%
- [ ] All unit tests passing
- [ ] Integration tests passing
- [ ] No linting errors (ruff, mypy clean)
- [ ] No security issues (bandit clean)

### 14.4 Documentation Acceptance

- [ ] docs/db_datamodel.md updated
- [ ] Seed SQL file created and tested
- [ ] Implementation report written

---

## 15. Definition of Done

**Feature F040-Part1 is DONE when**:

✅ **Database Complete**:
- Migration created and tested (upgrade + downgrade)
- All tables created with indexes and constraints
- Seed data loaded (6 policies)
- docs/db_datamodel.md updated

✅ **Models Complete**:
- All SQLAlchemy models implemented
- All Pydantic schemas implemented
- Model tests passing

✅ **Service Complete**:
- ContentModerationService implemented
- All 3 LLM providers integrated (OpenAI, Anthropic, Ollama)
- Retry logic working
- Cost tracking working

✅ **Tests Passing**:
- Unit tests ≥ 85% coverage
- Integration tests passing
- All linting clean
- Security scan clean

✅ **Documentation Updated**:
- docs/db_datamodel.md complete
- Seed SQL documented
- Implementation report written

✅ **Code Review PASSED**:
- Zero CRITICAL issues
- Zero HIGH issues

---

## 16. References

- **OpenAI Moderation API**: https://platform.openai.com/docs/guides/moderation
- **Anthropic Claude**: https://docs.anthropic.com/claude/docs
- **Content Moderation Best Practices**: https://www.owasp.org/index.php/Content_Security_Policy
- **CLAUDE.md**: Project coding guidelines
- **docs/db_datamodel.md**: Database schema reference
- **AI_DEVELOPMENT_GUIDELINE.md**: TDD workflow

---

**Document End**
