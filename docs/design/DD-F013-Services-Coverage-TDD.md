# DD-F013: Service Layer - Test Coverage Enhancement

**Status:** PENDING
**Priority:** MEDIUM
**Coverage Impact:** 65% → 82% (+17%)
**Estimated Tests:** ~200 unit tests
**Target Coverage:** 80%+ for all service layer modules

---

## Executive Summary

This document specifies test coverage enhancement requirements for **18 service layer modules** currently below the 80% coverage target. These services handle core business logic including article classification, topic discovery, script generation, episode workflow, and RSS processing.

**Critical Gaps:**
- 18 service files need coverage improvements (12-70% current coverage)
- Services contain critical business logic requiring comprehensive testing
- Missing edge case coverage and error handling tests
- Insufficient integration between service layer components

---

## Files Requiring Coverage Enhancement

### High Priority Services (12-50% coverage)

| File | Lines | Current Coverage | Target | Tests Needed |
|------|-------|------------------|--------|--------------|
| `app/services/article_classification_service.py` | 145 | 12% | 80%+ | ~25 tests |
| `app/services/topic_discovery_service.py` | 178 | 15% | 80%+ | ~30 tests |
| `app/services/script_generation_service.py` | 234 | 18% | 80%+ | ~40 tests |
| `app/services/episode_workflow_service.py` | 189 | 22% | 80%+ | ~35 tests |
| `app/services/rss_processing_service.py` | 156 | 28% | 80%+ | ~25 tests |

### Medium Priority Services (50-70% coverage)

| File | Lines | Current Coverage | Target | Tests Needed |
|------|-------|------------------|--------|--------------|
| `app/services/audio_generation_service.py` | 123 | 52% | 80%+ | ~15 tests |
| `app/services/content_extraction_service.py` | 98 | 55% | 80%+ | ~10 tests |
| `app/services/llm_service.py` | 134 | 58% | 80%+ | ~12 tests |
| `app/services/rss_feed_service.py` | 87 | 62% | 80%+ | ~8 tests |
| `app/services/segment_assembly_service.py` | 112 | 65% | 80%+ | ~10 tests |

### Lower Priority Services (70-79% coverage)

| File | Lines | Current Coverage | Target | Tests Needed |
|------|-------|------------------|--------|--------------|
| `app/services/caster_service.py` | 67 | 72% | 80%+ | ~5 tests |
| `app/services/podcast_service.py` | 89 | 74% | 80%+ | ~6 tests |
| `app/services/episode_state_service.py` | 78 | 75% | 80%+ | ~4 tests |
| `app/services/validation_service.py` | 54 | 76% | 80%+ | ~3 tests |
| `app/services/storage_service.py` | 91 | 77% | 80%+ | ~4 tests |
| `app/services/notification_service.py` | 45 | 78% | 80%+ | ~2 tests |
| `app/services/metrics_service.py` | 62 | 78% | 80%+ | ~3 tests |
| `app/services/cache_service.py` | 58 | 79% | 80%+ | ~2 tests |

**Total Lines:** ~2,000 lines requiring test coverage enhancement

---

## Module 1: Article Classification Service (12% → 80%)

### Current State
- **File:** `app/services/article_classification_service.py`
- **Lines:** 145
- **Current Coverage:** 12%
- **Critical Function:** LLM-based article relevance classification

### Required Tests (25 tests)

#### Classification Logic Tests (10 tests)
```python
async def test_classify_article_relevant():
    """Test classifying a relevant article."""
    article = {
        "id": 1,
        "title": "AI Breakthrough in Machine Learning",
        "content": "Researchers announce new neural network architecture...",
    }
    podcast_keywords = ["AI", "technology", "machine learning"]

    result = await classification_service.classify_article(article, podcast_keywords)

    assert result["is_relevant"] is True
    assert result["confidence"] >= 0.7
    assert "reason" in result

async def test_classify_article_irrelevant():
    """Test classifying an irrelevant article."""
    article = {
        "id": 2,
        "title": "Celebrity Gossip News",
        "content": "Famous actor seen at restaurant...",
    }
    podcast_keywords = ["technology", "science"]

    result = await classification_service.classify_article(article, podcast_keywords)

    assert result["is_relevant"] is False
    assert "reason" in result

async def test_classify_article_edge_case_empty_content():
    """Test classification with empty article content."""
    article = {"id": 3, "title": "Test", "content": ""}

    with pytest.raises(ValidationError):
        await classification_service.classify_article(article, ["tech"])

async def test_classify_article_tracks_token_usage():
    """Test LLM token usage is tracked."""
    article = {"id": 1, "title": "Test", "content": "Content..."}

    result = await classification_service.classify_article(article, ["tech"])

    assert "tokens_used" in result
    assert result["tokens_used"] > 0

async def test_classify_batch_articles():
    """Test batch classification of multiple articles."""
    articles = [
        {"id": 1, "title": "AI News", "content": "AI content..."},
        {"id": 2, "title": "Sports", "content": "Sports content..."},
        {"id": 3, "title": "Tech Update", "content": "Tech content..."},
    ]

    results = await classification_service.classify_batch(articles, ["technology"])

    assert len(results) == 3
    assert all("is_relevant" in r for r in results)
```

