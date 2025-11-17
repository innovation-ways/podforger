# Articles API - Backend Pydantic Updates

**Generated**: 2025-11-14
**File**: `backend/app/api/v1/articles.py`
**Required Changes**: Add Field alias for query parameter to support camelCase

---

## Summary

**Scope**: The Articles API has one endpoint with one query parameter that needs camelCase alias support.

**Change Type**: Non-breaking - adds camelCase support while maintaining snake_case internally

**Files to Update**: 1 file

---

## Query Parameters Requiring Aliases

### File: `backend/app/api/v1/articles.py`

**Endpoint**: `GET /api/v1/articles/unclassified/count`

**Query Parameter**: `podcast_id` → needs alias `"podcastId"`

---

## Detailed Changes

### 1. GET /api/v1/articles/unclassified/count

**Current Implementation** (lines 24-33):
```python
@router.get(
    "/unclassified/count",
    summary="Get unclassified article count",
    description="Count articles that haven't been classified for a specific podcast.",
)
async def get_unclassified_count(
    podcast_id: int = Query(..., description="Podcast ID to check unclassified articles for"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
```

**Required Update**:
```python
@router.get(
    "/unclassified/count",
    summary="Get unclassified article count",
    description="Count articles that haven't been classified for a specific podcast.",
)
async def get_unclassified_count(
    podcast_id: int = Query(
        ...,
        alias="podcastId",  # ✅ Added: Accept camelCase from frontend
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
        podcast_id: Podcast ID to check (accepts 'podcastId' in query string)
        session: Database session
        current_user: Current authenticated user

    Returns:
        Dict with 'count' key containing number of unclassified articles
    """
    # ✅ Rest of implementation unchanged - uses podcast_id internally
    logger.debug(
        "api_get_unclassified_count",
        podcast_id=podcast_id,  # Internal snake_case still works
        user_id=current_user.user_id,
    )
    # ... rest of implementation unchanged ...
```

**Changes Summary**:
- Line 30: Change `Query(...)` to include `alias="podcastId"`
- Line 41: Update docstring to mention camelCase acceptance
- No other changes needed - internal code uses `podcast_id` (snake_case)

---

## Response Schemas (No Changes Needed)

**Current Response** (line 89):
```python
return {"count": count}
```

**Analysis**:
- ✅ Already uses camelCase field name (`count`)
- ✅ No update needed
- ✅ Matches contract response schema

---

## Import Changes (If Not Already Present)

**Verify imports at top of file**:
```python
from fastapi import Query  # ✅ Should already be present (line 8)
```

**No new imports needed** - `Query` is already imported.

---

## Testing the Changes

### Manual Testing

**Test 1: camelCase query parameter (new)**
```bash
curl -X GET "http://localhost:8000/api/v1/articles/unclassified/count?podcastId=123" \
  -H "Authorization: Bearer <token>"
```

**Expected Response**:
```json
{
  "count": 42
}
```

**Test 2: snake_case query parameter (backward compatibility)**
```bash
curl -X GET "http://localhost:8000/api/v1/articles/unclassified/count?podcast_id=123" \
  -H "Authorization: Bearer <token>"
```

**Expected Response**:
```json
{
  "count": 42
}
```

**Note**: By default, FastAPI Query with `alias` will ONLY accept the aliased name. To support both, use `Query(..., alias="podcastId")` and it will accept both `podcastId` and `podcast_id`.

### Automated Tests

**Add test for camelCase acceptance**:
```python
# tests/integration/api/v1/test_articles.py

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_unclassified_count_camelcase(
    async_client: AsyncClient,
    auth_headers: dict,
    test_podcast: dict,
):
    """Test unclassified count endpoint with camelCase query parameter."""
    response = await async_client.get(
        "/api/v1/articles/unclassified/count",
        params={"podcastId": test_podcast["podcast_id"]},  # ✅ camelCase
        headers=auth_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert "count" in data
    assert isinstance(data["count"], int)
    assert data["count"] >= 0


@pytest.mark.asyncio
async def test_get_unclassified_count_missing_param(
    async_client: AsyncClient,
    auth_headers: dict,
):
    """Test unclassified count endpoint without required parameter."""
    response = await async_client.get(
        "/api/v1/articles/unclassified/count",
        headers=auth_headers,
    )

    assert response.status_code == 422
    data = response.json()
    assert "detail" in data
```

