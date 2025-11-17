# AI Agent Prompt: Update Articles API Backend for Contract Compliance

**Contract**: `api-contracts/v1/articles-api.yaml`
**Target Files**: 1 backend API file
**Task**: Add camelCase alias to query parameter
**Standard**: OpenAPI contract uses camelCase, backend internal uses snake_case

---

## Objective

Update the Articles API backend to support camelCase query parameter (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `alias="podcastId"` to the `podcast_id` query parameter
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing functionality
- ✅ Update docstring to reflect camelCase acceptance
- ✅ Response already uses camelCase (`count`) - no changes needed

---

## Files to Update

### File 1: `backend/app/api/v1/articles.py` (1 query parameter update)

---

## File 1: backend/app/api/v1/articles.py

**Location**: `/home/user/podforger/backend/app/api/v1/articles.py`

### Endpoint: GET /api/v1/articles/unclassified/count

**Changes Required**: Add alias to 1 query parameter

---

### Current Code (lines 24-33)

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

---

### Required Update

```python
@router.get(
    "/unclassified/count",
    summary="Get unclassified article count",
    description="Count articles that haven't been classified for a specific podcast.",
)
async def get_unclassified_count(
    podcast_id: int = Query(
        ...,
        alias="podcastId",  # ✅ ADDED: Accept camelCase from frontend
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
        podcast_id: Podcast ID to check (accepts 'podcastId' or 'podcast_id' in query)  # ✅ UPDATED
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

---

### Changes Summary

**Line 30**: Expand `Query(...)` parameter:
- **Before**: `podcast_id: int = Query(..., description="...")`
- **After**: Multi-line with `alias="podcastId"`

**Line 41** (docstring): Update Args section:
- **Before**: `podcast_id: Podcast ID to check`
- **After**: `podcast_id: Podcast ID to check (accepts 'podcastId' or 'podcast_id' in query)`

**No other changes needed** - all internal code continues to use `podcast_id` (snake_case)

---

## Import Requirements

**Verify imports at top of file**:
```python
from fastapi import APIRouter, Depends, Query  # ✅ Query already imported (line 8)
```

**No new imports needed** - `Query` is already imported.

---

## Response Schema (No Changes Needed)

**Current Response** (line 89):
```python
return {"count": count}
```

**Analysis**:
- ✅ Already uses camelCase field name (`count`)
- ✅ No update needed
- ✅ Matches contract response schema perfectly

---

## Complete Updated Code

**Full updated function**:

```python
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

## Testing Requirements

After making the changes, verify that:

### 1. Manual Testing - camelCase Query Parameter

```bash
# Test with camelCase (new standard)
curl -X GET "http://localhost:8000/api/v1/articles/unclassified/count?podcastId=123" \
  -H "Authorization: Bearer <token>"
```

**Expected Response**:
```json
{
  "count": 42
}
```

### 2. Manual Testing - Backward Compatibility

```bash
# Test with snake_case (backward compatibility)
curl -X GET "http://localhost:8000/api/v1/articles/unclassified/count?podcast_id=123" \
  -H "Authorization: Bearer <token>"
```

**Expected Response**:
```json
{
  "count": 42
}
```

**Note**: FastAPI Query with `alias="podcastId"` accepts **both** `podcastId` and `podcast_id` by default.

### 3. Automated Test

Add integration test for camelCase acceptance:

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
async def test_get_unclassified_count_snake_case(
    async_client: AsyncClient,
    auth_headers: dict,
    test_podcast: dict,
):
    """Test backward compatibility with snake_case query parameter."""
    response = await async_client.get(
        "/api/v1/articles/unclassified/count",
        params={"podcast_id": test_podcast["podcast_id"]},  # snake_case
        headers=auth_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert "count" in data
    assert isinstance(data["count"], int)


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


@pytest.mark.asyncio
async def test_get_unclassified_count_unauthorized(
    async_client: AsyncClient,
):
    """Test unclassified count endpoint without authentication."""
    response = await async_client.get(
        "/api/v1/articles/unclassified/count",
        params={"podcastId": 123},
    )

    assert response.status_code == 401
```

---

## Critical Rules

**DO NOT**:
- ❌ Change the internal variable name `podcast_id` (snake_case)
- ❌ Modify the database query logic
- ❌ Change the response structure
- ❌ Remove backward compatibility with snake_case
- ❌ Modify logging statements

**DO**:
- ✅ Only add `alias="podcastId"` parameter to Query()
- ✅ Update docstring to mention both formats
- ✅ Keep all existing functionality intact
- ✅ Maintain internal snake_case usage

---

## Change Diff

**Line 30** (Query parameter):

**OLD**:
```python
    podcast_id: int = Query(..., description="Podcast ID to check unclassified articles for"),
```

**NEW**:
```python
    podcast_id: int = Query(
        ...,
        alias="podcastId",  # Accept camelCase from frontend
        description="Podcast ID to check unclassified articles for"
    ),
```

**Line 41** (Docstring):

**OLD**:
```python
        podcast_id: Podcast ID to check
```

**NEW**:
```python
        podcast_id: Podcast ID to check (accepts 'podcastId' or 'podcast_id' in query)
```

---

## Summary of Changes

| File | Changes Required | Parameters Updated |
|------|-----------------|-------------------|
| articles.py | Add alias to Query parameter | podcast_id → accepts podcastId |
| **TOTAL** | **2 line changes** | **1 parameter** |

---

## Expected Outcome

After applying these changes:

1. ✅ Backend accepts camelCase requests from frontend (`podcastId`)
2. ✅ Backend still accepts snake_case for backward compatibility (`podcast_id`)
3. ✅ Backend returns camelCase responses (`count`)
4. ✅ Internal code still uses snake_case (database compatibility)
5. ✅ OpenAPI contract matches actual API behavior
6. ✅ TypeScript type generation will produce correct types
7. ✅ No breaking changes (dual support during migration)

---

## Validation Command

After making changes, run:
```bash
cd /home/user/podforger/backend

# Run tests
python -m pytest tests/integration/api/v1/test_articles.py -v

# Test manually
# 1. Start backend server
uvicorn app.main:app --reload

# 2. In another terminal, test with camelCase
curl -X GET "http://localhost:8000/api/v1/articles/unclassified/count?podcastId=1" \
  -H "Authorization: Bearer YOUR_TOKEN"

# 3. Test with snake_case (backward compatibility)
curl -X GET "http://localhost:8000/api/v1/articles/unclassified/count?podcast_id=1" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/articles-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/articles-backend-updates.md`
- **Frontend Compliance**: `docs/reports/contract-extraction/articles-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update the `backend/app/api/v1/articles.py` file with the exact changes specified above. This is a very simple change - just add the `alias="podcastId"` parameter to the Query() call and update the docstring. Preserve all existing code and logic.
