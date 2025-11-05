# DD-18 AI Developer and Code Reviewer Call Instructions

This document provides the exact text to use when calling the AI Developer and AI Code Reviewer for the DD-18 Prompts Enhancement implementation.

---

## Task Context

**Task**: Refactor PodForger's LLM prompt system from hardcoded prompts to database-driven prompts using the `prompt_templates` table.

**Scope**:
- 8 prompts across 3 services (ArticleClassificationService, TopicDiscoveryService, ScriptGenerationService)
- Create PromptTemplateService with in-memory caching
- Create seed file for default prompts
- Create Alembic migration for deployment
- Achieve 80%+ test coverage with TDD approach

**Estimated Time**: 8-12 hours

---

## AI Developer Call Instructions

Copy and paste this text when calling the AI Developer:

```
Task: Implement DD-18 Prompts Enhancement - Database-Driven LLM Prompts

Context:
PodForger currently has hardcoded LLM prompts scattered across multiple service files. We need to refactor all prompts to use the existing `prompt_templates` database table, implement a caching layer, and create deployment infrastructure.

Required Documents:
1. Design Document: docs/design/DD-18-Prompts-Enhancements.md
2. Implementation Guide: docs/prompts/DD-18-Implementation-Prompt.md
3. Database Schema: docs/db_datamodel.md (lines 614-641 for prompt_templates table)
4. Existing Model: backend/app/models/llm_extended.py (PromptTemplate model)

Key Requirements:
- Follow TDD: Write tests FIRST (Red-Green-Refactor cycle)
- Achieve 80%+ code coverage for all new code
- Implement in-memory per-instance caching (NOT Redis, NOT global cache)
- Create idempotent seed file and Alembic migration
- Refactor 3 services: ArticleClassificationService, TopicDiscoveryService, ScriptGenerationService
- Create 8 prompt templates in seed file

Critical Files to Modify:
- backend/app/services/article_classification_service.py
- backend/app/services/topic_discovery_service.py
- backend/app/services/script_generation_service.py
- backend/app/services/prompt_template_service.py (CREATE NEW)
- backend/alembic/versions/XXX_seed_prompt_templates.py (CREATE NEW)
- backend/tests/unit/services/test_prompt_template_service.py (CREATE NEW)

Success Criteria:
- grep -r "f\"\"\"Generate" backend/app/services/*.py returns ZERO results
- All tests pass with 80%+ coverage
- Migration is idempotent (can run multiple times safely)
- Cache hit rate >95% after first load per prompt

Implementation Order:
1. Phase 1: Environment setup and analysis (30-60 min)
2. Phase 2: Write tests FIRST - ALL TESTS SHOULD FAIL (1-2 hours)
3. Phase 3: Implement PromptTemplateService (2-3 hours)
4. Phase 4: Refactor all 3 services (2-3 hours)
5. Phase 5: Create seed file (1 hour)
6. Phase 6: Create Alembic migration (30-60 min)
7. Phase 7: Integration testing (1 hour)
8. Phase 8: Documentation updates (30 min)

Refer to docs/prompts/DD-18-Implementation-Prompt.md for detailed step-by-step instructions with complete code examples.
```

---

## AI Code Reviewer Call Instructions

Copy and paste this text when calling the AI Code Reviewer:

