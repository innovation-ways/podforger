# Code Review Prompt: F104 - News Segment LLM Refactor

**Feature ID**: F104
**Design Document**: `docs/design/DD-F104-News-Segment-LLM-Refactor.md`
**Implementation Report**: `docs/reports/F104-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2026-01-03
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the implementation of F104 - News Segment LLM Refactor.

**READ THESE DOCUMENTS COMPLETELY**:
1. Design Document: `docs/design/DD-F104-News-Segment-LLM-Refactor.md`
2. Implementation Report: `docs/reports/F104-implementation-report.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. PodForger Guidelines: `CLAUDE.md`
5. Database Schema: `docs/db_datamodel.md`

Your mission is to **thoroughly review** the implementation against the design document and PodForger quality standards, then generate a **PASS or FAIL** decision.

---

## Review Stages

### Stage 1: Database Changes Verification ⚠️ CRITICAL

#### 1.1 Migration File Exists
```bash
ls -la backend/alembic/versions/*f104*.py
```

**Checklist**:
- [ ] Migration file exists in `backend/alembic/versions/`
- [ ] Named: `2026_01_03_HHMM_f104_news_segment_refactor.py`
- [ ] Contains `upgrade()` function
- [ ] Contains `downgrade()` function

#### 1.2 Migration Content Verification
```bash
cat backend/alembic/versions/*f104*.py
```

**Verify upgrade() includes**:
- [ ] `ALTER TABLE episode_articles ADD COLUMN presentation_order INTEGER`
- [ ] `CREATE INDEX idx_episode_articles_presentation_order`

**Verify downgrade() includes**:
- [ ] `DROP INDEX idx_episode_articles_presentation_order`
- [ ] `ALTER TABLE episode_articles DROP COLUMN presentation_order`

#### 1.3 Migration Testing
```bash
cd backend
alembic upgrade head
alembic current  # Should show latest revision
alembic downgrade -1
alembic current  # Should show previous revision
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` succeeds
- [ ] `alembic downgrade -1` succeeds (rollback works)
- [ ] No errors during migration

#### 1.4 docs/db_datamodel.md Updated
```bash
git diff docs/db_datamodel.md
```

**Checklist**:
- [ ] `episode_articles` section updated with `presentation_order` field
- [ ] New partial index documented
- [ ] `podforger_config` seed data section updated with 4 new entries

**CRITICAL Issues (FAIL if found)**:
- Migration file missing
- `downgrade()` is empty or just `pass`
- `docs/db_datamodel.md` NOT updated

---

### Stage 2: Seed Data Verification ⚠️ CRITICAL

#### 2.1 Seed File Exists
```bash
ls database/seed/022_f104*.sql
cat database/seed/022_f104_news_segment_refactor.sql
```

**Checklist**:
- [ ] Seed file exists: `database/seed/022_f104_news_segment_refactor.sql`
- [ ] Contains 4 `podforger_config` entries for `news` module
- [ ] Contains transition styles JSON config
- [ ] Contains 4 prompt templates (intro, article, outro, headlines)
- [ ] Deactivates legacy `script_news` template

#### 2.2 Seed Idempotency Test
```bash
# Run twice - should not error
psql -U podforger -d podforger < database/seed/022_f104_news_segment_refactor.sql
psql -U podforger -d podforger < database/seed/022_f104_news_segment_refactor.sql
```

**Checklist**:
- [ ] Uses `ON CONFLICT DO UPDATE` or similar
- [ ] Second run produces no errors

#### 2.3 Verify Seed Data in Database
```sql
-- Check config values
SELECT * FROM podforger_config WHERE module = 'news';

-- Check prompt templates
SELECT template_name, is_active FROM prompt_templates WHERE template_name LIKE 'script_news%';
```