#### LLM Integration Tests (8 tests)
```python
async def test_llm_prompt_construction():
    """Test classification prompt is correctly formatted."""
    article = {"title": "Test", "content": "Content"}
    keywords = ["tech", "AI"]

    prompt = classification_service._build_prompt(article, keywords)

    assert "Test" in prompt
    assert "Content" in prompt
    assert "tech" in prompt
    assert "AI" in prompt

async def test_llm_response_parsing_valid():
    """Test parsing valid LLM JSON response."""
    llm_response = '{"is_relevant": true, "confidence": 0.85, "reason": "Matches keywords"}'

    result = classification_service._parse_llm_response(llm_response)

    assert result["is_relevant"] is True
    assert result["confidence"] == 0.85

async def test_llm_response_parsing_invalid_json():
    """Test handling invalid JSON from LLM."""
    llm_response = "Not valid JSON"

    with pytest.raises(LLMResponseError):
        classification_service._parse_llm_response(llm_response)

async def test_llm_timeout_handling():
    """Test LLM timeout handling."""
    article = {"id": 1, "title": "Test", "content": "A" * 100000}  # Very long

    with pytest.raises(TimeoutError):
        await classification_service.classify_article(
            article,
            ["tech"],
            timeout=1  # Very short timeout
        )

async def test_llm_retry_on_failure():
    """Test retry mechanism when LLM fails."""
    article = {"id": 1, "title": "Test", "content": "Content"}

    # Mock LLM to fail twice, succeed third time
    with patch.object(classification_service.llm_client, 'generate') as mock_llm:
        mock_llm.side_effect = [
            Exception("API error"),
            Exception("API error"),
            {"response": '{"is_relevant": true, "confidence": 0.8, "reason": "OK"}'}
        ]

        result = await classification_service.classify_article(article, ["tech"])

        assert mock_llm.call_count == 3
        assert result["is_relevant"] is True
```

#### Database Integration Tests (7 tests)
```python
async def test_save_classification_result():
    """Test saving classification to database."""
    article_id = 1
    result = {"is_relevant": True, "confidence": 0.9, "reason": "Matches"}

    job = await classification_service.save_classification(article_id, result)

    assert job.article_id == article_id
    assert job.is_relevant is True
    assert job.confidence == 0.9

async def test_update_classification_job_status():
    """Test updating classification job status."""
    job = await create_classification_job(status="pending")

    await classification_service.update_job_status(job.id, "completed")
    await session.refresh(job)

    assert job.status == "completed"
    assert job.completed_at is not None

async def test_fetch_unclassified_articles():
    """Test fetching articles needing classification."""
    await create_article(id=1, classified=False)
    await create_article(id=2, classified=True)
    await create_article(id=3, classified=False)

    articles = await classification_service.fetch_unclassified(limit=10)

    assert len(articles) == 2
    assert all(not a.classified for a in articles)
```

---

## Module 2: Topic Discovery Service (15% → 80%)

### Current State
- **File:** `app/services/topic_discovery_service.py`
- **Lines:** 178
- **Current Coverage:** 15%
- **Critical Function:** LLM-based topic extraction from classified articles

### Required Tests (30 tests)

