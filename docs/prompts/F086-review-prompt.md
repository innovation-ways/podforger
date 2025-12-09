# Code Review Prompt: F086 - Tavily Web Search Integration

**Feature ID**: F086
**Design Document**: `docs/design/DD-F086-Tavily-Integration.md`
**Implementation Prompt**: `docs/prompts/F086-backend-implementation-prompt.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-09
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the implementation of **F086: Tavily Web Search Integration**.

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Required Reading

**READ THESE DOCUMENTS COMPLETELY BEFORE STARTING**:

1. **Design Document**: `docs/design/DD-F086-Tavily-Integration.md`
2. **Implementation Prompt**: `docs/prompts/F086-backend-implementation-prompt.md`
3. **Implementation Report**: `docs/reports/F086-backend-implementation-report.md`
4. **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
5. **Database Schema**: `docs/db_datamodel.md`

---

## Review Stages

You will review the code in **6 stages**, each with specific checklists:

```
Stage 1: Database Changes Verification      CRITICAL
Stage 2: Service Implementation Review      CRITICAL
Stage 3: TDD Compliance                     CRITICAL
Stage 4: Security Review                    HIGH
Stage 5: Code Quality Review                MEDIUM
Stage 6: Integration & Performance Review   MEDIUM
```

---

## Stage 1: Database Changes Verification (CRITICAL)

### 1.1 Migration File Exists

**Commands to Run**:
```bash
# Find migration file
ls -la backend/alembic/versions/ | grep f086

