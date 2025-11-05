# DD-07 Implementation Prompt: Topic Selection & Script Generation

## Context

You are an AI developer implementing the **Topic Selection & Script Generation System** for PodForger. This is the creative engine of the platform, transforming selected news articles into engaging podcast episode scripts through LLM-based topic discovery, caster personality matching, and natural multi-speaker dialogue generation.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements, quality standards

2. **Database Schema**:
   - `docs/db_datamodel.md` - topics, episode_topics, episode_segments, casters tables

3. **Design Document**:
   - `docs/design/DD-07-Topic-Script-Generation.md` - Complete specification (3,452 lines)

4. **Related Designs**:
   - `docs/design/DD-05-Article-Classification-System.md` - LLM configuration selector
   - `docs/design/DD-06-Episode-State-Article-Selection.md` - Episode state machine

## Your Task

Implement topic discovery and script generation including:

1. **Topic Discovery Service** (LLM-based topic extraction with clustering)
2. **Script Generation Service** (Natural dialogue for all 6 segment types)
3. **Caster Matching Service** (Personality-based role assignment)
4. **Episode Workflow Service** (Complete orchestration)
5. **TTS Validation** (Script compatibility checking)

## Implementation Order

### Phase 1: Dependencies (1 hour)

**Verify existing dependencies** (from DD-05):
```toml
langfuse = "^2.9.0"
openai = "^1.6.0"
anthropic = "^0.8.0"
httpx = "^0.25.0"
```

**Optional NLP enhancement** (future):
```toml
scikit-learn = "^1.3.0"  # For TF-IDF and cosine similarity
```

All required dependencies should already exist from DD-05 implementation.

### Phase 2: TDD - Write Tests FIRST (5 hours)

Write comprehensive tests for all services:

**File**: `tests/unit/test_topic_discovery_service.py`

```python
import pytest
from backend.services.topic_discovery_service import TopicDiscoveryService
from backend.models import Topic, ClassifiedArticle, Episode, EpisodeTopic

class TestTopicDiscoveryService:

    @pytest.mark.asyncio
    async def test_discover_topics_from_articles(self, db_session, sample_articles):
        """Test LLM-based topic discovery from selected articles"""
        service = TopicDiscoveryService(db_session)

        topics = await service.discover_topics(
            podcast_id=1,
            articles=sample_articles,
            target_count=3
        )

        assert len(topics) == 3
        assert all(topic.topic_source == "llm" for topic in topics)
        assert all(len(topic.title) > 0 for topic in topics)
        assert all(len(topic.description) > 0 for topic in topics)

    @pytest.mark.asyncio
    async def test_detect_duplicate_topics(self, db_session):
        """Test topic similarity detection to prevent duplicates"""
        service = TopicDiscoveryService(db_session)

        # Create existing topic
        existing = Topic(
            podcast_id=1,
            title="Advances in AI Language Models",
            description="Recent breakthroughs in LLM technology",
            topic_source="llm"
        )
        db_session.add(existing)
        await db_session.commit()

        # Test similar topic detection
        is_duplicate = await service.is_duplicate_topic(
            podcast_id=1,
            title="AI Language Model Breakthroughs",
            similarity_threshold=0.8
        )

        assert is_duplicate is True

    @pytest.mark.asyncio
    async def test_manual_topics_override_llm(self, db_session):
        """Test that manual topics take precedence over LLM-generated"""
        service = TopicDiscoveryService(db_session)

        # Create manual topic
        manual_topic = Topic(
            podcast_id=1,
            title="Manual Topic",
            description="User-provided topic",
            topic_source="manual",
            status="active"
        )
        db_session.add(manual_topic)
        await db_session.commit()

        # Select topics for episode
        selected = await service.select_topics_for_episode(
            podcast_id=1,
            episode_id=1,
            target_count=3
        )

        # Manual topic should be first
        assert selected[0].topic_source == "manual"
        assert selected[0].title == "Manual Topic"

    @pytest.mark.asyncio
    async def test_topic_clustering(self, db_session, sample_articles):
        """Test topic clustering to group similar articles"""
        service = TopicDiscoveryService(db_session)

        clusters = await service.cluster_articles(sample_articles)

        assert len(clusters) >= 1
        assert all(len(cluster["articles"]) > 0 for cluster in clusters)
        assert all("common_topics" in cluster for cluster in clusters)

    @pytest.mark.asyncio
    async def test_topic_reuse_prevention(self, db_session):
        """Test that used topics are not selected again"""
        service = TopicDiscoveryService(db_session)

        # Create used topic
        used_topic = Topic(
            podcast_id=1,
            title="Used Topic",
            topic_source="llm",
            is_used=True,
            used_in_episode_id=1,
            status="used"
        )
        db_session.add(used_topic)
        await db_session.commit()

        # Select topics
        selected = await service.select_topics_for_episode(
            podcast_id=1,
            episode_id=2,
            target_count=3
        )

        # Used topic should not be selected
        assert all(topic.topic_id != used_topic.topic_id for topic in selected)
```