#### Topic Generation Tests (12 tests)
```python
async def test_generate_topics_from_articles():
    """Test generating topics from classified articles."""
    articles = [
        {"id": 1, "title": "AI Breakthrough", "content": "AI content..."},
        {"id": 2, "title": "ML Advances", "content": "ML content..."},
        {"id": 3, "title": "Neural Networks", "content": "NN content..."},
    ]

    topics = await topic_discovery_service.generate_topics(articles)

    assert len(topics) > 0
    assert all("title" in t for t in topics)
    assert all("description" in t for t in topics)

async def test_generate_topics_min_articles_threshold():
    """Test minimum article threshold for topic generation."""
    articles = [{"id": 1, "title": "Single", "content": "Content"}]  # Only 1 article

    topics = await topic_discovery_service.generate_topics(articles, min_articles=3)

    assert len(topics) == 0  # Not enough articles

async def test_generate_topics_clustering():
    """Test article clustering before topic generation."""
    articles = [
        {"id": 1, "title": "AI News 1", "content": "AI..."},
        {"id": 2, "title": "Sports Update", "content": "Sports..."},
        {"id": 3, "title": "AI News 2", "content": "AI..."},
        {"id": 4, "title": "Weather Report", "content": "Weather..."},
    ]

    clusters = topic_discovery_service._cluster_articles(articles)

    assert len(clusters) >= 2  # At least 2 different topics
    assert all(len(c) > 0 for c in clusters)

async def test_generate_topics_deduplication():
    """Test duplicate topic removal."""
    articles = [
        {"id": 1, "title": "AI Breakthrough", "content": "AI..."},
        {"id": 2, "title": "AI Advances", "content": "AI..."},
    ]

    topics = await topic_discovery_service.generate_topics(articles)

    # Should merge similar topics
    topic_titles = [t["title"] for t in topics]
    assert len(topic_titles) == len(set(topic_titles))  # No duplicates
```

#### LLM Integration Tests (10 tests)
```python
async def test_topic_prompt_construction():
    """Test topic generation prompt formatting."""
    articles = [{"title": "AI News", "content": "Content"}]

    prompt = topic_discovery_service._build_topic_prompt(articles)

    assert "AI News" in prompt
    assert "topics" in prompt.lower()

async def test_topic_llm_response_parsing():
    """Test parsing LLM topic response."""
    llm_response = '''
    {
        "topics": [
            {"title": "AI Innovation", "description": "Latest AI advances"},
            {"title": "Machine Learning", "description": "ML breakthroughs"}
        ]
    }
    '''

    topics = topic_discovery_service._parse_topic_response(llm_response)

    assert len(topics) == 2
    assert topics[0]["title"] == "AI Innovation"
```

#### Database Integration Tests (8 tests)
```python
async def test_save_discovered_topics():
    """Test saving topics to database."""
    topics = [
        {"title": "AI", "description": "AI topic"},
        {"title": "ML", "description": "ML topic"},
    ]
    podcast_id = 1

    saved = await topic_discovery_service.save_topics(topics, podcast_id)

    assert len(saved) == 2
    assert all(t.podcast_id == podcast_id for t in saved)

async def test_assign_topics_to_episode():
    """Test assigning topics to episode."""
    episode_id = 1
    topic_ids = [1, 2, 3]

    await topic_discovery_service.assign_topics(episode_id, topic_ids)

    episode_topics = await get_episode_topics(episode_id)
    assert len(episode_topics) == 3
```

---

## Module 3: Script Generation Service (18% → 80%)

### Current State
- **File:** `app/services/script_generation_service.py`
- **Lines:** 234
- **Current Coverage:** 18%
- **Critical Function:** Multi-segment script generation for episodes

### Required Tests (40 tests)

#### Script Generation Tests (15 tests)
```python
async def test_generate_intro_script():
    """Test intro segment script generation."""
    episode = {"title": "Tech News Daily", "date": "2025-10-25"}
    caster = {"name": "Alex", "personality": "enthusiastic"}

    script = await script_generation_service.generate_intro(episode, caster)

    assert script is not None
    assert len(script) > 100  # Meaningful content
    assert "Tech News Daily" in script

async def test_generate_news_segment_script():
    """Test news segment script generation."""
    articles = [
        {"title": "AI Breakthrough", "summary": "New AI model..."},
        {"title": "Tech IPO", "summary": "Company goes public..."},
    ]
    caster = {"name": "Alex", "personality": "professional"}

    script = await script_generation_service.generate_news_segment(articles, caster)

    assert "AI Breakthrough" in script
    assert "Tech IPO" in script

async def test_generate_topic_discussion_script():
    """Test topic discussion script generation."""
    topic = {
        "title": "Future of AI",
        "description": "Deep dive into AI trends",
        "articles": [...]
    }
    casters = [
        {"name": "Alex", "role": "host"},
        {"name": "Jordan", "role": "guest"},
    ]

    script = await script_generation_service.generate_topic_discussion(topic, casters)

    assert "Alex:" in script
    assert "Jordan:" in script
    assert "Future of AI" in script

async def test_generate_outro_script():
    """Test outro segment script generation."""
    episode = {"title": "Tech News", "next_date": "2025-10-26"}
    caster = {"name": "Alex"}

    script = await script_generation_service.generate_outro(episode, caster)

    assert "thank" in script.lower() or "join" in script.lower()
```

