"""
TDD Tests for Article Selection Service

These tests MUST fail initially - they define the expected behavior before implementation.
"""
import pytest
from datetime import datetime, timedelta, timezone
from app.services.article_selection_service import ArticleSelectionService
from app.models import (
    Podcast,
    RSSArticle,
    Episode,
    EpisodeArticle,
    RSSArticleClassification,
    RSSSource
)
from tests.utils.factories import TestDataFactory


class TestArticleSelectionService:
    """Test article selection logic with scoring"""

    @pytest.fixture
    async def selection_service(self, session):
        """Provide selection service instance"""
        return ArticleSelectionService(session)

    @pytest.fixture
    async def podcast(self, session, factory):
        """Create test podcast"""
        return await factory.create_podcast(
            session,
            title="Tech News Daily",
            description="Daily technology news podcast",
            topic_focus="technology,AI,software",
            target_duration_minutes=30
        )

    @pytest.fixture
    async def classified_articles(self, session, podcast, factory):
        """Create classified articles with varying scores and dates"""
        articles = []
        base_date = datetime.now(timezone.utc)

        # Create RSS source first
        source = await factory.create_rss_source(
            session,
            rss_name="Tech Feed",
            feed_url="https://example.com/feed"
        )

        # High relevance, recent articles with diverse topics (should be selected)
        reasoning_snippets = [
            "Article discusses AI and Cloud technologies",
            "Article discusses AI and machine learning advances",
            "Article discusses Security and privacy concerns",
            "Article discusses Cloud infrastructure and DevOps",
            "Article discusses Security threats and mitigation"
        ]

        for i in range(5):
            article = await factory.create_rss_article(
                session,
                source_id=source.rss_id,
                title=f"Recent AI Article {i}",
                url=f"https://example.com/recent{i}",
                published_date=base_date - timedelta(hours=i),
                content="Article content about AI and technology. " * 100
            )

            classification = await factory.create_classification(
                session,
                article=article,
                podcast=podcast,
                is_relevant=True,
                confidence_score=90 + i,
                reasoning_snippet=reasoning_snippets[i]
            )
            articles.append((article, classification))

        # Low relevance articles (should be filtered out)
        for i in range(3):
            article = await factory.create_rss_article(
                session,
                source_id=source.rss_id,
                title=f"Low Relevance {i}",
                url=f"https://example.com/low{i}",
                published_date=base_date - timedelta(hours=i),
                content="Article content. " * 100
            )

            await factory.create_classification(
                session,
                article=article,
                podcast=podcast,
                is_relevant=True,
                confidence_score=50 + i,  # Below 75 threshold
                reasoning_snippet="Article discusses other topics"
            )

        # Old articles (should be deprioritized)
        for i in range(3):
            article = await factory.create_rss_article(
                session,
                source_id=source.rss_id,
                title=f"Old Article {i}",
                url=f"https://example.com/old{i}",
                published_date=base_date - timedelta(days=3 + i),
                content="Article content about security. " * 100
            )

            await factory.create_classification(
                session,
                article=article,
                podcast=podcast,
                is_relevant=True,
                confidence_score=85,
                reasoning_snippet="Article discusses Security topics"
            )

        await session.commit()
        return articles

    @pytest.mark.asyncio
    async def test_select_articles_for_episode_basic(
        self,
        selection_service,
        podcast,
        classified_articles
    ):
        """Test basic article selection returns correct count"""
        selected = await selection_service.select_articles_for_episode(
            podcast_id=podcast.podcast_id,
            target_article_count=5
        )

        assert len(selected) == 5
        assert all(isinstance(a, RSSArticleClassification) for a in selected)

    @pytest.mark.asyncio
    async def test_article_selection_filters_low_confidence(
        self,
        selection_service,
        podcast,
        classified_articles
    ):
        """Test selection filters out low-confidence articles"""
        selected = await selection_service.select_articles_for_episode(
            podcast_id=podcast.podcast_id,
            target_article_count=10,
            min_confidence_score=75
        )

        # Should only get high-confidence articles (90+) and old articles (85)
        # Low confidence (50-53) should be filtered out
        assert all(a.confidence_score >= 75 for a in selected)
        assert len(selected) > 0

    @pytest.mark.asyncio
    async def test_article_selection_prefers_recent(
        self,
        selection_service,
        podcast,
        classified_articles
    ):
        """Test selection prioritizes recent articles via freshness scoring"""
        selected = await selection_service.select_articles_for_episode(
            podcast_id=podcast.podcast_id,
            target_article_count=3,
            min_confidence_score=75
        )

        assert len(selected) >= 3

        # Recent articles should score higher than old articles
        # Check that most selected articles are from recent set
        recent_count = sum(1 for a in selected if a.confidence_score >= 90)
        assert recent_count >= 2, "Should prefer recent high-confidence articles"

    @pytest.mark.asyncio
    async def test_article_selection_diversity_scoring(
        self,
        selection_service,
        podcast,
        classified_articles
    ):
        """Test diversity scoring prefers varied topics"""
        selected = await selection_service.select_articles_for_episode(
            podcast_id=podcast.podcast_id,
            target_article_count=5,
            min_confidence_score=75,
            diversity_weight=0.3
        )

        # Check reasoning diversity - should have mix of different topics
        # Extract keywords from reasoning snippets
        all_keywords = []
        for article in selected:
            if article.reasoning_snippet:
                # Simple keyword extraction from reasoning
                snippet_lower = article.reasoning_snippet.lower()
                if "ai" in snippet_lower or "cloud" in snippet_lower:
                    all_keywords.append("AI/Cloud")
                if "security" in snippet_lower:
                    all_keywords.append("Security")
                if "other" in snippet_lower:
                    all_keywords.append("Other")

        unique_keywords = set(all_keywords)
        assert len(unique_keywords) >= 2, "Should have topic diversity in reasoning"

    @pytest.mark.asyncio
    async def test_article_selection_excludes_already_used(
        self,
        selection_service,
        podcast,
        classified_articles,
        session
    ):
        """Test selection excludes articles already in other episodes"""
        # Create previous episode with 2 articles
        episode1 = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            status="completed"
        )
        session.add(episode1)
        await session.flush()

        # Associate first 2 articles with episode1
        article1_class, article2_class = classified_articles[0][1], classified_articles[1][1]
        session.add(EpisodeArticle(
            episode_id=episode1.episode_id,
            article_id=article1_class.article_id
        ))
        session.add(EpisodeArticle(
            episode_id=episode1.episode_id,
            article_id=article2_class.article_id
        ))
        await session.commit()

        # Select for new episode - should exclude those 2 articles
        selected = await selection_service.select_articles_for_episode(
            podcast_id=podcast.podcast_id,
            target_article_count=5
        )

        selected_ids = [a.article_id for a in selected]
        assert article1_class.article_id not in selected_ids
        assert article2_class.article_id not in selected_ids

    @pytest.mark.asyncio
    async def test_calculate_target_article_count(
        self,
        selection_service,
        podcast
    ):
        """Test duration-based article count calculation"""
        # Average article reading time: 2 minutes
        # 30 minute episode * 0.66 = 20 minutes for news
        # Target: 20 / 2 = 10 articles
        news_duration = int(podcast.target_duration_minutes * 0.66)
        count = selection_service.calculate_target_article_count(
            target_duration_minutes=news_duration,
            avg_article_duration_minutes=2.0
        )

        assert count == 10

    @pytest.mark.asyncio
    async def test_calculate_target_article_count_custom_duration(
        self,
        selection_service
    ):
        """Test article count calculation with custom parameters"""
        count = selection_service.calculate_target_article_count(
            target_duration_minutes=15,
            avg_article_duration_minutes=3.0
        )

        assert count == 5

    @pytest.mark.asyncio
    async def test_selection_with_insufficient_articles(
        self,
        selection_service,
        podcast
    ):
        """Test selection when fewer articles available than requested"""
        selected = await selection_service.select_articles_for_episode(
            podcast_id=podcast.podcast_id,
            target_article_count=100  # Way more than available
        )

        # Should return all available relevant articles
        assert len(selected) < 100
        assert len(selected) >= 0  # Could be 0 if no articles meet criteria

    @pytest.mark.asyncio
    async def test_selection_with_no_articles(
        self,
        selection_service,
        podcast,
        session,
        factory
    ):
        """Test selection when no articles are available"""
        # Create a new podcast with no classified articles
        new_podcast = await factory.create_podcast(
            session,
            title="Empty Podcast",
            description="No articles"
        )

        selected = await selection_service.select_articles_for_episode(
            podcast_id=new_podcast.podcast_id,
            target_article_count=5
        )

        assert selected == []


