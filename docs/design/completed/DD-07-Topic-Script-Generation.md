# Design Document: Topic Selection & Script Generation

**Document ID**: `DD-07-Topic-Script-Generation`
**Task/Issue ID**: `1.6.3, 1.6.4, 1.6.5`
**Author**: AI Agent
**Created**: 2025-10-25
**Last Updated**: 2025-10-25
**Status**: `COMPLETE`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-25 | AI Agent | Initial stub created |
| 1.0 | 2025-10-25 | AI Agent | Complete design document |

---

## Tasks Covered

This design document covers the following Phase 1 tasks:

| Task ID | Task Name | Complexity |
|---------|-----------|------------|
| 1.6.3 | Topic Selection & Generation | L |
| 1.6.4 | Script Generation Service | L |
| 1.6.5 | Caster Matching | M |

**Total Complexity**: Large (L)
**Priority**: 🟡 HIGH (creative core of product)

---

## 1. Overview and Context

### 1.1 Purpose

The **Topic Selection & Script Generation System** is the creative engine of PodForger, transforming selected news articles into engaging podcast episode scripts. This system discovers relevant topics from classified articles, matches topics to caster personalities, and generates natural multi-speaker dialogue for all episode segments.

This system covers:
- **Topic Discovery**: LLM-based topic extraction from selected articles
- **Topic Selection**: Manual topic prioritization and similarity-based deduplication
- **Script Generation**: Natural dialogue generation for all segment types
- **Caster Matching**: Personality-based role assignment for multi-speaker dynamics
- **Segment Orchestration**: Complete script assembly for episode lifecycle

### 1.2 Relationship to Other Documents

**Depends On**:
- **DD-01**: Database foundation (topics, episode_topics, episode_segments, casters tables)
- **DD-05**: LLM configuration selector for topic/script generation
- **DD-06**: Episode state machine and article selection

**Blocks**:
- **DD-08**: Audio generation requires completed scripts with caster assignments

**Related**:
- **DD-03**: Task queue integration for async topic/script generation

### 1.3 Key Business Requirements

**Topic Discovery**:
- Extract 3-5 distinct topics from selected articles per episode
- Cluster similar topics to avoid redundancy
- Support manual topic override (user-provided topics take precedence)
- Track topic reuse across episodes to prevent repetition

**Script Generation Requirements**:
- Generate natural multi-speaker dialogue (2-4 casters)
- Support all segment types: intro, news, topic, transitions, outro
- Maintain podcast personality and tone across segments
- Target duration per segment (news: 2min, topic: 5min, etc.)
- Include caster personality traits in dialogue style

**Quality Standards**:
- Scripts must sound natural when synthesized (TTS-friendly)
- Factual accuracy from article content (no hallucinations)
- Smooth transitions between segments
- Caster role consistency (host/guest dynamics)

### 1.4 Scope

**In Scope**:
- ✅ LLM-based topic discovery from selected articles
- ✅ Topic similarity detection and deduplication
- ✅ Manual topic selection with priority logic
- ✅ Script generation for all 6 segment types
- ✅ Caster personality matching and role assignment
- ✅ Multi-caster dialogue generation
- ✅ Script validation (length, tone, factual accuracy)
- ✅ Integration with episode state machine
- ✅ LLM cost tracking per script generation
- ✅ Langfuse observability for all LLM calls

**Out of Scope**:
- ❌ Audio synthesis (covered in DD-08)
- ❌ Topic voting by users (future feature)
- ❌ Real-time collaborative script editing (future feature)
- ❌ A/B testing of script variations (future feature)

---

## 2. Goals and Success Criteria

### 2.1 Goals

**Primary Goals**:
1. **Topic Quality**: Discover 3-5 distinct, relevant topics per episode with <10% duplication
2. **Script Naturalness**: Generate TTS-friendly scripts that sound like real podcast conversations
3. **Caster Matching**: Assign casters to roles based on personality traits with >80% appropriateness score
4. **Performance**: Generate complete episode script (all segments) in <3 minutes
5. **Cost Efficiency**: Optimize LLM usage to keep script generation cost <€0.50 per episode

**Secondary Goals**:
- Enable manual topic override for editorial control
- Support multiple podcast personalities (formal, casual, technical, humorous)
- Track topic reuse to prevent repetitive content
- Provide script preview before audio generation

### 2.2 Success Criteria

**Functional Requirements**:
- ✅ Topic discovery extracts 3-5 topics from selected articles
- ✅ Topic similarity detection prevents >90% duplicate topics
- ✅ Manual topics override LLM-generated topics
- ✅ Script generation produces valid scripts for all 6 segment types
- ✅ Caster assignment respects personality traits and role preferences
- ✅ Multi-caster dialogue includes speaker attribution
- ✅ Scripts pass TTS validation (no special characters, proper punctuation)
- ✅ State transitions: generating_topics → writing_script → generating_audio

**Non-Functional Requirements**:
- ✅ 80%+ test coverage for all services
- ✅ Script generation completes in <3 minutes per episode
- ✅ LLM cost tracked per topic/script generation
- ✅ Langfuse traces for all LLM interactions
- ✅ Structured logging for debugging and monitoring

**Quality Metrics**:
- Topic relevance score >80% (human evaluation)
- Script naturalness score >75% (human evaluation)
- Caster role appropriateness >80%
- Script length within ±10% of target duration
- Factual accuracy >95% (no hallucinations from article content)

---

## 3. Database Schema Validation

### 3.1 Schema Review from db_datamodel.md

**topics Table**:
```sql
CREATE TABLE topics (
    topic_id SERIAL PRIMARY KEY,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    description TEXT,
    topic_source VARCHAR(20) NOT NULL CHECK (topic_source IN ('manual', 'llm', 'search')),
    is_used BOOLEAN DEFAULT FALSE,
    used_in_episode_id INTEGER REFERENCES episodes(episode_id) ON DELETE SET NULL,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'used', 'archived')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_topics_podcast_id ON topics(podcast_id);
CREATE INDEX idx_topics_status ON topics(status);
CREATE INDEX idx_topics_is_used ON topics(is_used);
```

**episode_topics Table**:
```sql
CREATE TABLE episode_topics (
    episode_id INTEGER NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
    topic_id INTEGER NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    topic_order INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (episode_id, topic_id)
);

CREATE INDEX idx_episode_topics_episode_id ON episode_topics(episode_id);
CREATE INDEX idx_episode_topics_topic_id ON episode_topics(topic_id);
```

**episode_segments Table**:
```sql
CREATE TABLE episode_segments (
    segment_id SERIAL PRIMARY KEY,
    episode_id INTEGER NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
    topic_id INTEGER REFERENCES topics(topic_id) ON DELETE SET NULL,
    segment_type VARCHAR(20) NOT NULL CHECK (segment_type IN ('intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro')),
    segment_order INTEGER NOT NULL,
    script_text TEXT,
    participating_casters INTEGER[] DEFAULT '{}',
    audio_file_path VARCHAR(500),
    duration_seconds INTEGER,
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'generating', 'completed', 'failed')),
    llm_config_id INTEGER REFERENCES llm_configurations(config_id) ON DELETE SET NULL,
    llm_cost NUMERIC(10, 6),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_episode_segments_episode_id ON episode_segments(episode_id);
CREATE INDEX idx_episode_segments_status ON episode_segments(status);
CREATE INDEX idx_episode_segments_segment_type ON episode_segments(segment_type);
```

**casters Table**:
```sql
CREATE TABLE casters (
    caster_id SERIAL PRIMARY KEY,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(podcast_id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    role VARCHAR(50) NOT NULL CHECK (role IN ('host', 'cohost', 'guest', 'narrator')),
    personality_traits JSONB DEFAULT '{}',
    voice_config JSONB NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_casters_podcast_id ON casters(podcast_id);
CREATE INDEX idx_casters_role ON casters(role);
```

### 3.2 Schema Completeness

**✅ All Required Tables Present**:
- topics: Topic storage and tracking
- episode_topics: Topic-to-episode associations
- episode_segments: Script storage with caster assignments
- casters: Caster personality and voice configuration

**✅ All Required Fields Present**:
- topics.topic_source: Distinguishes manual, llm, search sources
- topics.is_used + used_in_episode_id: Tracks topic reuse
- episode_segments.script_text: Stores generated scripts
- episode_segments.participating_casters: Array of caster IDs
- episode_segments.llm_cost: Cost tracking per segment
- casters.personality_traits: JSONB for matching logic

**✅ Proper Constraints**:
- topic_source CHECK constraint enforces valid sources
- segment_type CHECK constraint for all 6 segment types
- status CHECK constraints for lifecycle tracking
- CASCADE deletes for episode cleanup

**No Schema Changes Required** - All necessary tables and fields exist.

---

## 4. Test-First Design (TDD)

### 4.1 Test Strategy Overview

**Test Pyramid**:
- **Unit Tests (60%)**: Service logic, topic clustering, caster matching algorithms
- **Integration Tests (30%)**: LLM integration, database operations, state transitions
- **End-to-End Tests (10%)**: Complete topic discovery → script generation flow

**TDD Workflow**:
1. Write test describing expected behavior
2. Run test (should FAIL - red)
3. Implement minimal code to pass test
4. Run test (should PASS - green)
5. Refactor for quality
6. Verify 80%+ coverage

### 4.2 Topic Discovery Service Tests

**File**: `tests/unit/test_topic_discovery_service.py`

**Test Cases**:

```python
import pytest
from backend.services.topic_discovery_service import TopicDiscoveryService
from backend.models import Topic, ClassifiedArticle, Episode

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

        clusters = await service.cluster_topics(sample_articles)

        assert len(clusters) >= 1
        assert all(len(cluster["articles"]) > 0 for cluster in clusters)
        assert all("topic_title" in cluster for cluster in clusters)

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

### 4.3 Script Generation Service Tests

**File**: `tests/unit/test_script_generation_service.py`

**Test Cases**:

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
    async def test_generate_transition_segment(self, db_session, sample_episode):
        """Test transition segment generation"""
        service = ScriptGenerationService(db_session)

        segment = await service.generate_transition_segment(
            episode_id=sample_episode.episode_id,
            transition_type="main_transition",
            from_segment_type="news",
            to_segment_type="topic"
        )

        assert segment.segment_type == "main_transition"
        assert segment.script_text is not None
        assert len(segment.script_text) < 200  # Should be brief

    @pytest.mark.asyncio
    async def test_generate_outro_segment(self, db_session, sample_episode):
        """Test outro segment generation"""
        service = ScriptGenerationService(db_session)

        segment = await service.generate_outro_segment(
            episode_id=sample_episode.episode_id
        )

        assert segment.segment_type == "outro"
        assert segment.script_text is not None

    @pytest.mark.asyncio
    async def test_multi_caster_dialogue_format(self, db_session, sample_episode):
        """Test that dialogue includes proper speaker attribution"""
        service = ScriptGenerationService(db_session)

        segment = await service.generate_topic_segment(
            episode_id=sample_episode.episode_id,
            topic=sample_topic,
            articles=sample_articles,
            target_duration_minutes=5
        )

        # Check speaker format
        assert "CASTER_" in segment.script_text
        assert ":" in segment.script_text

        # Check multiple speakers
        caster_count = segment.script_text.count("CASTER_")
        assert caster_count >= 4  # At least 2 speakers with 2+ lines each

    @pytest.mark.asyncio
    async def test_script_tts_validation(self, db_session, sample_episode):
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
    async def test_llm_cost_tracking(self, db_session, sample_episode):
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

### 4.4 Caster Matching Service Tests

**File**: `tests/unit/test_caster_matching_service.py`

**Test Cases**:

```python
import pytest
from backend.services.caster_matching_service import CasterMatchingService
from backend.models import Caster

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
    async def test_match_casters_to_segment_topic(self, db_session, sample_casters, sample_topic):
        """Test caster matching for topic segment based on personality"""
        service = CasterMatchingService(db_session)

        matched = await service.match_casters_to_segment(
            segment_type="topic",
            casters=sample_casters,
            topic=sample_topic,
            required_count=3
        )

        assert len(matched) == 3
        # Should include at least one host
        roles = [c.role for c in matched]
        assert "host" in roles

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

    @pytest.mark.asyncio
    async def test_caster_diversity_across_segments(self, db_session, sample_episode, sample_casters):
        """Test that caster assignments vary across segments"""
        service = CasterMatchingService(db_session)

        # Match for multiple segments
        matched_intro = await service.match_casters_to_segment("intro", sample_casters, 2)
        matched_news = await service.match_casters_to_segment("news", sample_casters, 2)
        matched_topic = await service.match_casters_to_segment("topic", sample_casters, 3)

        # Should have some variation
        all_casters = set(
            [c.caster_id for c in matched_intro] +
            [c.caster_id for c in matched_news] +
            [c.caster_id for c in matched_topic]
        )

        # At least 3 different casters across segments
        assert len(all_casters) >= 3
```

### 4.5 Integration Tests

**File**: `tests/integration/test_topic_script_generation_flow.py`

**Test Cases**:

```python
import pytest
from backend.services.episode_workflow_service import EpisodeWorkflowService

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
    async def test_complete_script_generation_flow(self, db_session, sample_episode, sample_topics):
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

        # Verify all 6+ segments created (intro, news, transitions, topics, outro)
        segment_types = [s.segment_type for s in segments]
        assert "intro" in segment_types
        assert "news" in segment_types
        assert "topic" in segment_types
        assert "outro" in segment_types

        # Verify scripts generated
        assert all(s.script_text is not None for s in segments)
        assert all(len(s.script_text) > 50 for s in segments)

    @pytest.mark.asyncio
    async def test_state_transition_validation(self, db_session, sample_episode):
        """Test that state transitions follow correct sequence"""
        workflow = EpisodeWorkflowService(db_session)

        # Should be able to go from generating_topics → writing_script
        await workflow.transition_episode_state(
            sample_episode.episode_id,
            "generating_topics"
        )

        await workflow.transition_episode_state(
            sample_episode.episode_id,
            "writing_script"
        )

        episode = await db_session.get(Episode, sample_episode.episode_id)
        assert episode.status == "writing_script"

    @pytest.mark.asyncio
    async def test_segment_order_correctness(self, db_session, sample_episode):
        """Test that segments are ordered correctly"""
        workflow = EpisodeWorkflowService(db_session)

        segments = await workflow.generate_all_segments(
            sample_episode.episode_id
        )

        # Check ordering
        segment_orders = [(s.segment_type, s.segment_order) for s in segments]

        # Intro should be first
        assert segment_orders[0][0] == "intro"
        assert segment_orders[0][1] == 1

        # Outro should be last
        assert segment_orders[-1][0] == "outro"
```

### 4.6 Test Coverage Requirements

**Minimum Coverage**: 80% for all services

**Critical Paths Requiring 100% Coverage**:
- Topic discovery LLM prompts
- Topic similarity calculation
- Script generation for all segment types
- Caster matching algorithm
- State transition validation
- LLM cost calculation

**Coverage Verification**:
```bash
pytest tests/unit/test_topic_discovery_service.py -v --cov=backend/services/topic_discovery_service --cov-report=term-missing
pytest tests/unit/test_script_generation_service.py -v --cov=backend/services/script_generation_service --cov-report=term-missing
pytest tests/unit/test_caster_matching_service.py -v --cov=backend/services/caster_matching_service --cov-report=term-missing
pytest tests/integration/ -v --cov=backend --cov-report=html
```

---

## 5. Detailed Implementation Design

### 5.1 Topic Discovery Service

**File**: `backend/services/topic_discovery_service.py`

**Purpose**: LLM-based topic extraction from classified articles with similarity detection

**Class Design**:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from backend.models import Topic, ClassifiedArticle, Episode, EpisodeTopic
from backend.services.llm_config_selector import LLMConfigSelector
from backend.services.llm_clients import LLMClientFactory
from langfuse import Langfuse
import structlog
from typing import List, Dict, Any, Optional
import json

logger = structlog.get_logger(__name__)

class TopicDiscoveryService:
    """
    Discovers and manages topics for podcast episodes

    Responsibilities:
    - LLM-based topic extraction from articles
    - Topic similarity detection (cosine similarity)
    - Topic clustering and deduplication
    - Manual topic prioritization
    - Topic-episode association management
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.llm_selector = LLMConfigSelector(session)
        self.langfuse = Langfuse()
        self.similarity_threshold = 0.85  # 85% similarity = duplicate

    async def discover_topics(
        self,
        podcast_id: int,
        articles: List[ClassifiedArticle],
        target_count: int = 5
    ) -> List[Topic]:
        """
        Discover topics from selected articles using LLM

        Process:
        1. Cluster articles by similarity
        2. For each cluster, extract topic via LLM
        3. Deduplicate against existing topics
        4. Return top N unique topics

        Args:
            podcast_id: Podcast identifier
            articles: Selected classified articles
            target_count: Target number of topics to discover

        Returns:
            List of Topic objects (not yet committed)
        """
        if not articles:
            logger.warning("no_articles_for_topic_discovery", podcast_id=podcast_id)
            return []

        # Get LLM config for topic generation
        llm_config = await self.llm_selector.select_config(
            usage_context="topic_generation",
            fallback_to_default=True
        )

        if not llm_config:
            raise ValueError("No LLM configuration available for topic_generation")

        # Cluster articles
        clusters = await self.cluster_articles(articles)

        logger.info(
            "articles_clustered",
            podcast_id=podcast_id,
            cluster_count=len(clusters)
        )

        # Extract topics from clusters
        discovered_topics = []

        for cluster in clusters[:target_count]:
            topic = await self._extract_topic_from_cluster(
                podcast_id=podcast_id,
                cluster=cluster,
                llm_config=llm_config
            )

            if topic:
                # Check for duplicates
                is_dup = await self.is_duplicate_topic(
                    podcast_id=podcast_id,
                    title=topic.title,
                    similarity_threshold=self.similarity_threshold
                )

                if not is_dup:
                    discovered_topics.append(topic)
                else:
                    logger.info(
                        "duplicate_topic_skipped",
                        topic_title=topic.title
                    )

        logger.info(
            "topics_discovered",
            podcast_id=podcast_id,
            discovered_count=len(discovered_topics)
        )

        return discovered_topics

    async def cluster_articles(
        self,
        articles: List[ClassifiedArticle]
    ) -> List[Dict[str, Any]]:
        """
        Cluster articles by topic similarity

        Simple clustering algorithm:
        1. Group by extracted_topics overlap
        2. Each cluster = articles with >50% topic overlap

        Args:
            articles: List of classified articles

        Returns:
            List of clusters, each with {"articles": [...], "common_topics": [...]}
        """
        clusters = []
        remaining = articles.copy()

        while remaining:
            seed = remaining.pop(0)
            cluster_articles = [seed]
            seed_topics = set(seed.extracted_topics or [])

            # Find similar articles
            to_remove = []
            for article in remaining:
                article_topics = set(article.extracted_topics or [])

                if not seed_topics or not article_topics:
                    continue

                # Jaccard similarity
                intersection = seed_topics & article_topics
                union = seed_topics | article_topics
                similarity = len(intersection) / len(union) if union else 0

                if similarity > 0.5:
                    cluster_articles.append(article)
                    to_remove.append(article)

            # Remove clustered articles
            for article in to_remove:
                remaining.remove(article)

            # Create cluster
            all_topics = set()
            for article in cluster_articles:
                all_topics.update(article.extracted_topics or [])

            clusters.append({
                "articles": cluster_articles,
                "common_topics": list(all_topics)
            })

        return clusters

    async def _extract_topic_from_cluster(
        self,
        podcast_id: int,
        cluster: Dict[str, Any],
        llm_config
    ) -> Optional[Topic]:
        """
        Extract a topic from article cluster using LLM

        Args:
            podcast_id: Podcast identifier
            cluster: Cluster dictionary with articles and common topics
            llm_config: LLM configuration to use

        Returns:
            Topic object (not committed) or None if extraction fails
        """
        # Build prompt
        articles_summary = []
        for article in cluster["articles"][:5]:  # Max 5 articles per cluster
            articles_summary.append({
                "title": article.article.title,
                "summary": (article.article.summary or "")[:300],
                "topics": article.extracted_topics or []
            })

        prompt = self._build_topic_extraction_prompt(
            articles_summary,
            cluster["common_topics"]
        )

        # Create Langfuse trace
        trace = self.langfuse.trace(
            name="topic_extraction",
            metadata={
                "podcast_id": podcast_id,
                "cluster_size": len(cluster["articles"])
            }
        )

        try:
            # Get LLM client
            llm_client = LLMClientFactory.create_client(llm_config)

            # Call LLM
            generation = trace.generation(
                name="topic_extraction_llm_call",
                model=llm_config.model_name,
                input=prompt
            )

            response = await llm_client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=llm_config.temperature,
                max_tokens=llm_config.max_tokens,
                response_format="json"
            )

            # Parse response
            result = json.loads(response["content"])

            # Calculate cost
            tokens_input = response.get("tokens_input", 0)
            tokens_output = response.get("tokens_output", 0)
            cost_eur = (
                (tokens_input / 1000 * llm_config.cost_per_1k_input_tokens) +
                (tokens_output / 1000 * llm_config.cost_per_1k_output_tokens)
            )

            # Update generation
            generation.end(
                output=result,
                usage={
                    "input": tokens_input,
                    "output": tokens_output
                },
                metadata={"cost_eur": cost_eur}
            )

            # Create Topic object
            topic = Topic(
                podcast_id=podcast_id,
                title=result["topic_title"],
                description=result["topic_description"],
                topic_source="llm",
                status="active"
            )

            logger.info(
                "topic_extracted",
                podcast_id=podcast_id,
                topic_title=topic.title,
                cost_eur=cost_eur
            )

            return topic

        except Exception as e:
            logger.exception("topic_extraction_error", error=str(e))
            return None

    def _build_topic_extraction_prompt(
        self,
        articles_summary: List[Dict[str, Any]],
        common_topics: List[str]
    ) -> str:
        """
        Build LLM prompt for topic extraction

        Args:
            articles_summary: List of article summaries
            common_topics: Common topics across cluster

        Returns:
            Formatted prompt string
        """
        articles_text = "\n\n".join([
            f"**Article**: {a['title']}\n**Summary**: {a['summary']}\n**Topics**: {', '.join(a['topics'])}"
            for a in articles_summary
        ])

        return f"""You are a podcast topic generator. Based on the following news articles, extract a single overarching podcast episode topic.

**Articles**:
{articles_text}

**Common Topics**: {', '.join(common_topics)}

**Task**: Generate a podcast topic that:
1. Encompasses the main theme across these articles
2. Is specific enough to be interesting
3. Is broad enough for 5-minute discussion
4. Would engage podcast listeners

**Output JSON**:
{{
    "topic_title": "Clear, engaging topic title (max 100 chars)",
    "topic_description": "2-3 sentence description of what this topic covers"
}}

Respond ONLY with valid JSON."""

    async def is_duplicate_topic(
        self,
        podcast_id: int,
        title: str,
        similarity_threshold: float = 0.85
    ) -> bool:
        """
        Check if topic is duplicate based on title similarity

        Uses simple Jaccard similarity on word tokens

        Args:
            podcast_id: Podcast identifier
            title: Topic title to check
            similarity_threshold: Similarity threshold (0-1)

        Returns:
            True if duplicate detected, False otherwise
        """
        # Get existing topics for podcast
        result = await self.session.execute(
            select(Topic).where(
                and_(
                    Topic.podcast_id == podcast_id,
                    Topic.status.in_(["active", "used"])
                )
            )
        )
        existing_topics = result.scalars().all()

        # Tokenize new title
        new_tokens = set(title.lower().split())

        for existing in existing_topics:
            existing_tokens = set(existing.title.lower().split())

            # Jaccard similarity
            intersection = new_tokens & existing_tokens
            union = new_tokens | existing_tokens

            if not union:
                continue

            similarity = len(intersection) / len(union)

            if similarity >= similarity_threshold:
                logger.info(
                    "duplicate_topic_detected",
                    new_title=title,
                    existing_title=existing.title,
                    similarity=similarity
                )
                return True

        return False

    async def select_topics_for_episode(
        self,
        podcast_id: int,
        episode_id: int,
        target_count: int = 3
    ) -> List[Topic]:
        """
        Select topics for episode with priority: manual > llm > search

        Process:
        1. Get all active topics for podcast
        2. Prioritize by source: manual first, then llm, then search
        3. Exclude already used topics
        4. Select top N
        5. Create episode_topics associations

        Args:
            podcast_id: Podcast identifier
            episode_id: Episode identifier
            target_count: Number of topics to select

        Returns:
            List of selected Topic objects
        """
        # Get active unused topics
        result = await self.session.execute(
            select(Topic).where(
                and_(
                    Topic.podcast_id == podcast_id,
                    Topic.status == "active",
                    Topic.is_used == False
                )
            ).order_by(
                # Priority order
                func.case(
                    (Topic.topic_source == "manual", 1),
                    (Topic.topic_source == "llm", 2),
                    (Topic.topic_source == "search", 3),
                    else_=4
                ).asc(),
                Topic.created_at.desc()
            ).limit(target_count)
        )

        selected_topics = result.scalars().all()

        # Create episode_topics associations
        for order, topic in enumerate(selected_topics, start=1):
            association = EpisodeTopic(
                episode_id=episode_id,
                topic_id=topic.topic_id,
                topic_order=order
            )
            self.session.add(association)

            # Mark topic as used
            topic.is_used = True
            topic.used_in_episode_id = episode_id
            topic.status = "used"

        await self.session.commit()

        logger.info(
            "topics_selected_for_episode",
            episode_id=episode_id,
            topic_count=len(selected_topics),
            sources=[t.topic_source for t in selected_topics]
        )

        return selected_topics
```