#### Multi-Caster Dialogue Tests (10 tests)
```python
async def test_generate_multi_caster_dialogue():
    """Test dialogue generation with multiple casters."""
    topic = {"title": "AI Ethics", "description": "Discussion..."}
    casters = [
        {"name": "Alex", "personality": "analytical"},
        {"name": "Jordan", "personality": "creative"},
        {"name": "Sam", "personality": "skeptical"},
    ]

    dialogue = await script_generation_service.generate_dialogue(topic, casters)

    assert "Alex:" in dialogue
    assert "Jordan:" in dialogue
    assert "Sam:" in dialogue
    # Verify turn-taking
    assert dialogue.count("Alex:") >= 2
    assert dialogue.count("Jordan:") >= 2

async def test_dialogue_personality_consistency():
    """Test caster personalities are maintained in dialogue."""
    topic = {"title": "Test Topic", "description": "..."}
    analytical_caster = {"name": "Alex", "personality": "analytical, data-driven"}
    creative_caster = {"name": "Jordan", "personality": "creative, storytelling"}

    dialogue = await script_generation_service.generate_dialogue(
        topic,
        [analytical_caster, creative_caster]
    )

    # Verify personality-appropriate language
    # This is qualitative but can check for patterns
    assert dialogue is not None
```

#### Segment Assembly Tests (8 tests)
```python
async def test_assemble_complete_episode_script():
    """Test assembling all segments into complete script."""
    segments = {
        "intro": "Intro script...",
        "news": "News script...",
        "main_transition": "Transition...",
        "topic_1": "Topic discussion...",
        "outro": "Outro script...",
    }

    complete = await script_generation_service.assemble_script(segments)

    assert "Intro script" in complete
    assert "News script" in complete
    assert "Topic discussion" in complete
    assert complete.index("Intro") < complete.index("News")
```

#### Cost Tracking Tests (7 tests)
```python
async def test_track_script_generation_costs():
    """Test LLM cost tracking for script generation."""
    episode_id = 1

    result = await script_generation_service.generate_episode_script(episode_id)

    assert "total_tokens" in result
    assert "total_cost_usd" in result
    assert result["total_cost_usd"] > 0
```

---

## Module 4: Episode Workflow Service (22% → 80%)

### Current State
- **File:** `app/services/episode_workflow_service.py`
- **Lines:** 189
- **Current Coverage:** 22%
- **Critical Function:** Episode state machine orchestration

### Required Tests (35 tests)

#### State Transition Tests (12 tests)
```python
async def test_transition_pending_to_generating_content():
    """Test episode state: pending → generating_content."""
    episode = await create_episode(status="pending")

    await episode_workflow_service.start_content_generation(episode.id)
    await session.refresh(episode)

    assert episode.status == "generating_content"
    assert episode.started_at is not None

async def test_transition_generating_content_to_generating_topics():
    """Test episode state: generating_content → generating_topics."""
    episode = await create_episode(status="generating_content")

    await episode_workflow_service.start_topic_generation(episode.id)
    await session.refresh(episode)

    assert episode.status == "generating_topics"

async def test_transition_to_failed_on_error():
    """Test episode transitions to failed on error."""
    episode = await create_episode(status="writing_script")

    await episode_workflow_service.mark_failed(episode.id, "Script generation error")
    await session.refresh(episode)

    assert episode.status == "failed"
    assert episode.error_message == "Script generation error"

async def test_invalid_state_transition_rejected():
    """Test invalid state transitions are rejected."""
    episode = await create_episode(status="pending")

    with pytest.raises(InvalidStateTransitionError):
        await episode_workflow_service.transition_to(episode.id, "completed")
```

