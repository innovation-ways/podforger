# Code Review Prompt: F045-Part2 - RSS Feed Generation & Hosting

**Feature ID**: F045-Part2
**Type**: Code Review
**Target Agent**: Code Reviewer Agent

---

## Review Objective

Comprehensive code review of Spotify RSS feed generation and hosting implementation.

**Critical Focus Areas**:
1. RSS feed compliance (RSS 2.0 + iTunes + Spotify specifications)
2. XML security (injection prevention)
3. Performance (caching, generation speed)
4. Test coverage ≥ 85%

---

## Review Process - 7 Stages

### Stage 1: RSS Compliance (CRITICAL)

**RSS 2.0 Specification**:
- [ ] `<rss version="2.0">` root element
- [ ] Required channel elements (title, link, description, language)
- [ ] Required item elements (title, link, guid, pubDate, enclosure)
- [ ] Valid XML structure (well-formed, parseable)

**iTunes Podcast Namespace**:
- [ ] `xmlns:itunes` namespace declared
- [ ] `<itunes:author>` present
- [ ] `<itunes:image>` present with valid URL
- [ ] `<itunes:category>` present
- [ ] `<itunes:explicit>` present (true/false)
- [ ] `<itunes:duration>` present for each episode

**Spotify Requirements**:
- [ ] `xmlns:spotify` namespace declared (optional but recommended)
- [ ] Valid enclosure URLs (accessible audio files)
- [ ] Enclosure `length` attribute (file size in bytes)
- [ ] Enclosure `type="audio/mpeg"`
- [ ] Unique and permanent GUIDs for episodes

**Validation Testing**:
```bash
# Test RSS feed with online validators
curl https://podforger.example.com/api/v1/rss/spotify/123.xml > feed.xml
# Validate at: https://podba.se/validate/
# Or: https://castfeedvalidator.com/
```

**CRITICAL**: If RSS feed fails validation, mark as CRITICAL issue.

---

### Stage 2: XML Security (CRITICAL)

**XML Injection Prevention**:
- [ ] XML generated using `lxml` library (not string concatenation)
- [ ] User content properly escaped in CDATA sections
- [ ] Special characters escaped (`&`, `<`, `>`, `"`, `'`)
- [ ] CDATA sections don't contain `]]>` (replaced with `]]&gt;`)

**Security Tests**:
```python
# Test XML injection prevention
def test_special_characters_escaped():
    podcast = create_test_podcast(title="Test & <Script>alert('xss')</Script>")
    rss_xml = await service.generate_feed(podcast.id)
    assert "&lt;Script&gt;" in rss_xml  # Escaped
    assert "<Script>" not in rss_xml  # Not present
```

**Verify No String Concatenation**:
```bash
# Should return ZERO results
grep -r "rss.*+.*<" backend/app/services/spotify_rss_feed_service.py
```

---

### Stage 3: Test Coverage & TDD Compliance

**Coverage Requirements**:
```bash
pytest --cov=backend/app/services/spotify_rss_feed_service \
       --cov=backend/app/services/spotify_rss_validator \
       --cov=backend/app/api/v1/rss/spotify \
       --cov-report=term-missing \
       --cov-fail-under=85
```

- [ ] Overall coverage ≥ 85%
- [ ] RSS generation service: 90%+ coverage
- [ ] RSS validation service: 90%+ coverage
- [ ] API endpoints: 80%+ coverage

**Test Quality**:
- [ ] Tests for all required RSS elements
- [ ] Tests for iTunes/Spotify metadata
- [ ] Tests for episode enclosure URLs
- [ ] Tests for special character escaping
- [ ] Tests for empty episodes list
- [ ] Tests for caching behavior
- [ ] Tests for cache invalidation
- [ ] Tests for ETag generation

---

### Stage 4: Performance Review

**Performance Targets**:
- RSS generation (uncached): < 500ms for 100 episodes
- RSS serving (cached): < 50ms
- Cache hit rate: > 90%
- Database query time: < 100ms

**Performance Tests**:
```bash
pytest backend/tests/performance/test_spotify_rss_performance.py
```

**Optimization Checks**:
- [ ] RSS feed cached in Redis (5-minute TTL)
- [ ] Single database query fetches podcast + episodes
- [ ] Episodes limited to 100 (no unbounded queries)
- [ ] Audio file size pre-calculated (not queried during RSS generation)
- [ ] ETag generated from feed hash (efficient)

---

### Stage 5: Code Quality Review

**Clean Code**:
- [ ] Functions single-purpose
- [ ] Descriptive function names
- [ ] Proper XML namespace handling
- [ ] Error handling for missing data
- [ ] Logging for RSS generation events

**Docstrings**:
- [ ] All public functions documented (Google style)
- [ ] Includes examples for complex functions

**Linting**:
```bash
ruff check backend/app
mypy backend/app
```

---

### Stage 6: Caching & Invalidation Review

**Redis Caching**:
- [ ] RSS feeds cached with key `rss:spotify:{podcast_id}`
- [ ] Cache TTL: 300 seconds (5 minutes)
- [ ] Cache checked before generation
- [ ] Cache hit logged for monitoring

**Cache Invalidation**:
- [ ] Invalidation endpoint exists (`POST .../invalidate-cache`)
- [ ] Cache invalidated when episodes published
- [ ] Cache invalidated when podcast updated
- [ ] Invalidation logged

**ETag Support**:
- [ ] ETag generated from feed content hash
- [ ] ETag returned in response headers
- [ ] 304 Not Modified supported (if request includes If-None-Match)

---

### Stage 7: Integration & Documentation Review

**API Endpoints**:
- [ ] `GET /api/v1/rss/spotify/{podcast_id}.xml` (public)
- [ ] `POST /api/v1/integrations/spotify/{podcast_id}/validate-rss` (authenticated)
- [ ] `POST /api/v1/integrations/spotify/{podcast_id}/invalidate-cache` (internal)

**Configuration**:
```bash
# .env variables
RSS_CACHE_TTL_SECONDS=300
RSS_MAX_EPISODES_PER_FEED=100
RSS_BASE_URL=https://podforger.example.com
AUDIO_BASE_URL=https://podforger-audio.s3.amazonaws.com
```

**Documentation**:
- [ ] docs/api-design.md updated with RSS endpoints
- [ ] .env.example updated with RSS configuration
- [ ] Implementation report written

---

## Review Report Template

```markdown
# Code Review Report: F045-Part2 - RSS Feed Generation

## Review Summary
- **Reviewer**: [Your name]
- **Date**: [Date]
- **Overall Status**: ✅ APPROVED / ⚠️ NEEDS CHANGES / ❌ REJECTED

## Issues Found

### CRITICAL Issues
[List any RSS compliance or XML security issues]

### HIGH Issues
[List performance or test coverage issues]

### MEDIUM Issues
[List code quality or documentation issues]

## RSS Compliance Validation
- [✅/❌] RSS 2.0 structure valid
- [✅/❌] iTunes namespace present
- [✅/❌] Spotify requirements met
- [✅/❌] Enclosure URLs valid
- **Status**: ✅ PASS / ❌ FAIL

## Test Coverage Report
- **Overall**: [X]%
- **RSS Service**: [X]%
- **Validator**: [X]%
- **Status**: ✅ PASS / ❌ FAIL (must be ≥ 85%)

## Performance Report
- **RSS generation**: [X]ms (target < 500ms)
- **RSS serving (cached)**: [X]ms (target < 50ms)
- **Status**: ✅ PASS / ❌ FAIL

## Final Verdict
[Explanation of approval/rejection decision]
```

---

**Be thorough - RSS feed errors will prevent Spotify ingestion!**