### 5.2 Script Generation Service

**File**: `backend/services/script_generation_service.py`

**Purpose**: Generate natural multi-speaker scripts for all episode segment types

**Class Design**:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.models import Episode, EpisodeSegment, Topic, Caster, RSSArticle, ClassifiedArticle
from backend.services.llm_config_selector import LLMConfigSelector
from backend.services.llm_clients import LLMClientFactory
from backend.services.caster_matching_service import CasterMatchingService
from langfuse import Langfuse
import structlog
from typing import List, Dict, Any, Optional
import json
from datetime import datetime

logger = structlog.get_logger(__name__)

class ScriptGenerationService:
    """
    Generates podcast scripts for all segment types

    Segment Types:
    - intro: Episode introduction (30-60 seconds)
    - news: News summary segment (2-3 minutes)
    - main_transition: Transition from news to topics (15-30 seconds)
    - topic: Deep-dive topic discussion (5-7 minutes)
    - quick_transition: Between topics (10-15 seconds)
    - outro: Episode conclusion (30-60 seconds)
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.llm_selector = LLMConfigSelector(session)
        self.caster_matcher = CasterMatchingService(session)
        self.langfuse = Langfuse()
        self.tts_validator = TTSValidator()

    async def generate_intro_segment(
        self,
        episode_id: int,
        casters: List[Caster]
    ) -> EpisodeSegment:
        """
        Generate intro segment script

        Intro includes:
        - Episode number and title
        - Caster introductions
        - Episode theme/hook

        Args:
            episode_id: Episode identifier
            casters: List of casters participating in episode

        Returns:
            EpisodeSegment with generated script
        """
        episode = await self.session.get(Episode, episode_id)
        podcast = await self.session.get(Podcast, episode.podcast_id)

        # Match casters for intro (usually host + cohost)
        matched_casters = await self.caster_matcher.match_casters_to_segment(
            segment_type="intro",
            casters=casters,
            required_count=2
        )

        # Build prompt
        prompt = self._build_intro_prompt(episode, podcast, matched_casters)

        # Generate script
        script_text, llm_cost, llm_config_id = await self._generate_script_with_llm(
            prompt=prompt,
            usage_context="script_generation",
            episode_id=episode_id,
            segment_type="intro"
        )

        # Validate for TTS
        is_valid, errors = self.tts_validator.validate_script(script_text)
        if not is_valid:
            logger.warning("intro_script_tts_validation_failed", errors=errors)
            script_text = self.tts_validator.sanitize_script(script_text)

        # Create segment
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type="intro",
            segment_order=1,
            script_text=script_text,
            participating_casters=[c.caster_id for c in matched_casters],
            status="completed",
            llm_config_id=llm_config_id,
            llm_cost=llm_cost
        )

        self.session.add(segment)
        await self.session.commit()
        await self.session.refresh(segment)

        logger.info(
            "intro_segment_generated",
            episode_id=episode_id,
            segment_id=segment.segment_id,
            caster_count=len(matched_casters)
        )

        return segment

    async def generate_news_segment(
        self,
        episode_id: int,
        articles: List[ClassifiedArticle],
        target_duration_minutes: int = 2
    ) -> EpisodeSegment:
        """
        Generate news summary segment script

        News segment covers:
        - Top 3-5 news articles
        - Brief summaries with key points
        - Multi-caster discussion format

        Args:
            episode_id: Episode identifier
            articles: Selected classified articles
            target_duration_minutes: Target segment duration

        Returns:
            EpisodeSegment with generated script
        """
        episode = await self.session.get(Episode, episode_id)
        podcast = await self.session.get(Podcast, episode.podcast_id)

        # Get casters
        result = await self.session.execute(
            select(Caster).where(
                and_(
                    Caster.podcast_id == podcast.podcast_id,
                    Caster.is_active == True
                )
            )
        )
        casters = result.scalars().all()

        # Match casters for news
        matched_casters = await self.caster_matcher.match_casters_to_segment(
            segment_type="news",
            casters=casters,
            required_count=2
        )

        # Build prompt
        prompt = self._build_news_prompt(
            episode,
            podcast,
            articles[:5],  # Max 5 news items
            matched_casters,
            target_duration_minutes
        )

        # Generate script
        script_text, llm_cost, llm_config_id = await self._generate_script_with_llm(
            prompt=prompt,
            usage_context="script_generation",
            episode_id=episode_id,
            segment_type="news"
        )

        # Validate for TTS
        is_valid, errors = self.tts_validator.validate_script(script_text)
        if not is_valid:
            script_text = self.tts_validator.sanitize_script(script_text)

        # Determine segment order (after intro)
        segment_order = 2

        # Create segment
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type="news",
            segment_order=segment_order,
            script_text=script_text,
            participating_casters=[c.caster_id for c in matched_casters],
            status="completed",
            llm_config_id=llm_config_id,
            llm_cost=llm_cost
        )

        self.session.add(segment)
        await self.session.commit()
        await self.session.refresh(segment)

        logger.info(
            "news_segment_generated",
            episode_id=episode_id,
            segment_id=segment.segment_id,
            article_count=len(articles)
        )

        return segment

    async def generate_topic_segment(
        self,
        episode_id: int,
        topic: Topic,
        articles: List[ClassifiedArticle],
        target_duration_minutes: int = 5
    ) -> EpisodeSegment:
        """
        Generate topic deep-dive segment script

        Topic segment includes:
        - Topic introduction
        - Key points and insights
        - Multi-caster discussion with depth
        - Examples and explanations

        Args:
            episode_id: Episode identifier
            topic: Topic to discuss
            articles: Related articles for context
            target_duration_minutes: Target segment duration

        Returns:
            EpisodeSegment with generated script
        """
        episode = await self.session.get(Episode, episode_id)
        podcast = await self.session.get(Podcast, episode.podcast_id)

        # Get casters
        result = await self.session.execute(
            select(Caster).where(
                and_(
                    Caster.podcast_id == podcast.podcast_id,
                    Caster.is_active == True
                )
            )
        )
        casters = result.scalars().all()

        # Match casters for topic (may include guest experts)
        matched_casters = await self.caster_matcher.match_casters_to_segment(
            segment_type="topic",
            casters=casters,
            topic=topic,
            required_count=3
        )

        # Build prompt
        prompt = self._build_topic_prompt(
            episode,
            podcast,
            topic,
            articles,
            matched_casters,
            target_duration_minutes
        )

        # Generate script
        script_text, llm_cost, llm_config_id = await self._generate_script_with_llm(
            prompt=prompt,
            usage_context="script_generation",
            episode_id=episode_id,
            segment_type="topic"
        )

        # Validate for TTS
        is_valid, errors = self.tts_validator.validate_script(script_text)
        if not is_valid:
            script_text = self.tts_validator.sanitize_script(script_text)

        # Determine segment order
        # Topic segments come after news and transitions
        result = await self.session.execute(
            select(func.max(EpisodeSegment.segment_order)).where(
                EpisodeSegment.episode_id == episode_id
            )
        )
        max_order = result.scalar() or 0
        segment_order = max_order + 1

        # Create segment
        segment = EpisodeSegment(
            episode_id=episode_id,
            topic_id=topic.topic_id,
            segment_type="topic",
            segment_order=segment_order,
            script_text=script_text,
            participating_casters=[c.caster_id for c in matched_casters],
            status="completed",
            llm_config_id=llm_config_id,
            llm_cost=llm_cost
        )

        self.session.add(segment)
        await self.session.commit()
        await self.session.refresh(segment)

        logger.info(
            "topic_segment_generated",
            episode_id=episode_id,
            segment_id=segment.segment_id,
            topic_id=topic.topic_id,
            caster_count=len(matched_casters)
        )

        return segment

    async def generate_transition_segment(
        self,
        episode_id: int,
        transition_type: str,
        from_segment_type: str,
        to_segment_type: str
    ) -> EpisodeSegment:
        """
        Generate transition segment script

        Transitions:
        - main_transition: From news to first topic (15-30 seconds)
        - quick_transition: Between topics (10-15 seconds)

        Args:
            episode_id: Episode identifier
            transition_type: "main_transition" or "quick_transition"
            from_segment_type: Previous segment type
            to_segment_type: Next segment type

        Returns:
            EpisodeSegment with generated script
        """
        episode = await self.session.get(Episode, episode_id)
        podcast = await self.session.get(Podcast, episode.podcast_id)

        # Get casters
        result = await self.session.execute(
            select(Caster).where(
                and_(
                    Caster.podcast_id == podcast.podcast_id,
                    Caster.is_active == True,
                    Caster.role == "host"
                )
            ).limit(1)
        )
        host = result.scalar_one_or_none()

        if not host:
            raise ValueError("No host caster found for transition")

        # Build prompt
        prompt = self._build_transition_prompt(
            transition_type,
            from_segment_type,
            to_segment_type,
            host
        )

        # Generate script
        script_text, llm_cost, llm_config_id = await self._generate_script_with_llm(
            prompt=prompt,
            usage_context="script_generation",
            episode_id=episode_id,
            segment_type=transition_type
        )

        # Validate for TTS
        is_valid, errors = self.tts_validator.validate_script(script_text)
        if not is_valid:
            script_text = self.tts_validator.sanitize_script(script_text)

        # Determine segment order
        result = await self.session.execute(
            select(func.max(EpisodeSegment.segment_order)).where(
                EpisodeSegment.episode_id == episode_id
            )
        )
        max_order = result.scalar() or 0
        segment_order = max_order + 1

        # Create segment
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type=transition_type,
            segment_order=segment_order,
            script_text=script_text,
            participating_casters=[host.caster_id],
            status="completed",
            llm_config_id=llm_config_id,
            llm_cost=llm_cost
        )

        self.session.add(segment)
        await self.session.commit()
        await self.session.refresh(segment)

        logger.info(
            "transition_segment_generated",
            episode_id=episode_id,
            segment_id=segment.segment_id,
            transition_type=transition_type
        )

        return segment

    async def generate_outro_segment(
        self,
        episode_id: int
    ) -> EpisodeSegment:
        """
        Generate outro segment script

        Outro includes:
        - Episode recap
        - Thank you message
        - Call to action (subscribe, rate, etc.)
        - Sign-off

        Args:
            episode_id: Episode identifier

        Returns:
            EpisodeSegment with generated script
        """
        episode = await self.session.get(Episode, episode_id)
        podcast = await self.session.get(Podcast, episode.podcast_id)

        # Get casters
        result = await self.session.execute(
            select(Caster).where(
                and_(
                    Caster.podcast_id == podcast.podcast_id,
                    Caster.is_active == True
                )
            )
        )
        casters = result.scalars().all()

        # Match casters for outro (usually host + cohost)
        matched_casters = await self.caster_matcher.match_casters_to_segment(
            segment_type="outro",
            casters=casters,
            required_count=2
        )

        # Build prompt
        prompt = self._build_outro_prompt(episode, podcast, matched_casters)

        # Generate script
        script_text, llm_cost, llm_config_id = await self._generate_script_with_llm(
            prompt=prompt,
            usage_context="script_generation",
            episode_id=episode_id,
            segment_type="outro"
        )

        # Validate for TTS
        is_valid, errors = self.tts_validator.validate_script(script_text)
        if not is_valid:
            script_text = self.tts_validator.sanitize_script(script_text)

        # Outro is always last
        result = await self.session.execute(
            select(func.max(EpisodeSegment.segment_order)).where(
                EpisodeSegment.episode_id == episode_id
            )
        )
        max_order = result.scalar() or 0
        segment_order = max_order + 1

        # Create segment
        segment = EpisodeSegment(
            episode_id=episode_id,
            segment_type="outro",
            segment_order=segment_order,
            script_text=script_text,
            participating_casters=[c.caster_id for c in matched_casters],
            status="completed",
            llm_config_id=llm_config_id,
            llm_cost=llm_cost
        )

        self.session.add(segment)
        await self.session.commit()
        await self.session.refresh(segment)

        logger.info(
            "outro_segment_generated",
            episode_id=episode_id,
            segment_id=segment.segment_id
        )

        return segment

    async def _generate_script_with_llm(
        self,
        prompt: str,
        usage_context: str,
        episode_id: int,
        segment_type: str
    ) -> tuple[str, float, int]:
        """
        Generate script using LLM with Langfuse tracing

        Args:
            prompt: LLM prompt
            usage_context: LLM configuration context
            episode_id: Episode identifier
            segment_type: Segment type for logging

        Returns:
            Tuple of (script_text, llm_cost_eur, llm_config_id)
        """
        # Get LLM config
        llm_config = await self.llm_selector.select_config(
            usage_context=usage_context,
            fallback_to_default=True
        )

        if not llm_config:
            raise ValueError(f"No LLM configuration for {usage_context}")

        # Create Langfuse trace
        trace = self.langfuse.trace(
            name="script_generation",
            metadata={
                "episode_id": episode_id,
                "segment_type": segment_type
            }
        )

        try:
            # Get LLM client
            llm_client = LLMClientFactory.create_client(llm_config)

            # Call LLM
            generation = trace.generation(
                name="script_generation_llm_call",
                model=llm_config.model_name,
                input=prompt
            )

            response = await llm_client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=llm_config.temperature,
                max_tokens=llm_config.max_tokens,
                response_format="text"
            )

            script_text = response["content"]

            # Calculate cost
            tokens_input = response.get("tokens_input", 0)
            tokens_output = response.get("tokens_output", 0)
            cost_eur = (
                (tokens_input / 1000 * llm_config.cost_per_1k_input_tokens) +
                (tokens_output / 1000 * llm_config.cost_per_1k_output_tokens)
            )

            # Update generation
            generation.end(
                output=script_text[:500],  # First 500 chars for logging
                usage={
                    "input": tokens_input,
                    "output": tokens_output
                },
                metadata={"cost_eur": cost_eur}
            )

            logger.info(
                "script_generated_with_llm",
                episode_id=episode_id,
                segment_type=segment_type,
                script_length=len(script_text),
                cost_eur=cost_eur
            )

            return script_text, cost_eur, llm_config.config_id

        except Exception as e:
            logger.exception("script_generation_error", error=str(e))
            raise

    def _build_intro_prompt(
        self,
        episode: Episode,
        podcast: Podcast,
        casters: List[Caster]
    ) -> str:
        """Build intro segment prompt"""
        caster_names = ", ".join([c.name for c in casters])

        return f"""You are a podcast script writer. Generate a natural intro segment for this episode.