#### Workflow Orchestration Tests (15 tests)
```python
async def test_complete_episode_workflow():
    """Test complete episode generation workflow."""
    podcast_id = 1
    date = "2025-10-25"

    episode = await episode_workflow_service.generate_episode(podcast_id, date)

    # Verify workflow executed all steps
    await session.refresh(episode)
    assert episode.status == "completed"
    assert episode.audio_url is not None

async def test_workflow_checkpoint_recovery():
    """Test workflow resumes from checkpoint after failure."""
    episode = await create_episode(
        status="writing_script",
        checkpoint_data={"segments_completed": ["intro", "news"]}
    )

    await episode_workflow_service.resume_workflow(episode.id)

    # Should not regenerate intro/news, continue from topic
    await session.refresh(episode)
    assert episode.status == "completed"

async def test_workflow_parallel_segment_generation():
    """Test parallel segment generation."""
    episode_id = 1
    segments = ["intro", "news", "topic_1", "topic_2", "outro"]

    await episode_workflow_service.generate_segments_parallel(episode_id, segments)

    # All segments should be generated
    episode_segments = await get_episode_segments(episode_id)
    assert len(episode_segments) == 5
```

#### Error Handling Tests (8 tests)
```python
async def test_workflow_retry_on_transient_error():
    """Test workflow retries on transient errors."""
    episode_id = 1

    with patch.object(episode_workflow_service, '_generate_audio') as mock:
        mock.side_effect = [
            TransientError("Network timeout"),
            TransientError("Network timeout"),
            {"audio_url": "s3://bucket/audio.mp3"}  # Success on 3rd try
        ]

        await episode_workflow_service.generate_episode_audio(episode_id)

        assert mock.call_count == 3

async def test_workflow_fails_after_max_retries():
    """Test workflow fails after max retry attempts."""
    episode_id = 1

    with patch.object(episode_workflow_service, '_generate_audio') as mock:
        mock.side_effect = TransientError("Persistent error")

        with pytest.raises(MaxRetriesExceededError):
            await episode_workflow_service.generate_episode_audio(
                episode_id,
                max_retries=3
            )
```

---

## Module 5: RSS Processing Service (28% → 80%)

### Current State
- **File:** `app/services/rss_processing_service.py`
- **Lines:** 156
- **Current Coverage:** 28%
- **Critical Function:** RSS feed fetching and article extraction

### Required Tests (25 tests)

#### Feed Fetching Tests (10 tests)
```python
async def test_fetch_rss_feed_success():
    """Test successful RSS feed fetch."""
    feed_url = "https://example.com/rss.xml"

    articles = await rss_processing_service.fetch_feed(feed_url)

    assert len(articles) > 0
    assert all("title" in a for a in articles)
    assert all("link" in a for a in articles)

async def test_fetch_rss_feed_invalid_url():
    """Test handling of invalid feed URL."""
    feed_url = "not-a-valid-url"

    with pytest.raises(InvalidURLError):
        await rss_processing_service.fetch_feed(feed_url)

async def test_fetch_rss_feed_timeout():
    """Test feed fetch timeout handling."""
    feed_url = "https://slow-server.com/rss.xml"

    with pytest.raises(TimeoutError):
        await rss_processing_service.fetch_feed(feed_url, timeout=1)

async def test_fetch_rss_feed_parse_error():
    """Test handling of malformed RSS XML."""
    feed_url = "https://example.com/invalid.xml"

    with patch('feedparser.parse') as mock_parse:
        mock_parse.return_value = {"bozo": True, "bozo_exception": Exception("Parse error")}

        with pytest.raises(RSSParseError):
            await rss_processing_service.fetch_feed(feed_url)
```

#### Content Extraction Tests (8 tests)
```python
async def test_extract_full_article_content():
    """Test full article content extraction."""
    article_url = "https://example.com/article.html"

    content = await rss_processing_service.extract_content(article_url)

    assert len(content) > 200  # More than RSS summary
    assert content is not None

async def test_extract_content_handles_paywall():
    """Test handling of paywalled articles."""
    article_url = "https://paywall-site.com/article.html"

    content = await rss_processing_service.extract_content(article_url)

    # Should gracefully handle or return partial content
    assert content is not None
```

