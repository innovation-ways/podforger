"""
Unit tests for LLM configuration and classification models.

Tests LLM configurations, classification jobs, and article classifications.
"""

import pytest
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone


@pytest.mark.asyncio
class TestLLMConfigurationModel:
    """Test LLMConfiguration model functionality."""


    @pytest.fixture
    async def test_user(self, session):
        """Create a test user for podcast ownership."""
        from app.models.user import User

        user = User(
            email="test@example.com",
            hashed_password="hashed",
            first_name="Test",
            last_name="User",
            is_active=True
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    async def test_llm_config_creation(self, session, test_user):
        """Test creating LLM configuration."""
        from app.models.llm import LLMConfiguration

        config = LLMConfiguration(
            config_name="Ollama Llama3",
            provider_name="ollama",
            model_name="llama3.1:8b",
            usage_context="classification",
            temperature=0.3,
            max_tokens=2500
        )
        session.add(config)
        await session.commit()
        await session.refresh(config)

        assert config.llm_config_id is not None
        assert config.config_name == "Ollama Llama3"
        assert config.provider_name == "ollama"
        assert config.model_name == "llama3.1:8b"
        assert config.usage_context == "classification"
        assert config.temperature == 0.3
        assert config.is_active is True  # Default

    async def test_llm_config_name_unique(self, session, test_user):
        """Test config name must be unique."""
        from app.models.llm import LLMConfiguration

        config1 = LLMConfiguration(
            config_name="Test Config",
            provider_name="ollama",
            model_name="test"
        )
        session.add(config1)
        await session.commit()

        config2 = LLMConfiguration(
            config_name="Test Config",  # Duplicate
            provider_name="openai",
            model_name="gpt-4"
        )
        session.add(config2)

        with pytest.raises(IntegrityError):
            await session.commit()

    async def test_llm_config_with_costs(self, session, test_user):
        """Test LLM config with cost tracking."""
        from app.models.llm import LLMConfiguration

        config = LLMConfiguration(
            config_name="OpenAI GPT-4",
            provider_name="openai",
            model_name="gpt-4-turbo",
            usage_context="script_generation",
            cost_per_1k_input_tokens=0.01,
            cost_per_1k_output_tokens=0.03
        )
        session.add(config)
        await session.commit()
        await session.refresh(config)

        assert config.cost_per_1k_input_tokens == 0.01
        assert config.cost_per_1k_output_tokens == 0.03

    async def test_llm_config_priority(self, session, test_user):
        """Test LLM config priority for fallback chain."""
        from app.models.llm import LLMConfiguration

        config = LLMConfiguration(
            config_name="Primary Ollama",
            provider_name="ollama",
            model_name="llama3.1",
            usage_context="classification",
            priority=1  # Highest priority
        )
        session.add(config)
        await session.commit()
        await session.refresh(config)

        assert config.priority == 1


@pytest.mark.asyncio
class TestClassificationJobModel:
    """Test ClassificationJob model functionality."""

    async def test_classification_job_creation(self, session, test_user):
        """Test creating classification job."""
        from app.models.podcast import Podcast
        from app.models.llm import LLMConfiguration
        from app.models.classification import ClassificationJob

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        llm_config = LLMConfiguration(
            config_name="Test Config",
            provider_name="ollama",
            model_name="llama3.1"
        )
        session.add(llm_config)
        await session.commit()
        await session.refresh(llm_config)

        job = ClassificationJob(
            podcast_id=podcast.podcast_id,
            llm_config_id=llm_config.llm_config_id,
            job_type="scheduled",
            status="pending"
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        assert job.job_id is not None
        assert job.podcast_id == podcast.podcast_id
        assert job.status == "pending"
        assert job.total_articles == 0  # Default

    async def test_classification_job_with_results(self, session, test_user):
        """Test classification job with completion results."""
        from app.models.podcast import Podcast
        from app.models.llm import LLMConfiguration
        from app.models.classification import ClassificationJob

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        llm_config = LLMConfiguration(
            config_name="Test",
            provider_name="ollama",
            model_name="test"
        )
        session.add(llm_config)
        await session.commit()
        await session.refresh(llm_config)

        job = ClassificationJob(
            podcast_id=podcast.podcast_id,
            llm_config_id=llm_config.llm_config_id,
            job_type="manual",
            status="completed",
            total_articles=100,
            articles_processed=100,
            articles_classified_relevant=35,
            articles_failed=0,
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc)
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        assert job.total_articles == 100
        assert job.articles_classified_relevant == 35
        assert job.status == "completed"


@pytest.mark.asyncio
class TestRSSArticleClassificationModel:
    """Test RSSArticleClassification model functionality."""

    async def test_classification_creation(self, session, test_user):
        """Test creating article classification."""
        from app.models.podcast import Podcast
        from app.models.rss import RSSSource, RSSArticle
        from app.models.llm import LLMConfiguration
        from app.models.classification import RSSArticleClassification

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        source = RSSSource(rss_name="Test", feed_url="https://test.com/feed/")
        session.add(source)
        await session.commit()
        await session.refresh(source)

        article = RSSArticle(
            source_id=source.rss_id,
            title="Test Article",
            url="https://test.com/article",
            published_date=datetime.now(timezone.utc)
        )
        session.add(article)
        await session.commit()
        await session.refresh(article)

        llm_config = LLMConfiguration(
            config_name="Test",
            provider_name="ollama",
            model_name="test"
        )
        session.add(llm_config)
        await session.commit()
        await session.refresh(llm_config)

        classification = RSSArticleClassification(
            article_id=article.article_id,
            podcast_id=podcast.podcast_id,
            llm_config_id=llm_config.llm_config_id,
            status="completed",
            is_relevant=True,
            confidence_score=85
        )
        session.add(classification)
        await session.commit()
        await session.refresh(classification)

        assert classification.classification_id is not None
        assert classification.is_relevant is True
        assert classification.confidence_score == 85

    async def test_classification_unique_per_article_podcast(self, session, test_user):
        """Test classification is unique per article-podcast pair."""
        from app.models.podcast import Podcast
        from app.models.rss import RSSSource, RSSArticle
        from app.models.llm import LLMConfiguration
        from app.models.classification import RSSArticleClassification

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        source = RSSSource(rss_name="Test", feed_url="https://test.com/feed/")
        session.add(source)
        await session.commit()
        await session.refresh(source)

        article = RSSArticle(
            source_id=source.rss_id,
            title="Test",
            url="https://test.com/1",
            published_date=datetime.now(timezone.utc)
        )
        session.add(article)
        await session.commit()
        await session.refresh(article)

        llm_config = LLMConfiguration(
            config_name="Test",
            provider_name="ollama",
            model_name="test"
        )
        session.add(llm_config)
        await session.commit()
        await session.refresh(llm_config)

        # First classification
        classification1 = RSSArticleClassification(
            article_id=article.article_id,
            podcast_id=podcast.podcast_id,
            llm_config_id=llm_config.llm_config_id,
            status="completed",
            is_relevant=True,
            confidence_score=80
        )
        session.add(classification1)
        await session.commit()

        # Try duplicate
        classification2 = RSSArticleClassification(
            article_id=article.article_id,
            podcast_id=podcast.podcast_id,  # Same pair
            llm_config_id=llm_config.llm_config_id,
            status="completed",
            is_relevant=False,
            confidence_score=20
        )
        session.add(classification2)

        with pytest.raises(IntegrityError):
            await session.commit()