**File**: `tests/unit/test_script_generation_service.py`

```python
import pytest
from backend.services.script_generation_service import ScriptGenerationService
from backend.models import Episode, EpisodeSegment, Caster

class TestScriptGenerationService:

    @pytest.mark.asyncio
    async def test_generate_intro_segment(self, db_session, sample_episode, sample_casters):
        """Test intro segment script generation"""
        service = ScriptGenerationService(db_session)

        segment = await service.generate_intro_segment(
            episode_id=sample_episode.episode_id,
            casters=sample_casters
        )

        assert segment.segment_type == "intro"
        assert segment.script_text is not None
        assert len(segment.script_text) > 100
        assert len(segment.participating_casters) >= 1
        assert segment.status == "completed"

    @pytest.mark.asyncio
    async def test_generate_news_segment(self, db_session, sample_episode, selected_articles):
        """Test news summary segment generation"""
        service = ScriptGenerationService(db_session)

        segment = await service.generate_news_segment(
            episode_id=sample_episode.episode_id,
            articles=selected_articles[:3],
            target_duration_minutes=2
        )

        assert segment.segment_type == "news"
        assert segment.script_text is not None
        assert "CASTER_1:" in segment.script_text  # Multi-speaker
        assert len(segment.participating_casters) >= 2

    @pytest.mark.asyncio
    async def test_generate_topic_segment(self, db_session, sample_episode, sample_topic, sample_articles):
        """Test topic deep-dive segment generation"""
        service = ScriptGenerationService(db_session)

        segment = await service.generate_topic_segment(
            episode_id=sample_episode.episode_id,
            topic=sample_topic,
            articles=sample_articles,
            target_duration_minutes=5
        )

        assert segment.segment_type == "topic"
        assert segment.topic_id == sample_topic.topic_id
        assert sample_topic.title in segment.script_text
        assert len(segment.participating_casters) >= 2

    @pytest.mark.asyncio
    async def test_script_tts_validation(self, db_session, sample_episode, sample_casters):
        """Test that scripts pass TTS validation rules"""
        service = ScriptGenerationService(db_session)

        segment = await service.generate_intro_segment(
            episode_id=sample_episode.episode_id,
            casters=sample_casters
        )

        validator = service.tts_validator
        is_valid, errors = validator.validate_script(segment.script_text)

        assert is_valid is True
        assert len(errors) == 0

    @pytest.mark.asyncio
    async def test_llm_cost_tracking(self, db_session, sample_episode, sample_casters):
        """Test that LLM costs are tracked per segment"""
        service = ScriptGenerationService(db_session)

        segment = await service.generate_intro_segment(
            episode_id=sample_episode.episode_id,
            casters=sample_casters
        )

        assert segment.llm_cost is not None
        assert segment.llm_cost > 0
        assert segment.llm_config_id is not None
```

**File**: `tests/unit/test_caster_matching_service.py`