#### Database Integration Tests (7 tests)
```python
async def test_save_fetched_articles():
    """Test saving fetched articles to database."""
    articles = [
        {"title": "Article 1", "link": "https://ex.com/1", "content": "..."},
        {"title": "Article 2", "link": "https://ex.com/2", "content": "..."},
    ]
    rss_source_id = 1

    saved = await rss_processing_service.save_articles(articles, rss_source_id)

    assert len(saved) == 2
    assert all(a.rss_source_id == rss_source_id for a in saved)

async def test_deduplicate_articles_by_url():
    """Test article deduplication by URL."""
    existing = await create_article(link="https://ex.com/article")

    articles = [{"title": "Same Article", "link": "https://ex.com/article", "content": "..."}]

    saved = await rss_processing_service.save_articles(articles, rss_source_id=1)

    assert len(saved) == 0  # Duplicate not saved
```

---

## Remaining Services (Summary)

### Audio Generation Service (52% → 80%)
- **Tests Needed:** ~15 tests
- **Focus:** TTS integration, audio quality validation, storage

### Content Extraction Service (55% → 80%)
- **Tests Needed:** ~10 tests
- **Focus:** Web scraping, content parsing, readability extraction

### LLM Service (58% → 80%)
- **Tests Needed:** ~12 tests
- **Focus:** Multi-provider support, cost tracking, error handling

### RSS Feed Service (62% → 80%)
- **Tests Needed:** ~8 tests
- **Focus:** Feed polling, update detection, scheduling

### Segment Assembly Service (65% → 80%)
- **Tests Needed:** ~10 tests
- **Focus:** Audio concatenation, normalization, quality checks

### Services at 70-79% Coverage
- **Caster Service:** ~5 tests (voice assignment, personality management)
- **Podcast Service:** ~6 tests (CRUD operations, scheduling)
- **Episode State Service:** ~4 tests (state transitions, validation)
- **Validation Service:** ~3 tests (schema validation, business rules)
- **Storage Service:** ~4 tests (S3 upload, local storage, cleanup)
- **Notification Service:** ~2 tests (email notifications, webhooks)
- **Metrics Service:** ~3 tests (metric collection, aggregation)
- **Cache Service:** ~2 tests (cache invalidation, TTL management)

---

## Test File Organization

```
tests/unit/services/
├── test_article_classification_service.py  (25 tests)
├── test_topic_discovery_service.py         (30 tests)
├── test_script_generation_service.py       (40 tests)
├── test_episode_workflow_service.py        (35 tests)
├── test_rss_processing_service.py          (25 tests)
├── test_audio_generation_service.py        (15 tests)
├── test_content_extraction_service.py      (10 tests)
├── test_llm_service.py                     (12 tests)
├── test_rss_feed_service.py                (8 tests)
├── test_segment_assembly_service.py        (10 tests)
├── test_caster_service.py                  (5 tests)
├── test_podcast_service.py                 (6 tests)
├── test_episode_state_service.py           (4 tests)
├── test_validation_service.py              (3 tests)
├── test_storage_service.py                 (4 tests)
├── test_notification_service.py            (2 tests)
├── test_metrics_service.py                 (3 tests)
└── test_cache_service.py                   (2 tests)

Total: ~239 unit tests
```

---

## Acceptance Criteria

### Per-Service Requirements

**Each service file must have:**
- [ ] ≥80% line coverage
- [ ] ≥75% branch coverage
- [ ] All public methods tested
- [ ] Error handling tested (exceptions, edge cases)
- [ ] LLM integration tested (mocked responses)
- [ ] Database operations tested (with test database)
- [ ] Async/await patterns tested correctly
- [ ] Cost tracking tested (for LLM-using services)

### Module-Wide Requirements

**Upon completion:**
- [ ] All 18 files reach ≥80% coverage
- [ ] Overall service layer coverage: ≥82%
- [ ] Zero failing tests
- [ ] All tests pass in CI/CD pipeline
- [ ] Test execution time: <3 minutes for full service suite
- [ ] No database connection leaks
- [ ] All async resources properly cleaned up
- [ ] Mocks properly reset between tests

---

## TDD Workflow

### RED-GREEN-REFACTOR Cycle

**🔴 RED Phase:**
1. Write failing test for service method
2. Test should fail because implementation incomplete or missing
3. Run test → Test fails ✗

**🟢 GREEN Phase:**
1. Implement minimal code to pass test
2. Focus on functionality, not optimization
3. Run test → Test passes ✓