**Podcast**: {podcast.name}
**Episode**: #{episode.episode_number} - {episode.title or "Untitled"}
**Casters**: {caster_names}

**Podcast Personality**: {podcast.podcast_personality or "Professional and engaging"}

**Intro Requirements**:
1. Welcome listeners (episode number, podcast name)
2. Introduce casters naturally
3. Tease episode content
4. Duration: 30-60 seconds when spoken
5. Natural conversational tone
6. Multi-speaker format

**Output Format**:
CASTER_1: [First caster's dialogue]
CASTER_2: [Second caster's response]
...

**Guidelines**:
- Start with energy and engagement
- Keep language conversational and natural
- Use contractions and natural speech patterns
- Avoid overly formal language
- Make caster personalities distinct

Generate the intro script now."""

    def _build_news_prompt(
        self,
        episode: Episode,
        podcast: Podcast,
        articles: List[ClassifiedArticle],
        casters: List[Caster],
        target_duration_minutes: int
    ) -> str:
        """Build news segment prompt"""
        # Format articles
        articles_text = ""
        for i, article in enumerate(articles, start=1):
            articles_text += f"\n**Article {i}**: {article.article.title}\n"
            articles_text += f"**Summary**: {article.article.summary[:200]}...\n"

        caster_names = ", ".join([c.name for c in casters])

        return f"""You are a podcast script writer. Generate a news summary segment.

**Podcast**: {podcast.name}
**Casters**: {caster_names}
**Target Duration**: {target_duration_minutes} minutes

**Articles**:
{articles_text}

**News Segment Requirements**:
1. Cover 3-5 top news items briefly
2. Multi-speaker discussion format
3. Natural conversational flow
4. Hit key points without deep analysis
5. Maintain energy and pace
6. Duration: approximately {target_duration_minutes} minutes when spoken

**Output Format**:
CASTER_1: [Introduces first news item]
CASTER_2: [Responds or adds insight]
CASTER_1: [Transitions to next item]
...

**Guidelines**:
- Keep each news item under 30 seconds
- Use natural transitions between items
- Vary sentence structure and length
- Include brief commentary/reactions
- Maintain conversational tone

Generate the news segment script now."""

    def _build_topic_prompt(
        self,
        episode: Episode,
        podcast: Podcast,
        topic: Topic,
        articles: List[ClassifiedArticle],
        casters: List[Caster],
        target_duration_minutes: int
    ) -> str:
        """Build topic segment prompt"""
        # Format supporting articles
        articles_text = ""
        for i, article in enumerate(articles[:3], start=1):
            articles_text += f"\n**Article {i}**: {article.article.title}\n"
            articles_text += f"**Summary**: {article.article.summary[:300]}...\n"

        # Format casters with personality traits
        casters_text = ""
        for caster in casters:
            traits = caster.personality_traits or {}
            casters_text += f"\n**{caster.name}** ({caster.role}):\n"
            casters_text += f"- Personality: {json.dumps(traits)}\n"

        return f"""You are a podcast script writer. Generate an in-depth topic discussion segment.

**Podcast**: {podcast.name}
**Topic**: {topic.title}
**Topic Description**: {topic.description}
**Target Duration**: {target_duration_minutes} minutes

**Casters**:
{casters_text}

**Supporting Articles**:
{articles_text}

**Topic Segment Requirements**:
1. Deep-dive into the topic with analysis
2. Multi-speaker discussion with distinct perspectives
3. Include key insights and examples
4. Maintain engagement throughout
5. Duration: approximately {target_duration_minutes} minutes when spoken
6. Respect caster personality traits in dialogue

**Output Format**:
CASTER_1: [Opens topic discussion]
CASTER_2: [Contributes perspective based on personality]
CASTER_3: [Adds different angle or expertise]
...

**Guidelines**:
- Use caster personalities to create distinct voices
- Include technical depth where appropriate
- Use examples and explanations
- Natural back-and-forth dialogue
- Avoid monologues - keep exchanges dynamic
- Build on each other's points

Generate the topic segment script now."""

    def _build_transition_prompt(
        self,
        transition_type: str,
        from_segment_type: str,
        to_segment_type: str,
        host: Caster
    ) -> str:
        """Build transition segment prompt"""
        duration = "15-30 seconds" if transition_type == "main_transition" else "10-15 seconds"

        return f"""You are a podcast script writer. Generate a smooth transition segment.

**Transition**: From {from_segment_type} to {to_segment_type}
**Host**: {host.name}
**Duration**: {duration}

**Transition Requirements**:
1. Natural flow from previous segment
2. Brief and concise
3. Set up next segment
4. Maintain podcast energy

**Output Format**:
{host.name}: [Transition dialogue]

**Guidelines**:
- Keep it short and natural
- Use simple, conversational language
- Create smooth continuity
- No forced enthusiasm

Generate the transition script now."""

    def _build_outro_prompt(
        self,
        episode: Episode,
        podcast: Podcast,
        casters: List[Caster]
    ) -> str:
        """Build outro segment prompt"""
        caster_names = ", ".join([c.name for c in casters])

        return f"""You are a podcast script writer. Generate an outro segment for this episode.

**Podcast**: {podcast.name}
**Episode**: #{episode.episode_number}
**Casters**: {caster_names}

**Outro Requirements**:
1. Brief episode recap
2. Thank listeners
3. Call to action (subscribe, rate, review)
4. Sign-off
5. Duration: 30-60 seconds when spoken
6. Multi-speaker format

**Output Format**:
CASTER_1: [Recap and thank you]
CASTER_2: [Call to action]
CASTER_1: [Sign-off]

**Guidelines**:
- Keep it warm and genuine
- Natural conversational tone
- Brief recap of highlights
- Clear call to action
- Memorable sign-off

Generate the outro script now."""


class TTSValidator:
    """
    Validates and sanitizes scripts for TTS compatibility

    TTS Requirements:
    - No special symbols (@, #, $, etc.)
    - Proper punctuation for pauses
    - No ALL CAPS (sounds like shouting)
    - Clear speaker attribution
    """

    def validate_script(self, script_text: str) -> tuple[bool, List[str]]:
        """
        Validate script for TTS compatibility

        Args:
            script_text: Script to validate

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        # Check for special characters
        special_chars = ['@', '#', '$', '%', '^', '&', '*']
        for char in special_chars:
            if char in script_text:
                errors.append(f"Contains special character: {char}")

        # Check for ALL CAPS sentences
        lines = script_text.split('\n')
        for line in lines:
            if line.isupper() and len(line) > 10:
                errors.append(f"Contains ALL CAPS line: {line[:50]}...")

        # Check for speaker attribution
        if "CASTER_" not in script_text and ":" not in script_text:
            errors.append("Missing speaker attribution (CASTER_X: format)")

        is_valid = len(errors) == 0
        return is_valid, errors

    def sanitize_script(self, script_text: str) -> str:
        """
        Sanitize script for TTS compatibility

        Args:
            script_text: Script to sanitize

        Returns:
            Sanitized script
        """
        # Remove special characters
        special_chars = ['@', '#', '$', '%', '^', '&', '*']
        for char in special_chars:
            script_text = script_text.replace(char, '')

        # Convert ALL CAPS to title case
        lines = []
        for line in script_text.split('\n'):
            if line.isupper() and len(line) > 10:
                line = line.title()
            lines.append(line)
        script_text = '\n'.join(lines)

        return script_text
```

### 5.3 Caster Matching Service

**File**: `backend/services/caster_matching_service.py`

**Purpose**: Match casters to segment roles based on personality traits and preferences

**Class Design**:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models import Caster, Topic
import structlog
from typing import List, Optional, Dict, Any
import random

logger = structlog.get_logger(__name__)

class CasterMatchingService:
    """
    Matches casters to episode segments based on:
    - Caster role (host, cohost, guest, narrator)
    - Personality traits
    - Segment type requirements
    - Topic relevance (for topic segments)
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def match_casters_to_segment(
        self,
        segment_type: str,
        casters: List[Caster],
        topic: Optional[Topic] = None,
        required_count: int = 2
    ) -> List[Caster]:
        """
        Match casters to segment based on type and requirements

        Matching Rules:
        - intro: Host + Cohost
        - news: Host + Cohost or Guest
        - topic: Host + Guest(s) matching topic
        - transition: Host only
        - outro: Host + Cohost

        Args:
            segment_type: Type of segment
            casters: Available casters
            topic: Topic for matching (topic segments only)
            required_count: Number of casters needed

        Returns:
            List of matched Caster objects
        """
        if segment_type in ["intro", "outro"]:
            return self._match_intro_outro(casters, required_count)

        elif segment_type == "news":
            return self._match_news(casters, required_count)

        elif segment_type == "topic":
            if not topic:
                raise ValueError("Topic required for topic segment matching")
            return self._match_topic(casters, topic, required_count)

        elif segment_type in ["main_transition", "quick_transition"]:
            return self._match_transition(casters)

        else:
            raise ValueError(f"Unknown segment type: {segment_type}")

    def _match_intro_outro(
        self,
        casters: List[Caster],
        required_count: int
    ) -> List[Caster]:
        """
        Match casters for intro/outro

        Priority: Host > Cohost > Guest
        """
        # Filter by role
        hosts = [c for c in casters if c.role == "host"]
        cohosts = [c for c in casters if c.role == "cohost"]
        guests = [c for c in casters if c.role == "guest"]

        matched = []

        # Add host first
        if hosts:
            matched.append(hosts[0])

        # Add cohost
        if cohosts and len(matched) < required_count:
            matched.append(cohosts[0])

        # Fill with guests if needed
        while len(matched) < required_count and guests:
            matched.append(guests.pop(0))

        return matched[:required_count]

    def _match_news(
        self,
        casters: List[Caster],
        required_count: int
    ) -> List[Caster]:
        """
        Match casters for news segment

        Preference for varied perspectives
        """
        hosts = [c for c in casters if c.role == "host"]
        cohosts = [c for c in casters if c.role == "cohost"]
        guests = [c for c in casters if c.role == "guest"]

        matched = []

        # Start with host
        if hosts:
            matched.append(hosts[0])

        # Mix cohosts and guests for variety
        others = cohosts + guests
        random.shuffle(others)

        while len(matched) < required_count and others:
            matched.append(others.pop(0))

        return matched[:required_count]

    def _match_topic(
        self,
        casters: List[Caster],
        topic: Topic,
        required_count: int
    ) -> List[Caster]:
        """
        Match casters for topic segment based on personality

        Scores casters based on:
        - Technical depth (for technical topics)
        - Humor (for lighter topics)
        - Formality (based on podcast style)
        """
        # Score each caster
        scored_casters = []
        for caster in casters:
            score = self.calculate_match_score(
                caster,
                topic_type=self._infer_topic_type(topic)
            )
            scored_casters.append((caster, score))

        # Sort by score (descending)
        scored_casters.sort(key=lambda x: x[1], reverse=True)

        # Ensure at least one host
        matched = []
        hosts = [c for c, score in scored_casters if c.role == "host"]

        if hosts:
            matched.append(hosts[0])
            scored_casters = [(c, s) for c, s in scored_casters if c.caster_id != hosts[0].caster_id]

        # Add top-scoring casters
        while len(matched) < required_count and scored_casters:
            caster, score = scored_casters.pop(0)
            matched.append(caster)

        return matched[:required_count]

    def _match_transition(
        self,
        casters: List[Caster]
    ) -> List[Caster]:
        """
        Match caster for transition (host only)
        """
        hosts = [c for c in casters if c.role == "host"]

        if not hosts:
            # Fallback to cohost
            cohosts = [c for c in casters if c.role == "cohost"]
            return [cohosts[0]] if cohosts else [casters[0]]

        return [hosts[0]]

    def calculate_match_score(
        self,
        caster: Caster,
        topic_type: str
    ) -> float:
        """
        Calculate match score for caster based on topic type

        Args:
            caster: Caster to score
            topic_type: "technical", "casual", "business", "entertainment"

        Returns:
            Match score (0-100)
        """
        traits = caster.personality_traits or {}

        # Extract personality dimensions (0-10 scale)
        technical_depth = traits.get("technical_depth", 5)
        humor = traits.get("humor", 5)
        formality = traits.get("formality", 5)
        enthusiasm = traits.get("enthusiasm", 5)

        # Score based on topic type
        if topic_type == "technical":
            score = (
                technical_depth * 3.0 +
                formality * 2.0 +
                humor * 1.0 +
                enthusiasm * 1.0
            ) / 7.0 * 10

        elif topic_type == "casual":
            score = (
                humor * 3.0 +
                enthusiasm * 2.0 +
                technical_depth * 1.0
            ) / 6.0 * 10

        elif topic_type == "business":
            score = (
                formality * 3.0 +
                technical_depth * 2.0 +
                enthusiasm * 1.0
            ) / 6.0 * 10

        elif topic_type == "entertainment":
            score = (
                enthusiasm * 3.0 +
                humor * 3.0
            ) / 6.0 * 10

        else:
            # Default balanced score
            score = (technical_depth + humor + formality + enthusiasm) / 4.0 * 10

        # Role bonus
        if caster.role == "host":
            score += 10
        elif caster.role == "cohost":
            score += 5

        return min(score, 100.0)

    def _infer_topic_type(self, topic: Topic) -> str:
        """
        Infer topic type from title/description

        Returns: "technical", "casual", "business", "entertainment"
        """
        text = f"{topic.title} {topic.description}".lower()

        # Technical keywords
        technical_keywords = ["ai", "algorithm", "software", "technology", "data", "code", "programming", "api"]
        if any(keyword in text for keyword in technical_keywords):
            return "technical"

        # Business keywords
        business_keywords = ["market", "economy", "finance", "investment", "strategy", "revenue", "growth"]
        if any(keyword in text for keyword in business_keywords):
            return "business"

        # Entertainment keywords
        entertainment_keywords = ["celebrity", "movie", "music", "sport", "game", "art", "culture"]
        if any(keyword in text for keyword in entertainment_keywords):
            return "entertainment"

        # Default to casual
        return "casual"
```

### 5.4 Episode Workflow Service

**File**: `backend/services/episode_workflow_service.py`

**Purpose**: Orchestrate complete topic discovery and script generation workflow

**Class Design**:

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from backend.models import Episode, ClassifiedArticle, Topic, EpisodeSegment, Caster
from backend.services.topic_discovery_service import TopicDiscoveryService
from backend.services.script_generation_service import ScriptGenerationService
from backend.services.episode_state_machine import EpisodeStateMachine, InvalidTransitionError
import structlog
from typing import List, Dict, Any

logger = structlog.get_logger(__name__)

class EpisodeWorkflowService:
    """
    Orchestrates episode topic and script generation workflow

    Workflow:
    1. generating_topics state:
       - Discover topics from selected articles
       - Select top N topics
       - Associate topics with episode
       - Transition to writing_script

    2. writing_script state:
       - Generate intro segment
       - Generate news segment
       - Generate topic segments (one per topic)
       - Generate transition segments
       - Generate outro segment
       - Transition to generating_audio
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.topic_service = TopicDiscoveryService(session)
        self.script_service = ScriptGenerationService(session)
        self.state_machine = EpisodeStateMachine()

    async def discover_and_select_topics(
        self,
        episode_id: int,
        selected_articles: List[ClassifiedArticle],
        target_topic_count: int = 3
    ) -> List[Topic]:
        """
        Discover and select topics for episode

        Args:
            episode_id: Episode identifier
            selected_articles: Articles selected for episode
            target_topic_count: Number of topics to select

        Returns:
            List of selected Topic objects
        """
        episode = await self.session.get(Episode, episode_id)

        # Discover topics
        discovered = await self.topic_service.discover_topics(
            podcast_id=episode.podcast_id,
            articles=selected_articles,
            target_count=target_topic_count * 2  # Discover extra for selection
        )

        # Commit discovered topics
        for topic in discovered:
            self.session.add(topic)
        await self.session.commit()

        # Select topics for episode
        selected_topics = await self.topic_service.select_topics_for_episode(
            podcast_id=episode.podcast_id,
            episode_id=episode_id,
            target_count=target_topic_count
        )

        logger.info(
            "topics_selected_for_episode",
            episode_id=episode_id,
            topic_count=len(selected_topics)
        )

        return selected_topics

    async def generate_all_segments(
        self,
        episode_id: int
    ) -> List[EpisodeSegment]:
        """
        Generate all segments for episode

        Segment Order:
        1. Intro
        2. News
        3. Main Transition
        4. Topic 1
        5. Quick Transition
        6. Topic 2
        7. Quick Transition
        8. Topic 3
        9. Outro

        Args:
            episode_id: Episode identifier

        Returns:
            List of generated EpisodeSegment objects
        """
        episode = await self.session.get(Episode, episode_id)

        # Get casters
        result = await self.session.execute(
            select(Caster).where(
                and_(
                    Caster.podcast_id == episode.podcast_id,
                    Caster.is_active == True
                )
            )
        )
        casters = list(result.scalars().all())

        # Get selected articles
        result = await self.session.execute(
            select(ClassifiedArticle)
            .join(EpisodeArticle, ClassifiedArticle.article_id == EpisodeArticle.article_id)
            .where(EpisodeArticle.episode_id == episode_id)
        )
        selected_articles = list(result.scalars().all())

        # Get selected topics
        result = await self.session.execute(
            select(Topic)
            .join(EpisodeTopic, Topic.topic_id == EpisodeTopic.topic_id)
            .where(EpisodeTopic.episode_id == episode_id)
            .order_by(EpisodeTopic.topic_order)
        )
        selected_topics = list(result.scalars().all())

        segments = []

        # 1. Generate intro
        intro = await self.script_service.generate_intro_segment(
            episode_id=episode_id,
            casters=casters
        )
        segments.append(intro)

        # 2. Generate news
        news = await self.script_service.generate_news_segment(
            episode_id=episode_id,
            articles=selected_articles,
            target_duration_minutes=2
        )
        segments.append(news)

        # 3. Main transition (news → topics)
        main_trans = await self.script_service.generate_transition_segment(
            episode_id=episode_id,
            transition_type="main_transition",
            from_segment_type="news",
            to_segment_type="topic"
        )
        segments.append(main_trans)

        # 4. Generate topic segments with quick transitions
        for i, topic in enumerate(selected_topics):
            # Get articles related to topic
            topic_articles = [
                a for a in selected_articles
                if topic.title.lower() in (a.article.title.lower() + " " + (a.article.summary or "").lower())
            ][:3]

            # Generate topic segment
            topic_seg = await self.script_service.generate_topic_segment(
                episode_id=episode_id,
                topic=topic,
                articles=topic_articles,
                target_duration_minutes=5
            )
            segments.append(topic_seg)

            # Add quick transition between topics (except after last)
            if i < len(selected_topics) - 1:
                quick_trans = await self.script_service.generate_transition_segment(
                    episode_id=episode_id,
                    transition_type="quick_transition",
                    from_segment_type="topic",
                    to_segment_type="topic"
                )
                segments.append(quick_trans)

        # 5. Generate outro
        outro = await self.script_service.generate_outro_segment(
            episode_id=episode_id
        )
        segments.append(outro)

        logger.info(
            "all_segments_generated",
            episode_id=episode_id,
            segment_count=len(segments)
        )

        return segments

    async def transition_episode_state(
        self,
        episode_id: int,
        new_state: str
    ) -> Episode:
        """
        Transition episode to new state with validation

        Args:
            episode_id: Episode identifier
            new_state: Target state

        Returns:
            Updated Episode object
        """
        episode = await self.session.get(Episode, episode_id)

        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Validate transition
        try:
            self.state_machine.transition(episode.status, new_state)
        except InvalidTransitionError as e:
            logger.error(
                "invalid_episode_transition",
                episode_id=episode_id,
                current_state=episode.status,
                target_state=new_state,
                error=str(e)
            )
            raise

        # Update episode
        episode.status = new_state
        episode.updated_at = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(episode)

        logger.info(
            "episode_state_transitioned",
            episode_id=episode_id,
            new_state=new_state
        )

        return episode
```

---

## 6. API Design

### 6.1 Topic Management Endpoints

**Base Path**: `/api/v1/podcasts/{podcast_id}/topics`

**Endpoints**:

```python
# Create manual topic
POST /api/v1/podcasts/{podcast_id}/topics
Body:
{
    "title": "AI Ethics in Healthcare",
    "description": "Exploring ethical considerations...",
    "topic_source": "manual"
}
Response: 201 Created, Topic object

# List topics for podcast
GET /api/v1/podcasts/{podcast_id}/topics
Query: status=active|used|archived, limit=20, offset=0
Response: 200 OK, {"topics": [...], "total": 50}

# Get topic details
GET /api/v1/podcasts/{podcast_id}/topics/{topic_id}
Response: 200 OK, Topic object

# Update topic
PATCH /api/v1/podcasts/{podcast_id}/topics/{topic_id}
Body: {"title": "Updated Title", "description": "..."}
Response: 200 OK, Updated Topic object

# Archive topic
DELETE /api/v1/podcasts/{podcast_id}/topics/{topic_id}
Response: 204 No Content (status → archived)
```

### 6.2 Episode Script Endpoints

**Base Path**: `/api/v1/episodes/{episode_id}`

**Endpoints**:

```python
# Generate topics for episode
POST /api/v1/episodes/{episode_id}/generate-topics
Body:
{
    "target_topic_count": 3
}
Response: 202 Accepted, {"job_id": "...", "status": "generating"}

# Get episode topics
GET /api/v1/episodes/{episode_id}/topics
Response: 200 OK, {"topics": [...]}

# Generate scripts for episode
POST /api/v1/episodes/{episode_id}/generate-scripts
Response: 202 Accepted, {"job_id": "...", "status": "generating"}

# List episode segments
GET /api/v1/episodes/{episode_id}/segments
Query: segment_type=intro|news|topic|outro, status=pending|completed
Response: 200 OK, {"segments": [...]}

# Get segment script
GET /api/v1/episodes/{episode_id}/segments/{segment_id}
Response: 200 OK, EpisodeSegment object

# Update segment script (manual editing)
PATCH /api/v1/episodes/{episode_id}/segments/{segment_id}
Body: {"script_text": "Updated script..."}
Response: 200 OK, Updated EpisodeSegment object

# Regenerate segment
POST /api/v1/episodes/{episode_id}/segments/{segment_id}/regenerate
Response: 202 Accepted, {"segment_id": "...", "status": "generating"}
```

### 6.3 Caster Management Endpoints

**Base Path**: `/api/v1/podcasts/{podcast_id}/casters`

**Endpoints**:

```python
# Create caster
POST /api/v1/podcasts/{podcast_id}/casters
Body:
{
    "name": "Sarah Tech",
    "role": "guest",
    "personality_traits": {
        "technical_depth": 9,
        "humor": 5,
        "formality": 7,
        "enthusiasm": 8
    },
    "voice_config": {"voice_id": "..."}
}
Response: 201 Created, Caster object

# List casters
GET /api/v1/podcasts/{podcast_id}/casters
Query: role=host|cohost|guest|narrator, is_active=true|false
Response: 200 OK, {"casters": [...]}

# Update caster
PATCH /api/v1/podcasts/{podcast_id}/casters/{caster_id}
Body: {"personality_traits": {...}}
Response: 200 OK, Updated Caster object

# Deactivate caster
DELETE /api/v1/podcasts/{podcast_id}/casters/{caster_id}
Response: 204 No Content (is_active → false)
```

---

## 7. Observability & Monitoring

### 7.1 Structured Logging

**Log Events**:

```python
# Topic Discovery
logger.info("articles_clustered", podcast_id=1, cluster_count=5)
logger.info("topic_extracted", podcast_id=1, topic_title="...", cost_eur=0.002)
logger.info("duplicate_topic_detected", new_title="...", existing_title="...", similarity=0.89)
logger.info("topics_selected_for_episode", episode_id=1, topic_count=3)

# Script Generation
logger.info("intro_segment_generated", episode_id=1, segment_id=1, caster_count=2)
logger.info("news_segment_generated", episode_id=1, segment_id=2, article_count=5)
logger.info("topic_segment_generated", episode_id=1, segment_id=3, topic_id=10)
logger.info("script_generated_with_llm", episode_id=1, segment_type="topic", script_length=2500, cost_eur=0.015)

# Caster Matching
logger.info("casters_matched_to_segment", segment_type="topic", matched_count=3, casters=[1, 3, 5])

# Errors
logger.exception("topic_extraction_error", error=str(e))
logger.warning("intro_script_tts_validation_failed", errors=[...])
```

### 7.2 Prometheus Metrics

**Metrics**:

```python
from prometheus_client import Counter, Histogram, Gauge

# Topic Discovery Metrics
topic_discovery_total = Counter(
    "topic_discovery_total",
    "Total topic discoveries",
    ["podcast_id", "status"]  # status: success, duplicate, error
)

topic_similarity_score = Histogram(
    "topic_similarity_score",
    "Topic similarity scores",
    ["podcast_id"],
    buckets=[0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

topics_per_episode = Histogram(
    "topics_per_episode",
    "Number of topics per episode",
    ["podcast_id"],
    buckets=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
)

# Script Generation Metrics
script_generation_duration = Histogram(
    "script_generation_duration_seconds",
    "Script generation duration",
    ["segment_type"],
    buckets=[5, 10, 20, 30, 60, 120, 180]
)

script_generation_cost_eur = Histogram(
    "script_generation_cost_eur",
    "Script generation cost in EUR",
    ["segment_type"],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0]
)

script_length_chars = Histogram(
    "script_length_chars",
    "Script length in characters",
    ["segment_type"],
    buckets=[100, 500, 1000, 2000, 5000, 10000]
)

scripts_tts_validation_total = Counter(
    "scripts_tts_validation_total",
    "TTS validation results",
    ["segment_type", "valid"]  # valid: true, false
)

# Caster Matching Metrics
casters_per_segment = Histogram(
    "casters_per_segment",
    "Number of casters per segment",
    ["segment_type"],
    buckets=[1, 2, 3, 4, 5]
)

caster_match_score = Histogram(
    "caster_match_score",
    "Caster match scores",
    ["segment_type", "caster_role"],
    buckets=[0, 20, 40, 60, 80, 100]
)
```

### 7.3 Langfuse Integration

**Traces**:

```python
# Topic Extraction Trace
trace = langfuse.trace(
    name="topic_extraction",
    metadata={
        "podcast_id": 1,
        "cluster_size": 5
    }
)

generation = trace.generation(
    name="topic_extraction_llm_call",
    model="gpt-4",
    input=prompt,
    output=result,
    usage={"input": 1500, "output": 150},
    metadata={"cost_eur": 0.002}
)

# Script Generation Trace
trace = langfuse.trace(
    name="script_generation",
    metadata={
        "episode_id": 1,
        "segment_type": "topic"
    }
)

generation = trace.generation(
    name="script_generation_llm_call",
    model="gpt-4",
    input=prompt,
    output=script_text[:500],
    usage={"input": 2500, "output": 1500},
    metadata={"cost_eur": 0.015}
)
```

---

## 8. AI-First Development Practices

### 8.1 AI Agent Workflow

**Stage 1-2: Automated Validation**:
- **Linting**: ruff, black for Python formatting
- **Tests**: pytest with 80%+ coverage requirement
- **Security**: bandit for Python security scanning
- **Type Checking**: mypy for type hints validation

**Stage 3: AI Code Review**:
- Architecture review: Service separation, dependency management
- Security review: Prompt injection handling, LLM cost validation
- Performance review: Database query optimization, async/await usage
- Quality review: Test coverage, error handling, logging

**Stage 4: Human Approval** (Risk-Based):
- **Low Risk** (Auto-Approve): Test additions, logging improvements, documentation
- **Medium Risk** (Review): New service methods, database queries, API endpoints
- **High Risk** (Required): LLM prompt changes, state machine modifications, cost calculation logic

### 8.2 Contract Testing

**Service Contracts**:

```python
# Topic Discovery Service Contract
class TopicDiscoveryServiceContract:
    async def discover_topics(podcast_id, articles, target_count) -> List[Topic]:
        """Contract: Returns 0 to target_count*2 topics, all with topic_source='llm'"""
        pass

    async def is_duplicate_topic(podcast_id, title, threshold) -> bool:
        """Contract: Returns True if similarity >= threshold, False otherwise"""
        pass

# Script Generation Service Contract
class ScriptGenerationServiceContract:
    async def generate_intro_segment(episode_id, casters) -> EpisodeSegment:
        """Contract: Returns segment with type='intro', script_text populated, participating_casters assigned"""
        pass

    async def generate_topic_segment(episode_id, topic, articles, duration) -> EpisodeSegment:
        """Contract: Returns segment with type='topic', topic_id set, script includes CASTER_ attribution"""
        pass
```

### 8.3 Feature Flags

**Feature Toggles**:

```python
# Enable/disable LLM-based topic discovery
FEATURE_LLM_TOPIC_DISCOVERY = os.getenv("FEATURE_LLM_TOPIC_DISCOVERY", "true").lower() == "true"

# Enable/disable topic similarity checking
FEATURE_TOPIC_DEDUPLICATION = os.getenv("FEATURE_TOPIC_DEDUPLICATION", "true").lower() == "true"

# Enable/disable multi-caster script generation
FEATURE_MULTI_CASTER_SCRIPTS = os.getenv("FEATURE_MULTI_CASTER_SCRIPTS", "true").lower() == "true"

# Enable/disable TTS validation
FEATURE_TTS_VALIDATION = os.getenv("FEATURE_TTS_VALIDATION", "true").lower() == "true"
```

---

## 9. Dependencies

### 9.1 External Dependencies

**Required**:
- DD-01: Database foundation (topics, episode_topics, episode_segments, casters tables)
- DD-05: LLM configuration selector for topic/script generation
- DD-06: Episode state machine and article selection

**Optional**:
- DD-03: Task queue for async topic/script generation

### 9.2 Python Packages

**New Dependencies**:
```toml
[tool.poetry.dependencies]
# Core already exists from DD-05
langfuse = "^2.9.0"
openai = "^1.6.0"
anthropic = "^0.8.0"
httpx = "^0.25.0"

# NLP for topic similarity
scikit-learn = "^1.3.0"  # For TF-IDF and cosine similarity (future enhancement)
```

**Existing Dependencies** (from previous DDs):
- fastapi, sqlalchemy, alembic, asyncpg
- pytest, pytest-asyncio, pytest-cov
- structlog, prometheus-client

---

## 10. Risks and Mitigation

### 10.1 Technical Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| LLM topic extraction quality varies | High | Medium | Manual topic override, similarity threshold tuning, human review |
| Script naturalness poor for TTS | High | Medium | TTS validation, script sanitization, iterative prompt refinement |
| Caster personality matching inaccurate | Medium | Low | Personality trait tuning, manual caster assignment option |
| Topic deduplication false positives | Medium | Medium | Adjustable similarity threshold, manual topic approval |
| Script generation exceeds cost budget | High | Low | Cost tracking, budget alerts, cached responses for common segments |

### 10.2 Operational Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| LLM provider downtime | High | Low | Multi-provider support, fallback to cached scripts |
| Script generation latency high | Medium | Medium | Async task queue, parallel segment generation |
| Topic quality degrades over time | Medium | Medium | Periodic manual review, feedback loop, A/B testing |
| Caster assignment inconsistent | Low | Low | Role-based defaults, manual override capability |

### 10.3 Business Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Generated content lacks engagement | High | Medium | Human review, iterative prompt improvement, user feedback |
| Scripts require heavy editing | Medium | Medium | Template refinement, personality trait tuning |
| LLM costs exceed budget | Medium | Low | Cost monitoring, budget alerts, prompt optimization |

---

## 11. Testing Strategy

### 11.1 Unit Tests (60%)

**Services to Test**:
- TopicDiscoveryService: topic extraction, clustering, deduplication
- ScriptGenerationService: all segment types, TTS validation
- CasterMatchingService: role matching, personality scoring
- EpisodeWorkflowService: state transitions, orchestration

**Coverage Requirements**:
- 100% for topic similarity calculation
- 100% for caster match scoring
- 100% for TTS validation logic
- 80%+ for all other service methods

### 11.2 Integration Tests (30%)

**Scenarios**:
- Complete topic discovery flow (articles → topics → episode association)
- Complete script generation flow (all segments for episode)
- LLM integration (mock and real API calls)
- Database transactions (episode_topics, episode_segments associations)

### 11.3 End-to-End Tests (10%)

**Scenarios**:
- Episode workflow: generating_topics → writing_script
- Topic discovery with manual override
- Script generation with custom personality traits
- Multi-podcast isolation (topics don't leak between podcasts)

### 11.4 Performance Tests

**Benchmarks**:
- Topic discovery: <30 seconds for 10 articles
- Script generation (all segments): <3 minutes per episode
- Caster matching: <100ms per segment
- Topic similarity check: <50ms per comparison

---

## 12. Migration and Rollout

### 12.1 Database Migrations

**No New Tables Required** - All tables exist in DD-01 schema.

**Data Seeding** (Optional):
```sql
-- Seed sample topics for testing
INSERT INTO topics (podcast_id, title, description, topic_source, status)
VALUES
(1, 'AI Breakthroughs in 2024', 'Latest advances in AI technology', 'manual', 'active'),
(1, 'Climate Policy Changes', 'New climate regulations worldwide', 'manual', 'active');

-- Seed sample casters with personality traits
INSERT INTO casters (podcast_id, name, role, personality_traits, voice_config)
VALUES
(1, 'Alex Host', 'host', '{"technical_depth": 7, "humor": 6, "formality": 5, "enthusiasm": 8}', '{"voice_id": "alex_1"}'),
(1, 'Sam Cohost', 'cohost', '{"technical_depth": 5, "humor": 8, "formality": 4, "enthusiasm": 9}', '{"voice_id": "sam_1"}'),
(1, 'Dr. Morgan Expert', 'guest', '{"technical_depth": 10, "humor": 3, "formality": 8, "enthusiasm": 6}', '{"voice_id": "morgan_1"}');
```

### 12.2 Rollout Plan

**Phase 1: Topic Discovery** (Week 1-2):
1. Deploy TopicDiscoveryService with feature flag OFF
2. Run topic discovery on 10 test episodes
3. Validate topic quality and deduplication
4. Enable feature flag for 10% of podcasts
5. Monitor LLM costs and quality metrics
6. Roll out to 100% after validation

**Phase 2: Script Generation** (Week 3-4):
1. Deploy ScriptGenerationService with feature flag OFF
2. Generate scripts for 5 test episodes
3. Validate script quality, TTS compatibility
4. Manual review of generated scripts
5. Enable feature flag for 10% of episodes
6. Monitor generation duration and costs
7. Roll out to 100% after validation

**Phase 3: Caster Matching** (Week 5):
1. Deploy CasterMatchingService
2. Test personality matching on sample segments
3. Validate caster diversity across episodes
4. Roll out to 100%

### 12.3 Monitoring During Rollout

**Key Metrics**:
- Topic discovery success rate
- Script generation success rate
- TTS validation pass rate
- Average LLM cost per episode
- Script generation duration
- User satisfaction with generated content

**Alerting**:
- Alert if topic discovery fails >5% of attempts
- Alert if script generation duration >5 minutes
- Alert if LLM cost exceeds €1.00 per episode
- Alert if TTS validation fails >10% of scripts

---

## 13. Future Enhancements

### 13.1 Advanced Topic Discovery

**Enhancements**:
- **Semantic Topic Clustering**: Use embeddings (OpenAI, sentence-transformers) for better topic grouping
- **Topic Trending Detection**: Identify emerging topics across multiple episodes
- **User Topic Voting**: Allow listeners to vote on topics for next episode
- **Topic Recommendations**: Suggest topics based on podcast history and listener engagement

### 13.2 Script Quality Improvements

**Enhancements**:
- **Script A/B Testing**: Generate multiple script variations, measure engagement
- **Sentiment Analysis**: Ensure script tone matches podcast personality
- **Factual Accuracy Checks**: Validate script content against article sources
- **Script Templates**: Pre-built templates for different segment types and styles

### 13.3 Caster Personalization

**Enhancements**:
- **Voice Cloning**: Clone real voices for casters (ElevenLabs, VibeVoice)
- **Dynamic Personality**: Adjust personality traits based on topic type
- **Caster Learning**: Improve match scoring based on episode feedback
- **Guest Caster Discovery**: Suggest guest casters based on topic expertise

### 13.4 Workflow Optimizations

**Enhancements**:
- **Parallel Segment Generation**: Generate multiple segments concurrently
- **Script Caching**: Cache common segment patterns (intros, outros)
- **Incremental Generation**: Generate segments as topics are discovered
- **Preview Mode**: Generate script previews before full episode

---

## 14. Success Metrics

### 14.1 Quality Metrics

**Topic Discovery**:
- Topic relevance score: >80% (human evaluation)
- Topic duplication rate: <10%
- Manual topic override rate: <20% (indicates LLM quality)

**Script Generation**:
- Script naturalness score: >75% (human evaluation)
- TTS validation pass rate: >90%
- Script editing rate: <30% (indicates generation quality)
- Factual accuracy: >95% (no hallucinations)

**Caster Matching**:
- Caster role appropriateness: >80%
- Caster diversity across segments: >3 unique casters per episode

### 14.2 Performance Metrics

**Latency**:
- Topic discovery: <30 seconds per episode
- Script generation (all segments): <3 minutes per episode
- Complete workflow (topics + scripts): <4 minutes per episode

**Cost Efficiency**:
- LLM cost per episode: <€0.50
- LLM cost per topic: <€0.02
- LLM cost per segment: <€0.10

### 14.3 Operational Metrics

**Reliability**:
- Topic discovery success rate: >95%
- Script generation success rate: >95%
- Episode workflow completion rate: >90%

**Observability**:
- 100% Langfuse trace coverage for LLM calls
- 100% structured logging for all operations
- <5 second metric publishing latency

---

## 15. Security Considerations

### 15.1 Prompt Injection Prevention

**Risks**:
- Malicious article content could inject prompts to manipulate topic extraction
- Crafted article titles could bypass topic deduplication

**Mitigations**:
- Reuse PromptInjectionValidator from DD-05
- Validate article content before topic discovery
- Sanitize topic titles and descriptions
- Limit article content length in prompts (max 8000 chars)
- Use structured output formats (JSON) for LLM responses

### 15.2 LLM Cost Protection

**Risks**:
- Uncontrolled LLM usage could exceed budget
- Malicious users could trigger excessive generation

**Mitigations**:
- Cost tracking per podcast and episode
- Budget limits with alerts
- Rate limiting on topic/script generation
- Cached responses for common patterns
- Fallback to manual topics if budget exceeded

### 15.3 Content Moderation

**Risks**:
- LLM-generated scripts could contain inappropriate content
- Topics could be offensive or controversial

**Mitigations**:
- Content moderation on generated scripts (future: OpenAI Moderation API)
- Human review for manual topics
- Profanity filter for scripts
- Editorial review before publication (future enhancement)

---

## 16. Documentation

### 16.1 User Documentation

**Topics**:
- Creating manual topics
- Reviewing LLM-generated topics
- Topic approval workflow
- Topic quality guidelines

**Scripts**:
- Reviewing generated scripts
- Editing scripts manually
- Regenerating segments
- Script quality expectations

**Casters**:
- Creating caster profiles
- Setting personality traits
- Voice configuration
- Caster matching preferences

### 16.2 Developer Documentation

**Services**:
- TopicDiscoveryService API reference
- ScriptGenerationService API reference
- CasterMatchingService API reference
- EpisodeWorkflowService orchestration

**Integration**:
- LLM configuration for topic/script generation
- Langfuse trace setup
- Prometheus metrics setup
- Task queue integration

### 16.3 Operations Documentation

**Monitoring**:
- Key metrics and thresholds
- Alert response procedures
- Cost monitoring and budget management
- Performance troubleshooting

**Troubleshooting**:
- Topic discovery failures
- Script generation errors
- TTS validation issues
- LLM provider outages

---

## Appendix A: LLM Prompt Templates

### A.1 Topic Extraction Prompt

```
You are a podcast topic generator. Based on the following news articles, extract a single overarching podcast episode topic.

**Articles**:
[Article 1, 2, 3...]

**Common Topics**: [topic1, topic2, ...]

**Task**: Generate a podcast topic that:
1. Encompasses the main theme across these articles
2. Is specific enough to be interesting
3. Is broad enough for 5-minute discussion
4. Would engage podcast listeners

**Output JSON**:
{
    "topic_title": "Clear, engaging topic title (max 100 chars)",
    "topic_description": "2-3 sentence description of what this topic covers"
}

Respond ONLY with valid JSON.
```

### A.2 Script Generation Prompts

**Intro Segment**:
```
Generate a natural intro segment for this episode.

**Podcast**: [name]
**Episode**: #[number] - [title]
**Casters**: [names]
**Duration**: 30-60 seconds

**Requirements**:
1. Welcome listeners
2. Introduce casters naturally
3. Tease episode content
4. Multi-speaker format

**Output Format**:
CASTER_1: [dialogue]
CASTER_2: [dialogue]

Generate the intro script now.
```

**Topic Segment**:
```
Generate an in-depth topic discussion segment.

**Topic**: [title]
**Description**: [description]
**Casters**: [names with personalities]
**Supporting Articles**: [articles]
**Duration**: 5 minutes

**Requirements**:
1. Deep-dive into topic
2. Multi-speaker discussion
3. Include insights and examples
4. Respect caster personalities

**Output Format**:
CASTER_1: [dialogue]
CASTER_2: [dialogue]

Generate the topic script now.
```

---

## Appendix B: Database Queries

### B.1 Topic Selection Query

```sql
-- Select topics for episode (manual > llm > search priority)
SELECT t.*
FROM topics t
WHERE t.podcast_id = :podcast_id
  AND t.status = 'active'
  AND t.is_used = FALSE
ORDER BY
  CASE
    WHEN t.topic_source = 'manual' THEN 1
    WHEN t.topic_source = 'llm' THEN 2
    WHEN t.topic_source = 'search' THEN 3
    ELSE 4
  END ASC,
  t.created_at DESC
LIMIT :target_count;
```

### B.2 Episode Segments Query

```sql
-- Get all segments for episode ordered by segment_order
SELECT es.*
FROM episode_segments es
WHERE es.episode_id = :episode_id
ORDER BY es.segment_order ASC;
```

### B.3 Caster Match Query

```sql
-- Get active casters for podcast
SELECT c.*
FROM casters c
WHERE c.podcast_id = :podcast_id
  AND c.is_active = TRUE
ORDER BY
  CASE c.role
    WHEN 'host' THEN 1
    WHEN 'cohost' THEN 2
    WHEN 'guest' THEN 3
    WHEN 'narrator' THEN 4
  END ASC;
```

---

**Document Status**: COMPLETE
**Implementation Ready**: YES
**Estimated Implementation Time**: 36 hours

---

**Next Steps**:
1. Review and approve design document
2. Create DD-07 Implementation Prompt (docs/prompts/DD-07-Implementation-Prompt.md)
3. Implement services following TDD methodology
4. Deploy with feature flags
5. Monitor topic quality and script generation costs