```python
import pytest
from backend.services.caster_matching_service import CasterMatchingService
from backend.models import Caster, Topic

class TestCasterMatchingService:

    @pytest.mark.asyncio
    async def test_match_casters_to_segment_intro(self, db_session, sample_casters):
        """Test caster matching for intro segment"""
        service = CasterMatchingService(db_session)

        matched = await service.match_casters_to_segment(
            segment_type="intro",
            casters=sample_casters,
            required_count=2
        )

        assert len(matched) == 2
        # Host should be first for intro
        assert matched[0].role == "host"

    @pytest.mark.asyncio
    async def test_personality_trait_matching(self, db_session):
        """Test matching based on personality traits"""
        service = CasterMatchingService(db_session)

        caster_technical = Caster(
            podcast_id=1,
            name="Tech Expert",
            role="guest",
            personality_traits={
                "technical_depth": 9,
                "humor": 3,
                "formality": 7
            },
            voice_config={}
        )

        caster_casual = Caster(
            podcast_id=1,
            name="Casual Host",
            role="host",
            personality_traits={
                "technical_depth": 4,
                "humor": 8,
                "formality": 3
            },
            voice_config={}
        )

        # Match for technical topic
        score_technical = service.calculate_match_score(
            caster_technical,
            topic_type="technical"
        )

        score_casual = service.calculate_match_score(
            caster_casual,
            topic_type="technical"
        )

        # Technical caster should score higher
        assert score_technical > score_casual
```

**File**: `tests/integration/test_topic_script_generation_flow.py`

```python
import pytest
from backend.services.episode_workflow_service import EpisodeWorkflowService
from backend.models import EpisodeTopic, Episode

class TestTopicScriptGenerationFlow:

    @pytest.mark.asyncio
    async def test_complete_topic_discovery_flow(self, db_session, sample_episode, selected_articles):
        """Test complete topic discovery and selection"""
        workflow = EpisodeWorkflowService(db_session)

        # Transition to generating_topics
        await workflow.transition_episode_state(
            sample_episode.episode_id,
            "generating_topics"
        )

        # Discover topics
        topics = await workflow.discover_and_select_topics(
            sample_episode.episode_id,
            selected_articles
        )

        assert len(topics) >= 3

        # Verify episode_topics associations
        result = await db_session.execute(
            select(EpisodeTopic).where(
                EpisodeTopic.episode_id == sample_episode.episode_id
            )
        )
        associations = result.scalars().all()
        assert len(associations) == len(topics)

    @pytest.mark.asyncio
    async def test_complete_script_generation_flow(self, db_session, sample_episode):
        """Test complete script generation for all segments"""
        workflow = EpisodeWorkflowService(db_session)

        # Transition to writing_script
        await workflow.transition_episode_state(
            sample_episode.episode_id,
            "writing_script"
        )

        # Generate all segments
        segments = await workflow.generate_all_segments(
            sample_episode.episode_id
        )

        # Verify all 6+ segments created
        segment_types = [s.segment_type for s in segments]
        assert "intro" in segment_types
        assert "news" in segment_types
        assert "topic" in segment_types
        assert "outro" in segment_types

        # Verify scripts generated
        assert all(s.script_text is not None for s in segments)
        assert all(len(s.script_text) > 50 for s in segments)
```

**All tests should FAIL initially** - This is TDD!

### Phase 3: Topic Discovery Service (6 hours)

**File**: `backend/services/topic_discovery_service.py`

Implement the complete TopicDiscoveryService as specified in DD-07 Section 5.1.

**Key Methods**:
- `discover_topics()` - LLM-based topic extraction from article clusters
- `cluster_articles()` - Group articles by topic similarity (Jaccard similarity)
- `is_duplicate_topic()` - Detect duplicate topics (>85% similarity)
- `select_topics_for_episode()` - Select topics with priority: manual > llm > search
- `_extract_topic_from_cluster()` - Extract single topic from article cluster using LLM
- `_build_topic_extraction_prompt()` - Build LLM prompt for topic extraction