**🔵 REFACTOR Phase:**
1. Improve code quality
2. Extract common patterns
3. Optimize performance
4. Run test → Test still passes ✓

---

## Implementation Phases

### Phase 1: High Priority Services (Week 1-2)
- [ ] Article Classification Service (25 tests)
- [ ] Topic Discovery Service (30 tests)
- [ ] Script Generation Service (40 tests)
- [ ] Episode Workflow Service (35 tests)
- [ ] RSS Processing Service (25 tests)
- **Coverage Impact:** 65% → 74%

### Phase 2: Medium Priority Services (Week 3)
- [ ] Audio Generation Service (15 tests)
- [ ] Content Extraction Service (10 tests)
- [ ] LLM Service (12 tests)
- [ ] RSS Feed Service (8 tests)
- [ ] Segment Assembly Service (10 tests)
- **Coverage Impact:** 74% → 78%

### Phase 3: Lower Priority Services (Week 4)
- [ ] All remaining 8 services (39 tests total)
- [ ] Edge cases and integration scenarios
- **Coverage Impact:** 78% → 82%

### Phase 4: Integration & Refinement (Week 5)
- [ ] Cross-service integration tests
- [ ] Performance optimization
- [ ] Final coverage verification
- **Target:** 82%+ overall coverage

**Total Duration:** 5 weeks
**Final Coverage:** 82%+

---

## Test Fixtures Required

### Common Fixtures (in conftest.py)

```python
@pytest.fixture
async def llm_client_mock():
    """Mock LLM client for testing."""
    client = AsyncMock()
    client.generate.return_value = {
        "response": '{"result": "success"}',
        "prompt_eval_count": 100,
        "eval_count": 50,
    }
    return client

@pytest.fixture
async def sample_articles():
    """Sample articles for testing."""
    return [
        {
            "id": 1,
            "title": "AI Breakthrough",
            "content": "Researchers announce new AI model...",
            "link": "https://example.com/ai-news",
        },
        {
            "id": 2,
            "title": "Tech IPO Success",
            "content": "Startup goes public with strong debut...",
            "link": "https://example.com/tech-ipo",
        },
    ]

@pytest.fixture
async def sample_podcast():
    """Sample podcast for testing."""
    return {
        "id": 1,
        "title": "Tech News Daily",
        "description": "Daily technology news",
        "topic_keywords": ["technology", "AI", "software"],
    }

@pytest.fixture
async def sample_casters():
    """Sample casters for testing."""
    return [
        {
            "id": 1,
            "name": "Alex",
            "voice_id": "voice_1",
            "personality": "enthusiastic, knowledgeable",
        },
        {
            "id": 2,
            "name": "Jordan",
            "voice_id": "voice_2",
            "personality": "analytical, questioning",
        },
    ]
```

---

## Dependencies & References

### Required Reading
- `backend/app/services/*.py` - Source code for all services
- `backend/tests/unit/services/test_*.py` - Existing test patterns
- `docs/architecture.md` - Service architecture and dependencies
- `docs/testing-guide.md` - Testing standards and patterns

### Service Dependencies
- **LLM Services:** Ollama, OpenAI, Anthropic clients
- **Database:** SQLAlchemy async sessions
- **Storage:** S3 (boto3), local filesystem
- **Audio:** VibeVoice TTS, FFmpeg for processing
- **RSS:** feedparser, requests, BeautifulSoup

---

## Risk Mitigation

### Potential Issues

**Issue:** LLM mocking complexity for realistic responses
**Mitigation:** Create comprehensive LLM response fixtures

**Issue:** Async test execution complexity
**Mitigation:** Use pytest-asyncio, proper async context managers

**Issue:** Database state pollution between tests
**Mitigation:** Use transactions, rollback after each test

**Issue:** Long test execution times
**Mitigation:** Use pytest-xdist for parallel execution, optimize fixtures

---

## Success Metrics

### Quantitative
- **Line coverage:** 80%+ for each service file
- **Branch coverage:** 75%+ overall
- **Test count:** ~240 service layer tests
- **Test execution time:** <3 minutes
- **Zero flaky tests**

### Qualitative
- All business logic paths tested
- Error handling comprehensively tested
- Integration points validated
- Tests serve as service documentation
- Tests catch regressions effectively

---

**Status:** Ready for implementation
**Last Updated:** 2025-11-08
**Document Version:** 1.0
