# F095 Backend Code Review Prompt

**Feature**: F095 - Podcast Generation Instructions (LLM Description)
**Component**: Backend (Python/FastAPI)
**Design Document**: `docs/design/DD-F095-LLM-Description.md`

---

## Review Context

You are reviewing the backend implementation of F095, which adds a new `description_llm` field to podcasts for AI generation instructions.

**Key Implementation Requirements**:
1. Alembic migration for new TEXT column
2. Schema changes with proper validation (500 chars for description, 5000 for description_llm)
3. Prompt template updates (all 8 templates)
4. Service updates to include field in LLM prompts
5. Prompt injection validation
6. Public endpoints must NOT return the field

---

## Review Checklist

### 1. Database Migration Verification ⚠️ CRITICAL

**File**: `backend/alembic/versions/2025_12_21_*_f095_*.py`

```markdown
[ ] 1.1 Migration file exists with correct naming convention
[ ] 1.2 upgrade() function adds description_llm column:
    - Type: Text (not String)
    - Nullable: True
    - Has comment explaining purpose
[ ] 1.3 downgrade() function properly removes column
[ ] 1.4 Migration tested:
    - `alembic upgrade head` succeeds
    - `alembic downgrade -1` succeeds
    - `alembic upgrade head` succeeds again
[ ] 1.5 No additional columns or changes beyond design spec
```

**Auto-Fail Criteria**:
- ❌ Migration missing downgrade() function
- ❌ Wrong column type (e.g., String instead of Text)
- ❌ Column marked as NOT NULL

---

### 2. Model Verification

**File**: `backend/app/models/podcast.py`

```markdown
[ ] 2.1 description_llm column added after topic_focus
[ ] 2.2 Column definition correct:
    - Column(Text, nullable=True)
    - Has comment with F095 reference
[ ] 2.3 No other model changes beyond design spec
```

---

### 3. Schema Verification ⚠️ CRITICAL

**File**: `backend/app/schemas/podcast.py`

```markdown
[ ] 3.1 PodcastCreate schema:
    - description max_length changed from 1000 to 500
    - description_llm field added with max_length=5000
    - Alias "descriptionLlm" configured correctly
[ ] 3.2 PodcastUpdate schema:
    - Same changes as PodcastCreate
[ ] 3.3 PodcastResponse schema:
    - description_llm field with serialization_alias="descriptionLlm"
[ ] 3.4 Example in json_schema_extra updated
```

**Verify Public Schemas EXCLUDED**:

**File**: `backend/app/schemas/public_podcast.py`

```markdown
[ ] 3.5 PublicPodcastSummary does NOT include description_llm
[ ] 3.6 PublicPodcastDetail does NOT include description_llm
[ ] 3.7 LandingPagePodcast does NOT include description_llm
```

**Auto-Fail Criteria**:
- ❌ description_llm in any public schema
- ❌ Wrong max_length values
- ❌ Missing alias configuration

---

### 4. Prompt Template Verification ⚠️ CRITICAL

**File**: `database/seed/019_f095_prompt_template_updates.sql`

```markdown
[ ] 4.1 Seed file exists at correct location
[ ] 4.2 All 8 templates updated:
    - article_classification
    - topic_generation
    - script_intro
    - script_news
    - script_topic
    - script_main_transition
    - script_quick_transition
    - script_outro
[ ] 4.3 Each template:
    - Includes {podcast_llm_instructions} variable
    - Has variables JSON updated to include the new variable
    - Version incremented
[ ] 4.4 Seed file is idempotent (uses UPDATE, not INSERT)
[ ] 4.5 Verification query included at end
```

**Auto-Fail Criteria**:
- ❌ Any template missing the new variable
- ❌ Variables JSON not updated
- ❌ Seed file not idempotent

---

### 5. Service Verification ⚠️ CRITICAL

**Files**:
- `backend/app/services/article_classification_service.py`
- `backend/app/services/topic_research_service.py`
- `backend/app/services/script_generation_service.py`

```markdown
[ ] 5.1 article_classification_service.py:
    - _build_classification_prompt() includes podcast_llm_instructions
    - Uses podcast.description_llm or "N/A" as fallback
[ ] 5.2 topic_research_service.py:
    - Topic generation includes podcast_llm_instructions
[ ] 5.3 script_generation_service.py:
    - All script generation methods include podcast_llm_instructions
    - Intro, news, topic, transitions, outro all updated
[ ] 5.4 Consistent fallback pattern: `podcast.description_llm or "N/A"`
```

**Auto-Fail Criteria**:
- ❌ Any service missing the new variable in prompt
- ❌ No fallback for null description_llm