```
Task: Code Review for DD-18 Prompts Enhancement Implementation

Context:
Review the implementation of database-driven LLM prompts refactoring. This is a critical infrastructure change that affects all LLM interactions in PodForger. The review must ensure complete migration from hardcoded prompts to database-driven prompts with proper caching and testing.

Required Documents:
1. Design Document: docs/design/DD-18-Prompts-Enhancements.md
2. Code Review Checklist: docs/prompts/DD-18-Code-Review-Prompt.md
3. Implementation Guide: docs/prompts/DD-18-Implementation-Prompt.md (for context)
4. Database Schema: docs/db_datamodel.md (prompt_templates table)

Files to Review:
- backend/app/services/prompt_template_service.py (NEW)
- backend/app/services/article_classification_service.py (MODIFIED)
- backend/app/services/topic_discovery_service.py (MODIFIED)
- backend/app/services/script_generation_service.py (MODIFIED)
- backend/tests/unit/services/test_prompt_template_service.py (NEW)
- backend/tests/unit/services/test_article_classification_service.py (MODIFIED)
- backend/tests/unit/services/test_topic_discovery_service.py (MODIFIED)
- backend/tests/unit/services/test_script_generation_service.py (MODIFIED)
- backend/alembic/versions/XXX_seed_prompt_templates.py (NEW)

Critical Verification Commands:
1. NO hardcoded prompts remain:
   grep -r "f\"\"\"Generate" backend/app/services/*.py
   Expected: ZERO results

2. All prompt types present in seed:
   grep -E "(article_classification|topic_generation|script_intro|script_news|script_topic|script_main_transition|script_quick_transition|script_outro)" backend/alembic/versions/*seed_prompt*.py
   Expected: ALL 8 prompts found

3. Test coverage meets requirements:
   pytest --cov=backend/app/services --cov-report=term-missing
   Expected: ≥80% coverage for all services, ≥95% for PromptTemplateService

Review Focus Areas:
1. PromptTemplateService Implementation (Section 1 of checklist)
   - In-memory caching per instance (NOT global, NOT Redis)
   - Cache key structure and invalidation
   - Error handling for missing/invalid prompts
   - Variable validation and substitution
   - Performance benchmarks met

2. Service Refactoring (Section 2-4 of checklist)
   - Complete removal of hardcoded prompts
   - Proper dependency injection of PromptTemplateService
   - Error handling preserved or improved
   - No regression in functionality

3. Testing Quality (Section 5 of checklist)
   - TDD followed (tests written first)
   - 80%+ coverage achieved
   - Cache behavior tested (hits, misses, invalidation)
   - Error scenarios covered
   - Integration tests validate end-to-end flow

4. Database Layer (Section 6-7 of checklist)
   - Seed file creates all 8 prompts
   - Migration is idempotent (ON CONFLICT DO NOTHING)
   - Variables JSON matches implementation
   - Prompts active by default (is_active=1)

5. Performance (Section 8 of checklist)
   - Cache hit latency <0.5ms
   - Database load latency <10ms
   - Cache hit rate >95% after warmup
   - No N+1 query patterns

Security & Quality Gates:
- SQL injection prevention (parameterized queries)
- Input validation for template variables
- Error messages don't leak sensitive data
- Code follows existing style (black, isort, mypy)

Success Criteria:
✅ Zero hardcoded prompts remain (grep verification)
✅ All 8 prompts in seed file with correct variables
✅ Test coverage ≥80% overall, ≥95% for PromptTemplateService
✅ All tests pass
✅ Migration is idempotent
✅ Performance benchmarks met
✅ No security vulnerabilities introduced
✅ Code style compliance (black, isort, mypy)

Refer to docs/prompts/DD-18-Code-Review-Prompt.md for the complete 11-section review checklist with specific verification commands and acceptance criteria.
```

---

## Document References Summary

### Design & Planning
- **Design Document**: `docs/design/DD-18-Prompts-Enhancements.md`
  - 1500+ lines, 16 sections
  - Complete technical specifications
  - Implementation examples
  - Database schema details

### Implementation Guidance
- **Implementation Prompt**: `docs/prompts/DD-18-Implementation-Prompt.md`
  - 8-phase step-by-step guide
  - Complete code examples
  - Time estimates
  - Verification commands

### Quality Assurance
- **Code Review Prompt**: `docs/prompts/DD-18-Code-Review-Prompt.md`
  - 11-section review checklist
  - Critical verification commands
  - Performance benchmarks
  - Security checks

### Reference Documentation
- **Database Schema**: `docs/db_datamodel.md` (lines 614-641)
  - prompt_templates table structure
  - Field descriptions
  - Constraints and indexes

- **Existing Model**: `backend/app/models/llm_extended.py` (lines 59-101)
  - PromptTemplate SQLAlchemy model
  - Already implements required fields

### Source Files to Analyze
- `backend/app/services/article_classification_service.py` (1 prompt)
- `backend/app/services/topic_discovery_service.py` (1 prompt)
- `backend/app/services/script_generation_service.py` (6 prompts)

---

## Quick Start Commands

### For AI Developer
```bash
# 1. Review design document
cat docs/design/DD-18-Prompts-Enhancements.md

# 2. Follow implementation guide
cat docs/prompts/DD-18-Implementation-Prompt.md

# 3. Start with Phase 1: Setup and Analysis
cd /mnt/c/dev/sandbox/podforger/backend
source venv/bin/activate
pytest --version  # Verify test environment
```

### For AI Code Reviewer
```bash
# 1. Review checklist
cat docs/prompts/DD-18-Code-Review-Prompt.md

# 2. Run critical verification
grep -r "f\"\"\"Generate" backend/app/services/*.py

# 3. Check test coverage
pytest --cov=backend/app/services --cov-report=term-missing

# 4. Verify seed file
grep -E "(article_classification|topic_generation|script_)" backend/alembic/versions/*seed_prompt*.py
```

---

## Notes

- **TDD Mandatory**: Tests MUST be written before implementation (Red-Green-Refactor)
- **Coverage Requirement**: 80%+ overall, 95%+ for PromptTemplateService
- **Cache Strategy**: In-memory per instance, NOT global or Redis
- **Migration**: Must be idempotent using `ON CONFLICT (template_name) DO NOTHING`
- **Verification**: Zero hardcoded prompts must remain after implementation

---

## Timeline

- **Implementation**: 8-12 hours (AI Developer)
- **Code Review**: 2-3 hours (AI Code Reviewer)
- **Total**: 10-15 hours

---

## Success Definition

The implementation is successful when:
1. All 8 prompts stored in database
2. Zero hardcoded prompts remain in service files
3. PromptTemplateService implements caching with >95% hit rate
4. All tests pass with ≥80% coverage
5. Seed file and migration are idempotent
6. Performance benchmarks met (<10ms load, <0.5ms cache hit)
7. No security vulnerabilities introduced
