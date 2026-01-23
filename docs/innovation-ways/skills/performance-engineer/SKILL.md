---
name: performance-optimization
description: Optimize application and system performance with observability, tracing, caching, and load testing. Use when asked to improve performance, add monitoring, optimize slow code, or scale systems (e.g., "why is this slow?", "add observability", "optimize performance", "implement caching", "load test the API").
---

# Performance Engineering

Optimize performance through systematic profiling, observability implementation, and optimization patterns.

## Performance Analysis Process

### 1. Measure First
```
Never optimize without measuring
Profile → Identify → Optimize → Verify
```

### 2. Identify Bottlenecks

| Layer | Tools | Common Issues |
|-------|-------|---------------|
| Application | Profilers, APM | Slow functions, memory leaks |
| Database | EXPLAIN ANALYZE | Missing indexes, N+1 queries |
| Network | Tracing | Latency, serialization |
| Infrastructure | Metrics | CPU, memory, disk I/O |

## Observability Stack

### OpenTelemetry Integration

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

# Setup tracer
provider = TracerProvider()
processor = BatchSpanProcessor(OTLPSpanExporter())
provider.add_span_processor(processor)
trace.set_tracer_provider(provider)

tracer = trace.get_tracer(__name__)

# Usage
@tracer.start_as_current_span("process_episode")
async def process_episode(episode_id: int):
    span = trace.get_current_span()
    span.set_attribute("episode.id", episode_id)

    with tracer.start_as_current_span("fetch_data"):
        data = await fetch_episode_data(episode_id)

    with tracer.start_as_current_span("generate_audio"):
        audio = await generate_audio(data)

    return audio
```

### Metrics Collection

```python
from prometheus_client import Counter, Histogram, Gauge

# Request metrics
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_LATENCY = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 5.0]
)

# Business metrics
EPISODES_GENERATED = Counter('episodes_generated_total', 'Episodes generated')
QUEUE_SIZE = Gauge('job_queue_size', 'Current job queue size')
```

### Structured Logging

```python
import structlog

logger = structlog.get_logger()

async def process_request(request_id: str, user_id: int):
    log = logger.bind(request_id=request_id, user_id=user_id)

    log.info("processing_started")

    try:
        result = await do_work()
        log.info("processing_completed", duration_ms=result.duration)
    except Exception as e:
        log.error("processing_failed", error=str(e))
        raise
```

## Caching Strategies

### Cache Hierarchy

```
L1: In-Process Cache (fastest, limited size)
L2: Distributed Cache - Redis (fast, shared)
L3: CDN (for static assets)
L4: Database Query Cache
```

### Redis Caching Pattern

```python
import redis.asyncio as redis
from functools import wraps
import json

redis_client = redis.from_url(settings.redis_url)

def cache(ttl_seconds: int = 300, prefix: str = ""):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Build cache key
            key = f"{prefix}:{func.__name__}:{hash((args, tuple(kwargs.items())))}"

            # Try cache
            cached = await redis_client.get(key)
            if cached:
                return json.loads(cached)

            # Execute and cache
            result = await func(*args, **kwargs)
            await redis_client.setex(
                key,
                ttl_seconds,
                json.dumps(result, default=str)
            )
            return result
        return wrapper
    return decorator

# Usage
@cache(ttl_seconds=300, prefix="podcasts")
async def get_podcast_details(podcast_id: int) -> dict:
    # Expensive operation
    ...
```

### Cache Invalidation

```python
async def invalidate_podcast_cache(podcast_id: int):
    pattern = f"podcasts:*:{podcast_id}*"
    keys = await redis_client.keys(pattern)
    if keys:
        await redis_client.delete(*keys)

# Invalidate on update
async def update_podcast(podcast_id: int, data: PodcastUpdate):
    result = await service.update(podcast_id, data)
    await invalidate_podcast_cache(podcast_id)
    return result
```

## Load Testing

### Locust Test

```python
from locust import HttpUser, task, between

class PodcastUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        # Login
        response = self.client.post("/auth/login", json={
            "email": "test@example.com",
            "password": "testpass123"
        })
        self.token = response.json()["access_token"]
        self.client.headers = {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def list_podcasts(self):
        self.client.get("/api/v1/podcasts")

    @task(2)
    def get_episodes(self):
        self.client.get("/api/v1/podcasts/1/episodes")

    @task(1)
    def create_episode(self):
        self.client.post("/api/v1/episodes", json={
            "podcast_id": 1,
            "title": "Test Episode"
        })
```

## Core Web Vitals

### Frontend Performance

| Metric | Target | Optimization |
|--------|--------|--------------|
| LCP (Largest Contentful Paint) | < 2.5s | Optimize images, SSR |
| FID (First Input Delay) | < 100ms | Code splitting, defer JS |
| CLS (Cumulative Layout Shift) | < 0.1 | Reserve space for images |

### React Optimization

```tsx
// Code splitting
const HeavyComponent = lazy(() => import('./HeavyComponent'));

// Memoization
const ExpensiveList = memo(function ExpensiveList({ items }) {
  return items.map(item => <Item key={item.id} {...item} />);
});

// Virtualization for long lists
import { FixedSizeList } from 'react-window';

function VirtualList({ items }) {
  return (
    <FixedSizeList
      height={400}
      width={300}
      itemCount={items.length}
      itemSize={50}
    >
      {({ index, style }) => (
        <div style={style}>{items[index].name}</div>
      )}
    </FixedSizeList>
  );
}
```

## Performance Checklist

### Backend
- [ ] Database queries optimized (EXPLAIN ANALYZE)
- [ ] Appropriate indexes created
- [ ] N+1 queries eliminated
- [ ] Connection pooling configured
- [ ] Response compression enabled
- [ ] Async I/O used throughout

### Caching
- [ ] Cache strategy defined per endpoint
- [ ] Cache invalidation implemented
- [ ] Cache-Control headers set
- [ ] CDN configured for static assets

### Monitoring
- [ ] APM/tracing implemented
- [ ] Key metrics dashboarded
- [ ] Alerts configured for SLOs
- [ ] Error tracking enabled

## Output Requirements

1. **Measure before/after**: Quantify improvements
2. **Identify root cause**: Don't optimize symptoms
3. **Document trade-offs**: Caching adds complexity
4. **Set SLOs**: Define target performance

## Anti-Patterns

- **Don't optimize prematurely**: Measure first
- **Don't cache everything**: Adds complexity
- **Don't ignore the database**: Often the bottleneck
- **Don't forget invalidation**: Stale cache is a bug
