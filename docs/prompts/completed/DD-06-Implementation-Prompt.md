# DD-06 Implementation Prompt: Episode State & Article Selection

## Context

You are an AI developer implementing the **Episode State Management & Article Selection System** for PodForger. This system manages episode lifecycle through an 11-state state machine and selects high-quality articles using composite scoring (relevance + freshness + diversity).

## Required Reading (READ THESE FIRST)

1. **Project Instructions**: `CLAUDE.md`
2. **Database Schema**: `docs/db_datamodel.md` (episodes, episode_articles tables)
3. **Design Document**: `docs/design/DD-06-Episode-State-Article-Selection.md` (2019 lines)
4. **Related**: DD-05 (Classification), DD-03 (Task Queue)

## Your Task

Implement episode state management and article selection with:

1. **Episode State Machine** (11 states with transition validation)
2. **Article Selection Service** (composite scoring algorithm)
3. **Episode Service** (lifecycle management)
4. **Episode-Article Association** (junction table)
5. **Task Queue Integration** (automatic state transitions)

## Implementation Order

### Phase 1: Database Migration (2 hours)

**Create episode_articles junction table**:

```python
# database/migrations/versions/XXXX_create_episode_articles.py
def upgrade():
    op.create_table(
        'episode_articles',
        sa.Column('episode_id', sa.Integer(), nullable=False),
        sa.Column('article_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['episode_id'], ['episodes.episode_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['article_id'], ['rss_articles.article_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('episode_id', 'article_id')
    )
    op.create_index('idx_episode_articles_article_id', 'episode_articles', ['article_id'])
```

Test migration:
```bash
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

### Phase 2: TDD - Write Tests FIRST (4 hours)

Write comprehensive tests:
- State machine tests (12 tests) - transitions, validation, terminal states
- Article selection tests (10 tests) - scoring, filtering, diversity, deduplication
- Episode service tests (8 tests) - creation, state transitions, article association

**All must FAIL initially**

### Phase 3: Episode State Machine (4 hours)

**File**: `backend/services/episode_state_machine.py`

```python
from enum import Enum
from typing import Dict, List, Set

class EpisodeStatus(str, Enum):
    PENDING = "pending"
    GENERATING_CONTENT = "generating_content"
    GENERATING_TOPICS = "generating_topics"
    WRITING_SCRIPT = "writing_script"
    GENERATING_AUDIO = "generating_audio"
    PROCESSING_AUDIO = "processing_audio"
    CONCATENATING_AUDIO = "concatenating_audio"
    COMPLETED = "completed"
    FAILED = "failed"

class InvalidTransitionError(Exception):
    pass

class EpisodeStateMachine:
    TRANSITIONS: Dict[EpisodeStatus, Set[EpisodeStatus]] = {
        EpisodeStatus.PENDING: {
            EpisodeStatus.GENERATING_CONTENT,
            EpisodeStatus.FAILED
        },
        EpisodeStatus.GENERATING_CONTENT: {
            EpisodeStatus.GENERATING_TOPICS,
            EpisodeStatus.FAILED
        },
        # ... all other transitions from DD-06 Section 5.1
        EpisodeStatus.COMPLETED: set(),  # Terminal
        EpisodeStatus.FAILED: set()  # Terminal
    }

    def can_transition(self, current: str, new: str) -> bool:
        try:
            curr_enum = EpisodeStatus(current)
            new_enum = EpisodeStatus(new)
        except ValueError:
            return False

        allowed = self.TRANSITIONS.get(curr_enum, set())
        return new_enum in allowed

    def transition(self, current: str, new: str) -> str:
        if not self.can_transition(current, new):
            raise InvalidTransitionError(
                f"Invalid transition: {current} → {new}"
            )
        return new

    def get_allowed_transitions(self, current: str) -> List[str]:
        try:
            curr_enum = EpisodeStatus(current)
        except ValueError:
            return []

        allowed = self.TRANSITIONS.get(curr_enum, set())
        return [s.value for s in allowed]

    def is_terminal_state(self, state: str) -> bool:
        return state in [EpisodeStatus.COMPLETED.value, EpisodeStatus.FAILED.value]
