# Code Review Prompt: F038-Part2 - Backend API & Services

**AI Agent Role**: Code Reviewer Agent
**Feature**: F038-Part2 - Backend API & Services
**Design Document**: `docs/design/F038-Part2-Backend-API.md`

---

## 7-Stage Systematic Review

### Stage 1: Design Compliance
- [ ] 5 API endpoints implemented exactly as specified
- [ ] RatingService has all required methods
- [ ] RatingAggregationService complete
- [ ] Pydantic schemas match design spec
- [ ] Authorization rules implemented

### Stage 2: TDD Compliance
- [ ] Tests written BEFORE implementation
- [ ] Coverage ≥ 85%
- [ ] Unit tests: 40+ tests
- [ ] Integration tests: 30+ tests
- [ ] No skipped tests

### Stage 3: Security Review
**CRITICAL**:
- [ ] Authorization: User cannot rate own podcast (403)
- [ ] Input validation: rating_value 1-5, review_text ≤ 2000 chars
- [ ] SQL injection prevention (parameterized queries)
- [ ] Review text sanitization (XSS prevention)
- [ ] Duplicate rating returns 409 (not 500)

### Stage 4: Code Quality
- [ ] Type hints on all functions
- [ ] Docstrings on all services/endpoints
- [ ] Async/await patterns
- [ ] No TODO comments or stubs
- [ ] Proper error handling (HTTPException with details)

### Stage 5: Performance
- [ ] Aggregate updates use database transactions
- [ ] Denormalized fields (podcast.avg_rating) used
- [ ] No N+1 queries
- [ ] Efficient aggregation queries

### Stage 6: Testing
**Critical Tests**:
- [ ] Duplicate rating prevention (409)
- [ ] Own podcast rating prevention (403)
- [ ] Aggregate updates on create/update/delete
- [ ] Concurrent rating handling
- [ ] Edge cases (no ratings, all 5-stars, etc.)

### Stage 7: Documentation
- [ ] docs/api-design.md updated with all 5 endpoints
- [ ] OpenAPI docs auto-generated
- [ ] Implementation report created

---

## Review Decision

- **APPROVE**: Zero CRITICAL/HIGH issues, coverage ≥ 85%
- **APPROVE WITH COMMENTS**: Minor issues only
- **REQUEST CHANGES**: CRITICAL/HIGH issues found

Create review report: `docs/reports/F038-Part2-review-report.md`

**END OF REVIEW PROMPT**