**Implementation Notes**:
- Use `LLMConfigSelector` to get LLM configuration for `usage_context="topic_generation"`
- Use `LLMClientFactory.create_client()` to get LLM client
- Create Langfuse trace for all LLM calls
- Calculate and store LLM costs (EUR per topic)
- Implement simple Jaccard similarity for topic deduplication
- Cluster articles by `extracted_topics` overlap (>50% similarity)

**Validation**: Topic discovery tests should pass

### Phase 4: Script Generation Service (8 hours)

**File**: `backend/services/script_generation_service.py`

Implement ScriptGenerationService as specified in DD-07 Section 5.2.

**Key Methods**:
- `generate_intro_segment()` - Episode introduction (30-60 seconds)
- `generate_news_segment()` - News summary (2-3 minutes, 3-5 articles)
- `generate_topic_segment()` - Topic deep-dive (5-7 minutes)
- `generate_transition_segment()` - Transitions (main: 15-30s, quick: 10-15s)
- `generate_outro_segment()` - Episode conclusion (30-60 seconds)
- `_generate_script_with_llm()` - Common LLM call handler with Langfuse
- `_build_intro_prompt()`, `_build_news_prompt()`, etc. - Prompt builders

**Segment Type Requirements**:
- **intro**: Host + Cohost, welcome listeners, tease content
- **news**: 2+ casters, cover 3-5 articles briefly
- **topic**: 3+ casters, deep-dive with personality-based dialogue
- **main_transition**: Host only, transition from news to topics
- **quick_transition**: Host only, transition between topics
- **outro**: Host + Cohost, recap, thank you, call to action

**Implementation Notes**:
- Use `CasterMatchingService` to match casters to segments
- Use `usage_context="script_generation"` for LLM config
- Generate multi-speaker format: `CASTER_1: [dialogue]`
- Track LLM cost per segment
- Validate scripts with `TTSValidator`
- Set `segment_order` correctly (intro=1, news=2, etc.)

**Validation**: Script generation tests should pass

### Phase 5: TTS Validator (1 hour)

**File**: `backend/services/script_generation_service.py` (same file)

Implement `TTSValidator` class as specified in DD-07 Section 5.2.

**Key Methods**:
- `validate_script()` - Check for TTS compatibility issues
- `sanitize_script()` - Fix TTS compatibility issues

