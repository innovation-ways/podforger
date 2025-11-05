"""
Caster Matching Service

Personality-based role assignment for multi-speaker dynamics.
"""

import structlog
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.caster import Caster, CasterRole
from app.models.topic import Topic
from app.models.episode import SegmentType

logger = structlog.get_logger(__name__)


class CasterMatchingService:
    """Service for matching casters to segment types based on personality."""

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def match_casters_to_segment(
        self,
        podcast_id: int,
        segment_type: SegmentType,
        topic: Optional[Topic] = None,
    ) -> list[Caster]:
        """
        Match casters to segment type based on roles and personalities.

        Args:
            podcast_id: Podcast ID
            segment_type: Type of segment
            topic: Optional topic for personality matching

        Returns:
            List of matched casters in speaking order
        """
        logger.info(
            "Matching casters to segment",
            podcast_id=podcast_id,
            segment_type=segment_type,
            topic_id=topic.topic_id if topic else None,
        )

        # Get all active casters for podcast
        result = await self.db.execute(
            select(Caster).where(
                and_(Caster.podcast_id == podcast_id, Caster.is_active == True)  # noqa: E712
            )
        )
        casters = result.scalars().all()

        if not casters:
            logger.warning("No active casters found", podcast_id=podcast_id)
            return []

        # Score and rank casters for this segment
        caster_scores = []
        for caster in casters:
            score = await self._score_caster_for_segment(caster, segment_type, topic)
            caster_scores.append((caster, score))

        # Sort by score (highest first), then by role priority
        role_priority = {
            CasterRole.HOST: 2,
            CasterRole.GUEST: 1,
        }

        caster_scores.sort(
            key=lambda x: (x[1], role_priority.get(x[0].role, 0)), reverse=True
        )

        # Select appropriate number of casters based on segment type
        if segment_type in [SegmentType.MAIN_TRANSITION, SegmentType.QUICK_TRANSITION]:
            # Transitions: prefer host, single caster
            for caster, score in caster_scores:
                if caster.role == CasterRole.HOST:
                    return [caster]
            return [caster_scores[0][0]] if caster_scores else []

        elif segment_type in [SegmentType.INTRO, SegmentType.OUTRO]:
            # Intro/outro: all casters, role-ordered
            matched = [c for c, _ in caster_scores]
            return matched

        else:
            # News/topic: minimum 2 for dialogue, prefer diverse personalities
            if len(caster_scores) == 1:
                return [caster_scores[0][0]]

            # Select top 2-3 with personality diversity
            selected = [caster_scores[0][0]]  # Highest score first

            for caster, score in caster_scores[1:]:
                if len(selected) >= 3:
                    break
                # Check personality diversity
                if await self._has_personality_diversity(selected, caster):
                    selected.append(caster)

            # Ensure at least 2 casters for dialogue
            if len(selected) == 1 and len(caster_scores) > 1:
                selected.append(caster_scores[1][0])

            return selected

    async def _score_caster_for_segment(
        self, caster: Caster, segment_type: SegmentType, topic: Optional[Topic]
    ) -> float:
        """
        Score caster suitability for segment.

        Args:
            caster: Caster to score
            segment_type: Segment type
            topic: Optional topic for matching

        Returns:
            Score (0.0-1.0)
        """
        score = 0.5  # Base score

        # Role-based scoring
        if segment_type in [SegmentType.INTRO, SegmentType.OUTRO]:
            if caster.role == CasterRole.HOST:
                score += 0.3
            elif caster.role == CasterRole.GUEST:
                score += 0.2

        elif segment_type in [SegmentType.MAIN_TRANSITION, SegmentType.QUICK_TRANSITION]:
            if caster.role == CasterRole.HOST:
                score += 0.4
            elif caster.role == CasterRole.GUEST:
                score += 0.2

        # Personality-based scoring for content segments
        if segment_type in [SegmentType.NEWS, SegmentType.TOPIC] and topic:
            traits = caster.personality_traits_dict.get("traits", [])

            # Technical topics prefer analytical casters
            if any(
                keyword in topic.topic_title.lower()
                for keyword in ["technical", "engineering", "architecture", "algorithm"]
            ):
                if "analytical" in traits or "technical" in traits:
                    score += 0.2

            # Business topics prefer knowledgeable casters
            if any(
                keyword in topic.topic_title.lower()
                for keyword in ["business", "market", "strategy", "finance"]
            ):
                if "knowledgeable" in traits or "analytical" in traits:
                    score += 0.2

            # General topics benefit from enthusiasm
            if "enthusiastic" in traits or "engaging" in traits:
                score += 0.1

        return min(score, 1.0)

    async def _score_personality_match(
        self, caster: Caster, required_traits: list[str]
    ) -> float:
        """
        Score personality trait match.

        Args:
            caster: Caster to score
            required_traits: List of desired traits

        Returns:
            Match score (0.0-1.0)
        """
        caster_traits = set(caster.personality_traits_dict.get("traits", []))
        required_set = set(required_traits)

        if not required_set:
            return 0.5  # Neutral score

        # Jaccard similarity
        intersection = len(caster_traits & required_set)
        union = len(caster_traits | required_set)

        if union == 0:
            return 0.0

        return intersection / union

    async def _has_personality_diversity(
        self, selected_casters: list[Caster], candidate: Caster
    ) -> bool:
        """
        Check if candidate adds personality diversity.

        Args:
            selected_casters: Already selected casters
            candidate: Candidate caster

        Returns:
            True if candidate adds diversity
        """
        candidate_traits = set(candidate.personality_traits_dict.get("traits", []))

        # Collect all traits from selected casters
        selected_traits = set()
        for caster in selected_casters:
            selected_traits.update(caster.personality_traits_dict.get("traits", []))

        # Check if candidate has unique traits
        unique_traits = candidate_traits - selected_traits

        return len(unique_traits) > 0 or len(candidate_traits) == 0  # Empty traits OK