```

**Validation**: State machine tests should pass

### Phase 4: Article Selection Service (6 hours)

**File**: `backend/services/article_selection_service.py`

```python
from sqlalchemy import select, and_, not_, exists
from backend.models import ClassifiedArticle, RSSArticle, EpisodeArticle

class ArticleSelectionService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def select_articles_for_episode(
        self,
        podcast_id: int,
        target_article_count: int,
        min_confidence_score: int = 75,
        max_age_days: int = 7,
        diversity_weight: float = 0.2
    ) -> List[ClassifiedArticle]:
        """
        Select articles with composite scoring
        
        Scoring:
            composite = (relevance + freshness) * (1 - diversity_weight) +
                        diversity * diversity_weight
            
            relevance = confidence_score (0-100)
            freshness = 100 - (age_hours / max_age_hours * 100)
            diversity = unique_topics / total_topics * 100
        """
        cutoff_date = datetime.utcnow() - timedelta(days=max_age_days)

        # Get candidates excluding already used articles
        query = (
            select(ClassifiedArticle)
            .join(RSSArticle, ClassifiedArticle.article_id == RSSArticle.article_id)
            .where(
                and_(
                    ClassifiedArticle.podcast_id == podcast_id,
                    ClassifiedArticle.is_relevant == True,
                    ClassifiedArticle.confidence_score >= min_confidence_score,
                    ClassifiedArticle.status == "completed",
                    RSSArticle.published_date >= cutoff_date,
                    # Exclude already used
                    not_(
                        exists(
                            select(1).where(
                                EpisodeArticle.article_id == ClassifiedArticle.article_id
                            )
                        )
                    )
                )
            )
            .order_by(RSSArticle.published_date.desc())
            .limit(target_article_count * 2)
        )

        result = await self.session.execute(query)
        candidates = list(result.scalars().all())

        if not candidates:
            logger.warning("no_articles_available", podcast_id=podcast_id)
            return []

        # Score articles
        scored = []
        for article in candidates:
            score = await self._calculate_score(
                article,
                max_age_days,
                diversity_weight,
                selected_topics=set()
            )
            scored.append((article, score))

        # Sort and select top N
        scored.sort(key=lambda x: x[1], reverse=True)
        selected = [article for article, _ in scored[:target_article_count]]

        logger.info(
            "articles_selected",
            podcast_id=podcast_id,
            count=len(selected)
        )

        return selected

    async def _calculate_score(
        self,
        article: ClassifiedArticle,
        max_age_days: int,
        diversity_weight: float,
        selected_topics: set
    ) -> float:
        """Calculate composite score"""
        # Relevance
        relevance_score = article.confidence_score or 0

        # Freshness
        article_obj = await self.session.get(RSSArticle, article.article_id)
        age_hours = (datetime.utcnow() - article_obj.published_date).total_seconds() / 3600
        max_age_hours = max_age_days * 24
        freshness_score = max(0, 100 - (age_hours / max_age_hours * 100))

        # Diversity
        diversity_score = 0
        if article.extracted_topics:
            unique = set(article.extracted_topics) - selected_topics
            diversity_score = (len(unique) / len(article.extracted_topics)) * 100

        # Composite
        composite = (
            (relevance_score + freshness_score) * (1 - diversity_weight) +
            diversity_score * diversity_weight
        )

        return composite

    def calculate_target_article_count(
        self,
        target_duration_minutes: int,
        avg_article_duration_minutes: float = 2.0
    ) -> int:
        """Calculate article count from duration"""
        count = int(target_duration_minutes / avg_article_duration_minutes)
        return max(1, count)
```

**Validation**: Article selection tests should pass

### Phase 5: Episode Service (4 hours)

**File**: `backend/services/episode_service.py`

```python
from backend.models import Episode, EpisodeArticle
from backend.services.episode_state_machine import EpisodeStateMachine, InvalidTransitionError
from backend.services.article_selection_service import ArticleSelectionService