**TTS Requirements**:
- No special characters (@, #, $, %, ^, &, *)
- No ALL CAPS sentences (sounds like shouting)
- Must have speaker attribution (CASTER_X: format)
- Proper punctuation for pauses

**Validation**: TTS validation tests should pass

### Phase 6: Caster Matching Service (4 hours)

**File**: `backend/services/caster_matching_service.py`

Implement CasterMatchingService as specified in DD-07 Section 5.3.

**Key Methods**:
- `match_casters_to_segment()` - Main matching method for all segment types
- `_match_intro_outro()` - Match for intro/outro (Host + Cohost)
- `_match_news()` - Match for news (Host + variety)
- `_match_topic()` - Match for topic (personality-based scoring)
- `_match_transition()` - Match for transitions (Host only)
- `calculate_match_score()` - Score caster based on topic type and personality
- `_infer_topic_type()` - Infer topic type from title/description

**Personality Scoring Algorithm**:
```python
# Technical topics
score = (technical_depth * 3 + formality * 2 + humor * 1 + enthusiasm * 1) / 7 * 10

# Casual topics
score = (humor * 3 + enthusiasm * 2 + technical_depth * 1) / 6 * 10

# Business topics
score = (formality * 3 + technical_depth * 2 + enthusiasm * 1) / 6 * 10

# Entertainment topics
score = (enthusiasm * 3 + humor * 3) / 6 * 10

# Role bonus: host +10, cohost +5
```

**Implementation Notes**:
- Personality traits stored as JSONB: `{"technical_depth": 7, "humor": 6, "formality": 5, "enthusiasm": 8}`
- Each trait is 0-10 scale
- Infer topic type from keywords in title/description
- Ensure at least one host in topic segments

**Validation**: Caster matching tests should pass

### Phase 7: Episode Workflow Service (3 hours)

**File**: `backend/services/episode_workflow_service.py`

Implement EpisodeWorkflowService as specified in DD-07 Section 5.4.

**Key Methods**:
- `discover_and_select_topics()` - Complete topic discovery and selection
- `generate_all_segments()` - Generate all segments for episode
- `transition_episode_state()` - Transition episode state with validation

**Segment Generation Order**:
1. Intro
2. News
3. Main Transition
4. Topic 1
5. Quick Transition (if more topics)
6. Topic 2
7. Quick Transition (if more topics)
8. Topic 3
9. Outro

**Implementation Notes**:
- Use `TopicDiscoveryService` for topic operations
- Use `ScriptGenerationService` for script generation
- Use `EpisodeStateMachine` for state validation
- Get casters, articles, topics from database
- Associate topic-related articles with topic segments

**Validation**: Integration tests should pass

### Phase 8: API Endpoints (4 hours)

**File**: `backend/api/v1/topics.py`

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_session
from backend.services.topic_discovery_service import TopicDiscoveryService
from backend.models import Topic

router = APIRouter()

@router.post("/podcasts/{podcast_id}/topics", status_code=201)
async def create_manual_topic(
    podcast_id: int,
    topic_data: TopicCreate,
    session: AsyncSession = Depends(get_session)
):
    """Create manual topic for podcast"""
    topic = Topic(
        podcast_id=podcast_id,
        title=topic_data.title,
        description=topic_data.description,
        topic_source="manual",
        status="active"
    )
    session.add(topic)
    await session.commit()
    await session.refresh(topic)
    return topic

@router.get("/podcasts/{podcast_id}/topics")
async def list_topics(
    podcast_id: int,
    status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    session: AsyncSession = Depends(get_session)
):
    """List topics for podcast"""
    query = select(Topic).where(Topic.podcast_id == podcast_id)

    if status:
        query = query.where(Topic.status == status)

    query = query.limit(limit).offset(offset)

    result = await session.execute(query)
    topics = result.scalars().all()

    return {"topics": topics, "total": len(topics)}
```

**File**: `backend/api/v1/episodes.py`

```python
@router.post("/episodes/{episode_id}/generate-topics", status_code=202)
async def generate_topics_for_episode(
    episode_id: int,
    target_topic_count: int = 3,
    session: AsyncSession = Depends(get_session),
    background_tasks: BackgroundTasks
):
    """Generate topics for episode (async)"""
    # Queue background task
    background_tasks.add_task(
        execute_topic_generation,
        episode_id,
        target_topic_count
    )

    return {"job_id": "...", "status": "generating"}

@router.post("/episodes/{episode_id}/generate-scripts", status_code=202)
async def generate_scripts_for_episode(
    episode_id: int,
    session: AsyncSession = Depends(get_session),
    background_tasks: BackgroundTasks
):
    """Generate scripts for episode (async)"""
    background_tasks.add_task(
        execute_script_generation,
        episode_id
    )

    return {"job_id": "...", "status": "generating"}

@router.get("/episodes/{episode_id}/segments")
async def list_episode_segments(
    episode_id: int,
    segment_type: Optional[str] = None,
    status: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """List segments for episode"""
    query = select(EpisodeSegment).where(
        EpisodeSegment.episode_id == episode_id
    )

    if segment_type:
        query = query.where(EpisodeSegment.segment_type == segment_type)

    if status:
        query = query.where(EpisodeSegment.status == status)

    query = query.order_by(EpisodeSegment.segment_order)

    result = await session.execute(query)
    segments = result.scalars().all()

    return {"segments": segments}
```

### Phase 9: Task Integration (2 hours)

**File**: `backend/tasks/topic_script_tasks.py`

```python
from backend.tasks.registry import register_task
from backend.services.episode_workflow_service import EpisodeWorkflowService
from backend.database import async_session_maker

@register_task("generate_episode_topics")
async def execute_generate_episode_topics(payload: dict):
    """Task executor: Generate topics for episode"""
    episode_id = payload["episode_id"]
    target_topic_count = payload.get("target_topic_count", 3)

    async with async_session_maker() as session:
        workflow = EpisodeWorkflowService(session)

        # Transition to generating_topics
        await workflow.transition_episode_state(
            episode_id,
            "generating_topics"
        )

        # Get selected articles
        result = await session.execute(
            select(ClassifiedArticle)
            .join(EpisodeArticle)
            .where(EpisodeArticle.episode_id == episode_id)
        )
        selected_articles = result.scalars().all()

        # Discover and select topics
        await workflow.discover_and_select_topics(
            episode_id,
            selected_articles,
            target_topic_count
        )

        # Transition to writing_script
        await workflow.transition_episode_state(
            episode_id,
            "writing_script"
        )

@register_task("generate_episode_scripts")
async def execute_generate_episode_scripts(payload: dict):
    """Task executor: Generate scripts for episode"""
    episode_id = payload["episode_id"]

    async with async_session_maker() as session:
        workflow = EpisodeWorkflowService(session)

        # Generate all segments
        await workflow.generate_all_segments(episode_id)

        # Transition to generating_audio
        await workflow.transition_episode_state(
            episode_id,
            "generating_audio"
        )
```

### Phase 10: Testing (4 hours)

**Test all components**:
- Run all unit tests (topic discovery, script generation, caster matching)
- Run all integration tests (complete workflow)
- Test with mocked LLM responses
- Test with real LLM integration (small-scale)
- Verify 80%+ coverage

**Coverage Verification**:
```bash
pytest tests/unit/test_topic_discovery_service.py -v --cov=backend/services/topic_discovery_service --cov-report=term-missing
pytest tests/unit/test_script_generation_service.py -v --cov=backend/services/script_generation_service --cov-report=term-missing
pytest tests/unit/test_caster_matching_service.py -v --cov=backend/services/caster_matching_service --cov-report=term-missing
pytest tests/integration/ -v --cov=backend --cov-report=html
```

### Phase 11: Observability (3 hours)

**Structured Logging** (`backend/services/topic_discovery_service.py`, etc.):
```python
logger.info("articles_clustered", podcast_id=1, cluster_count=5)
logger.info("topic_extracted", podcast_id=1, topic_title="...", cost_eur=0.002)
logger.info("duplicate_topic_detected", new_title="...", existing_title="...", similarity=0.89)
logger.info("topics_selected_for_episode", episode_id=1, topic_count=3)

logger.info("intro_segment_generated", episode_id=1, segment_id=1, caster_count=2)
logger.info("script_generated_with_llm", episode_id=1, segment_type="topic", cost_eur=0.015)
logger.info("casters_matched_to_segment", segment_type="topic", matched_count=3)

logger.exception("topic_extraction_error", error=str(e))
logger.warning("script_tts_validation_failed", errors=[...])
```

**Prometheus Metrics** (`backend/observability/metrics.py`):
```python
from prometheus_client import Counter, Histogram

# Topic Discovery
topic_discovery_total = Counter(
    "topic_discovery_total",
    "Total topic discoveries",
    ["podcast_id", "status"]
)

topic_similarity_score = Histogram(
    "topic_similarity_score",
    "Topic similarity scores",
    ["podcast_id"],
    buckets=[0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

# Script Generation
script_generation_cost_eur = Histogram(
    "script_generation_cost_eur",
    "Script generation cost in EUR",
    ["segment_type"],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0]
)

script_generation_duration = Histogram(
    "script_generation_duration_seconds",
    "Script generation duration",
    ["segment_type"],
    buckets=[5, 10, 20, 30, 60, 120, 180]
)

scripts_tts_validation_total = Counter(
    "scripts_tts_validation_total",
    "TTS validation results",
    ["segment_type", "valid"]
)

# Caster Matching
caster_match_score = Histogram(
    "caster_match_score",
    "Caster match scores",
    ["segment_type", "caster_role"],
    buckets=[0, 20, 40, 60, 80, 100]
)
```

**Langfuse Integration** (already implemented in services):
- Topic extraction traces with cost tracking
- Script generation traces with token usage
- All LLM calls traced automatically

## Success Criteria

**Functional**:
- [ ] Topic discovery extracts 3-5 topics from articles
- [ ] Topic similarity detection prevents >90% duplicates
- [ ] Manual topics override LLM topics (priority logic works)
- [ ] Script generation produces scripts for all 6 segment types
- [ ] Multi-caster dialogue format with CASTER_X: attribution
- [ ] TTS validation passes for >90% of scripts
- [ ] Caster matching assigns appropriate personalities to segments
- [ ] State transitions work: generating_topics → writing_script

**Non-Functional**:
- [ ] 80%+ test coverage for all services
- [ ] Topic discovery completes in <30 seconds
- [ ] Script generation (all segments) completes in <3 minutes
- [ ] LLM cost tracked per topic and segment
- [ ] Langfuse traces created for all LLM calls
- [ ] Structured logging for all operations

**Quality**:
- [ ] All tests passing
- [ ] No TODO comments
- [ ] Type hints on all functions
- [ ] Docstrings on all public methods
- [ ] No partial implementations

## Time Estimates

**Total**: 36 hours

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Dependencies | 1h |
| 2 | TDD - Write Tests FIRST | 5h |
| 3 | Topic Discovery Service | 6h |
| 4 | Script Generation Service | 8h |
| 5 | TTS Validator | 1h |
| 6 | Caster Matching Service | 4h |
| 7 | Episode Workflow Service | 3h |
| 8 | API Endpoints | 4h |
| 9 | Task Integration | 2h |
| 10 | Testing | 4h |
| 11 | Observability | 3h |

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST for all services
2. **Don't hardcode LLM configs**: Use `usage_context` to select configs
3. **Don't forget cost tracking**: Track EUR cost for every LLM call
4. **Don't skip TTS validation**: Always validate and sanitize scripts
5. **Don't ignore personality traits**: Use caster personalities in matching
6. **Don't skip Langfuse traces**: Trace all LLM interactions
7. **Don't create partial scripts**: Generate complete, valid scripts or fail
8. **Don't bypass state machine**: Always validate episode state transitions

## Getting Help

If you're stuck:

1. **Schema Questions**: Check `docs/db_datamodel.md`
2. **Implementation Details**: DD-07 has complete code examples
3. **Test Specifications**: DD-07 Section 4 has all test requirements
4. **TDD Process**: See `CLAUDE.md` for workflow
5. **LLM Integration**: See DD-05 for multi-provider patterns
6. **Error Messages**: Read carefully - they point to exact issues

## Final Checklist Before Submission

- [ ] Read all required documentation
- [ ] Followed TDD: tests written FIRST
- [ ] All tests passing
- [ ] 80%+ test coverage verified
- [ ] No TODO comments in code
- [ ] All type hints present
- [ ] Docstrings on public methods
- [ ] Structured logging implemented
- [ ] Metrics defined (Prometheus)
- [ ] Langfuse traces working
- [ ] Success criteria checklist complete
- [ ] No security vulnerabilities

## Quick Start Commands

```bash
# Read design document
cat docs/design/DD-07-Topic-Script-Generation.md

# Verify dependencies exist (from DD-05)
poetry show langfuse openai anthropic httpx

# Create test files
mkdir -p tests/unit tests/integration
touch tests/unit/test_topic_discovery_service.py
touch tests/unit/test_script_generation_service.py
touch tests/unit/test_caster_matching_service.py
touch tests/integration/test_topic_script_generation_flow.py

# Run tests with coverage
pytest tests/unit/test_topic_discovery_service.py -v --cov=backend/services/topic_discovery_service --cov-report=term-missing
pytest tests/ -v --cov=backend --cov-report=html

# Check linting
ruff check backend/
black --check backend/

# Start development environment
docker-compose up -d  # PostgreSQL
```

---

**Remember**: This is the **creative engine** of PodForger. Topic quality and script naturalness are critical for user satisfaction. Write tests first, validate scripts for TTS, and track LLM costs carefully!

Good luck! 🚀