class TestArticleEpisodeAssociation:
    """Integration tests for article-episode association.

    These tests verify that articles are properly linked to episodes via the
    episode_articles junction table. This is critical for ensuring the News
    segment displays article references in the episode detail UI.

    Bug Context: Episodes 181-183 had 0 articles in episode_articles, causing
    the News segment to not display any sources. These tests ensure the
    association workflow works correctly.
    """

    @pytest.fixture
    async def selection_service(self, session):
        """Provide selection service instance"""
        return ArticleSelectionService(session)

    @pytest.fixture
    async def podcast_with_articles(self, session, factory):
        """Create a podcast with classified articles ready for selection."""
        from datetime import datetime, timedelta, timezone

        # Create podcast with news segment enabled
        podcast = await factory.create_podcast(
            session,
            title="News Test Podcast",
            description="Podcast for testing article association",
            topic_focus="technology,AI",
            target_duration_minutes=30
        )

        # Create RSS source
        source = await factory.create_rss_source(
            session,
            rss_name="Tech News Feed",
            feed_url="https://example.com/tech-feed"
        )

        base_date = datetime.now(timezone.utc)

        # Create 10 classified articles with high confidence
        for i in range(10):
            article = await factory.create_rss_article(
                session,
                source_id=source.rss_id,
                title=f"Tech Article {i}: AI Innovation {i}",
                url=f"https://example.com/article{i}",
                published_date=base_date - timedelta(hours=i),
                content="Technology and AI article content. " * 100
            )

            await factory.create_classification(
                session,
                article=article,
                podcast=podcast,
                is_relevant=True,
                confidence_score=85 + i % 10,  # 85-94 confidence
                reasoning_snippet=f"Article discusses AI and technology topic {i}"
            )

        await session.commit()
        return podcast

    @pytest.mark.asyncio
    async def test_episode_article_association_creates_records(
        self,
        selection_service,
        podcast_with_articles,
        session,
        factory
    ):
        """Test that associating articles creates episode_articles records."""
        # Create an episode
        episode = Episode(
            podcast_id=podcast_with_articles.podcast_id,
            episode_number=1,
            status="pending"
        )
        session.add(episode)
        await session.flush()

        # Select articles for the episode
        selected = await selection_service.select_articles_for_episode(
            podcast_id=podcast_with_articles.podcast_id,
            target_article_count=5
        )

        assert len(selected) == 5

        # Create associations (simulating what EpisodeService.select_and_associate_articles does)
        for article in selected:
            association = EpisodeArticle(
                episode_id=episode.episode_id,
                article_id=article.article_id
            )
            session.add(association)

        await session.commit()

        # Verify associations exist in database
        from sqlalchemy import select, func
        count_query = (
            select(func.count())
            .select_from(EpisodeArticle)
            .where(EpisodeArticle.episode_id == episode.episode_id)
        )
        result = await session.execute(count_query)
        count = result.scalar()

        assert count == 5

    @pytest.mark.asyncio
    async def test_get_episode_articles_returns_associated_articles(
        self,
        selection_service,
        podcast_with_articles,
        session
    ):
        """Test get_episode_articles retrieves articles linked to an episode."""
        # Create an episode
        episode = Episode(
            podcast_id=podcast_with_articles.podcast_id,
            episode_number=1,
            status="completed"
        )
        session.add(episode)
        await session.flush()

        # Select and associate articles
        selected = await selection_service.select_articles_for_episode(
            podcast_id=podcast_with_articles.podcast_id,
            target_article_count=3
        )

        for article in selected:
            association = EpisodeArticle(
                episode_id=episode.episode_id,
                article_id=article.article_id
            )
            session.add(association)

        await session.commit()

        # Use get_episode_articles to retrieve them
        episode_articles = await selection_service.get_episode_articles(
            episode_id=episode.episode_id
        )

        assert len(episode_articles) == 3
        # Verify article IDs match
        selected_ids = {a.article_id for a in selected}
        returned_ids = {a.article_id for a in episode_articles}
        assert selected_ids == returned_ids

    @pytest.mark.asyncio
    async def test_multiple_episodes_get_unique_articles(
        self,
        selection_service,
        podcast_with_articles,
        session
    ):
        """Test that multiple episodes select different articles (no overlap)."""
        # Create first episode and associate articles
        episode1 = Episode(
            podcast_id=podcast_with_articles.podcast_id,
            episode_number=1,
            status="completed"
        )
        session.add(episode1)
        await session.flush()

        selected1 = await selection_service.select_articles_for_episode(
            podcast_id=podcast_with_articles.podcast_id,
            target_article_count=5
        )

        for article in selected1:
            session.add(EpisodeArticle(
                episode_id=episode1.episode_id,
                article_id=article.article_id
            ))
        await session.commit()

        # Create second episode and associate articles
        episode2 = Episode(
            podcast_id=podcast_with_articles.podcast_id,
            episode_number=2,
            status="completed"
        )
        session.add(episode2)
        await session.flush()

        selected2 = await selection_service.select_articles_for_episode(
            podcast_id=podcast_with_articles.podcast_id,
            target_article_count=5
        )

        for article in selected2:
            session.add(EpisodeArticle(
                episode_id=episode2.episode_id,
                article_id=article.article_id
            ))
        await session.commit()

        # Verify no overlap between episode articles
        episode1_ids = {a.article_id for a in selected1}
        episode2_ids = {a.article_id for a in selected2}

        assert episode1_ids.isdisjoint(episode2_ids), \
            "Episodes should not share articles"

    @pytest.mark.asyncio
    async def test_association_survives_session_commit(
        self,
        selection_service,
        podcast_with_articles,
        session,
        factory
    ):
        """Test that episode-article associations persist after session commit."""
        # Create episode
        episode = Episode(
            podcast_id=podcast_with_articles.podcast_id,
            episode_number=1,
            status="pending"
        )
        session.add(episode)
        await session.flush()
        episode_id = episode.episode_id

        # Select and associate articles
        selected = await selection_service.select_articles_for_episode(
            podcast_id=podcast_with_articles.podcast_id,
            target_article_count=7
        )

        article_ids = []
        for article in selected:
            session.add(EpisodeArticle(
                episode_id=episode_id,
                article_id=article.article_id
            ))
            article_ids.append(article.article_id)

        await session.commit()

        # Clear session cache and re-query
        session.expire_all()

        # Retrieve articles using fresh query
        from sqlalchemy import select
        query = (
            select(EpisodeArticle.article_id)
            .where(EpisodeArticle.episode_id == episode_id)
        )
        result = await session.execute(query)
        persisted_ids = [row[0] for row in result.all()]

        assert len(persisted_ids) == len(article_ids)
        assert set(persisted_ids) == set(article_ids)

    @pytest.mark.asyncio
    async def test_news_segment_article_count_calculation(
        self,
        selection_service
    ):
        """Test article count calculation based on news segment duration."""
        # 14 minutes news segment at 2 min per article = 7 articles
        count = selection_service.calculate_target_article_count(
            target_duration_minutes=14,
            avg_article_duration_minutes=2.0
        )
        assert count == 7

        # 10 minutes news segment at 2 min per article = 5 articles
        count = selection_service.calculate_target_article_count(
            target_duration_minutes=10,
            avg_article_duration_minutes=2.0
        )
        assert count == 5

        # Edge case: 0 minutes should return minimum of 1
        count = selection_service.calculate_target_article_count(
            target_duration_minutes=0,
            avg_article_duration_minutes=2.0
        )
        assert count == 1
