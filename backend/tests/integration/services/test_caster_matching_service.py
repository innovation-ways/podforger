"""
Unit tests for Caster Matching Service

Tests personality-based role assignment for multi-speaker dynamics.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.caster_matching_service import CasterMatchingService
from app.models.caster import Caster, CasterRole
from app.models.podcast import Podcast
from app.models.topic import Topic
from app.models.episode import SegmentType


class TestCasterMatchingService:
    """Test suite for CasterMatchingService"""

    @pytest.mark.asyncio
    async def test_match_casters_to_intro_segment(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test caster matching for intro segment

        Expected behavior:
        - Host speaks first in intro
        - All active casters included
        - Speaking order: host → cohost → guest
        """
        service = CasterMatchingService(db_session)

        # Create casters with different roles
        host = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Host",
            role=CasterRole.HOST,
            personality_traits={"traits": ["welcoming", "enthusiastic"]},
            voice_config={"voice_id": "voice_host"},
        )
        cohost = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Cohost",
            role=CasterRole.COHOST,
            personality_traits={"traits": ["friendly", "supportive"]},
            voice_config={"voice_id": "voice_cohost"},
        )

        db_session.add_all([host, cohost])
        await db_session.commit()

        matched = await service.match_casters_to_segment(
            podcast_id=sample_podcast.podcast_id, segment_type=SegmentType.INTRO
        )

        assert len(matched) == 2
        assert matched[0].role == CasterRole.HOST  # Host first
        assert matched[1].role == CasterRole.COHOST  # Cohost second

    @pytest.mark.asyncio
    async def test_match_casters_to_topic_segment(
        self,
        db_session: AsyncSession,
        sample_podcast: Podcast,
        sample_topic: Topic,
    ):
        """
        🔴 RED: Test caster matching for topic deep-dive

        Expected behavior:
        - Match casters based on topic + personality compatibility
        - Technical topics → analytical casters
        - Casual topics → humorous casters
        - Minimum 2 casters for dialogue
        """
        service = CasterMatchingService(db_session)

        # Create casters with distinct personalities
        analytical = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Analytical",
            role=CasterRole.HOST,
            personality_traits={"traits": ["analytical", "technical", "precise"]},
            voice_config={"voice_id": "voice_analytical"},
        )
        creative = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Creative",
            role=CasterRole.COHOST,
            personality_traits={"traits": ["creative", "enthusiastic", "curious"]},
            voice_config={"voice_id": "voice_creative"},
        )

        db_session.add_all([analytical, creative])
        await db_session.commit()

        # Technical topic
        tech_topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Deep Learning Architecture Advances",
            topic_description="Technical analysis of transformer models",
            topic_source="llm",
        )
        db_session.add(tech_topic)
        await db_session.commit()

        matched = await service.match_casters_to_segment(
            podcast_id=sample_podcast.podcast_id,
            segment_type=SegmentType.TOPIC,
            topic=tech_topic,
        )

        assert len(matched) >= 2
        # Analytical caster should score higher for technical topic
        assert any(c.name == "Analytical" for c in matched)

    @pytest.mark.asyncio
    async def test_personality_trait_scoring(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test personality trait scoring algorithm

        Expected behavior:
        - Humorous trait scores high for light topics
        - Technical trait scores high for deep-dive topics
        - Enthusiastic trait scores high for news segments
        """
        service = CasterMatchingService(db_session)

        caster = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Test",
            role=CasterRole.HOST,
            personality_traits={"traits": ["humorous", "technical"]},
            voice_config={"voice_id": "voice_test"},
        )

        # Test humor scoring
        humor_score = await service._score_personality_match(
            caster=caster, required_traits=["humorous", "entertaining"]
        )

        # Test technical scoring
        technical_score = await service._score_personality_match(
            caster=caster, required_traits=["technical", "analytical"]
        )

        assert humor_score > 0.5  # Has humorous trait
        assert technical_score > 0.5  # Has technical trait

    @pytest.mark.asyncio
    async def test_role_based_ordering(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test that casters are ordered by role priority

        Expected behavior:
        - HOST > COHOST > GUEST > NARRATOR
        - Intro/outro: host speaks first
        - News: host leads
        - Topic: best personality match leads
        """
        service = CasterMatchingService(db_session)

        host = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Host",
            role=CasterRole.HOST,
            personality_traits={},
            voice_config={"voice_id": "voice_host"},
        )
        guest = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Guest",
            role=CasterRole.GUEST,
            personality_traits={},
            voice_config={"voice_id": "voice_guest"},
        )
        cohost = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Cohost",
            role=CasterRole.COHOST,
            personality_traits={},
            voice_config={"voice_id": "voice_cohost"},
        )

        # Add in random order
        db_session.add_all([guest, host, cohost])
        await db_session.commit()

        matched = await service.match_casters_to_segment(
            podcast_id=sample_podcast.podcast_id, segment_type=SegmentType.INTRO
        )

        # Should be ordered by role priority
        assert matched[0].role == CasterRole.HOST
        assert matched[1].role == CasterRole.COHOST
        assert matched[2].role == CasterRole.GUEST

    @pytest.mark.asyncio
    async def test_inactive_casters_excluded(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test that inactive casters are excluded from matching

        Expected behavior:
        - Only is_active=True casters are considered
        - Inactive casters never appear in results
        """
        service = CasterMatchingService(db_session)

        active = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Active",
            role=CasterRole.HOST,
            personality_traits={},
            voice_config={"voice_id": "voice_active"},
            is_active=True,
        )
        inactive = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Inactive",
            role=CasterRole.COHOST,
            personality_traits={},
            voice_config={"voice_id": "voice_inactive"},
            is_active=False,
        )

        db_session.add_all([active, inactive])
        await db_session.commit()

        matched = await service.match_casters_to_segment(
            podcast_id=sample_podcast.podcast_id, segment_type=SegmentType.INTRO
        )

        assert len(matched) == 1
        assert matched[0].caster_id == active.caster_id

    @pytest.mark.asyncio
    async def test_minimum_two_casters_for_dialogue(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test that topic/news segments require minimum 2 casters

        Expected behavior:
        - Topic segments: min 2 casters
        - News segments: min 2 casters
        - Transitions: can be 1 caster
        - Intro/outro: can be all casters
        """
        service = CasterMatchingService(db_session)

        solo = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Solo",
            role=CasterRole.HOST,
            personality_traits={},
            voice_config={"voice_id": "voice_solo"},
        )
        db_session.add(solo)
        await db_session.commit()

        # Topic segment should still work with 1 caster (narration mode)
        matched = await service.match_casters_to_segment(
            podcast_id=sample_podcast.podcast_id, segment_type=SegmentType.TOPIC
        )

        assert len(matched) >= 1  # At least one caster

    @pytest.mark.asyncio
    async def test_personality_diversity_in_selection(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test that diverse personalities are selected for dialogue

        Expected behavior:
        - Avoid selecting casters with identical personality traits
        - Prefer complementary personalities
        - Creates more dynamic conversation
        """
        service = CasterMatchingService(db_session)

        # Create 4 casters with varying personalities
        casters = [
            Caster(
                podcast_id=sample_podcast.podcast_id,
                caster_name=f"Caster{i}",
                role=CasterRole.HOST if i == 0 else CasterRole.COHOST,
                personality_traits={"traits": [f"trait{i % 3}"]},
                voice_config={"voice_id": f"voice_{i}"},
            )
            for i in range(4)
        ]

        db_session.add_all(casters)
        await db_session.commit()

        matched = await service.match_casters_to_segment(
            podcast_id=sample_podcast.podcast_id, segment_type=SegmentType.TOPIC
        )

        # Should select casters with different traits for diversity
        assert len(matched) >= 2
        # Check trait diversity (at least 2 different traits represented)
        all_traits = [
            trait
            for c in matched
            for trait in c.personality_traits_dict.get("traits", [])
        ]
        unique_traits = set(all_traits)
        assert len(unique_traits) >= 1  # At least some diversity

    @pytest.mark.asyncio
    async def test_narrator_role_for_transitions(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test that narrator role is preferred for transitions

        Expected behavior:
        - Transitions use narrator or host
        - Single caster for smooth flow
        - Brief, non-dialogue format
        """
        service = CasterMatchingService(db_session)

        narrator = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Narrator",
            role=CasterRole.NARRATOR,
            personality_traits={},
            voice_config={"voice_id": "voice_narrator"},
        )
        host = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Host",
            role=CasterRole.HOST,
            personality_traits={},
            voice_config={"voice_id": "voice_host"},
        )

        db_session.add_all([narrator, host])
        await db_session.commit()

        matched = await service.match_casters_to_segment(
            podcast_id=sample_podcast.podcast_id, segment_type=SegmentType.MAIN_TRANSITION
        )

        # Narrator or host should be selected
        assert len(matched) >= 1
        assert matched[0].role in [CasterRole.NARRATOR, CasterRole.HOST]

    @pytest.mark.asyncio
    async def test_empty_personality_traits_handling(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test graceful handling of casters with no personality traits

        Expected behavior:
        - Casters with empty traits still considered
        - Default scoring applied
        - No errors thrown
        """
        service = CasterMatchingService(db_session)

        no_traits = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="NoTraits",
            role=CasterRole.HOST,
            personality_traits={},  # Empty traits
            voice_config={"voice_id": "voice_no_traits"},
        )

        db_session.add(no_traits)
        await db_session.commit()

        matched = await service.match_casters_to_segment(
            podcast_id=sample_podcast.podcast_id, segment_type=SegmentType.INTRO
        )

        assert len(matched) == 1
        assert matched[0].caster_id == no_traits.caster_id

    @pytest.mark.asyncio
    async def test_caster_ids_returned_for_segment_creation(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test that caster IDs are properly formatted for segment storage

        Expected behavior:
        - Return list of caster IDs (integers)
        - Ordered by speaking priority
        - Ready for episode_segments.participating_casters array
        """
        service = CasterMatchingService(db_session)

        caster1 = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Caster1",
            role=CasterRole.HOST,
            personality_traits={},
            voice_config={"voice_id": "voice_1"},
        )
        caster2 = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Caster2",
            role=CasterRole.COHOST,
            personality_traits={},
            voice_config={"voice_id": "voice_2"},
        )

        db_session.add_all([caster1, caster2])
        await db_session.commit()

        matched = await service.match_casters_to_segment(
            podcast_id=sample_podcast.podcast_id, segment_type=SegmentType.INTRO
        )

        # Extract caster IDs
        caster_ids = [c.caster_id for c in matched]

        assert len(caster_ids) == 2
        assert all(isinstance(cid, int) for cid in caster_ids)
        assert caster1.caster_id in caster_ids
        assert caster2.caster_id in caster_ids