# Check migration content
cat backend/alembic/versions/*f086*.py
```

**Checklist**:
- [ ] Migration file exists: `2025_12_09_*_f086_tavily_integration.py`
- [ ] File has descriptive revision ID
- [ ] `upgrade()` function is complete
- [ ] `downgrade()` function is complete (NOT just `pass`)

### 1.2 Migration Content Verification

**Verify `upgrade()` includes**:
- [ ] `ADD COLUMN result_summary TEXT` on `topic_search_results`
- [ ] `ADD COLUMN search_provider VARCHAR(50) NOT NULL DEFAULT 'tavily'` on `topic_search_results`
- [ ] `ADD COLUMN position INTEGER` on `topic_search_results`
- [ ] `CREATE INDEX idx_topic_search_results_topic_id` (if not exists)

**Verify `downgrade()` includes**:
- [ ] `DROP INDEX idx_topic_search_results_topic_id`
- [ ] `DROP COLUMN position`
- [ ] `DROP COLUMN search_provider`
- [ ] `DROP COLUMN result_summary`

### 1.3 Migration Testing

**Commands to Run**:
```bash
cd backend

# Check current revision
alembic current

# Apply migration
alembic upgrade head

# Verify columns exist
psql -U podforger -c "\d topic_search_results" | grep -E "result_summary|search_provider|position"

# Verify index
psql -U podforger -c "\di idx_topic_search_results_topic_id"

# Test rollback
alembic downgrade -1
alembic current

# Re-apply
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] `result_summary` column exists in `topic_search_results`
- [ ] `search_provider` column exists with default 'tavily'
- [ ] `position` column exists
- [ ] Index `idx_topic_search_results_topic_id` exists
- [ ] `alembic downgrade -1` executes without errors

**Critical Issues** (FAIL if any found):
-  Migration file does not exist
-  `downgrade()` is empty or just `pass`
-  Migration fails on upgrade
-  Migration fails on downgrade

### 1.4 docs/db_datamodel.md Updated

**Commands to Run**:
```bash
# Check if updated
git diff docs/db_datamodel.md | head -100

# Search for F086 references
grep -n "F086" docs/db_datamodel.md
grep -n "result_summary" docs/db_datamodel.md
grep -n "search_provider" docs/db_datamodel.md
```

**Checklist**:
- [ ] `topic_search_results` table has `result_summary` column documented
- [ ] `topic_search_results` table has `search_provider` column documented
- [ ] `topic_search_results` table has `position` column documented
- [ ] `idx_topic_search_results_topic_id` index documented
- [ ] F086 references added with brackets (e.g., `**[F086]**`)

**Critical Issues** (FAIL if any found):
-  Migration exists but `docs/db_datamodel.md` NOT updated
-  New columns not documented

### 1.5 Seed Data Verification

**Commands to Run**:
```bash
# Check seed file exists
ls -la database/seed/ | grep tavily

# Review seed file
cat database/seed/017_tavily_config.sql

# Test seed file (idempotency)
psql -U podforger -d podforger_test < database/seed/017_tavily_config.sql
psql -U podforger -d podforger_test < database/seed/017_tavily_config.sql

# Verify config data
psql -U podforger -d podforger_test -c "SELECT * FROM podforger_config WHERE module = 'research';"

# Verify prompt template data (DD-18)
psql -U podforger -d podforger_test -c "SELECT template_name, template_type FROM prompt_templates WHERE template_name = 'topic_research_summary';"
```

**Checklist**:
- [ ] Seed file exists: `database/seed/017_tavily_config.sql`
- [ ] Seed uses `ON CONFLICT` for idempotency
- [ ] Running seed twice doesn't cause errors
- [ ] Config rows created:
  - [ ] `module='research', config_key='research_enabled'`
  - [ ] `module='research', config_key='tavily_results_count'`
  - [ ] `module='research', config_key='tavily_search_depth'`
- [ ] **Prompt template `topic_research_summary` created (DD-18)**
- [ ] **Prompt template has all required variables: topic_title, topic_description, page_title, page_url, page_content**

**Critical Issues** (FAIL if any found):
-  Seed file does not exist
-  Seed file not idempotent (fails on second run)
-  **Prompt template `topic_research_summary` NOT in seed file (DD-18 violation)**

### Stage 1 Summary

**Database Changes Review**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any]

---

## Stage 2: Service Implementation Review (CRITICAL)

### 2.1 TavilyClient Service

**Files to Review**:
- `backend/app/services/tavily_client.py`

**Commands to Run**:
```bash
# Check file exists
cat backend/app/services/tavily_client.py

# Verify imports
grep -n "import" backend/app/services/tavily_client.py
```

**Checklist**:
- [ ] `TavilySearchResult` dataclass exists with fields:
  - [ ] `url: str`
  - [ ] `title: str`
  - [ ] `content: str`
  - [ ] `score: float`
  - [ ] `published_date: str | None`
- [ ] `TavilyAPIError` exception class exists
- [ ] `TavilyRateLimitError` exception class exists
- [ ] `TavilyClient` class exists with:
  - [ ] `__init__(api_key: str)` method
  - [ ] `async search(query: str, max_results: int, search_depth: str) -> list[TavilySearchResult]` method
- [ ] Proper error handling for:
  - [ ] API errors (non-200 status)
  - [ ] Rate limits (429 status)
  - [ ] Timeouts
- [ ] Langfuse logging integration

### 2.2 TopicResearchService

**Files to Review**:
- `backend/app/services/topic_research_service.py`

**Commands to Run**:
```bash
# Check file exists
cat backend/app/services/topic_research_service.py

# Check status constants
grep -n "STATUS" backend/app/services/topic_research_service.py

# CRITICAL: Check for DD-18 compliance (no hardcoded prompts)
grep -n "PromptTemplateService\|prompt_service\|get_prompt" backend/app/services/topic_research_service.py

# Check for HARDCODED prompts (should find NONE)
grep -n "Summarize the following\|prompt = f\"\|prompt = '''" backend/app/services/topic_research_service.py
```

**Checklist**:
- [ ] Status constants defined:
  - [ ] `STATUS_PENDING = "pending"`
  - [ ] `STATUS_SEARCHING = "searching"`
  - [ ] `STATUS_EXTRACTING = "extracting"`
  - [ ] `STATUS_SUMMARIZING = "summarizing"`
  - [ ] `STATUS_COMPLETED = "completed"`
  - [ ] `STATUS_FAILED = "failed"`
- [ ] `TopicResearchService` class exists with:
  - [ ] `research_topic(topic_id: int, force_refresh: bool = False)` method
  - [ ] `_process_search_result()` method
  - [ ] `_build_search_query()` method
  - [ ] `_generate_summary()` method
  - [ ] `get_research_for_script(topic_id: int)` method
- [ ] Uses ConfigService for settings:
  - [ ] `research_enabled`
  - [ ] `tavily_results_count`
  - [ ] `tavily_search_depth`
- [ ] Graceful error handling (doesn't block episode generation)
- [ ] Creates `TopicResearchJob` record
- [ ] Creates `TopicSearchResult` records

### 2.2.1 DD-18 Compliance: Prompt Template Usage (CRITICAL)

**Commands to Run**:
```bash
# Verify PromptTemplateService is imported
grep -n "from app.services.prompt_template_service import" backend/app/services/topic_research_service.py

# Verify prompt_service is initialized
grep -n "self.prompt_service\|PromptTemplateService" backend/app/services/topic_research_service.py

# Verify get_prompt is called with correct template name
grep -A 10 "_generate_summary" backend/app/services/topic_research_service.py | grep -E "get_prompt|topic_research_summary"

# NEGATIVE CHECK: Ensure NO hardcoded prompts exist
grep -c "Summarize the following" backend/app/services/topic_research_service.py
# ^ This should return 0 (no matches)
```

**Checklist**:
- [ ] `PromptTemplateService` imported from `app.services.prompt_template_service`
- [ ] `self.prompt_service = PromptTemplateService(db)` in `__init__`
- [ ] `_generate_summary()` calls `await self.prompt_service.get_prompt()`
- [ ] Template name is `"topic_research_summary"`
- [ ] Variables passed: `topic_title`, `topic_description`, `page_title`, `page_url`, `page_content`
- [ ] **NO hardcoded prompt strings in code**

**Critical Issues** (FAIL if any found):
-  **Hardcoded prompt found in `_generate_summary()` (DD-18 violation)**
-  PromptTemplateService not used
-  Wrong template name used

### 2.3 Model Updates

**Files to Review**:
- `backend/app/models/llm_extended.py`

**Commands to Run**:
```bash
# Check model columns
grep -A 20 "class TopicSearchResult" backend/app/models/llm_extended.py
```

**Checklist**:
- [ ] `TopicSearchResult` model has:
  - [ ] `result_summary = Column(Text, nullable=True)`
  - [ ] `search_provider = Column(String(50), nullable=False, server_default="tavily")`
  - [ ] `position = Column(Integer, nullable=True)`

### 2.4 Configuration

**Files to Review**:
- `backend/app/core/config.py`

**Commands to Run**:
```bash
grep -n "TAVILY" backend/app/core/config.py
```

**Checklist**:
- [ ] `TAVILY_API_KEY: str | None = None` added to Settings class

### Stage 2 Summary

**Service Implementation Review**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any]

---

## Stage 3: TDD Compliance Verification (CRITICAL)

### 3.1 Test Files Exist

**Commands to Run**:
```bash
# Find F086 test files
find backend/tests -name "*tavily*" -o -name "*topic_research*"

# List test files
ls -la backend/tests/unit/services/test_tavily_client.py
ls -la backend/tests/unit/services/test_topic_research_service.py
ls -la backend/tests/integration/services/test_topic_research_integration.py
```

**Checklist**:
- [ ] `backend/tests/unit/services/test_tavily_client.py` exists
- [ ] `backend/tests/unit/services/test_topic_research_service.py` exists
- [ ] `backend/tests/integration/services/test_topic_research_integration.py` exists

### 3.2 Test Execution

**Commands to Run**:
```bash
cd backend

# Run TavilyClient unit tests
pytest tests/unit/services/test_tavily_client.py -v

# Run TopicResearchService unit tests
pytest tests/unit/services/test_topic_research_service.py -v

# Run integration tests
pytest tests/integration/services/test_topic_research_integration.py -v

# Run all F086 tests
pytest -k "tavily or topic_research" -v
```

**Checklist**:
- [ ] All unit tests pass (100% pass rate)
- [ ] All integration tests pass
- [ ] No skipped tests (unless justified)
- [ ] No test failures

**Critical Issues** (FAIL if any found):
-  Any tests failing
-  Test files missing

### 3.3 Test Coverage

**Commands to Run**:
```bash
cd backend

# Check coverage for F086 files
pytest --cov=backend/app/services/tavily_client --cov=backend/app/services/topic_research_service --cov-report=term-missing -k "tavily or topic_research"
```

**Checklist**:
- [ ] `tavily_client.py` coverage >= 85%
- [ ] `topic_research_service.py` coverage >= 85%
- [ ] No critical code paths untested

**Critical Issues** (FAIL if any found):
-  Test coverage < 85%
-  New code not covered by tests

### 3.4 Test Quality Review

**Manual Review**: Read test code

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests have descriptive names
- [ ] TavilyClient tests cover:
  - [ ] Successful search
  - [ ] Rate limit handling
  - [ ] API error handling
  - [ ] Timeout handling
  - [ ] Empty results
  - [ ] Result parsing
  - [ ] Missing API key
- [ ] TopicResearchService tests cover:
  - [ ] Full research pipeline
  - [ ] Job creation
  - [ ] Result storage
  - [ ] Research disabled scenario
  - [ ] Existing results (skip)
  - [ ] Force refresh
  - [ ] Graceful error handling
  - [ ] Get research for script
- [ ] Mocks used appropriately for external services

### Stage 3 Summary

**TDD Compliance Review**: [ ] PASS  [ ] FAIL

**Test Coverage**: ____%

**Critical Issues Found**: [List any]

---

## Stage 4: Security Review (HIGH)

### 4.1 Security Scan

**Commands to Run**:
```bash
cd backend
bandit -r app/services/tavily_client.py app/services/topic_research_service.py -ll
```

**Checklist**:
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues

### 4.2 API Key Handling

**Manual Review**: Check API key usage

**Checklist**:
- [ ] `TAVILY_API_KEY` loaded from environment (not hardcoded)
- [ ] API key not logged or exposed
- [ ] API key validated before use (raises error if missing)
- [ ] No API key in test files (use mocks)

### 4.3 Input Validation

**Checklist**:
- [ ] Search query sanitized/validated
- [ ] `max_results` bounded (1-10)
- [ ] `search_depth` validated (basic/advanced only)
- [ ] No SQL injection (parameterized queries via SQLAlchemy)

### 4.4 Error Information Exposure

**Checklist**:
- [ ] API errors don't expose sensitive details to user
- [ ] Logs contain useful debug info without exposing secrets
- [ ] Exception messages are safe to display

**High Issues** (should fix):
-  API key potentially exposed in logs
-  Missing input validation

### Stage 4 Summary

**Security Review**: [ ] PASS  [ ] FAIL

**Issues Found**: [List any]

---

## Stage 5: Code Quality Review (MEDIUM)

### 5.1 Linting and Type Checking

**Commands to Run**:
```bash
cd backend
ruff check app/services/tavily_client.py
ruff check app/services/topic_research_service.py
mypy app/services/tavily_client.py
mypy app/services/topic_research_service.py
```

**Checklist**:
- [ ] No ruff errors in new files
- [ ] No mypy errors in new files
- [ ] Type hints present on all functions

### 5.2 Code Structure

**Manual Review**:

**Checklist**:
- [ ] New code follows existing PodForger patterns
- [ ] No code duplication
- [ ] Clear naming conventions (snake_case)
- [ ] Proper separation of concerns
- [ ] Async/await used correctly

### 5.3 Documentation

**Checklist**:
- [ ] All public functions have docstrings
- [ ] Docstrings follow Google style
- [ ] Complex logic has comments
- [ ] No TODO comments in production code
- [ ] Exception classes have documentation

### 5.4 Logging

**Checklist**:
- [ ] Structured logging used (structlog)
- [ ] Appropriate log levels (info, warning, error)
- [ ] Langfuse integration for observability
- [ ] Log messages are helpful for debugging

### Stage 5 Summary

**Code Quality Review**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Issues Found**: [List any]

---

## Stage 6: Integration & Performance Review (MEDIUM)

### 6.1 TopicDiscoveryService Integration

**Files to Review**:
- `backend/app/services/topic_discovery_service.py`

**Commands to Run**:
```bash
# Check integration
grep -n "research" backend/app/services/topic_discovery_service.py
grep -n "TopicResearchService" backend/app/services/topic_discovery_service.py
```

**Checklist**:
- [ ] `TopicResearchService` imported
- [ ] `research_topic()` called after topic creation in `discover_topics()`
- [ ] Research failure doesn't block topic discovery
- [ ] Proper exception handling with logging

### 6.2 Database Query Efficiency

**Commands to Run**:
```bash
# Check index usage
psql -U podforger -c "
EXPLAIN ANALYZE
SELECT * FROM topic_search_results
WHERE topic_id = 1
ORDER BY position ASC;
"
```

**Checklist**:
- [ ] Index `idx_topic_search_results_topic_id` exists
- [ ] Query uses index (Index Scan, not Seq Scan)
- [ ] No N+1 queries in research pipeline

### 6.3 Graceful Degradation

**Checklist**:
- [ ] Tavily API failure doesn't crash episode generation
- [ ] Content extraction failure continues with other results
- [ ] LLM summary failure continues with other results
- [ ] Proper status tracking in `TopicResearchJob`

### Stage 6 Summary

**Integration & Performance Review**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Issues Found**: [List any]

---

## Final Review Decision

### Review Summary

| Stage | Result |
|-------|--------|
| 1. Database Changes | [ ] PASS  [ ] FAIL |
| 2. Service Implementation | [ ] PASS  [ ] FAIL |
| 3. TDD Compliance | [ ] PASS  [ ] FAIL |
| 4. Security | [ ] PASS  [ ] FAIL |
| 5. Code Quality | [ ] PASS  [ ] ACCEPTABLE |
| 6. Integration & Performance | [ ] GOOD  [ ] ACCEPTABLE |

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [List any]

**HIGH Issues** (should fix before merge):
1. [List any]

**MEDIUM Issues** (can defer):
1. [List any]

**LOW Issues** (nice to have):
1. [List any]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] PASS  [ ] FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output

Generate code review report at: `docs/reports/F086-code-review-report.md`

The report must include:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Next steps

---

## If Review FAILS

1. Launch **Fixer Agent** with this prompt file and code review report
2. Fixer Agent resolves CRITICAL and HIGH issues
3. Re-run this code review

## If Review PASSES

1. Code is ready for merge
2. Create PR with:
   - Summary of F086 changes
   - Link to design document
   - Test coverage results
3. Request human approval

---

**Code Review Prompt End**
