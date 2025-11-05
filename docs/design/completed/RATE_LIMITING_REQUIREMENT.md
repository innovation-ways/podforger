# Rate Limiting Requirement for DD-F004

**Issue**: Code review identified missing rate limiting on cover image upload endpoint

**Status**: ⚠️ REQUIRED FOR PRODUCTION

---

## Problem

The podcast cover image upload endpoint (`POST /api/v1/podcasts/upload-cover`) currently has no rate limiting, which exposes the system to:

1. **Abuse**: Malicious users can upload unlimited files
2. **Storage Exhaustion**: Repeated uploads can fill disk space
3. **Resource Consumption**: Large file uploads consume bandwidth and CPU
4. **DOS Attacks**: Automated scripts can overwhelm the service

**Location**: `backend/app/api/v1/podcasts_f004.py:61-91`

---

## Recommended Solution

### Option 1: SlowAPI (Recommended)

SlowAPI is a FastAPI-compatible rate limiter using Redis.

**Installation**:
```bash
pip install slowapi
```

**Add to `requirements.txt`**:
```txt
slowapi==0.1.9
```

**Implementation**:

1. **Create rate limiter configuration** (`backend/app/core/rate_limiter.py`):
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
```

2. **Add to FastAPI app** (`backend/app/main.py`):
```python
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.rate_limiter import limiter

app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

3. **Apply to upload endpoint** (`backend/app/api/v1/podcasts_f004.py`):
```python
from app.core.rate_limiter import limiter

@router.post("/upload-cover", response_model=CoverImageUploadResponse)
@limiter.limit("10/hour")  # 10 uploads per hour per IP
async def upload_cover_image(
    request: Request,  # Add Request dependency
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    # ... existing code ...
```

**Rate Limit Recommendations**:
- **Per IP**: `10/hour` (prevents abuse from single source)
- **Per User**: `20/day` (authenticated users get more quota)
- **Global**: `1000/hour` (protect service-wide)

---

### Option 2: FastAPI-Limiter

Alternative using Redis-based limiter.

**Installation**:
```bash
pip install fastapi-limiter
```

**Configuration**:
```python
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter
import aioredis

@app.on_event("startup")
async def startup():
    redis = await aioredis.from_url("redis://localhost:6379")
    await FastAPILimiter.init(redis)

@router.post("/upload-cover", dependencies=[Depends(RateLimiter(times=10, hours=1))])
async def upload_cover_image(...):
    pass
```

---

### Option 3: Custom User-Based Rate Limiting

For authenticated endpoints, track per-user limits in database.

**Database Table**:
```sql
CREATE TABLE user_rate_limits (
    user_id INT PRIMARY KEY,
    upload_count INT DEFAULT 0,
    last_reset TIMESTAMP
);
```

**Middleware**:
```python
async def check_user_upload_limit(
    db: AsyncSession,
    user_id: int,
    limit: int = 10,
    window_hours: int = 1
) -> bool:
    # Query user's upload count in time window
    # Increment if under limit
    # Raise HTTPException(429) if over limit
    pass
```

---

## Environment Configuration

**Add to `.env.dev`**:
```env
# Rate Limiting
REDIS_URL=redis://localhost:6379/0
RATE_LIMIT_ENABLED=true
RATE_LIMIT_UPLOADS_PER_HOUR=10
RATE_LIMIT_UPLOADS_PER_DAY=20
```

**Add to `backend/app/core/config.py`**:
```python
class Settings(BaseSettings):
    # Rate Limiting
    REDIS_URL: str = "redis://localhost:6379/0"
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_UPLOADS_PER_HOUR: int = 10
    RATE_LIMIT_UPLOADS_PER_DAY: int = 20
```

---

## Testing

**Unit Test** (`backend/tests/test_rate_limiting.py`):
```python
@pytest.mark.asyncio
async def test_upload_rate_limit_exceeded(client, test_user_token):
    """Should reject upload after rate limit reached"""
    headers = {"Authorization": f"Bearer {test_user_token}"}

    # Upload 10 times (within limit)
    for i in range(10):
        response = await client.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": create_test_image()},
            headers=headers
        )
        assert response.status_code == 200

    # 11th upload should fail
    response = await client.post(
        "/api/v1/podcasts/upload-cover",
        files={"file": create_test_image()},
        headers=headers
    )
    assert response.status_code == 429
    assert "rate limit" in response.json()["detail"].lower()
```

---

## Response Format

When rate limit is exceeded:

**Status Code**: `429 Too Many Requests`

**Response Body**:
```json
{
  "detail": "Rate limit exceeded: 10 per 1 hour",
  "retry_after": 3540  // seconds until limit resets
}
```

**Response Headers**:
```
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1698765432
Retry-After: 3540
```

---

## Implementation Checklist

- [ ] Add slowapi to requirements.txt
- [ ] Create rate_limiter.py configuration
- [ ] Add limiter to FastAPI app
- [ ] Apply rate limit to upload endpoint
- [ ] Add environment variables for rate limits
- [ ] Write unit tests for rate limiting
- [ ] Update API documentation with rate limits
- [ ] Add rate limit headers to responses
- [ ] Test with Redis running locally
- [ ] Document rate limits in API docs

---

## Priority

**Production Blocker**: YES

This must be implemented before deploying to production to prevent:
- Storage exhaustion attacks
- Service degradation from abuse
- Unnecessary infrastructure costs

**Timeline**: Implement within 2 hours (straightforward with SlowAPI)

---

## References

- [SlowAPI Documentation](https://github.com/laurentS/slowapi)
- [FastAPI-Limiter](https://github.com/long2ice/fastapi-limiter)
- [Redis Documentation](https://redis.io/docs/)
- [HTTP 429 Status Code](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/429)