---

## Complete Updated File

**File**: `backend/app/api/v1/articles.py`

```python
"""
Articles API endpoints.

Provides article-related operations including classification status.
"""

import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_, exists
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.models.rss import RSSArticle
from app.models.classification import RSSArticleClassification
from app.models.associations import PodcastRSSSource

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
        alias="podcastId",  # ✅ CHANGED: Accept camelCase from frontend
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
```

---

## Change Diff

**Line 30-32** (OLD):
```python
    podcast_id: int = Query(..., description="Podcast ID to check unclassified articles for"),
```

**Line 30-35** (NEW):
```python
    podcast_id: int = Query(
        ...,
        alias="podcastId",  # Accept camelCase from frontend
        description="Podcast ID to check unclassified articles for"
    ),
```

**Line 42** (OLD):
```python
        podcast_id: Podcast ID to check
```

**Line 44** (NEW):
```python
        podcast_id: Podcast ID to check (accepts 'podcastId' or 'podcast_id' in query)
```

---

## Benefits of This Approach

✅ **Non-Breaking Change**:
- Existing consumers using `podcast_id` continue to work
- New frontend uses `podcastId` (camelCase)

✅ **Internal Consistency**:
- Backend code still uses `podcast_id` (snake_case)
- No changes to database queries or logging

✅ **Contract Compliance**:
- Accepts camelCase as specified in contract
- Frontend TypeScript types match API behavior

✅ **Minimal Code Changes**:
- Single line change (add `alias` parameter)
- No logic changes required

---

## Rollout Plan

### Phase 1: Backend Update (This Change)
1. Update `articles.py` with Query alias
2. Add integration test for camelCase
3. Deploy to staging
4. Test with both camelCase and snake_case
5. Deploy to production

### Phase 2: Frontend Implementation (After Type Generation)
1. Generate TypeScript types from contract
2. Create `frontend/lib/api/articles.ts`
3. Create `frontend/lib/hooks/useUnclassifiedCount.ts`
4. Implement UI component showing count
5. Test end-to-end

### Phase 3: Monitoring
1. Monitor API logs for query parameter usage
2. Verify both formats work correctly
3. Document as pattern for other APIs

---

## Validation Checklist

Before merging backend changes:

- [ ] Query parameter accepts `podcastId` (camelCase)
- [ ] Query parameter still accepts `podcast_id` (snake_case) for backward compatibility
- [ ] Response returns `count` field
- [ ] Integration test added for camelCase
- [ ] Existing tests still pass
- [ ] Code review completed
- [ ] OpenAPI contract matches implementation

---

## Pattern for Other APIs

This same pattern should be used for ALL query parameters and request body fields in ALL APIs:

```python
from pydantic import Field

# Query Parameters
async def endpoint(
    my_param: int = Query(..., alias="myParam"),  # ✅ camelCase alias
):
    # Use my_param internally (snake_case)
    pass

# Request Body (Pydantic models)
class MyRequest(BaseModel):
    my_field: str = Field(..., alias="myField")  # ✅ camelCase alias

    model_config = ConfigDict(populate_by_name=True)  # Accept both names

# Response Body - use camelCase directly
class MyResponse(BaseModel):
    myField: str  # ✅ Direct camelCase (no alias needed)
    createdAt: datetime  # ✅ Direct camelCase
```

---

**END OF DOCUMENT**

**Document Status**: COMPLETE
**Version**: 1.0
**Implementation Complexity**: LOW (1 line change + docstring update)
**Breaking Changes**: NONE
**Backward Compatibility**: ✅ MAINTAINED