class EpisodeService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.state_machine = EpisodeStateMachine()
        self.selection_service = ArticleSelectionService(session)

    async def create_episode(
        self,
        podcast_id: int,
        title: Optional[str] = None
    ) -> Episode:
        """Create episode in pending state"""
        # Get next episode number
        last_episode = await self.session.execute(
            select(Episode)
            .where(Episode.podcast_id == podcast_id)
            .order_by(Episode.episode_number.desc())
            .limit(1)
        )
        last = last_episode.scalar_one_or_none()
        next_number = (last.episode_number + 1) if last else 1

        episode = Episode(
            podcast_id=podcast_id,
            episode_number=next_number,
            title=title,
            status="pending"
        )

        self.session.add(episode)
        await self.session.commit()
        await self.session.refresh(episode)

        logger.info("episode_created", episode_id=episode.episode_id)
        return episode

    async def transition_state(self, episode_id: int, new_state: str) -> Episode:
        """Transition with validation"""
        episode = await self.session.get(Episode, episode_id)
        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        # Validate transition
        self.state_machine.transition(episode.status, new_state)

        # Update episode
        episode.status = new_state
        episode.updated_at = datetime.utcnow()

        if new_state == "completed":
            episode.completed_date = datetime.utcnow()

        await self.session.commit()
        return episode

    async def select_and_associate_articles(
        self,
        episode_id: int,
        target_count: Optional[int] = None
    ) -> Dict[str, Any]:
        """Select and link articles to episode"""
        episode = await self.session.get(Episode, episode_id)
        podcast = await self.session.get(Podcast, episode.podcast_id)

        # Calculate target
        if target_count is None:
            target_count = self.selection_service.calculate_target_article_count(
                podcast.news_segment_minutes or 20
            )

        # Select articles
        selected = await self.selection_service.select_articles_for_episode(
            podcast_id=podcast.podcast_id,
            target_article_count=target_count
        )

        # Associate
        for article in selected:
            assoc = EpisodeArticle(
                episode_id=episode_id,
                article_id=article.article_id
            )
            self.session.add(assoc)

        await self.session.commit()

        return {
            "selected_count": len(selected),
            "article_ids": [a.article_id for a in selected]
        }
```

**Validation**: Episode service tests should pass

### Phase 6: SQLAlchemy Model (1 hour)

**File**: `backend/models/episode_article.py`

```python
from sqlalchemy import Column, Integer, ForeignKey, TIMESTAMP, func
from backend.database import Base

class EpisodeArticle(Base):
    __tablename__ = "episode_articles"

    episode_id = Column(Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), primary_key=True)
    article_id = Column(Integer, ForeignKey("rss_articles.article_id", ondelete="CASCADE"), primary_key=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
```

### Phase 7: Task Integration (3 hours)

**File**: `backend/tasks/episode_tasks.py`

```python
from backend.tasks.registry import register_task

@register_task("select_episode_articles")
async def execute_select_episode_articles(payload: dict):
    episode_id = payload["episode_id"]
    
    async with async_session_maker() as session:
        service = EpisodeService(session)
        
        # Transition to generating_content
        await service.transition_state(episode_id, "generating_content")
        
        # Select articles
        await service.select_and_associate_articles(episode_id)
        
        # Transition to generating_topics
        await service.transition_state(episode_id, "generating_topics")
```

### Phase 8: Testing (4 hours)

Test all components:
- State machine transitions
- Article selection scoring
- Episode lifecycle
- CASCADE deletes
- Concurrent operations

Verify 80%+ coverage

### Phase 9: Observability (2 hours)

Add metrics:
- Episode state distribution
- State transition counts
- Article selection counts
- Selection score distribution
- Invalid transition attempts

## Success Criteria

- [ ] State machine with 11 states working
- [ ] Invalid transitions raise error
- [ ] Article selection with composite scoring
- [ ] Deduplication working
- [ ] Episode-article association tracked
- [ ] Task integration operational
- [ ] All tests passing (80%+ coverage)
- [ ] episode_articles migration applied

## Time Estimates

**Total**: 28 hours

```bash
cat docs/design/DD-06-Episode-State-Article-Selection.md
# Create migration
alembic revision --autogenerate -m "add episode_articles"
```

Remember: **State machine integrity is critical** - validate all transitions!