**Checklist**:
- [ ] `news_article_duration` = 90
- [ ] `news_intro_duration` = 30
- [ ] `news_outro_duration` = 20
- [ ] `news_intro_preview_count` = 5
- [ ] `script_news_intro` is_active = true
- [ ] `script_news_article` is_active = true
- [ ] `script_news_outro` is_active = true
- [ ] `script_news_headlines` is_active = true
- [ ] `script_news` is_active = false (deactivated)

**CRITICAL Issues (FAIL if found)**:
- Seed file missing
- Seed not idempotent
- Config values missing
- Prompt templates missing

---

### Stage 3: Model Changes Verification ⚠️ HIGH

#### 3.1 EpisodeArticle Model Updated
```bash
rg "presentation_order" backend/app/models/topic.py
```

**Checklist**:
- [ ] `presentation_order = Column(Integer, nullable=True, default=None)` added
- [ ] Column is nullable (for backward compatibility)

---

### Stage 4: Service Implementation Verification ⚠️ CRITICAL

#### 4.1 New Methods Exist
```bash
rg "def _get_news_config|def _generate_news_intro|def _generate_news_article_script|def _generate_news_outro|def _generate_headlines_only|def _select_transition_styles|def _update_article_presentation_order|def _assemble_news_segment" backend/app/services/script_generation_service.py
```

**Checklist**:
- [ ] `_get_news_config()` - Loads from database
- [ ] `_generate_news_intro()` - Generates intro
- [ ] `_generate_news_article_script()` - Per-article generation
- [ ] `_generate_news_outro()` - Generates outro
- [ ] `_generate_headlines_only_segment()` - Short duration fallback
- [ ] `_select_transition_styles()` - Varies transitions
- [ ] `_update_article_presentation_order()` - Saves order
- [ ] `_assemble_news_segment_script()` - Assembles parts

#### 4.2 generate_news_segment() Refactored
```bash
rg -A 50 "async def generate_news_segment" backend/app/services/script_generation_service.py
```

**Verify Implementation Flow**:
- [ ] Loads news config from database
- [ ] Calculates article count: `(segment_duration - intro - outro) / article_duration`
- [ ] No hardcoded article limits (no "5" or similar)
- [ ] Checks for headlines-only mode (calculated_count == 0)
- [ ] Generates intro with preview articles
- [ ] Loops through articles with transition styles
- [ ] Retry once on LLM failure, then skip
- [ ] Updates `presentation_order` in database
- [ ] Generates outro
- [ ] Assembles and saves segment

#### 4.3 Config Loading from Database
```bash
rg -A 20 "_get_news_config" backend/app/services/script_generation_service.py
```

**Checklist**:
- [ ] Queries `podforger_config` table
- [ ] Filters by `module = 'news'`
- [ ] Handles integer/json value types
- [ ] Returns defaults if not found

#### 4.4 Transition Variety
```bash
rg -A 15 "_select_transition_styles" backend/app/services/script_generation_service.py
```

**Checklist**:
- [ ] First article returns None (after intro)
- [ ] Other articles get random style from available
- [ ] Uses `random.shuffle` or similar for variety

#### 4.5 Error Handling
```bash
rg "retry|skip|except" backend/app/services/script_generation_service.py
```

**Checklist**:
- [ ] LLM calls wrapped in try/except
- [ ] Retry once on failure
- [ ] Skip article after second failure
- [ ] Log warnings/errors appropriately

**CRITICAL Issues (FAIL if found)**:
- Hardcoded article count
- Hardcoded durations
- No config loading from database
- No retry/skip error handling
- Missing methods

---

### Stage 5: TDD Compliance ⚠️ CRITICAL

#### 5.1 Test Files Exist
```bash
ls backend/tests/unit/services/test_script_generation_service_f104.py
ls backend/tests/integration/services/test_script_generation_f104_integration.py
```

#### 5.2 Run Tests
```bash
cd backend
pytest tests/unit/services/test_script_generation_service_f104.py -v
pytest tests/integration/services/test_script_generation_f104_integration.py -v
```

**Checklist**:
- [ ] All unit tests pass (100%)
- [ ] All integration tests pass (100%)
- [ ] No skipped tests

