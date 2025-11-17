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


class TestArticleSelectionService:
    """Test article selection logic with scoring"""

    @pytest.fixture
    async def selection_service(self, db_session):
        """Provide selection service instance"""
        return ArticleSelectionService(db_session)

    @pytest.fixture
    async def podcast(self, db_session):
        """Create test podcast"""
        # Create user first
        from app.models.user import User
        from app.auth.password import hash_password

        user = User(
            email="testuser@example.com",
            hashed_password=hash_password("TestPass123!"),
            first_name="Test",
            last_name="User",
            is_active=True,
            is_verified=True
        )
        db_session.add(user)
        await db_session.flush()

        podcast = Podcast(
            user_id=user.user_id,
            title="Tech News Daily",
            description="Daily technology news podcast",
            topic_focus="technology,AI,software",
            target_duration_minutes=30,
            language_code="en"
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)
        return podcast

    @pytest.fixture
    async def classified_articles(self, db_session, podcast):
        """Create classified articles with varying scores and dates"""
        articles = []
        base_date = datetime.now(timezone.utc)

        # Create RSS source first
        source = RSSSource(
            rss_name="Tech Feed",
            feed_url="https://example.com/feed",
            rss_areas=["technology"],
            is_active=True
        )
        db_session.add(source)
        await db_session.flush()

        # High relevance, recent articles with diverse topics (should be selected)
        reasoning_snippets = [
            "Article discusses AI and Cloud technologies",
            "Article discusses AI and machine learning advances",
            "Article discusses Security and privacy concerns",
            "Article discusses Cloud infrastructure and DevOps",
            "Article discusses Security threats and mitigation"
        ]

        for i in range(5):
            article = RSSArticle(
                source_id=source.rss_id,
                title=f"Recent AI Article {i}",
                url=f"https://example.com/recent{i}",
                published_date=base_date - timedelta(hours=i),
                content="Article content about AI and technology. " * 100
            )
            db_session.add(article)
            await db_session.flush()

            classification = RSSArticleClassification(
                article_id=article.article_id,
                podcast_id=podcast.podcast_id,
                is_relevant=True,
                confidence_score=90 + i,
                reasoning_snippet=reasoning_snippets[i],
                status="completed"
            )
            db_session.add(classification)
            articles.append((article, classification))

        # Low relevance articles (should be filtered out)
        for i in range(3):
            article = RSSArticle(
                source_id=source.rss_id,
                title=f"Low Relevance {i}",
                url=f"https://example.com/low{i}",
                published_date=base_date - timedelta(hours=i),
                content="Article content. " * 100
            )
            db_session.add(article)
            await db_session.flush()

            classification = RSSArticleClassification(
                article_id=article.article_id,
                podcast_id=podcast.podcast_id,
                is_relevant=True,
                confidence_score=50 + i,  # Below 75 threshold
                reasoning_snippet="Article discusses other topics",
                status="completed"
            )
            db_session.add(classification)

        # Old articles (should be deprioritized)
        for i in range(3):
            article = RSSArticle(
                source_id=source.rss_id,
                title=f"Old Article {i}",
                url=f"https://example.com/old{i}",
                published_date=base_date - timedelta(days=3 + i),
                content="Article content about security. " * 100
            )
            db_session.add(article)
            await db_session.flush()

            classification = RSSArticleClassification(
                article_id=article.article_id,
                podcast_id=podcast.podcast_id,
                is_relevant=True,
                confidence_score=85,
                reasoning_snippet="Article discusses Security topics",
                status="completed"
            )
            db_session.add(classification)

        await db_session.commit()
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
        db_session
    ):
        """Test selection excludes articles already in other episodes"""
        # Create previous episode with 2 articles
        episode1 = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            status="completed"
        )
        db_session.add(episode1)
        await db_session.flush()

        # Associate first 2 articles with episode1
        article1_class, article2_class = classified_articles[0][1], classified_articles[1][1]
        db_session.add(EpisodeArticle(
            episode_id=episode1.episode_id,
            article_id=article1_class.article_id
        ))
        db_session.add(EpisodeArticle(
            episode_id=episode1.episode_id,
            article_id=article2_class.article_id
        ))
        await db_session.commit()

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
        db_session
    ):
        """Test selection when no articles are available"""
        # Create user
        from app.models.user import User
        from app.auth.password import hash_password

        user = User(
            email="empty@example.com",
            hashed_password=hash_password("TestPass123!"),
            first_name="Empty",
            last_name="User",
            is_active=True,
            is_verified=True
        )
        db_session.add(user)
        await db_session.flush()

        # Create a new podcast with no classified articles
        new_podcast = Podcast(
            user_id=user.user_id,
            title="Empty Podcast",
            description="No articles",
            language_code="en"
        )
        db_session.add(new_podcast)
        await db_session.commit()

        selected = await selection_service.select_articles_for_episode(
            podcast_id=new_podcast.podcast_id,
            target_article_count=5
        )

        assert selected == []
