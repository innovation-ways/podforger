"""
Articles API endpoints.

Provides article-related operations including classification status.
"""

import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.associations import PodcastRSSSource
from app.models.classification import RSSArticleClassification
from app.models.rss import RSSArticle
from app.models.user import User

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/articles", tags=["articles"])


@router.get(
    "/unclassified/count",
    summary="Get unclassified article count",
    description="Count articles that haven't been classified for a specific podcast.",
)
async def get_unclassified_count(
    podcast_id: int = Query(
        ...,
        alias="podcastId",
        description="Podcast ID to check unclassified articles for"
    ),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
    """
    Get count of unclassified articles for a podcast.

    Unclassified articles are those from RSS sources associated with the podcast
    that don't have a classification entry for this podcast_id.

    Args:
        podcast_id: Podcast ID to check (accepts 'podcastId' or 'podcast_id' in query)
        session: Database session
        current_user: Current authenticated user

    Returns:
        Dict with 'count' key containing number of unclassified articles
    """
    logger.debug(
        "api_get_unclassified_count",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
    )

    # Build query: articles from podcast's RSS sources that aren't classified
    # for this podcast
    subquery = (
        select(RSSArticle.article_id)
        .select_from(RSSArticle)
        .join(
            PodcastRSSSource,
            RSSArticle.source_id == PodcastRSSSource.rss_id,
        )
        .where(PodcastRSSSource.podcast_id == podcast_id)
        .where(
            ~exists(
                select(1)
                .select_from(RSSArticleClassification)
                .where(
                    and_(
                        RSSArticleClassification.article_id == RSSArticle.article_id,
                        RSSArticleClassification.podcast_id == podcast_id,
                    )
                )
            )
        )
    )

    # Count the results
    count_query = select(func.count()).select_from(subquery.subquery())
    result = await session.execute(count_query)
    count = result.scalar() or 0

    logger.debug(
        "unclassified_count_result",
        podcast_id=podcast_id,
        count=count,
    )

    return {"count": count}