#### 5.3 Test Coverage
```bash
pytest --cov=app/services/script_generation_service --cov-report=term-missing tests/
```

**Checklist**:
- [ ] Coverage >= 85%
- [ ] Critical paths covered (generate_news_segment, error handling)

#### 5.4 Test Quality Review
Check test files cover:
- [ ] Article count calculation (parametrized)
- [ ] Intro generation
- [ ] Per-article generation with transitions
- [ ] Outro generation
- [ ] Full pipeline assembly
- [ ] Headlines-only mode
- [ ] Presentation order saving
- [ ] Transition variety
- [ ] LLM failure retry/skip
- [ ] Config loading

**CRITICAL Issues (FAIL if found)**:
- Tests missing
- Tests failing
- Coverage < 85%

---

### Stage 6: Security Review ⚠️ HIGH

#### 6.1 Security Scan
```bash
bandit -r backend/app/services/script_generation_service.py -ll
```

**Checklist**:
- [ ] No HIGH severity issues
- [ ] No CRITICAL severity issues

#### 6.2 SQL Injection Check
```bash
rg "f\".*SELECT|INSERT|UPDATE|DELETE" backend/app/services/script_generation_service.py
```

**Checklist**:
- [ ] All queries use SQLAlchemy ORM
- [ ] No string interpolation in SQL

#### 6.3 Prompt Injection Check
- [ ] Article summaries passed through existing F095 validation
- [ ] User content (podcast instructions) sanitized

---

### Stage 7: Code Quality ⚠️ MEDIUM

#### 7.1 Linting
```bash
ruff check backend/app/services/script_generation_service.py
```

**Checklist**:
- [ ] No linting errors

#### 7.2 Type Checking
```bash
mypy backend/app/services/script_generation_service.py
```

**Checklist**:
- [ ] No type errors
- [ ] Type hints on all new methods

#### 7.3 Code Structure
- [ ] Methods are focused (< 50 lines ideal)
- [ ] No code duplication
- [ ] Clear naming conventions
- [ ] Docstrings on all public methods

---

### Stage 8: Performance Review ⚠️ MEDIUM

#### 8.1 LLM Call Count
Verify implementation uses:
- 1 call for intro
- N calls for N articles
- 1 call for outro
- Total: N+2 calls (acceptable)

#### 8.2 Database Queries
- [ ] Config loaded in single query
- [ ] Presentation order updated efficiently
- [ ] No N+1 queries for article retrieval

---

## Final Review Decision

### Summary

| Stage | Status | Issues |
|-------|--------|--------|
| 1. Database Changes | [ ] PASS / [ ] FAIL | |
| 2. Seed Data | [ ] PASS / [ ] FAIL | |
| 3. Model Changes | [ ] PASS / [ ] FAIL | |
| 4. Service Implementation | [ ] PASS / [ ] FAIL | |
| 5. TDD Compliance | [ ] PASS / [ ] FAIL | |
| 6. Security | [ ] PASS / [ ] FAIL | |
| 7. Code Quality | [ ] PASS / [ ] FAIL | |
| 8. Performance | [ ] PASS / [ ] FAIL | |

### Issues Found

**CRITICAL Issues (Must Fix)**:
1. [List any]

**HIGH Issues (Should Fix)**:
1. [List any]

**MEDIUM Issues (Can Defer)**:
1. [List any]

---

### PASS/FAIL Decision

**Criteria**:
- **PASS**: Zero CRITICAL + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] PASS / [ ] FAIL

**Justification**: [Explain decision]

---

## Output

Generate code review report at:
`docs/reports/F104-code-review-report.md`

Include:
- All stage results
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Commands used for verification
- Test coverage percentage
- Next steps

---

## If Review FAILS

Launch Fixer Agent with:
1. Code review report
2. List of CRITICAL and HIGH issues
3. Instructions to fix each issue
4. Re-run review after fixes

---

**Code Review Prompt End**
