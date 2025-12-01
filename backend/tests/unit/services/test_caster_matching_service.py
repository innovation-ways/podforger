"""Unit tests for CasterMatchingService.

Tests personality-based role assignment for multi-speaker dynamics.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.services.caster_matching_service import CasterMatchingService
from app.models.caster import Caster, CasterRole
from app.models.topic import Topic
from app.models.episode import SegmentType


class TestCasterMatchingService:
    """Tests for CasterMatchingService."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def mock_host_caster(self):
        """Create mock host caster."""
        caster = MagicMock(spec=Caster)
        caster.caster_id = 1
        caster.caster_name = "Host Alex"
        caster.role = CasterRole.HOST
        caster.is_active = True
        caster.personality_traits = '{"traits": ["enthusiastic", "analytical"]}'
        caster.personality_traits_dict = {"traits": ["enthusiastic", "analytical"]}
        return caster

    @pytest.fixture
    def mock_guest_caster(self):
        """Create mock guest caster."""
        caster = MagicMock(spec=Caster)
        caster.caster_id = 2
        caster.caster_name = "Guest Bailey"
        caster.role = CasterRole.GUEST
        caster.is_active = True
        caster.personality_traits = '{"traits": ["technical", "knowledgeable"]}'
        caster.personality_traits_dict = {"traits": ["technical", "knowledgeable"]}
        return caster

    @pytest.fixture
    def mock_topic(self):
        """Create mock Topic."""
        topic = MagicMock(spec=Topic)
        topic.topic_id = 1
        topic.topic_title = "Technical Architecture Deep Dive"
        return topic

    @pytest.fixture
    def service(self, mock_session):
        """Create CasterMatchingService instance."""
        return CasterMatchingService(mock_session)

    @pytest.mark.asyncio
    async def test_match_casters_to_segment_returns_empty_when_no_casters(
        self, service, mock_session
    ):
        """Test match_casters_to_segment returns empty list when no active casters."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.NEWS,
        )

        # Assert
        assert result == []

    @pytest.mark.asyncio
    async def test_match_casters_to_intro_returns_all_casters(
        self, service, mock_session, mock_host_caster, mock_guest_caster
    ):
        """Test match_casters_to_segment returns all casters for intro."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [
            mock_host_caster,
            mock_guest_caster,
        ]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.INTRO,
        )

        # Assert - should return all casters for intro
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_match_casters_to_outro_returns_all_casters(
        self, service, mock_session, mock_host_caster, mock_guest_caster
    ):
        """Test match_casters_to_segment returns all casters for outro."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [
            mock_host_caster,
            mock_guest_caster,
        ]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.OUTRO,
        )

        # Assert - should return all casters for outro
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_match_casters_to_main_transition_prefers_host(
        self, service, mock_session, mock_host_caster, mock_guest_caster
    ):
        """Test match_casters_to_segment prefers host for main transition."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [
            mock_guest_caster,
            mock_host_caster,
        ]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.MAIN_TRANSITION,
        )

        # Assert - should return only host for transitions
        assert len(result) == 1
        assert result[0].role == CasterRole.HOST

    @pytest.mark.asyncio
    async def test_match_casters_to_quick_transition_prefers_host(
        self, service, mock_session, mock_host_caster, mock_guest_caster
    ):
        """Test match_casters_to_segment prefers host for quick transition."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [
            mock_guest_caster,
            mock_host_caster,
        ]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.QUICK_TRANSITION,
        )

        # Assert - should return only host for transitions
        assert len(result) == 1
        assert result[0].role == CasterRole.HOST

    @pytest.mark.asyncio
    async def test_match_casters_to_transition_falls_back_to_guest_when_no_host(
        self, service, mock_session, mock_guest_caster
    ):
        """Test match_casters_to_segment falls back to guest when no host."""
        # Arrange - only guest caster available
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_guest_caster]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.MAIN_TRANSITION,
        )

        # Assert - should return guest as fallback
        assert len(result) == 1
        assert result[0].role == CasterRole.GUEST

    @pytest.mark.asyncio
    async def test_match_casters_to_news_returns_multiple_for_dialogue(
        self, service, mock_session, mock_host_caster, mock_guest_caster
    ):
        """Test match_casters_to_segment returns 2+ casters for news dialogue."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [
            mock_host_caster,
            mock_guest_caster,
        ]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.NEWS,
        )

        # Assert - should return at least 2 for dialogue
        assert len(result) >= 2

    @pytest.mark.asyncio
    async def test_match_casters_to_topic_returns_multiple_for_dialogue(
        self, service, mock_session, mock_host_caster, mock_guest_caster
    ):
        """Test match_casters_to_segment returns 2+ casters for topic dialogue."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [
            mock_host_caster,
            mock_guest_caster,
        ]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.TOPIC,
        )

        # Assert - should return at least 2 for dialogue
        assert len(result) >= 2

    @pytest.mark.asyncio
    async def test_match_casters_handles_single_caster_for_content(
        self, service, mock_session, mock_host_caster
    ):
        """Test match_casters_to_segment handles single caster for content segments."""
        # Arrange - only one caster available
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_host_caster]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.NEWS,
        )

        # Assert - should return the single caster
        assert len(result) == 1
        assert result[0] == mock_host_caster

    @pytest.mark.asyncio
    async def test_score_caster_for_intro_prefers_host(
        self, service, mock_host_caster, mock_guest_caster
    ):
        """Test _score_caster_for_segment gives higher score to host for intro."""
        # Act
        host_score = await service._score_caster_for_segment(
            mock_host_caster, SegmentType.INTRO, None
        )
        guest_score = await service._score_caster_for_segment(
            mock_guest_caster, SegmentType.INTRO, None
        )

        # Assert - host should score higher
        assert host_score > guest_score

    @pytest.mark.asyncio
    async def test_score_caster_for_transition_prefers_host(
        self, service, mock_host_caster, mock_guest_caster
    ):
        """Test _score_caster_for_segment gives higher score to host for transitions."""
        # Act
        host_score = await service._score_caster_for_segment(
            mock_host_caster, SegmentType.MAIN_TRANSITION, None
        )
        guest_score = await service._score_caster_for_segment(
            mock_guest_caster, SegmentType.MAIN_TRANSITION, None
        )

        # Assert - host should score higher for transitions
        assert host_score > guest_score

    @pytest.mark.asyncio
    async def test_score_caster_for_technical_topic_prefers_analytical(
        self, service, mock_topic
    ):
        """Test _score_caster_for_segment prefers analytical casters for technical topics."""
        # Arrange
        analytical_caster = MagicMock(spec=Caster)
        analytical_caster.role = CasterRole.GUEST
        analytical_caster.personality_traits_dict = {"traits": ["analytical", "technical"]}

        general_caster = MagicMock(spec=Caster)
        general_caster.role = CasterRole.GUEST
        general_caster.personality_traits_dict = {"traits": ["friendly", "casual"]}

        # Act
        analytical_score = await service._score_caster_for_segment(
            analytical_caster, SegmentType.TOPIC, mock_topic
        )
        general_score = await service._score_caster_for_segment(
            general_caster, SegmentType.TOPIC, mock_topic
        )

        # Assert - analytical caster should score higher for technical topic
        assert analytical_score > general_score

    @pytest.mark.asyncio
    async def test_score_caster_for_business_topic(self, service):
        """Test _score_caster_for_segment handles business topics."""
        # Arrange
        business_topic = MagicMock(spec=Topic)
        business_topic.topic_title = "Market Strategy Analysis"

        knowledgeable_caster = MagicMock(spec=Caster)
        knowledgeable_caster.role = CasterRole.GUEST
        knowledgeable_caster.personality_traits_dict = {"traits": ["knowledgeable", "analytical"]}

        # Act
        score = await service._score_caster_for_segment(
            knowledgeable_caster, SegmentType.TOPIC, business_topic
        )

        # Assert - should get bonus for knowledgeable trait on business topic
        assert score > 0.5  # Base score

    @pytest.mark.asyncio
    async def test_score_caster_enthusiasm_bonus(self, service):
        """Test _score_caster_for_segment gives bonus for enthusiasm."""
        # Arrange
        topic = MagicMock(spec=Topic)
        topic.topic_title = "General Discussion"

        enthusiastic_caster = MagicMock(spec=Caster)
        enthusiastic_caster.role = CasterRole.GUEST
        enthusiastic_caster.personality_traits_dict = {"traits": ["enthusiastic"]}

        neutral_caster = MagicMock(spec=Caster)
        neutral_caster.role = CasterRole.GUEST
        neutral_caster.personality_traits_dict = {"traits": []}

        # Act
        enthusiastic_score = await service._score_caster_for_segment(
            enthusiastic_caster, SegmentType.TOPIC, topic
        )
        neutral_score = await service._score_caster_for_segment(
            neutral_caster, SegmentType.TOPIC, topic
        )

        # Assert
        assert enthusiastic_score > neutral_score

    @pytest.mark.asyncio
    async def test_score_caster_capped_at_one(self, service, mock_host_caster):
        """Test _score_caster_for_segment caps score at 1.0."""
        # Arrange - create caster that would score very high
        super_caster = MagicMock(spec=Caster)
        super_caster.role = CasterRole.HOST
        super_caster.personality_traits_dict = {
            "traits": ["enthusiastic", "analytical", "technical", "knowledgeable", "engaging"]
        }

        topic = MagicMock(spec=Topic)
        topic.topic_title = "Technical Architecture for Business Strategy"

        # Act
        score = await service._score_caster_for_segment(
            super_caster, SegmentType.INTRO, topic
        )

        # Assert - score should not exceed 1.0
        assert score <= 1.0

    @pytest.mark.asyncio
    async def test_score_personality_match_full_overlap(self, service):
        """Test _score_personality_match with full trait overlap."""
        # Arrange
        caster = MagicMock(spec=Caster)
        caster.personality_traits_dict = {"traits": ["a", "b", "c"]}

        # Act
        score = await service._score_personality_match(caster, ["a", "b", "c"])

        # Assert - perfect match
        assert score == 1.0

    @pytest.mark.asyncio
    async def test_score_personality_match_partial_overlap(self, service):
        """Test _score_personality_match with partial trait overlap."""
        # Arrange
        caster = MagicMock(spec=Caster)
        caster.personality_traits_dict = {"traits": ["a", "b"]}

        # Act - 1 overlap out of 3 unique traits
        score = await service._score_personality_match(caster, ["a", "c", "d"])

        # Assert - Jaccard: 1 / 4 = 0.25
        assert score == pytest.approx(0.25)

    @pytest.mark.asyncio
    async def test_score_personality_match_no_overlap(self, service):
        """Test _score_personality_match with no trait overlap."""
        # Arrange
        caster = MagicMock(spec=Caster)
        caster.personality_traits_dict = {"traits": ["a", "b"]}

        # Act
        score = await service._score_personality_match(caster, ["c", "d"])

        # Assert - no overlap
        assert score == 0.0

    @pytest.mark.asyncio
    async def test_score_personality_match_empty_required(self, service):
        """Test _score_personality_match with empty required traits."""
        # Arrange
        caster = MagicMock(spec=Caster)
        caster.personality_traits_dict = {"traits": ["a", "b"]}

        # Act
        score = await service._score_personality_match(caster, [])

        # Assert - neutral score
        assert score == 0.5

    @pytest.mark.asyncio
    async def test_has_personality_diversity_with_unique_traits(self, service):
        """Test _has_personality_diversity returns True for unique traits."""
        # Arrange
        selected = [MagicMock(spec=Caster)]
        selected[0].personality_traits_dict = {"traits": ["a", "b"]}

        candidate = MagicMock(spec=Caster)
        candidate.personality_traits_dict = {"traits": ["c", "d"]}

        # Act
        result = await service._has_personality_diversity(selected, candidate)

        # Assert - candidate has unique traits
        assert result is True

    @pytest.mark.asyncio
    async def test_has_personality_diversity_with_overlapping_traits(self, service):
        """Test _has_personality_diversity returns False for overlapping traits."""
        # Arrange
        selected = [MagicMock(spec=Caster)]
        selected[0].personality_traits_dict = {"traits": ["a", "b", "c"]}

        candidate = MagicMock(spec=Caster)
        candidate.personality_traits_dict = {"traits": ["a", "b"]}  # Subset of selected

        # Act
        result = await service._has_personality_diversity(selected, candidate)

        # Assert - no unique traits
        assert result is False

    @pytest.mark.asyncio
    async def test_has_personality_diversity_empty_traits_ok(self, service):
        """Test _has_personality_diversity returns True for empty traits."""
        # Arrange
        selected = [MagicMock(spec=Caster)]
        selected[0].personality_traits_dict = {"traits": ["a", "b"]}

        candidate = MagicMock(spec=Caster)
        candidate.personality_traits_dict = {"traits": []}

        # Act
        result = await service._has_personality_diversity(selected, candidate)

        # Assert - empty traits are allowed
        assert result is True

    @pytest.mark.asyncio
    async def test_match_casters_limits_to_three_for_content(
        self, service, mock_session
    ):
        """Test match_casters_to_segment limits to 3 casters for content segments."""
        # Arrange - create 5 casters
        casters = []
        for i in range(5):
            c = MagicMock(spec=Caster)
            c.caster_id = i
            c.role = CasterRole.GUEST if i > 0 else CasterRole.HOST
            c.personality_traits_dict = {"traits": [f"trait_{i}"]}
            casters.append(c)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = casters
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.NEWS,
        )

        # Assert - should return at most 3 casters
        assert len(result) <= 3

    @pytest.mark.asyncio
    async def test_match_casters_passes_topic_for_scoring(
        self, service, mock_session, mock_host_caster, mock_topic
    ):
        """Test match_casters_to_segment passes topic to scoring."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_host_caster]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.match_casters_to_segment(
            podcast_id=1,
            segment_type=SegmentType.TOPIC,
            topic=mock_topic,
        )

        # Assert - should process with topic
        assert len(result) == 1