---

### 6. Security Verification ⚠️ HIGH

```markdown
[ ] 6.1 Prompt injection validation implemented:
    - In podcast create endpoint/service
    - In podcast update endpoint/service
    - Uses existing PromptInjectionValidator
[ ] 6.2 Validation returns appropriate error (400 or 422)
[ ] 6.3 Security incident logging (if validation fails and content is suspicious)
[ ] 6.4 No SQL injection vulnerabilities (SQLAlchemy ORM used)
```

---

### 7. Test Coverage Verification ⚠️ CRITICAL

**Files**:
- `backend/tests/unit/schemas/test_podcast_f095_schema.py`
- `backend/tests/unit/services/test_article_classification_f095.py`
- `backend/tests/integration/api/test_podcast_api_f095.py`

```markdown
[ ] 7.1 Unit tests for schema validation:
    - Create with descriptionLlm
    - Create without descriptionLlm (optional)
    - Max length enforcement (5001 chars rejected)
    - Description max length reduced to 500
    - Response serialization to camelCase
[ ] 7.2 Unit tests for service:
    - Prompt includes podcast_llm_instructions when set
    - Prompt handles null description_llm (N/A fallback)
[ ] 7.3 Integration tests:
    - Create podcast with descriptionLlm
    - Update podcast descriptionLlm
    - Get podcast returns descriptionLlm for owner
    - Public endpoint excludes descriptionLlm
    - Validation error for oversized content
[ ] 7.4 Test coverage ≥ 85%
[ ] 7.5 All tests pass
```

**Auto-Fail Criteria**:
- ❌ Test coverage < 85%
- ❌ Any tests failing
- ❌ Missing tests for critical paths

---

### 8. Documentation Verification

```markdown
[ ] 8.1 docs/db_datamodel.md updated:
    - description_llm added to podcasts table
    - Type, nullable, description documented
[ ] 8.2 Implementation report created:
    - docs/reports/F095-backend-implementation-report.md
```

---

### 9. Code Quality Verification

```markdown
[ ] 9.1 Linting passes: ruff check backend/
[ ] 9.2 Type checking passes: mypy backend/
[ ] 9.3 Code follows project conventions:
    - Snake_case for Python
    - Type hints present
    - Async/await used correctly
    - Proper error handling
[ ] 9.4 No debug statements (print, pdb) left in code
[ ] 9.5 No hardcoded values that should be configurable
```

---

## Severity Levels

### CRITICAL 🔴 (Must Fix Before Merge)

- Migration missing downgrade function
- description_llm in public schemas
- Prompt templates not updated
- Services not passing variable to prompts
- Test coverage < 85%
- Any tests failing

### HIGH 🟠 (Should Fix Before Merge)

- Missing prompt injection validation
- Missing docs/db_datamodel.md update
- Missing seed file
- Incomplete test coverage for edge cases

### MEDIUM 🟡 (Should Fix, Can Defer)

- Code style inconsistencies
- Missing docstrings on new code
- Suboptimal error messages

### LOW ⚪ (Nice to Have)

- Variable naming suggestions
- Additional test cases

---

## Pass/Fail Decision

**PASS Requirements**:
- [ ] Zero CRITICAL issues
- [ ] Zero unresolved HIGH issues
- [ ] All tests pass
- [ ] Migration works (up and down)
- [ ] Seed file runs successfully

**Review Decision**: ___PASS___ / ___FAIL___

---

## Review Report Template

```markdown
# F095 Backend Code Review Report

**Reviewer**: [Agent Name]
**Date**: [Date]
**Implementation By**: [Agent Name]

## Summary

[1-2 sentence summary of review findings]

## Issues Found

### CRITICAL 🔴
1. [Issue description] - [File:Line]

### HIGH 🟠
1. [Issue description] - [File:Line]

### MEDIUM 🟡
1. [Issue description] - [File:Line]

### LOW ⚪
1. [Issue description] - [File:Line]

## Verification Results

| Check | Status | Notes |
|-------|--------|-------|
| Migration | ✅/❌ | |
| Model | ✅/❌ | |
| Schemas | ✅/❌ | |
| Prompt Templates | ✅/❌ | |
| Services | ✅/❌ | |
| Security | ✅/❌ | |
| Tests | ✅/❌ | Coverage: X% |
| Documentation | ✅/❌ | |

## Decision

**Status**: PASS / FAIL

**Required Actions** (if FAIL):
1. [Action required]
2. [Action required]

## Recommendations (Optional)

[Non-blocking suggestions for improvement]
```

---

**Document End**
